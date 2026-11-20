# Brief pour agent IA — Créer le rapport professionnel du projet AASR

> **Mode d'emploi :** copie tout le contenu de ce fichier dans ton agent IA, dans le dossier
> `C:\Projet_AASR`. L'agent doit produire `report/rapport.md` puis `report/rapport.pdf`.
> Le précédent rapport a été supprimé volontairement : il faut le recréer, pas le compléter.

---

## 0. Ta mission

Tu es un ingénieur senior en cybersécurité et en machine learning. Tu dois rédiger, en
**français**, un **rapport professionnel de 10 à 15 pages** pour un projet universitaire de
Master 1 AASR (Architecture et Administration des Systèmes et Réseaux), sujet 2 :
**détection d'anomalies non supervisée (attaques zero-day)**.

Contraintes absolues :

1. **Aucun chiffre inventé.** Chaque nombre du rapport doit provenir d'une exécution réelle
   présente dans `results/tables/`. Si un chiffre n'est pas dans ce brief ni dans les CSV,
   ne l'écris pas.
2. **Le rapport doit être professionnel** : plan clair, typographie soignée, tableaux
   lisibles, figures légendées et commentées, pas de remplissage.
3. **Le PDF doit faire entre 10 et 15 pages** (idéalement 14-15).
4. **La source Markdown reste modifiable** : produire d'abord `report/rapport.md`, puis
   le PDF avec `python report/build_pdf.py`.
5. **L'honnêteté scientifique prime** : les résultats sont modestes. Ne pas les embellir.
6. **Citer les sources** : articles originaux, documentation, jeu de données.

---

## 1. Identité du projet

| Champ | Valeur |
|---|---|
| Titre | Détection d'anomalies non supervisée — attaques zero-day |
| Option | AASR, Master 1, sujet 2 |
| Jeu de données | UNSW-NB15 (2015, laboratoire) |
| Méthodes comparées | Isolation Forest, One-Class SVM, LOF, autoencodeur, K-means |
| Scénarios | S1 baseline, S2 zero-day par famille, S3 pollution |
| Stratégies de seuil | 4 (+ plusieurs percentiles) |
| Graine | 42 |
| Validation croisée | 5 plis |
| Bootstrap | 200 tirages, intervalles 95 % |
| Durée d'exécution | 991,5 secondes (~16,5 min) sur CPU i5-1135G7, 16 Go RAM |
| Matériel | Windows 11, Python 3.10+, CPU, 8-16 Go RAM |

Fichiers utiles dans le dépôt :

- `src/` : code source du pipeline (8 modules Python)
- `scripts/` : `download_data.py`, `run_all.py`
- `notebooks/` : 4 notebooks d'analyse (exploration, prétraitement, modèles, analyse critique)
- `results/tables/` : 23 fichiers CSV et JSON (les résultats officiels)
- `results/figures/` : 18 figures PNG
- `report/build_pdf.py` : convertisseur Markdown → PDF (ReportLab, déjà présent)
- `report/guide_code.pdf` : guide ligne par ligne du code (document de référence)
- `report/etapes_projet_detaillees.pdf` : les 14 étapes avec le pourquoi (document de référence)

---

## 2. Contexte et problématique

Un réseau reçoit des millions de connexions par jour. Les attaquants inventent sans cesse
de nouvelles attaques, donc une détection par signatures connues est toujours en retard.

**Question centrale :** peut-on apprendre à reconnaître le trafic normal, puis repérer une
attaque jamais vue ?

C'est la **détection d'anomalies non supervisée** : aucune étiquette d'attaque n'est donnée
au modèle pendant l'apprentissage. Le modèle voit seulement du trafic normal. Ce qui s'en
écarte est signalé.

Trois difficultés structurent le rapport :

1. **Le seuil de décision** : à partir de quelle note de suspicion déclenche-t-on une alerte ?
2. **Les faux positifs** : une alerte sur du trafic normal. C'est le vrai problème
   opérationnel : les analystes sont vite débordés.
3. **La pollution** : si des attaques se sont glissées dans le trafic « normal » d'apprentissage,
   la référence apprise est mauvaise.

Ce que la prof regarde : les 5 méthodes sont-elles bien comparées, les 3 scénarios sont-ils
faits, les faux positifs sont-ils discutés, le rapport fait-il 10-15 pages, le dépôt est-il
propre et reproductible, les sources sont-elles citées.

---

## 3. Le jeu de données — faits exacts

UNSW-NB15 est un trafic réseau généré en laboratoire en 2015. Il a été choisi plutôt que
CIC-IDS2017 car les fichiers sont légers (environ 12 Mo) et l'étiquetage plus fiable.
CIC-IDS2017 est volumineux (plusieurs Go) et contient des erreurs d'étiquetage connues.

Les deux fichiers fournis sont découpés « à l'envers » : le fichier *training* contient
surtout des attaques, le fichier *testing* surtout du normal. Le code les fusionne puis
refait son propre découpage.

### Nettoyage (`results/tables/audit_nettoyage.json`)

| Étape | Résultat |
|---|---|
| Lignes brutes | 257 673 |
| Colonnes en entrée | 45 |
| Colonne `id` supprimée | identifiant quasi-identifiant |
| Lignes non finies | 0 |
| Doublons exacts supprimés | 94 928 |
| Lignes restantes | 162 745 |
| Colonnes restantes | 44 |
| Trafic normal | 85 722 |
| Attaques | 77 023 |

### Familles d'attaques

| Famille | Effectif |
|---|---:|
| Normal | 85 722 |
| Exploits | 27 434 |
| Fuzzers | 20 960 |
| Reconnaissance | 9 991 |
| Generic | 7 599 |
| DoS | 5 500 |
| Analysis | 2 032 |
| Backdoor | 1 880 |
| Shellcode | 1 456 |
| Worms | 171 |

Les familles sont très inégales : `Worms` ne compte que 171 exemples. Cette différence
explique les mauvais résultats sur les familles rares.

### Découpage (`results/tables/audit_decoupage.json`)

- Normal : 60 % train / 20 % validation / 20 % test.
- Attaques, **famille par famille** : 10 % réglage / 60 % test / 30 % pollution.
- Plafonds : 20 000 normal train, 5 000 validation, 10 000 test, 6 000 attaques par
  famille en test, 1 500 par famille en réglage.
- Tailles finales : 20 000 / 5 000 / 10 000 normaux ; 29 177 attaques de test,
  5 863 de réglage, 23 107 de pollution.
- Audit par empreinte : `hash_overlaps = {}` → **0 recouvrement** entre les jeux.

---

## 4. Le pipeline, étape par étape (avec le pourquoi)

À intégrer dans la section méthodes du rapport. Chaque étape à un but précis.

1. **Fusionner les deux CSV** — annule le découpage inversé d'origine. Sinon on entraînerait
   sur des attaques en croyant entraîner sur du normal.
2. **Nettoyer** — supprimer `id`, les valeurs non finies, les doublons et les colonnes
   constantes. Les doublons sont une fuite de données ; `id` est un quasi-identifiant.
3. **Découper sans recouvrement** — une seule permutation puis des tranches consécutives.
   Le test ne sert qu'une fois à la fin.
4. **Prétraiter sur le normal uniquement** — `log(1+x)`, centrage-réduction par médiane
   et écart interquartile, bornage ±5, one-hot des variables catégorielles, modalités rares
   regroupées en `_RARE_`. Nécessaire car LOF, SVM et K-means utilisent des distances.
   La médiane résiste aux valeurs extrêmes que l'on cherche justement à détecter.
5. **Sélectionner les variables sans étiquettes** — retrait des colonnes quasi constantes
   puis des colonnes corrélées à plus de 0,95. 60 → **51 variables**. Utiliser `label`
   ici serait une fuite.
6. **Régler les hyperparamètres sur la validation** — jamais sur le test. SVM sur
   10 000 points pour limiter le coût CPU du noyau RBF. Arrêt anticipé de l'autoencodeur
   après 5 époques sans progrès.
7. **Construire les cinq détecteurs avec une interface commune** — `fit(X)` et
   `score_samples(X)`, convention **score grand = suspect**. Indispensable pour comparer
   PR-AUC et ROC-AUC entre méthodes très différentes.
8. **Choisir le seuil** — décision opérationnelle, pas simple détail mathématique.
9. **Évaluer S1, S2, S3** — trois questions distinctes.
10. **Auditer** — fuite, scores suspects, tests de permutation et d'ablation.
11. **Visualiser et rédiger** — figures légendées, rapport, soutenance.

---

## 5. Méthodes et réglages (`results/tables/best_hyperparameters.json`)

Convention universelle : `score_samples(X)` donne une note continue, **plus grande = plus
suspect**. Quand scikit-learn renvoie l'inverse, le code prend l'opposé du score.

| Méthode | Idée | Réglages retenus |
|---|---|---|
| Isolation Forest | Une anomalie est isolée avec peu de coupures aléatoires | 200 arbres, 256 points/arbre |
| One-Class SVM | Bulle souple autour du normal, noyau RBF | `nu = 0,05`, `gamma = 0,05` |
| LOF | Anomalie = quartier moins dense que celui des voisins | 50 voisins, `novelty=True` |
| Autoencodeur | Réseau qui recopie le normal ; attaque mal recopiée | 51→64→32→16→32→64→51, 40 époques max |
| K-means | Attaque = loin du centre de son groupe | 4 groupes, normalisation par rayon médian |

Quatre stratégies de seuil :

1. Percentiles des scores du normal de validation : p95, p99, p99,9.
2. Seuil maximisant le F1 sur un jeu avec attaques de réglage (optimiste en zero-day).
3. Seuil visant un FPR cible (1 % et 0,1 %).
4. Médiane + 3 × MAD (mesure de dispersion robuste).

**Seuil retenu dans les tableaux : p99**, soit 1 % de fausses alertes visé sur la validation.

---

## 6. Protocole des trois scénarios

| Scénario | Question | Protocole |
|---|---|---|
| S1 — Baseline | Est-ce que ça marche en conditions normales ? | Train sur le normal, test sur normal + toutes les attaques |
| S2 — Zero-day | Détecte-t-on une famille jamais vue ? | Une famille cachée à la fois, y compris pour le seuil F1-max ; modèles non réentraînés |
| S3 — Pollution | Que se passe-t-il si le train est pollué ? | Injection de 0/1/5/10 % d'attaques du pool pollution ; seuil figé au modèle propre |

Précisions importantes à écrire dans le rapport :

- En S2, le seuil F1-max est **recalculé sans la famille testée**. Sinon ce ne serait pas du
  zero-day et le résultat serait trop optimiste.
- En S3, le seuil reste celui du modèle propre pour isoler l'effet de l'apprentissage.
- Le test contient 10 000 flux normaux et 29 177 attaques : la précision élevée est donc
  trompeuse,car la prévalence d'attaques est de 74 % dans ce jeu, contre beaucoup moins
  dans un réseau réel.

---

## 7. Résultats officiels — à recopier exactement

### 7.1 S1, seuil p99 (`results/tables/s1_metrics.csv`)

| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

Lecture : meilleur F1 = autoencodeur (0,371) ; meilleure PR-AUC = LOF (0,947) ; meilleur
débit = K-means et autoencodeur. Le rappel plafonne à 0,229 : à 1 % de fausses alertes,
on rate environ trois attaques sur quatre.

### 7.2 Coût opérationnel (`s1_threshold_free_metrics.csv`)

Sur un million de flux par jour et 200 alertes traitables par analyste et par jour :

| Modèle | FPR | Fausses alertes/jour | Journées-analyste/jour |
|---|---:|---:|---:|
| Isolation Forest | 0,0128 | 12 800 | 64 |
| One-Class SVM | 0,0105 | 10 500 | 52,5 |
| LOF | 0,0121 | 12 100 | 60,5 |
| Autoencodeur | 0,0106 | 10 600 | 53 |
| K-means | 0,0112 | 11 200 | 56 |

Le seuil dérive entre validation et test (`09_threshold_drift.png`) : le FPR visé sur la
validation ne se transpose pas exactement sur le test.

### 7.3 Validation croisée et bootstrap

F1 moyens sur 5 plis (`cv_summary.csv`) : autoencodeur 0,324 ; LOF 0,308 ; One-Class SVM
0,251 ; K-means 0,089 ; Isolation Forest 0,044. Ces scores sont plus faibles qu'en S1,
ce qui est attendu avec des découpages différents.

Intervalles de confiance bootstrap à 95 % (`bootstrap_ci.csv`, F1) :

| Modèle | Moyenne | Borne basse | Borne haute |
|---|---:|---:|---:|
| Isolation Forest | 0,139 | 0,134 | 0,145 |
| One-Class SVM | 0,260 | 0,254 | 0,265 |
| LOF | 0,333 | 0,326 | 0,339 |
| Autoencodeur | 0,372 | 0,366 | 0,378 |
| K-means | 0,107 | 0,102 | 0,112 |

L'ordre des modèles est donc stable. `paired_bootstrap.csv` donne les différences
appariées entre modèles.

### 7.4 S2 — rappel par famille cachée, seuil p99 (`s2_family_metrics.csv`)

| Famille | Autoencodeur | Isolation Forest | LOF | One-Class SVM | K-means |
|---|---:|---:|---:|---:|---:|
| Generic | 0,730 | 0,468 | 0,687 | 0,537 | 0,238 |
| Exploits | 0,303 | 0,002 | 0,260 | 0,160 | 0,016 |
| DoS | 0,202 | 0,004 | 0,169 | 0,130 | 0,045 |
| Worms | 0,184 | 0,010 | 0,136 | 0,155 | 0,010 |
| Backdoor | 0,172 | 0,004 | 0,126 | 0,084 | 0,059 |
| Analysis | 0,090 | 0,002 | 0,064 | 0,057 | 0,028 |
| Reconnaissance | 0,050 | 0,001 | 0,037 | 0,024 | 0,012 |
| Fuzzers | 0,039 | 0,005 | 0,021 | 0,034 | 0,026 |
| Shellcode | 0,014 | 0,000 | 0,018 | 0,010 | 0,000 |

Lecture : `Generic` est bien détectée ; `Shellcode`, `Analysis` et `Reconnaissance` sont
quasi invisibles. La détection zero-day dépend fortement de la famille.

### 7.5 S3 — rappel selon la pollution (`s3_pollution.csv`)

| Modèle | 0 % | 1 % | 5 % | 10 % |
|---|---:|---:|---:|---:|
| Autoencodeur | 0,229 | 0,175 | 0,070 | 0,043 |
| Isolation Forest | 0,075 | 0,035 | 0,031 | 0,044 |
| K-means | 0,057 | 0,049 | 0,023 | 0,008 |
| LOF | 0,200 | 0,145 | 0,055 | 0,033 |
| One-Class SVM | 0,150 | 0,127 | 0,053 | 0,041 |

Rappel moyen : **0,142 à 0 % → 0,034 à 10 %**. La pollution détruit la baseline dès 1 %.

### 7.6 Vérification des scores élevés

- Aucun modèle n'atteint 0,98 de F1 ni 0,99 de PR-AUC dans le protocole retenu.
- `results/tables/sanity_flags.csv` est vide.
- Tests faits : étiquettes permutées, ablation de la variable la plus discriminante
  `ct_state_ttl` (`sanity_ablation.csv`).
- `feature_selection_impact.csv` : la sélection supervisée par importance Random Forest
  donne une PR-AUC de **0,992** pour l'autoencodeur. Ce score est une **fuite de données**
  (les étiquettes ont servi à choisir les variables). Il doit être présenté comme
  **avertissement**, jamais comme résultat retenu.
- Protocole retenu (`normal_only_retenu`, 51 variables) : autoencodeur PR-AUC 0,929.

---

## 8. Analyse critique attendue

**Faux positifs.** À 1 % de FPR, environ 10 000 connexions normales sur un million
déclenchent une alerte. La dérive seuil validation/test montre qu'un seuil unique n'est pas
réaliste. Pistes : calibration par segment, listes blanches, agrégation temporelle,
combinaison de modèles.

**Faux négatifs.** `Shellcode`, `Analysis`, `Reconnaissance` sont les plus ratées : leurs
flux sont discrets ou proches du normal. Une méthode purement géométrique ne les distingue
pas. Pistes : features temporelles multi-flux, agrégation sur plusieurs connexions.

**Fuite de données.** `id` supprimé, 94 928 doublons retirés, audit par empreinte à
0 recouvrement, scaler/encodeur/sélection/seuils ajustés sans le test, sélection supervisée
présentée comme contre-exemple.

**Biais du jeu.** UNSW-NB15 date de 2015, est synthétique (laboratoire), ne contient pas de
trafic chiffré moderne, et la distribution des attaques est artificielle. `Worms` n'a que
171 exemples.

**Généralisation.** Les bons résultats sur `Generic` ne garantissent rien pour les autres
familles. Le test croisé sur un second jeu n'a pas été fait faute de temps : à annoncer
comme limite, pas à masquer.

---

## 9. Proposition de déploiement

Figure : `results/figures/16_deploiement.png`.

Sonde sur un port **SPAN** ou **TAP**, en sortie de passerelle ou sur un segment critique.
Extraction des flux avec **Zeek** ou **Suricata**. Baseline normale collectée sur le réseau
cible, puis nettoyée et validée avant apprentissage — réponse directe au problème de
pollution. Modèle recommandé : **autoencodeur** (meilleur F1, 0,0008 ms par flux), avec le
**LOF** en second avis (PR-AUC 0,947). Seuils calibrés par segment avec retour des analystes
du **SOC**, alertes priorisées vers le **SIEM**. Un IDS à signatures (Snort/Suricata) couvre
le connu ; le détecteur d'anomalies couvre l'inconnu. Surveillance de la dérive avec
réentraînement validé.

Points opérationnels : million de flux/jour, CPU modeste, vie privée, risques d'évasion et
d'empoisonnement.

---

## 10. Inventaire des figures (`results/figures/`)

18 PNG. Chaque figure utilisée dans le rapport doit être légendée **et commentée**.

| Fichier | Contenu |
|---|---|
| `01_classes.png` | Distribution des classes et des familles d'attaques |
| `02_boxplots.png` | Boxplots des variables importantes (écheche log) |
| `03_correlation.png` | Matrice de corrélation |
| `04_pca.png` | Projection PCA normal / attaques |
| `05_tsne.png` | Projection t-SNE normal / attaques |
| `06_scores.png` | Distributions des scores par modèle |
| `07_pr_roc.png` | Courbes précision-rappel et ROC des 5 modèles |
| `08_recall_fpr.png` | Rappel en fonction du FPR |
| `09_threshold_drift.png` | Dérive du FPR entre validation et test |
| `10_time_f1.png` | Compromis temps d'inférence / F1 |
| `11_zero_day_families_recall.png` | Rappel par famille en zero-day |
| `12_zero_day_families_pr_auc.png` | PR-AUC par famille en zero-day |
| `13_pollution.png` | Dégradation du rappel sous pollution |
| `14_importance_rf.png` | Importance Random Forest |
| `15_importance_mi.png` | Information mutuelle |
| `16_deploiement.png` | Architecture de déploiement proposée |
| `17_decoupage.png` | Schéma du découpage et des pools d'attaques |
| `18_prevalence.png` | Sensibilité à la prévalence d'attaques |

Figures recommandées pour le rapport (6 à 8 suffisent) : `01`, `07`, `09`, `11`, `13`,
`16`, `17`, et éventuellement `18`.

---

## 11. Inventaire des tableaux (`results/tables/`)

23 fichiers : `audit_decoupage.json`, `audit_nettoyage.json`, `best_hyperparameters.json`,
`bootstrap_ci.csv`, `cv_metrics.csv`, `cv_summary.csv`, `feature_importance.csv`,
`feature_selection_impact.csv`, `feature_selection_report.json`, `hyperparameter_tuning.csv`,
`paired_bootstrap.csv`, `preprocessing_metadata.json`, `prevalence_sweep.csv`,
`run_metadata.json`, `s1_metrics.csv`, `s1_scores.npz`, `s1_threshold_drift.csv`,
`s1_threshold_free_metrics.csv`, `s2_family_metrics.csv`, `s3_pollution.csv`,
`sanity_ablation.csv`, `sanity_flags.csv`, `summary.md`.

---

## 12. Glossaire à insérer dans le rapport

Le rapport doit contenir un tableau « Abréviation / Signification / Explication simple ».
Au minimum : AASR, UNSW-NB15, CIC-IDS2017, IF, SVM, OCSVM, LOF, AE, K-means, RBF, ReLU,
MSE, MLP, PCA, t-SNE, TP, FP, TN, FN, TPR, FPR, FNR, F1, ROC, AUC, ROC-AUC, PR-AUC,
CV, MAD, IQR, log1p, CPU, RAM, CSV, JSON, PDF, PPTX, IDS, IPS, SIEM, SOC, SPAN, TAP,
IP, TCP, UDP.

---

## 13. Spécifications du rapport à produire

### Structure imposée (12 sections)

1. Introduction et problématique
2. Glossaire des abréviations
3. État de l'art court et jeu de données
4. Exploration des données
5. Prétraitement et sélection de variables
6. Méthodes et protocole expérimental
7. Résultats (S1, seuil/FPR, CV/bootstrap, S2, S3, vérification scores)
8. Analyse critique
9. Proposition de déploiement
10. Conclusion et perspectives
11. Bibliographie
12. (Optionnel) Annexes courtes si nécessaire hors du compte de pages

### Style professionnel

- Langue : français. Tutoiement interdit, style impersonnel ou « nous ».
- Titre clair, sous-titres numérotés, paragraphes courts (3-6 lignes).
- Police : Helvetica ou équivalent, corps 9-10 pt, titres 14-18 pt, bleu nuit
  `#1D3557` pour les titres principaux et bleu `#2B7BBA` pour les secondaires.
- Tableaux : en-tête coloré, valeurs numériques alignées, gras sur le meilleur résultat.
- Figures : largeur maximale 12 cm, légende sous la figure, commentaire dans le texte
  qui dit **ce que la figure montre** et **pourquoi c'est important**.
- Mise en page A4, marges 1,8 cm, pied de page avec numéro de page.
- Ne pas dépasser 15 pages : privilégier 6-8 figures et condenser le texte.
- Aucun « remplissage » : chaque paragraphe apporte une information.

### Bibliographie minimale à citer

- Liu, Ting & Zhou (2008), *Isolation Forest*, ICDM.
- Schölkopf et al. (2001), *Estimating the Support of a High-Dimensional Distribution*,
  Neural Computation.
- Breunig et al. (2000), *LOF: Identifying Density-Based Local Outliers*, SIGMOD.
- Moustafa & Slay (2015), *UNSW-NB15: a comprehensive data set for network intrusion
  detection systems*, MILCOM.
- Goodfellow et al. (2016), *Deep Learning*, chapitre autoencodeurs.
- Documentation scikit-learn, PyTorch, ReportLab.
- Miroir CSV UNSW-NB15 et référence du classement inversé des partitions.

---

## 14. Règles absolues

1. **Ne jamais inventer un chiffre.** En cas de doute, lire le CSV correspondant.
2. **Ne jamais présenter la sélection supervisée (PR-AUC 0,992) comme un résultat retenu.**
   C'est une fuite, à citer comme avertissement.
3. **Ne pas prétendre que le projet atteint 98 % de F1 ou 99 % de PR-AUC.** Le meilleur
   F1 est 0,371.
4. **Toujours lire le FPR avec le rappel** : une précision de 0,98 avec 1 % de FPR peut
   produire 10 000 fausses alertes par jour.
5. **Distinguer les trois scénarios** et expliquer pourquoi le seuil est figé en S3 et
   recalculé sans la famille en S2.
6. **Citer toute source externe**, avec URL.
7. **Ne pas supprimer les autres livrables** (`guide_code.pdf`,
   `etapes_projet_detaillees.pdf`, `src/`, `results/`, `slides/`).

---

## 15. Checklist de validation avant livraison

- [ ] `report/rapport.md` existe et est lisible.
- [ ] `report/rapport.pdf` existe et fait **10 à 15 pages** réelles
      (vérifier avec `len(re.findall(rb'/Type\s*/Page(?![s])', pdf_bytes))`).
- [ ] Les 5 méthodes sont comparées dans un tableau S1.
- [ ] Les 3 scénarios S1/S2/S3 ont chacun leur section et leurs chiffres exacts.
- [ ] Le glossaire contient toutes les abréviations de la section 12.
- [ ] 6 à 8 figures sont insérées, légendées et commentées.
- [ ] Les faux positifs sont discutés avec le chiffre 10 500-12 800 alertes/jour.
- [ ] La fuite de données est explicitement auditée (0 recouvrement).
- [ ] Le score 0,992 est présenté comme fuite rejetée.
- [ ] La bibliographie contient les références de la section 13.
- [ ] Tous les chiffres du rapport sont présents dans ce brief ou dans `results/tables/`.

---

## 16. Commande de génération du PDF

Le convertisseur `report/build_pdf.py` est déjà présent et lit `report/rapport.md` :

```bash
cd C:\Projet_AASR
python report/build_pdf.py
```

Il gère les titres `#`/`##`/`###`, les listes `- `, les tableaux Markdown à pipes,
les images `![légende](../results/figures/xx.png)`, le gras `**...**` et le code `` `...` ``.
Pour forcer un saut de page, écrire `\newpage` sur une ligne seule.

Si le rendu ne convient pas, l'agent peut améliorer `report/build_pdf.py`, mais il doit
conserver la sortie `report/rapport.pdf` et la limite de 15 pages.
