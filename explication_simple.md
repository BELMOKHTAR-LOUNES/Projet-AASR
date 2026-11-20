# Explication simple du projet AASR — détection d'attaques zero-day

Ce document explique **ce que j'ai fait, dans l'ordre**, avec des mots simples.
Il complète le rapport technique (`report/rapport.md`) sans le remplacer.

---

## 1. Le but, en une phrase

Apprendre à reconnaître le **trafic réseau normal**, puis vérifier si un détecteur
arrive à repérer des **attaques qu'il n'a jamais vues** pendant son entraînement
(c'est ce qu'on appelle du *zero-day*).

> Règle d'or du projet : **on n'apprend que sur du trafic normal**.
> Aucune attaque n'est utilisée pour construire les modèles du scénario principal.

---

## 2. Les étapes que j'ai suivies (communes aux 5 modèles)

### Étape 1 — Récupérer les données
J'ai téléchargé le jeu de données **UNSW-NB15** (des enregistrements de connexions
réseau, avec une étiquette « normal » ou « attaque », et le nom de la famille
d'attaque quand c'est une attaque).

Petit détail important : les deux fichiers CSV fournis sont découpés « à l'envers »
par rapport à l'habitude (le fichier *training* contient surtout des attaques et le
fichier *testing* surtout du normal). Je les ai donc **fusionnés, mélangés puis
recoupés moi-même**. C'est une source d'erreur classique que j'ai volontairement
corrigée.

### Étape 2 — Nettoyer
- J'ai supprimé la colonne `id` (un identifiant unique, inutile et trompeur).
- J'ai trouvé **94 928 lignes en double** et je les ai enlevées.
- Il reste **162 745 connexions** : 85 722 normales et 77 023 attaques.

Pourquoi c'est crucial ? Si la même connexion se retrouve à la fois dans l'entraînement
et dans le test, le modèle « triche » sans qu'on s'en rende compte.

### Étape 3 — Découper en trois tiroirs
| Tiroir | Contenu | Rôle |
|---|---|---|
| **Train** | 20 000 connexions normales | construire le modèle |
| **Validation** | 5 000 connexions normales | choisir le seuil de décision |
| **Test** | 10 000 normales + attaques | mesurer les performances finales |

J'ai aussi gardé des attaques de côté : 60 % pour le test, 10 % pour régler
certains seuils, 30 % pour simuler de la pollution (scénario S3).

Un audit par **hachage** (une empreinte unique par ligne) confirme qu'il y a
**0 recouvrement** entre les tiroirs.

### Étape 4 — Préparer les nombres
Les modèles ne savent pas lire du texte : j'ai transformé les colonnes catégorielles
en nombres, puis ramené toutes les valeurs à peu près dans la même échelle
(une opération appelée *standardisation*).

**Anti-fuite** : cette transformation est apprise **uniquement sur le normal du train**.
Le test n'a jamais servi à la régler, même pour choisir « telle colonne est utile ».

### Étape 5 — Donner une note d'anomalie
Les 5 modèles ont tous la même interface :

```python
modele.fit(X_train)            # il apprend le normal
note = modele.score_samples(X) # il donne une note à chaque connexion
```

Convention choisie : **plus la note est grande, plus c'est suspect**.
C'est cette convention commune qui permet de comparer des méthodes très
différentes et de calculer des courbes de performance (PR-AUC, ROC-AUC).

### Étape 6 — Choisir un seuil
Une note seule ne dit pas « attaque » ou « normale ». Il faut fixer un seuil.
J'ai testé **4 familles de stratégies** :

1. **Percentiles** : seuil au 95ᵉ, 99ᵉ ou 99,9ᵉ percentile des notes vues sur la validation normale.
2. **F1-max** : seuil qui maximise le F1 (réglé sur des attaques connues, jamais en zero-day).
3. **FPR cible** : seuil qui vise un taux de fausses alertes choisi (1 %).
4. **Médiane + k × MAD** : seuil basé sur la dispersion robuste des notes normales.

Le seuil utilisé dans les tableaux est le **p99** : on accepte 1 % de fausses
alertes sur du trafic normal, et on regarde ce qu'on détecte.

### Étape 7 — Évaluer
J'ai calculé : précision, rappel, F1, PR-AUC, ROC-AUC, taux de fausses alertes
(FPR), taux de fuites (FNR), matrice de confusion, temps d'inférence et coût
opérationnel lié aux fausses alertes. J'ai aussi fait **5 plis de validation
croisée** et **200 tirages bootstrap** pour vérifier que les résultats ne sont
pas dus au hasard.

---

## 3. Les trois scénarios

| Scénario | Question posée | Ce que je fais |
|---|---|---|
| **S1 — Baseline** | Est-ce que ça marche en conditions normales ? | Entraînement sur du normal, test sur normal + toutes les attaques |
| **S2 — Zero-day** | Est-ce que ça marche sur une famille jamais vue ? | Je cache totalement une famille (ex. Shellcode), je l'entraîne sans, je teste dessus |
| **S3 — Pollution** | Que se passe-t-il si des attaques se glissent dans l'entraînement ? | J'injecte 0 %, 1 %, 5 % puis 10 % d'attaques dans le train, et je garde le seuil du modèle propre |

---

## 4. Les 5 modèles, un par un

### 4.1 Isolation Forest — « couper au hasard »

**Idée simple.** On dessine des frontières au hasard dans les données. Une connexion
normale est au milieu du troupeau : il faut beaucoup de coupes pour l'isoler.
Une anomalie est à l'écart : une seule coupe suffit souvent. Le modèle mesure donc
**combien de coupes ont été nécessaires**.

**Ce qu'il apprend.** 200 arbres très courts, chacun sur un petit échantillon
de 256 connexions normales.

**Score.** Une note calculée à partir de la profondeur moyenne de la connexion dans
les arbres : **peu de coupes nécessaires = grosse note suspecte**.

**Réglages.** J'ai gardé les valeurs par défaut recommandées par scikit-learn
(200 arbres, 256 connexions par arbre) : ce modèle n'avait pas besoin de réglage
fin ici, contrairement aux trois suivants.

**Résultat (S1, p99).** F1 = 0,140 ; PR-AUC = 0,886 ; 0,013 ms par flux.

**En clair.** Très rapide, correct pour repérer les gros écarts, mais il laisse
passer la plupart des attaques à 1 % de fausses alertes. En zero-day il détecte
mieux `Generic` (rappel 0,468) que `Shellcode` (0,000).

---

### 4.2 One-Class SVM — « tracer un contour »

**Idée simple.** On trace une espèce de **bulle souple** autour du trafic normal.
Tout ce qui tombe à l'extérieur de la bulle est suspect. Le noyau RBF permet à
la bulle d'avoir une forme tordue plutôt qu'une simple sphère.

**Ce qu'il apprend.** La frontière de la bulle, avec un paramètre `nu` qui fixe
la proportion de points qu'on accepte de laisser dehors. J'ai essayé 3 valeurs de
`nu` et 2 de `gamma` ; les meilleures, retenues sur la validation (jamais sur le
test), sont **nu = 0,05 et gamma = 0,05**.

**Score.** La distance signée à la frontière, prise en sens inverse : plus on est
loin à l'extérieur, plus la note est grande.

**Résultat (S1, p99).** F1 = 0,260 ; PR-AUC = 0,818 ; 0,10 ms par flux.

**En clair.** Meilleur que l'Isolation Forest sur le F1, mais c'est le **plus lent**
des cinq et le moins bon en PR-AUC : sa bulle est trop stricte pour les attaques
dissimulées. Très sensible au réglage de `nu` et `gamma`.

---

### 4.3 LOF — « comparer avec ses voisins »

**Idée simple.** Pour chaque connexion, on regarde ses voisins les plus proches.
J'en ai testé 10, 20 et 50 : **50** a donné la meilleure ROC-AUC sur la validation.
Une connexion normale vit dans un quartier dense. Une anomalie vit dans un quartier
clairsemé : la densité de ses voisins est bien plus faible que la sienne.
Le *Local Outlier Factor* mesure ce décalage de densité **localement**, ce qui lui
permet de repérer des anomalies même dans des zones normalement peu denses.

**Détail technique important.** J'ai utilisé la version `novelty=True`, c'est-à-dire
que le modèle est entraîné sur le normal puis capable de noter de **nouveaux**
flux. La version par défaut de scikit-learn ne sait pas faire ça.

**Score.** L'opposé du facteur d'anomalie renvoyé par scikit-learn.

**Résultat (S1, p99).** F1 = 0,333 ; **PR-AUC = 0,947 (la meilleure)** ; 0,052 ms par flux.

**En clair.** C'est le meilleur pour classer les attaques par « degré de suspicion »
(PR-AUC). En revanche, comme tout modèle à base de distance, il souffre beaucoup
de la pollution : à 10 % d'attaques dans le train, sa PR-AUC tombe à 0,837.

---

### 4.4 Autoencodeur — « recopier puis mesurer l'erreur »

**Idée simple.** C'est un petit réseau de neurones auquel on demande de **recopier
son entrée**. Il est forcé de passer par un goulot d'étranglement (16 valeurs au
lieu de 51), donc il apprend à ne garder que l'essentiel du trafic normal.
Quand on lui présente une attaque, il ne sait pas bien la recopier : **l'erreur de
reconstruction est grande**, et c'est notre note d'anomalie.

**Architecture.** Après sélection, il reste **51 variables**, donc le réseau fait
`51 → 64 → 32 → 16 → 32 → 64 → 51` (détail dans `feature_selection_report.json`),
avec ReLU, entraînement Adam sur 40 époques maximum et **early stopping** sur la
validation normale : on s'arrête dès que l'erreur sur la validation cesse de baisser,
pour éviter d'apprendre par cœur.

**Score.** L'erreur moyenne au carré entre l'entrée et la sortie.

**Résultat (S1, p99).** **F1 = 0,371 (le meilleur)** ; PR-AUC = 0,929 ;
0,0008 ms par flux (presque le plus rapide, derrière K-means à 0,0007).

**En clair.** C'est le meilleur compromis global de ce projet. Il détecte le mieux
les familles zero-day en moyenne (`Generic` 0,730, `Exploits` 0,303). Il est aussi
quasi le plus rapide à l'usage, une fois entraîné. Par contre son entraînement est plus
long et plus sensible à la graine que les méthodes classiques.

---

### 4.5 K-means — « ranger en tiroirs et mesurer l'écart »

**Idée simple.** On range le trafic normal en quelques groupes autour de centres.
J'ai comparé 4, 8 et 16 groupes avec le score de silhouette (une mesure de
« compacteté » calculée sur le normal du train) : **4 groupes** ont été retenus.
Pour une nouvelle connexion, on regarde le centre du groupe le plus proche et on
mesure sa distance. Une connexion conforme tombe près d'un centre ; une attaque
s'en écarte.

**Détail important.** La distance est **divisée par le rayon habituel du groupe**
(la médiane des distances des points du groupe à son centre). Sans ça, un groupe
naturellement très étalé serait toujours noté suspect. Ce sont ces rayons, appris
sur le train, qui servent de référence.

**Score.** Distance au centre le plus proche, normalisée par le rayon de ce centre.

**Résultat (S1, p99).** F1 = 0,107 ; PR-AUC = 0,868 ; 0,0007 ms par flux.

**En clair.** Le plus rapide en inférence, mais le moins performant. Il suppose que
le normal forme des boules compactes, ce qui est trop simpliste pour du trafic réseau.
C'est un bon point de comparaison («baseline naïve »), pas un bon détecteur ici.

---

## 5. Ce que j'ai observé, en résumé

| Modèle | F1 | PR-AUC | ms/flux | Ce que je retiens |
|---|---:|---:|---:|---|
| Isolation Forest | 0,140 | 0,886 | 0,0130 | Rapide, mais beaucoup de fuites |
| One-Class SVM | 0,260 | 0,818 | 0,1000 | Lent et trop strict |
| LOF | 0,333 | **0,947** | 0,0516 | Meilleur classement des suspects |
| Autoencodeur | **0,371** | 0,929 | 0,0008 | Meilleur F1, débit quasi maximal |
| K-means | 0,107 | 0,868 | 0,0007 | Trop simple pour être efficace |

**Trois conclusions principales :**

1. **Le compromis est dur.** À 1 % de fausses alertes, on ne rattrape qu'environ
   un quart des attaques. La précision paraît élevée (0,94 à 0,98) uniquement parce
   que les attaques sont nombreuses dans le test.
2. **En zero-day, tout dépend de la famille.** `Generic` est bien vue (rappel jusqu'à
   0,730) ; `Shellcode`, `Analysis` et `Reconnaissance` se confondent avec le normal
   (rappel ≤ 0,09).
3. **La pollution casse le détecteur.** Le rappel moyen passe de 0,142 à 0,034 quand
   on injecte 10 % d'attaques dans l'entraînement. C'est l'argument le plus fort pour
   nettoyer les données avant entraînement.

---

## 6. Ce que je n'ai pas fait / limites à garder en tête

- Je n'ai **aucun résultat « parfait »** : aucun modèle n'atteint F1 ≥ 0,98 ni
  PR-AUC ≥ 0,99, et je ne l'ai pas masqué.
- Le jeu de données date de 2015 et reste synthétique : ces chiffres ne prouvent pas
  qu'un tel système fonctionnerait tel quel sur un réseau réel aujourd'hui.
- Les familles rares (Worms, Shellcode) ont peu d'exemples : leurs résultats sont
  donc plus incertains, malgré les 200 tirages bootstrap.
- Le seuil p99 est un choix opérationnel arbitraire (1 % de fausses alertes accepté).
  Un autre seuil donnerait un autre compromis ; les courbes et les autres stratégies
  sont dans les figures et les CSV.
- Le trafic chiffré n'est pas traité spécifiquement ici.

---

## 7. Où trouver les détails

- Chiffres bruts : `results/tables/s1_metrics.csv`, `s2_family_metrics.csv`, `s3_pollution.csv`
- Synthèse générée automatiquement : `results/tables/summary.md`
- Rapport complet (15 pages) : `report/rapport.pdf`
- Soutenance (16 diapositives) : `slides/soutenance.pptx`
- Code des modèles : `src/models.py`
- Projet rejoué dans Jupyter : `notebooks/00_projet_complet.ipynb`
- Guide PDF expliquant chaque ligne de ce notebook : `report/guide_code.pdf`
- Commande de reproduction : `python scripts/run_all.py`
