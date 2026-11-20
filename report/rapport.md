# Détection d'anomalies non supervisée — attaques zero-day

Rapport de projet — Master 1 AASR, sujet 2. Jeu de données : UNSW-NB15.
Tous les chiffres viennent d'une exécution réelle de `scripts/run_all.py` (graine 42, 5 plis, 200 tirages bootstrap).

---

## 1. Le problème en une page

Un réseau reçoit des millions de connexions par jour. Les attaquants inventent sans cesse de nouvelles attaques. Une signature connue ne suffit donc pas.

**Question du projet :** peut-on apprendre à reconnaître le trafic normal, puis repérer automatiquement une attaque jamais vue ?

On appelle cela de la **détection d'anomalies non supervisée**. « Non supervisée » signifie qu'on ne donne pas d'étiquettes d'attaque au modèle pendant l'apprentissage. Le modèle voit seulement du trafic normal. Ce qui s'en écarte est signalé.

**Trois difficultés sont étudiées :**

1. Le choix du **seuil** : à partir de quelle valeur de suspicion déclenche-t-on une alerte ?
2. Les **faux positifs** : une alerte sur du trafic normal. C'est le vrai problème opérationnel, car les analystes sont rapidement débordés.
3. La **pollution** : si des attaques se sont glissées dans le trafic « normal » d'apprentissage, le modèle apprend une mauvaise référence.

**Ce qui est rendu :** ce rapport, un support de soutenance de 16 diapositives, et un dépôt Git reproductible. Cinq méthodes sont comparées : Isolation Forest, One-Class SVM, LOF, autoencodeur et K-means.

Le rapport suit ce plan : le jeu de données, la préparation, les méthodes, les résultats, l'analyse critique et une proposition de déploiement.

---

## 2. Glossaire : signification des abréviations

Cette table est à garder sous les yeux pendant la lecture et la soutenance.

| Abréviation | Signification complète | Explication simple |
|---|---|---|
| AASR | Architecture et Administration des Systèmes et Réseaux | Nom du master |
| UNSW-NB15 | University of New South Wales — Network Based 2015 | Jeu de données réseau utilisé ici |
| CIC-IDS2017 | Canadian Institute for Cybersecurity — Intrusion Detection System 2017 | Autre jeu, plus lourd, non retenu |
| IF | Isolation Forest | Forêt d'isolation, méthode 1 |
| SVM | Support Vector Machine | Machine à vecteurs de support |
| OCSVM | One-Class SVM | SVM qui n'apprend qu'une seule classe : le normal |
| LOF | Local Outlier Factor | Facteur d'anomalie local, méthode 3 |
| AE | AutoEncoder | Autoencodeur, réseau qui recopie son entrée, méthode 4 |
| K-means | K-moyennes | Regroupement en k groupes, méthode 5 |
| RBF | Radial Basis Function | Noyau gaussien, donne une frontière souple au SVM |
| ReLU | Rectified Linear Unit | Fonction d'activation simple du réseau de neurones |
| MSE | Mean Squared Error | Erreur quadratique moyenne |
| MLP | MultiLayer Perceptron | Réseau de neurones à plusieurs couches |
| PCA | Principal Component Analysis | Réduction de dimensions en 2 axes |
| t-SNE | t-distributed Stochastic Neighbor Embedding | Projection 2D pour visualiser des groupes |
| TP | True Positive | Attaque bien détectée |
| FP | False Positive | Fausse alerte sur du normal |
| TN | True Negative | Normal bien classé |
| FN | False Negative | Attaque ratée |
| TPR | True Positive Rate | Taux de détection, identique au rappel |
| FPR | False Positive Rate | Taux de fausses alertes |
| FNR | False Negative Rate | Taux d'attaques ratées |
| F1 | F-mesure (F-score) | Moyenne harmonique de la précision et du rappel |
| ROC | Receiver Operating Characteristic | Courbe qui montre le compromis détection / fausses alertes |
| AUC | Area Under the Curve | Aire sous une courbe : un seul chiffre pour résumer |
| ROC-AUC | ROC Area Under the Curve | Qualité du classement normal / attaque |
| PR-AUC | Precision-Recall Area Under the Curve | Qualité du classement, adaptée aux données déséquilibrées |
| CV | Cross-Validation | Validation croisée, plusieurs découpages pour vérifier la stabilité |
| MAD | Median Absolute Deviation | Écart absolu médian, mesure de dispersion robuste |
| IQR | InterQuartile Range | Écart entre les quartiles 25 et 75 |
| log1p | log(1 + x) | Compression des grandes valeurs |
| CPU | Central Processing Unit | Processeur |
| RAM | Random Access Memory | Mémoire vive |
| CSV | Comma-Separated Values | Fichier de tableau en texte |
| JSON | JavaScript Object Notation | Fichier de données structurées en texte |
| PDF | Portable Document Format | Format du rapport |
| PPTX | PowerPoint Open XML | Format des diapositives |
| IDS | Intrusion Detection System | Système de détection d'intrusion |
| IPS | Intrusion Prevention System | Système qui bloque l'intrusion |
| SIEM | Security Information and Event Management | Centralisation des logs de sécurité |
| SOC | Security Operations Center | Centre opérationnel de sécurité |
| SPAN | Switched Port Analyzer | Copie du trafic d'un switch vers une sonde |
| TAP | Test Access Point | Boîtier qui copie physiquement le trafic |
| IP | Internet Protocol | Adresse réseau d'une machine |
| TCP / UDP | Transmission Control Protocol / User Datagram Protocol | Deux façons de transporter des données sur le réseau |

---

## 3. Le jeu de données et son exploration

UNSW-NB15 est un jeu de trafic réseau généré en laboratoire en 2015. Il contient des connexions étiquetées « normales » ou « attaques », avec le nom de la famille d'attaque. Il a été choisi plutôt que CIC-IDS2017 car les fichiers sont légers (environ 12 Mo) et l'étiquetage plus fiable.

Les deux fichiers fournis sont découpés « à l'envers » : le fichier *training* contient surtout des attaques et le fichier *testing* surtout du normal. Ils ont donc été fusionnés puis recoupés.

**Nettoyage :**

| Étape | Résultat |
|---|---|
| Lignes brutes | 257 673 |
| Colonne `id` supprimée | identifiant inutile et trompeur |
| Doublons exacts supprimés | 94 928 |
| Lignes restantes | 162 745 |
| Dont trafic normal | 85 722 |
| Dont attaques | 77 023 |
| Familles d'attaques | 9 |

Une empreinte unique a été calculée pour chaque ligne. Elle permet de vérifier qu'aucune ligne n'apparaît dans deux jeux différents. Le contrôle donne **0 recouvrement**.

![Distribution des classes et des familles d'attaques.](../results/figures/01_classes.png)

Les familles sont très inégales : `Exploits` compte 27 434 attaques, alors que `Worms` n'en compte que 171. Cette différence rend la détection des familles rares difficile.

Une projection 2D (t-SNE, figure `05_tsne.png`) montre que certaines attaques forment des groupes séparés, tandis que d'autres se mélangent au trafic normal. C'est exactement ce que les résultats confirmeront plus loin.

---

## 4. Préparer les données sans tricher

La règle d'or est simple : **aucune information du jeu de test ne doit servir à préparer le modèle**.

Les étapes sont les suivantes :

1. **Découpage.** Le trafic normal est réparti en 60 % apprentissage, 20 % validation, 20 % test. Les attaques sont réparties par famille en 10 % réglage, 60 % test, 30 % pollution.
2. **Transformation des valeurs.** Les colonnes très asymétriques passent par `log(1 + x)`. Les valeurs sont ensuite centrées et réduites avec la médiane et l'écart interquartile, puis bornées entre -5 et +5.
3. **Colonnes catégorielles.** `proto`, `service`, `state` sont encodées en colonnes numériques. Les modalités rares sont regroupées dans une catégorie `_RARE_`.
4. **Sélection de variables.** Les colonnes quasi constantes sont retirées, puis celles qui sont corrélées à plus de 0,95 avec une autre sont éliminées. On passe de 60 à **51 variables**.

Scaler, encodeur et sélection sont ajustés **uniquement sur le trafic normal d'apprentissage**. Le jeu de validation sert uniquement à choisir le seuil.

![Schéma du découpage et des trois pools d'attaques.](../results/figures/17_decoupage.png)

À titre de comparaison, une sélection utilisant les étiquettes (importance Random Forest) fait monter la PR-AUC de l'autoencodeur à 0,992. Ce score presque parfait s'explique : les étiquettes ont servi à choisir les variables. C'est une fuite de données. Cette approche est donc présentée comme un avertissement, jamais comme le protocole retenu.

---

## 5. Les cinq méthodes

Les cinq détecteurs ont la même interface : `fit(X)` pour apprendre, `score_samples(X)` pour attribuer une note. **Plus la note est grande, plus la connexion est suspecte.** Cette convention commune permet de comparer des méthodes très différentes.

| Méthode | Idée en une phrase | Paramètre principal retenu |
|---|---|---|
| Isolation Forest | Une anomalie est isolée avec peu de coupures aléatoires | 200 arbres, 256 points par arbre |
| One-Class SVM | Une bulle souple entoure le normal ; ce qui est dehors est suspect | nu = 0,05 ; gamma = 0,05 |
| LOF | Une anomalie est dans un quartier moins dense que ses voisins | 50 voisins |
| Autoencodeur | Un réseau recopie le normal ; une attaque est mal recopiée | 51 → 64 → 32 → 16 → 32 → 64 → 51 |
| K-means | Une attaque est loin du centre de son groupe habituel | 4 groupes |

Les réglages sont choisis sur le normal de validation et sur un petit jeu d'attaques de réglage, jamais sur le test. L'autoencodeur s'arrête dès que l'erreur sur la validation cesse de baisser : c'est l'arrêt anticipé.

**Quatre façons de choisir le seuil sont comparées :**

1. Percentile des scores du normal de validation : 95e, 99e, 99,9e.
2. Seuil qui maximise le F1 sur un jeu avec attaques. Il est optimiste en zero-day, car il suppose qu'on connaît déjà les attaques.
3. Seuil visant un taux de fausses alertes choisi, par exemple 1 % ou 0,1 %.
4. Médiane + 3 × MAD, une mesure de dispersion résistante aux valeurs extrêmes.

Le seuil utilisé dans les tableaux est le **99e percentile** : on accepte 1 % de fausses alertes sur la validation normale, puis on regarde ce qui se passe sur le test.

**Métriques calculées :** précision, rappel, F1, PR-AUC, ROC-AUC, FPR, FNR, matrice de confusion, temps d'inférence en millisecondes par flux, et coût opérationnel des fausses alertes. Le coût suppose un million de flux par jour et 200 alertes traitables par analyste et par jour.

---

## 6. Les trois scénarios

| Scénario | Question | Méthode |
|---|---|---|
| S1 — Baseline | Est-ce que ça marche en conditions normales ? | Apprentissage sur le normal, test sur normal + toutes les attaques |
| S2 — Zero-day | Est-ce qu'une famille jamais vue est détectée ? | Une famille est cachée, y compris pour le réglage du seuil |
| S3 — Pollution | Que se passe-t-il si le train est pollué ? | Injection de 0, 1, 5 et 10 % d'attaques, avec le seuil du modèle propre |

---

## 7. Résultats

### 7.1 Scénario S1 — la baseline

| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

**En clair :** l'autoencodeur a le meilleur F1 (0,371) et le débit le plus élevé avec K-means. Le LOF a la meilleure PR-AUC (0,947), donc le meilleur classement des flux suspects. Le rappel reste faible pour tout le monde : à 1 % de fausses alertes, on ne détecte qu'environ un quart des attaques.

La précision paraît élevée (0,94 à 0,98), mais elle est trompeuse : les attaques représentent 74 % du jeu de test. Dans un vrai réseau, elles seraient beaucoup plus rares.

![Courbes précision-rappel et ROC des cinq modèles.](../results/figures/07_pr_roc.png)

La figure `08_recall_fpr.png` montre le rappel en fonction du taux de fausses alertes : les deux grandeurs progressent ensemble, ce qui est le compromis central du projet.

La validation croisée sur 5 plis donne des F1 plus faibles : 0,324 pour l'autoencodeur, 0,308 pour le LOF, 0,251 pour le SVM, 0,089 pour K-means et 0,044 pour Isolation Forest. Les 200 tirages bootstrap confirment l'ordre des modèles, avec par exemple un intervalle de confiance du F1 de l'autoencodeur entre 0,366 et 0,378.

### 7.2 Choix du seuil et dérive

La figure `09_threshold_drift.png` montre la dérive du taux de fausses alertes entre validation et test. Un seuil réglé sur la validation ne donne pas exactement le même taux de fausses alertes sur le test. Sur un million de flux par jour, un FPR de 1 % produit entre 10 500 et 12 800 fausses alertes, soit l'équivalent de 52 à 64 journées d'analyste. C'est le vrai coût opérationnel du projet.

### 7.3 Scénario S2 — attaques jamais vues

| Famille | Autoencodeur | Isolation Forest | LOF | One-Class SVM | K-means |
|---|---:|---:|---:|---:|---:|
| Generic | 0,730 | 0,468 | 0,687 | 0,537 | 0,238 |
| Exploits | 0,303 | 0,002 | 0,260 | 0,160 | 0,015 |
| DoS | 0,202 | 0,004 | 0,169 | 0,130 | 0,045 |
| Worms | 0,184 | 0,010 | 0,136 | 0,155 | 0,010 |
| Backdoor | 0,172 | 0,004 | 0,126 | 0,084 | 0,059 |
| Analysis | 0,090 | 0,002 | 0,064 | 0,057 | 0,028 |
| Reconnaissance | 0,050 | 0,001 | 0,037 | 0,024 | 0,012 |
| Fuzzers | 0,039 | 0,005 | 0,021 | 0,034 | 0,026 |
| Shellcode | 0,014 | 0,000 | 0,018 | 0,010 | 0,000 |

**En clair :** `Generic` est bien détectée. `Shellcode`, `Analysis` et `Reconnaissance` sont quasi invisibles : leurs flux ressemblent trop au trafic normal pour une méthode de distance. La détection zero-day n'est donc pas uniforme.

![Rappel par famille d'attaque en scénario zero-day.](../results/figures/11_zero_day_families_recall.png)

### 7.4 Scénario S3 — pollution de l'apprentissage

| Modèle | 0 % | 1 % | 5 % | 10 % |
|---|---:|---:|---:|---:|
| Autoencodeur | 0,229 | 0,175 | 0,070 | 0,043 |
| Isolation Forest | 0,075 | 0,035 | 0,031 | 0,044 |
| K-means | 0,057 | 0,049 | 0,023 | 0,008 |
| LOF | 0,200 | 0,145 | 0,055 | 0,033 |
| One-Class SVM | 0,150 | 0,127 | 0,053 | 0,041 |

**En clair :** le rappel moyen passe de 0,142 à 0,034 quand on injecte 10 % d'attaques. La pollution détruit la baseline. Le seuil reste celui du modèle propre, donc la baisse vient bien de l'apprentissage et pas du réglage.

![Dégradation du rappel selon le taux de pollution.](../results/figures/13_pollution.png)

### 7.5 Vérification des scores élevés

Aucun modèle n'atteint 0,98 de F1 ni 0,99 de PR-AUC dans le protocole retenu. Le fichier `results/tables/sanity_flags.csv` est vide. Un test avec les étiquettes permutées et un test en retirant la variable la plus discriminante (`ct_state_ttl`) ont été faits : ils confirment qu'il n'y a pas de fuite dans le protocole officiel.

Le seul score proche de 0,99 (PR-AUC = 0,992) apparaît quand on sélectionne les variables avec les étiquettes. Il est expliqué et rejeté plus haut.

---

## 8. Analyse critique

**Faux positifs.** À 1 % de FPR, environ 10 000 connexions normales sur un million déclenchent une alerte. La dérive entre validation et test montre que le seuil doit être recalibré par segment de réseau. Pistes : seuils adaptatifs, listes blanches, agrégation temporelle des alertes et combinaison de plusieurs modèles.

**Faux négatifs.** Les familles `Shellcode`, `Analysis` et `Reconnaissance` sont les plus ratées. Leurs flux sont discrets ou proches du normal : une méthode basée sur la distance ne les distingue pas. Il faudrait des features temporelles ou une agrégation sur plusieurs flux.

**Fuite de données.** L'identifiant `id` a été supprimé, 94 928 doublons retirés et un audit par hachage vérifie que les jeux sont disjoints. Scaler, encodeur, sélection et seuils n'ont jamais vu le test. La sélection supervisée est montrée comme contre-exemple.

**Biais du jeu.** UNSW-NB15 date de 2015 et a été généré en laboratoire. Le trafic chiffré moderne est absent. La distribution des attaques est artificielle et la famille `Worms` ne compte que 171 exemples.

**Généralisation.** Les bons résultats sur `Generic` ne garantissent rien pour les autres familles. Le passage à un second jeu de données n'a pas été fait faute de temps.

---

## 9. Proposition de déploiement

![Architecture proposée pour un déploiement réel.](../results/figures/16_deploiement.png)

La sonde se place sur un point SPAN ou TAP, en sortie de passerelle ou sur un segment critique. Les flux sont extraits avec Zeek ou Suricata, puis envoyés à un pipeline temps réel.

La baseline normale doit être collectée sur le réseau cible, puis nettoyée et validée avant apprentissage. C'est la réponse directe au problème de pollution.

Le modèle recommandé est l'autoencodeur : meilleur F1 (0,371), temps d'inférence de 0,0008 ms par flux et robustesse correcte. Le LOF peut servir de second avis grâce à sa PR-AUC de 0,947.

Le seuil est calibré par segment, avec un retour des analystes du SOC. Les alertes partent vers le SIEM, avec priorisation. Un IDS à signatures (Snort ou Suricata) couvre le connu, tandis que le détecteur d'anomalies couvre l'inconnu. Une surveillance de la dérive déclenche un réentraînement validé.

Points opérationnels : volumétrie d'un million de flux par jour, ressources CPU modestes, respect de la vie privée, et risques d'évasion et d'empoisonnement du modèle.

---

## 10. Conclusion

Cinq méthodes ont été comparées dans trois scénarios, avec quatre stratégies de seuil, une validation croisée, des intervalles de confiance et un audit de fuite. Le résultat principal n'est pas un score maximal, mais un **compromis mesuré** : la détection dépend fortement de la famille d'attaque, et le taux de fausses alertes conditionne l'acceptabilité opérationnelle.

Perspectives : test croisé sur un second jeu, ensemble de modèles, seuils adaptatifs, agrégation temporelle et surveillance de dérive en ligne.

---

## 11. Bibliographie

- Liu, F. T., Ting, K. M. & Zhou, Z.-H. (2008). *Isolation Forest*. ICDM. <https://ieeexplore.ieee.org/document/4781136>
- Schölkopf, B. *et al.* (2001). *Estimating the Support of a High-Dimensional Distribution*. Neural Computation. <https://direct.mit.edu/neco/article/13/7/1443/7069>
- Breunig, M. M., Kriegel, H.-P., Ng, R. T. & Sander, J. (2000). *LOF: Identifying Density-Based Local Outliers*. SIGMOD. <https://dl.acm.org/doi/10.1145/342009.335388>
- Moustafa, N. & Slay, J. (2015). *UNSW-NB15: a comprehensive data set for network intrusion detection systems*. MILCOM. <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Moustafa, N. & Slay, J. (2016). *The evaluation of Network Anomaly Detection Systems* (feature set). <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Goodfellow, I. *et al.* (2016). *Deep Learning*, chapitre autoencodeurs. <https://www.deeplearningbook.org/>
- Documentation scikit-learn. <https://scikit-learn.org/stable/>
- Documentation PyTorch. <https://pytorch.org/docs/stable/>
- Miroir CSV UNSW-NB15. <https://github.com/ColdAsYou165/dataset_UNSWNB15>
- Référence du classement inversé des partitions. <https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py>
- ReportLab. <https://www.reportlab.com/docs/reportlab-userguide.pdf>
- python-pptx. <https://python-pptx.readthedocs.io/>
