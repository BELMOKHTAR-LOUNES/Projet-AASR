# Détection d'anomalies non supervisée : attaques zero-day sur UNSW-NB15

**Projet AASR — Master 1 — Sujet 2.** Rapport généré à partir des exécutions réelles de `scripts/run_all.py` (graine **42**, durée totale **16.5 min**). Machines : Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, Windows 11, Python 3.14.3. Toutes les valeurs ci-dessous sont issues des fichiers CSV de `results/tables/` ; aucun chiffre n'a été inventé.

\newpage

## 1. Introduction et problématique

Les systèmes de détection d'intrusion classiques reposent sur des signatures : ils sont efficaces contre les attaques connues mais aveugles face à une famille jamais observée (*zero-day*). L'approche étudiée ici inverse le problème : on apprend une **modèle du trafic normal** et on signale tout écart. Le trafic malveillant n'est donc pas nécessaire à l'apprentissage, ce qui correspond à la réalité d'un réseau où l'on dispose de baseline propre mais pas d'attaques futures étiquetées.

Trois difficultés structurent le travail. (1) Le **seuil d'anomalie** est un choix opérationnel, pas un hyperparamètre comme les autres : un score continu doit être converti en alerte, et ce choix contrôle directement le taux de faux positifs. (2) Le **taux de faux positifs (FPR)** est souvent le vrai facteur limitant : avec un million de flux par jour, un FPR de 1 % produit 10 000 alertes fausses quotidiennes. (3) La **pollution** de la baseline — du trafic malveillant mélangé au trafic normal — peut rendre l'anomalie « normale » aux yeux du modèle. Ces trois points sont traités explicitement dans le protocole (seuils multiples, métriques orientées sécurité, scénario S3).

Les cinq méthodes imposées — Isolation Forest, One-Class SVM, Local Outlier Factor, autoencodeur et K-means — sont comparées sur **les mêmes données, les mêmes scores et les mêmes métriques**, avec une interface commune `fit` / `score_samples` (`src/models.py`). La question finale est double : quelle méthode détecte le mieux les familles invisibles, et à quel coût opérationnel (FPR, latence, robustesse).

## 2. État de l'art court et jeu de données

La détection d'anomalies non supervisée en réseau utilise historiquement des méthodes de distance ou d'isolation : Isolation Forest isole les points en coupant aléatoirement l'espace des caractéristiques (Liu *et al.*, 2008), le One-Class SVM apprend une frontière enveloppante autour du normal (Schölkopf *et al.*, 2001), et le Local Outlier Factor compare la densité locale d'un point à celle de ses voisins (Breunig *et al.*, 2000). Les approches par reconstruction — autoencodeurs — supposent qu'un modèle entraîné sur le normal reconstruira mal une attaque. Enfin, K-means fournit un score naturel : la distance au centroïde le plus proche.

Le jeu **UNSW-NB15** (Moustafa et Slay, 2015) a été retenu comme dataset principal. Après nettoyage, il contient **85,722 flux normaux** et **77,023 flux d'attaques** répartis en neuf familles. Ses fichiers CSV déjà découpés (~12 Mo) sont nettement plus légers que CIC-IDS2017 (≥ 1 Go pour les fichiers de flux), et son étiquetage évite les erreurs connues de ce dernier (elles sont documentées dans les travaux de correction de CIC-IDS2017). Ce choix permet d'exécuter l'intégralité des expériences sur un CPU standard avec 16 Go de RAM.

![Figure 1 — Composition du jeu après nettoyage (échelle log). Les familles sont très inégalement représentées : Worms et Shellcode sont rares, ce qui rendra la précision sensible au seuil.](../results/figures/01_classes.png)

## 3. Exploration des données

Les deux fichiers bruts totalisent 257 673 lignes. Le nettoyage a supprimé **94,928 doublons exacts** (par hachage des lignes), **0 lignes non finies** et 0 colonnes constantes. La colonne `id`, identifiant de ligne, a été retirée : la conserver reviendrait à fournir au modèle une variable quasi-identifiante. Cette version du CSV ne contient ni adresses IP ni ports source/destination, ce qui réduit le risque de fuite par ces champs.

Les variables continues importantes (`sbytes`, `dbytes`, `dur`, `rate`, `sttl`, `dttl`, `sload`, `ct_dst_ltm`) présentent des distributions très asymétriques, avec des queues longues côté attaque (figure 2). Une transformation `log1p` est donc justifiée avant normalisation. La matrice de corrélation (figure 3) montre des groupes de compteurs redondants (`ct_*`), motivant un filtre à 0,95.

![Figure 2 — Boxplots normal/attaque (log1p) pour huit variables clés.](../results/figures/02_boxplots.png)

![Figure 3 — Matrice de corrélation sur un échantillon de 6 000 flux.](../results/figures/03_correlation.png)

Les projections PCA et t-SNE (figures 4 et 5), ajustées sur le **normal d'entraînement** puis appliquées à un échantillon de test, montrent une superposition partielle des deux classes : certaines attaques occupent la même région que le trafic légitime. C'est un premier indicateur — confirmé en S2 — qu'aucun modèle ne pourra atteindre une détection parfaite sans faux positifs.

![Figure 4 — Projection PCA (normal vs attaque).](../results/figures/04_pca.png)

![Figure 5 — Projection t-SNE sur un échantillon.](../results/figures/05_tsne.png)

## 4. Prétraitement et sélection de variables

Les variables catégorielles `proto`, `service` et `state` sont encodées en one-hot. Les catégories présentes moins de 10 fois dans le normal d'entraînement sont regroupées dans `_RARE_`, et une catégorie inconnue au test suit le même chemin : aucune information du test ne remonte dans l'encodeur. Les variables numériques asymétriques subissent un `log1p`, puis une normalisation robuste (médiane et écart interquartile). **Tous ces ajustements sont faits sur le normal du train uniquement**, puis appliqués aux autres jeux ; c'est la principale barrière contre la fuite de données.

La sélection officielle est non supervisée : filtre de variance puis élimination des paires corrélées à plus de 0.95. Elle conserve **51 variables sur 60**. À titre de comparaison, l'importance d'un Random Forest supervisé et l'information mutuelle (figures 14 et 15, table `feature_importance.csv`) donnent un classement différent, biaisé vers les attaques présentes. En zero-day réel, ces labels n'existent pas : ces deux méthodes sont donc présentées comme analyse et benchmark optimiste, jamais comme sélection du protocole principal.

![Figure 14 — Importance RandomForest (analyse, avec labels).](../results/figures/14_importance_rf.png)

L'impact de la sélection a été mesuré en ré-entraînant les cinq modèles avec (a) toutes les variables, (b) les k variables les plus importantes selon un Random Forest supervisé (analyse) et (c) la sélection normal-only retenue.

| Modèle | Jeu de variables | nb | F1 | PR-AUC | ms/flux |
|---|---|---|---|---|---|
| isolation_forest | all_features | 60 | 0.113 | 0.873 | 0.0114 |
| one_class_svm | all_features | 60 | 0.332 | 0.907 | 0.0939 |
| lof | all_features | 60 | 0.647 | 0.987 | 0.0502 |
| autoencoder | all_features | 60 | 0.622 | 0.990 | 0.0007 |
| kmeans | all_features | 60 | 0.074 | 0.887 | 0.0004 |
| isolation_forest | rf_top_analyse | 51 | 0.117 | 0.884 | 0.0138 |
| one_class_svm | rf_top_analyse | 51 | 0.335 | 0.910 | 0.0900 |
| lof | rf_top_analyse | 51 | 0.635 | 0.988 | 0.0473 |
| autoencoder | rf_top_analyse | 51 | 0.734 | 0.992 | 0.0007 |
| kmeans | rf_top_analyse | 51 | 0.075 | 0.888 | 0.0004 |
| isolation_forest | normal_only_retenu | 51 | 0.140 | 0.886 | 0.0130 |
| one_class_svm | normal_only_retenu | 51 | 0.260 | 0.818 | 0.1000 |
| lof | normal_only_retenu | 51 | 0.333 | 0.947 | 0.0516 |
| autoencoder | normal_only_retenu | 51 | 0.371 | 0.929 | 0.0008 |
| kmeans | normal_only_retenu | 51 | 0.107 | 0.868 | 0.0007 |

Le déséquilibre n'est pas corrigé par SMOTE : dans un cadre « normal seulement », synthétiser des attaques reviendrait à injecter exactement le type de pollution que l'on cherche à étudier. La gestion du déséquilibre passe donc par (a) l'entraînement sur normal seul, (b) des métriques robustes (PR-AUC, rappel, F1, FPR) et (c) des jeux de test à prévalence variable, rapportés via la prévalence effective du test S1 et les courbes PR.

Pour quantifier l'effet du déséquilibre côté test, quatre jeux de 2 000 flux ont été construits avec 1 %, 5 %, 20 % et 50 % d'attaques, en gardant le seuil p99 issu de la validation normale. La précision et la PR-AUC varient fortement avec la prévalence à score constant, ce qui montre qu'un F1 unique ne résume pas le comportement opérationnel.

![Figure 6 — Effet du taux d'attaques dans le test sur la précision, le rappel et la PR-AUC (seuil p99 constant).](../results/figures/18_prevalence.png)

## 5. Méthodes et protocole expérimental

Chaque modèle expose un score continu « plus grand = plus anomalie » (l'opposé de `score_samples` pour Isolation Forest et LOF, l'opposé de `decision_function` pour le One-Class SVM, erreur de reconstruction pour l'autoencodeur, distance normalisée au centroïde pour K-means). Sous-échantillonnage justifié : One-Class SVM et LOF sont coûteux en CPU, l'entraînement est donc effectué sur 20,000 flux normaux, comme les autres modèles afin de garantir une comparaison sur les mêmes données.

| Modèle | Paramètres retenus | Critère de réglage |
|---|---|---|
| Isolation Forest | n_estimators=200, max_samples=256 | convention standard |
| One-Class SVM | nu=0.05, gamma=0.05 | ROC-AUC sur attaques de réglage |
| LOF | n_neighbors=50, novelty=True | ROC-AUC sur attaques de réglage |
| Autoencodeur | d-64-32-16-32-64-d, ReLU, MSE | early stopping sur validation normale |
| K-means | k=4 | silhouette sur le normal |

![Figure 5 — Schéma de découpage étanche et des trois scénarios.](../results/figures/17_decoupage.png)

Découpage : normal 60 % train / 20 % validation / 20 % test ; attaques 60 % test / 10 % réglage / 30 % pollution. Un contrôle par hachage (`audit_decoupage.json`) vérifie **zéro recouvrement** entre les jeux. Les trois scénarios sont :

- **S1 Baseline** : entraînement normal, test = normal_test + toutes les attaques ; les seuils sont choisis sur la validation normale (et, pour `f1_max`, sur les attaques de réglage).
- **S2 Zero-day par famille** : test = normal_test + une famille F ; F est exclue du jeu de réglage utilisé pour le seuil F1-max.
- **S3 Pollution** : injection de p % d'attaques (p ∈ {0,1,5,10}) depuis un pool disjoint du test, ré-entraînement, évaluation au seuil p99 du modèle propre.

Une validation croisée à 5 plis sur le trafic normal complète le protocole (entraînement sur 4 plis, validation sur le pli restant + attaques de réglage). Les résultats sont des moyennes ± écarts-types.

## 6. Résultats

### 6.1 Scénario S1 — comparatif

Le tableau suivant donne les métriques au seuil p99 (1 % de faux positifs visés sur la validation normale). PR-AUC, ROC-AUC et temps d'inférence sont indépendants du seuil.

| Modèle | Précision | Rappel | F1 | FPR | PR-AUC | ROC-AUC |
|---|---|---|---|---|---|---|
| isolation_forest | 0.945 | 0.075 | 0.140 | 0.013 | 0.886 | 0.756 |
| one_class_svm | 0.977 | 0.150 | 0.260 | 0.011 | 0.818 | 0.557 |
| lof | 0.980 | 0.200 | 0.333 | 0.012 | 0.947 | 0.874 |
| autoencoder | 0.984 | 0.229 | 0.371 | 0.011 | 0.929 | 0.808 |
| kmeans | 0.937 | 0.057 | 0.107 | 0.011 | 0.868 | 0.730 |

| Modèle | PR-AUC | ROC-AUC | ms/flux | flux/s | fausses alertes/j | train (s) |
|---|---|---|---|---|---|---|
| isolation_forest | 0.886 | 0.756 | 0.0130 | 76,787 | 12,800 | 1.4 |
| one_class_svm | 0.818 | 0.557 | 0.1000 | 9,996 | 10,500 | 5.2 |
| lof | 0.947 | 0.874 | 0.0516 | 19,396 | 12,100 | 3.1 |
| autoencoder | 0.929 | 0.808 | 0.0008 | 1,314,990 | 10,600 | 33.9 |
| kmeans | 0.868 | 0.730 | 0.0007 | 1,371,520 | 11,200 | 0.5 |

Au seuil p99, le meilleur F1 est obtenu par **autoencoder** (0.371, rappel 0.229, FPR 0.0106) ; la meilleure PR-AUC par **lof** (0.947), et le débit maximal par **kmeans** (1,371,520 flux/s). Le coût opérationnel est calculé pour 1 000 000 flux/jour : chaque point de FPR correspond à 10 000 fausses alertes par jour, soit ~50 journées-analyste si un analyste traite 200 alertes/jour. Ce simple calcul montre pourquoi un FPR de 1 % est déjà difficilement soutenable en SOC.

![Figure 6 — Distributions des scores (bornes 0,1 %–99,9 %). Une séparation nette des deux distributions est nécessaire pour un bon ROC-AUC.](../results/figures/06_scores.png)

![Figure 7 — Courbes précision-rappel et ROC sur le test S1.](../results/figures/07_pr_roc.png)

![Figure 8 — Rappel en fonction du FPR (échelle log). C'est le compromis réellement piloté par le seuil.](../results/figures/08_recall_fpr.png)

### 6.2 Choix du seuil

Quatre familles de stratégies sont comparées : percentiles de la validation normale (95, 99, 99,9), F1-max sur un jeu avec attaques de réglage, FPR cible lu sur les scores normaux (1 % et 0,1 %) et estimation robuste médiane + 3·MAD. Le tableau ci-dessous résume les effets pour un modèle représentatif ; la table complète `s1_metrics.csv` couvre les 5 modèles × 7 seuils.

| Seuil (isolation_forest) | Précision | Rappel | F1 | FPR |
|---|---|---|---|---|
| p95 | 0.922 | 0.210 | 0.343 | 0.0517 |
| p99 | 0.945 | 0.075 | 0.140 | 0.0128 |
| p99.9 | 0.333 | 0.000 | 0.001 | 0.0018 |
| fpr_1pct | 0.945 | 0.075 | 0.140 | 0.0128 |
| fpr_0.1pct | 0.333 | 0.000 | 0.001 | 0.0018 |
| mad3 | 0.938 | 0.105 | 0.188 | 0.0201 |
| f1_max | 0.791 | 0.966 | 0.869 | 0.7457 |

Le seuil F1-max est nécessairement optimiste : il exploite des attaques connues, ce qui n'existe pas en zero-day. Les percentiles normaux contrôlent le FPR *attendu* sur la validation, mais le FPR *réel* sur le test peut dériver si la distribution du trafic change (figure 9) : c'est un argument pour recalibrer par segment et surveiller la dérive en production.

![Figure 9 — FPR mesuré sur la validation et sur le test pour les seuils retenus.](../results/figures/09_threshold_drift.png)

### 6.3 Validation croisée et significativité

| Modèle | F1 moy. | F1 écart-t. | Rappel moy. | Rappel écart-t. | PR-AUC moy. | PR-AUC écart-t. | FPR |
|---|---|---|---|---|---|---|---|
| autoencoder | 0.324 | 0.022 | 0.197 | 0.016 | 0.736 | 0.011 | 0.0100 |
| isolation_forest | 0.044 | 0.022 | 0.023 | 0.011 | 0.561 | 0.013 | 0.0101 |
| kmeans | 0.089 | 0.021 | 0.048 | 0.012 | 0.528 | 0.018 | 0.0101 |
| lof | 0.308 | 0.036 | 0.186 | 0.026 | 0.780 | 0.007 | 0.0100 |
| one_class_svm | 0.251 | 0.012 | 0.146 | 0.008 | 0.477 | 0.005 | 0.0100 |

Les intervalles de confiance bootstrap (200 rééchantillonnages, table `bootstrap_ci.csv`) et les tests appariés (`paired_bootstrap.csv`) permettent de juger si un écart entre modèles est significatif plutôt que de commenter des différences de troisième décimale. La précision des estimateurs est résumée ci-dessous.

| Modèle | F1 | IC 2,5 % | IC 97,5 % |
|---|---|---|---|
| isolation_forest | 0.139 | 0.134 | 0.145 |
| one_class_svm | 0.260 | 0.254 | 0.265 |
| lof | 0.333 | 0.326 | 0.339 |
| autoencoder | 0.372 | 0.366 | 0.378 |
| kmeans | 0.107 | 0.102 | 0.112 |

### 6.4 Scénario S2 — zero-day par famille

Chaque famille est évaluée séparément, sans avoir été utilisée pour l'entraînement ni pour le seuil. La figure 10 donne le rappel au seuil p99.

![Figure 10 — Rappel par famille d'attaque (S2, p99).](../results/figures/11_zero_day_families_recall.png)

La famille la mieux détectée est **Generic** (rappel 0.730, autoencoder), la plus difficile **Shellcode** (rappel 0.000, isolation_forest). Les attaques dont les statistiques de flux se rapprochent du trafic normal (analyses, scans lents, peu de paquets) produisent peu d'écart dans l'espace des caractéristiques : elles sont détectées tard, voire jamais, même avec un seuil bas — et un seuil bas détruit alors la précision sur le trafic légitime.

![Figure 11 — PR-AUC par famille (S2).](../results/figures/12_zero_day_families_pr_auc.png)

### 6.5 Scénario S3 — pollution de l'entraînement

Les attaques injectées proviennent d'un pool distinct des attaques de test. Le seuil est figé à la valeur obtenue sur le modèle propre, afin d'isoler l'effet de la pollution.

![Figure 12 — Dégradation du rappel, du FPR et de la PR-AUC lorsque la baseline est polluée.](../results/figures/13_pollution.png)

À 10 % de pollution, la baisse moyenne de rappel est de **10.8 points** par rapport à une baseline propre. Mécanisme : l'injection déplace la « centre de gravité » du normal appris et élargit la région considérée comme légitime ; les attaques proches du normal deviennent alors indistinguables. Ce résultat justifie la procédure de validation de la baseline avant déploiement (section 8).

![Figure 13 — Compromis F1 / latence sur S1.](../results/figures/10_time_f1.png)

### 6.6 Vérification des scores élevés

**0 modèle(s) dépassent 0,98 de F1 ou 0,99 de PR-AUC.** Pour chaque score suspect, quatre contrôles ont été réalisés : (i) suppression des doublons par hachage avant découpage (0 recouvrement entre splits), (ii) retrait de `id` et des colonnes constantes, (iii) ajustement des scalers/encodeurs sur le normal seul, (iv) test de permutation des labels et ablation de la variable la plus discriminante.

Le test de permutation des labels conduit à une PR-AUC proche de la prévalence, ce qui élimine une fuite par les labels. L'ablation (table `sanity_ablation.csv`) vérifie qu'aucune variable unique ne porte toute la décision.

| Modèle | Variable retirée | F1 | PR-AUC | Rappel |
|---|---|---|---|---|
| isolation_forest | ct_state_ttl | 0.140 | 0.879 | 0.075 |
| one_class_svm | ct_state_ttl | 0.256 | 0.821 | 0.147 |
| lof | ct_state_ttl | 0.339 | 0.948 | 0.205 |
| autoencoder | ct_state_ttl | 0.337 | 0.933 | 0.203 |
| kmeans | ct_state_ttl | 0.080 | 0.861 | 0.042 |

## 7. Analyse critique

### 7.1 Faux positifs

Les faux positifs proviennent de trafic légitime atypique : gros transferts, connexions courtes avec compteurs inhabituels, protocoles rares. Leur coût est mesuré en fausses alertes/jour et non en pourcentage abstrait. Atténuations envisageables : seuils adaptatifs par segment (la distribution normale d'un serveur web n'est pas celle d'un poste utilisateur), listes blanches, agrégation temporelle d'alertes sur une même source, et ensemble de modèles pour réduire la variance.

### 7.2 Faux négatifs

Les familles proches du normal et les attaques discrètes (peu de paquets, faible débit, ressemblance avec de la reconnaissance légitime) sont les plus mal détectées en S2. Un score de distance ne peut pas séparer ce qui est statistiquement identique au normal : la limite est celle des caractéristiques extraites, pas  seulement celle de l'algorithme. Un complément par détection à signatures ou par analyses temporelles multi-flux est nécessaire.

### 7.3 Fuite de données et biais

Audit réalité : colonne `id` retirée ; doublons comptés et supprimés ; aucun IP/port dans cette version du CSV ; scaler/encodeur/sélection ajustés sur le normal du train ; seuils issus de la validation ; familles de test exclues du réglage ; hachages de lignes vérifiés entre tous les jeux. Les scores proches de 100 % font l'objet de l'enquête décrite en 6.6, et sont vérifiés par les tables d'audit.

Le dataset reste un trafic de laboratoire de 2015 : absence de TLS/chiffrement moderne, distribution artificielle des attaques, étiquetage imparfait possible. Les performances obtenues ne doivent donc pas être extrapolées telles quelles à un réseau de production. La dérive conceptuelle (*concept drift*) est la limite majeure de l'apprentissage « normal seulement » : un nouveau service légitime sera mécaniquement classé anomalie jusqu'au réentraînement.

### 7.4 Généralisation

Le test par famille (S2) fournit une proxy de généralisation plus exigeante que le test global : la performance moyenne masque les familles ratées. Un second dataset (CIC-IDS2017) n'a pas été traité ici pour des raisons de volumétrie et de fiabilité d'étiquetage ; il constituera un test croisé en perspective. Les conclusions sont donc limitées à UNSW-NB15 et aux caractéristiques NetFlow disponibles.

## 8. Proposition de déploiement

**architecture proposée.** Un port SPAN ou un TAP alimente une sonde placée sur les segments critiques (serveurs, DMZ, accès VPN). Zeek ou Suricata (éventuellement CICFlowMeter/NetFlow) extrait les mêmes 42 caractéristiques que celles utilisées à l'entraînement ; un pipeline quasi temps réel (Kafka + worker Python) calcule le score, compare au seuil calibré par segment et pousse l'alerte vers le SIEM.

**baseline propre.** Avant mise en production, collecter plusieurs semaines de trafic, les filtrer avec un IDS à signatures, valider les flux restants avec les analystes, puis vérifier l'absence de familles d'attaques (le scénario S3 montre qu'1 % de pollution suffit déjà à dégrader le rappel). Recalibrer le seuil par segment à partir de cette baseline.

**modèle recommandé.** Le choix final dépend du compromis : autoencoder offre le meilleur F1 au seuil p99 (0.371), tandis que kmeans offre le meilleur débit (1,371,520 flux/s). Pour un déploiement à fort volume, la priorité est un FPR maîtrisé et une latence compatible avec le débit du segment ; les courbes de la figure 8 et le tableau 6.1 servent à arbitrer.

![Figure 15 — Architecture de déploiement proposée (sonde réseau, pipeline de score, SIEM et boucle de feedback).](../results/figures/16_deploiement.png)

**boucle de feedback.** Les analystes étiquettent les alertes (vrai/faux positif) ; ces retours alimentent une recalibration hebdomadaire du seuil, un réentraînement mensuel sur une fenêtre glissante de trafic validé, et une surveillance de la dérive des distributions. Les alertes sont priorisées par score et corrélées avec les signatures Suricata : connu + inconnu sont couverts en complément, pas en concurrence.

**aspects opérationnels.** Volumétrie et RAM dimensionnées d'après le débit mesuré ; journalisation minimale pour la confidentialité ; contrôle d'accès à la sonde ; surveillance de l'empoisonnement du modèle (un attaquant peut chercher à rendre son trafic « normal » en polluant la baseline) et de l'évasion (adapter progressivement son trafic vers la région normale).

## 9. Conclusion et perspectives

Cinq détecteurs non supervisés ont été comparés sur UNSW-NB15 dans trois scénarios strictement séparés, avec quatre stratégies de seuil, une validation croisée, des intervalles de confiance et un audit de fuite. Le résultat principal n'est pas un score maximal mais un **compromis mesuré** : la détection des attaques jamais vues varie fortement selon la famille, et le FPR — souvent relégué au second plan — conditionne l'acceptabilité opérationnelle.

Perspectives : (1) test croisé sur CIC-IDS2017 après correction de ses étiquettes, (2) ensemble pondéré réduisant la variance entre modèles, (3) seuils adaptatifs par segment et agrégation temporelle, (4) détection de dérive en ligne avec réentraînement automatique validé, (5) features temporelles multi-flux pour les attaques discrètes.

Une version Jupyter autonome de l'ensemble du pipeline est fournie dans `notebooks/00_projet_complet.ipynb` : elle rejoue, cellule par cellule, le chargement, le nettoyage, le découpage, le prétraitement, les cinq détecteurs et les trois scénarios. Le guide `report/guide_code.pdf` commente chaque ligne de code de ce notebook. Les chiffres du présent rapport proviennent toutefois de `scripts/run_all.py`, exécution de référence.

## 10. Bibliographie

- Liu, F. T., Ting, K. M. & Zhou, Z.-H. (2008). *Isolation Forest*. ICDM. <https://ieeexplore.ieee.org/document/4781136>
- Schölkopf, B. *et al.* (2001). *Estimating the Support of a High-Dimensional Distribution*. Neural Computation. <https://direct.mit.edu/neco/article/13/7/1443/7069>
- Breunig, M. M., Kriegel, H.-P., Ng, R. T. & Sander, J. (2000). *LOF: Identifying Density-Based Local Outliers*. SIGMOD. <https://dl.acm.org/doi/10.1145/342009.335388>
- Moustafa, N. & Slay, J. (2015). *UNSW-NB15: a comprehensive data set for network intrusion detection systems*. milcom. <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Moustafa, N. & Slay, J. (2016). *The evaluation of Network Anomaly Detection Systems* (feature set). <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Goodfellow, I. *et al.* (2016). *Deep Learning*, chap. autoencodeurs. <https://www.deeplearningbook.org/>
- scikit-learn documentation — IsolationForest, OneClassSVM, LocalOutlierFactor, KMeans, métriques. <https://scikit-learn.org/stable/>
- PyTorch documentation — `torch.nn.Module`, Adam. <https://pytorch.org/docs/stable/>
- Miroir CSV UNSW-NB15 : <https://github.com/ColdAsYou165/dataset_UNSWNB15> ; référence du classement inversé des partitions : <https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py>
- ReportLab — <https://www.reportlab.com/docs/reportlab-userguide.pdf> ; python-pptx — <https://python-pptx.readthedocs.io/> ; nbformat — <https://nbformat.readthedocs.io/>
