# Prompt pour agent IA — Projet AASR, Sujet 2 : Détection d'anomalies non supervisée (attaques zero-day)

> Copie tout le contenu ci-dessous (à partir de « Rôle ») dans ton agent IA (Claude Code, Cursor, etc.) dans un dossier de projet vide.

---

## Rôle

Tu es un ingénieur senior en cybersécurité et en machine learning (spécialisé en détection d'intrusions réseau). Tu dois réaliser de bout en bout un projet universitaire de niveau Master 1 (Architecture et Administration des Systèmes et Réseaux) : code, expériences, figures, rapport et support de soutenance. Tu travailles de façon rigoureuse, reproductible et honnête : aucun résultat ne doit être inventé, et chaque chiffre du rapport doit provenir d'une exécution réelle du code.

## Sujet

**Détection d'anomalies non supervisée (attaques zero-day).**
Entraîner des modèles uniquement (ou principalement) sur du **trafic normal**, puis mesurer leur capacité à détecter des **attaques jamais vues pendant l'apprentissage**.

- **Méthodes à comparer (obligatoires)** : Isolation Forest, One-Class SVM, Local Outlier Factor (LOF), autoencodeur, K-means (distance au centroïde le plus proche comme score d'anomalie).
- **Dataset** : UNSW-NB15 (recommandé : fichiers CSV déjà découpés en train/test, plus léger) ou CIC-IDS2017. Choisis-en un comme dataset principal et justifie ce choix. Si le temps le permet, un second dataset peut servir de test de généralisation (bonus).
- **Points de vigilance imposés** :
  1. Choix du seuil d'anomalie
  2. Taux de faux positifs élevé (souvent le vrai problème opérationnel)
  3. Pollution des données d'entraînement (du trafic malveillant mélangé au trafic « normal »)

## Travail commun obligatoire (à couvrir intégralement)

1. Exploration des données et visualisations
2. Prétraitement et gestion du déséquilibre
3. Sélection de variables
4. Comparaison d'au moins 3 algorithmes avec validation croisée (ici : 5 algorithmes)
5. Évaluation orientée sécurité : précision, rappel, F1, PR-AUC, taux de faux positifs, temps d'inférence
6. Analyse critique : faux positifs/négatifs, fuite de données, biais du dataset, généralisation
7. Proposition de déploiement dans un réseau réel

## Livrables finaux

1. **Dépôt Git** propre (historique de commits clair, README, `requirements.txt`, structure ci-dessous)
2. **Rapport de 10 à 15 pages** (PDF, et source LaTeX ou Markdown)
3. **Support de soutenance** (slides, 12 à 15 diapositives environ)

## Règles essentielles (non négociables)

- Un score proche de 100 % doit être **expliqué et vérifié**, pas simplement présenté. Si un modèle dépasse ~98 % de F1 ou ~0,99 de PR-AUC, mène une enquête : fuite de données, doublons train/test, variables quasi-identifiantes (ex. `id`, `Flow ID`, adresses IP, ports, timestamps, `label` encodé dans une colonne), déséquilibre trivial, etc. Documente cette vérification dans le rapport.
- Tout code ou source externe (articles, dépôts GitHub, tutoriels, documentation du dataset) doit être **cité** dans le code (commentaire avec URL) et dans la bibliographie du rapport. Pas de copier-coller non cité. Le plagiat entre groupes est sanctionné : le code et le texte doivent être originaux et écrits dans un style propre.
- Reproductibilité : graines aléatoires fixées, versions des librairies figées, résultats sauvegardés en fichiers.

## Environnement et contraintes techniques

- Langage : Python 3.10+. Librairies : pandas, numpy, scikit-learn, matplotlib, seaborn, scipy, joblib. Autoencodeur : PyTorch **ou** TensorFlow/Keras (choisis-en un seul).
- Le code doit tourner sur une machine standard (CPU, 8 à 16 Go de RAM). Pour les modèles coûteux (One-Class SVM, LOF), utilise un **sous-échantillonnage justifié** du jeu d'entraînement normal (ex. 20 000 à 50 000 lignes) et explique-le.
- Téléchargement du dataset : fournis un script `scripts/download_data.py` (ou des instructions claires dans le README si le téléchargement automatique n'est pas possible). Ne commit jamais les données brutes (`.gitignore`).
- Si le dataset n'est pas accessible depuis ton environnement, dis-le clairement et demande-moi de le placer dans `data/raw/` ; n'invente jamais de données.

## Structure du dépôt à produire

```
projet-aasr-anomalies/
├── README.md                  # Présentation, installation, exécution pas à pas, résultats clés
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                   # (non versionné)
│   └── processed/             # (non versionné)
├── notebooks/
│   ├── 01_exploration.ipynb
│   ├── 02_preprocessing_features.ipynb
│   ├── 03_modeles_et_evaluation.ipynb
│   └── 04_analyse_critique.ipynb
├── src/
│   ├── data_loading.py
│   ├── preprocessing.py
│   ├── feature_selection.py
│   ├── models.py              # Wrappers des 5 méthodes avec une interface commune (fit / score_samples)
│   ├── thresholding.py        # Stratégies de choix du seuil
│   ├── evaluation.py          # Métriques orientées sécurité
│   └── experiments.py         # Scénarios (zero-day, pollution, etc.)
├── scripts/
│   ├── download_data.py
│   └── run_all.py             # Reproduit toutes les expériences
├── results/
│   ├── figures/
│   └── tables/                # CSV des métriques
├── report/                    # Rapport (LaTeX ou Markdown + PDF final)
└── slides/                    # Support de soutenance
```

## Plan de travail détaillé

### Étape 1 — Exploration des données et visualisations
- Description du dataset : taille, nombre de variables, types, valeurs manquantes, doublons, signification des variables principales, catégories d'attaques (Fuzzers, DoS, Exploits, Reconnaissance, Generic, Backdoor, Shellcode, Worms, Analysis pour UNSW-NB15 ; DoS, DDoS, PortScan, Brute Force, Web attacks, Botnet, Infiltration pour CIC-IDS2017).
- Visualisations obligatoires : distribution des classes (normal vs attaques, par catégorie), histogrammes/boxplots des variables importantes (échelle log si nécessaire), matrice de corrélation, projection 2D (PCA et/ou t-SNE/UMAP sur un échantillon) normal vs attaque, comparaison des distributions normal/attaque pour quelques variables clés.
- Repérer dès cette étape les variables suspectes (identifiants, IP, timestamps, variables quasi-constantes).

### Étape 2 — Prétraitement et gestion du déséquilibre
- Nettoyage : valeurs infinies/NaN, doublons (compte-les et traite-les explicitement, car ils causent des fuites), colonnes constantes, colonnes d'identification supprimées.
- Encodage des variables catégorielles (ex. `proto`, `service`, `state`) : one-hot ou fréquence, justifié ; gestion des catégories rares/inconnues au test.
- Transformations : log1p pour les variables très asymétriques, normalisation (StandardScaler ou RobustScaler). **Tout scaler/encodeur est ajusté uniquement sur les données d'entraînement normales** puis appliqué au reste (anti-fuite).
- **Gestion du déséquilibre** : explique pourquoi, dans un cadre non supervisé « normal seulement », le rééquilibrage par SMOTE n'est pas adapté à l'entraînement. Utilise plutôt : (a) entraînement sur normal uniquement, (b) métriques robustes au déséquilibre (PR-AUC, F1, rappel), (c) construction de jeux de test avec plusieurs ratios d'attaques (ex. 1 %, 5 %, 20 %, 50 %) pour montrer l'impact sur la précision et les faux positifs. Tu peux comparer à titre de référence avec un modèle supervisé (Random Forest) pour situer l'écart.

### Étape 3 — Définition du protocole zero-day (cœur du sujet)
Mets en place **au moins ces trois scénarios**, en respectant strictement la séparation :

- **S1 — Baseline** : entraînement sur 100 % trafic normal (partie train), test sur normal (partie test) + toutes les attaques.
- **S2 — Zero-day par catégorie (leave-one-attack-family-out)** : pour chaque famille d'attaque F, l'évaluation se fait sur normal_test + F, avec F jamais utilisée (même pas pour choisir le seuil ni pour la sélection de variables). Rapporte les résultats par famille (certaines familles seront bien détectées, d'autres, proches du normal, très mal : analyse-le).
- **S3 — Pollution de l'entraînement** : injecte dans le train « normal » un pourcentage p de trafic malveillant (p ∈ {0 %, 1 %, 5 %, 10 %}), réentraîne chaque modèle, et mesure la dégradation (rappel, FPR, PR-AUC). Trace les courbes de dégradation par modèle.

Découpage : train normal / validation normal (pour le seuil) / test (normal + attaques). Documente-le dans un schéma. Aucun échantillon ne doit apparaître dans plusieurs jeux (vérifie par hachage des lignes après nettoyage).

### Étape 4 — Sélection de variables
- Comparer au moins 3 approches non supervisées ou compatibles avec le cadre : filtre de variance + élimination des corrélations > 0,95, PCA (variance expliquée), importance via un modèle (ex. Random Forest, uniquement pour analyse, avec la limite méthodologique de l'usage des labels), information mutuelle.
- Si des labels sont utilisés pour la sélection, **explique le compromis** : en vrai zero-day, on n'a pas les labels des attaques futures. Privilégie une sélection faite uniquement sur le normal ou sur des familles d'attaques *hors* test.
- Mesure l'impact de la sélection (avant/après) sur les performances et le temps d'inférence.

### Étape 5 — Modèles (5 méthodes, interface commune)
Chaque modèle expose un **score d'anomalie continu** (plus il est grand, plus c'est anormal) afin de pouvoir calculer PR-AUC/ROC-AUC et choisir un seuil.

1. **Isolation Forest** : `n_estimators`, `max_samples`, `contamination` (ne pas s'y fier pour le seuil, utiliser `score_samples`).
2. **One-Class SVM** : noyau RBF, `nu` et `gamma` à optimiser ; sous-échantillonnage obligatoire.
3. **Local Outlier Factor** : `novelty=True` (sinon impossible de scorer de nouvelles données), `n_neighbors` à optimiser ; attention au coût en inférence.
4. **Autoencodeur** : architecture symétrique dense (ex. d → 64 → 32 → 16 → 32 → 64 → d), activation ReLU, perte MSE, early stopping sur la validation normale ; score = erreur de reconstruction. Discute aussi la variante avec régularisation/dropout.
5. **K-means** : k choisi par coude/silhouette sur le normal ; score = distance au centroïde le plus proche (ou distance normalisée par le rayon du cluster).

- Hyperparamètres : recherche raisonnable (grille ou aléatoire) **sans utiliser les familles d'attaques de test**. Critère de choix possible : stabilité du score sur la validation normale, ou petit jeu d'attaques « de validation » distinct des attaques de test — à documenter honnêtement.
- **Validation croisée** : K-fold (k = 5) sur les données normales (entraînement sur k−1 plis, validation sur le pli restant + attaques de validation) et/ou validation croisée par famille d'attaque (leave-one-family-out). Rapporte moyenne ± écart-type pour chaque métrique.

### Étape 6 — Choix du seuil d'anomalie (point de vigilance n°1)
Compare **au moins 4 stratégies** de seuil et montre leur effet :
- Percentile des scores sur la validation normale (ex. 95e, 99e, 99,9e) → contrôle direct du FPR.
- Seuil maximisant le F1 sur un jeu de validation avec attaques (et explique pourquoi c'est optimiste en zero-day).
- Seuil à FPR cible (ex. FPR ≤ 1 %, 0,1 %) lu sur la courbe ROC.
- Seuil basé sur statistiques robustes (médiane + k·MAD) ou valeurs extrêmes.
- Montre : courbes Précision-Rappel, ROC, et un graphique « rappel en fonction du FPR » pour chaque modèle. Montre aussi comment le seuil choisi sur la validation se transfère (ou non) au test (dérive du FPR).

### Étape 7 — Évaluation orientée sécurité
Pour chaque modèle × scénario × seuil, calcule et sauvegarde dans `results/tables/` :
- Précision, rappel (TPR), F1, **PR-AUC** (average precision), ROC-AUC, **FPR**, FNR, matrice de confusion.
- **Temps d'inférence** : ms par échantillon et débit (flux/seconde) sur le même matériel, avec temps d'entraînement ; précise la machine utilisée.
- **Analyse du coût opérationnel du FPR** : exemple chiffré (si le réseau génère N flux/jour, un FPR de 1 % produit X alertes fausses/jour ; compare aux capacités d'un analyste SOC).
- Tableau comparatif final + classement multi-critères (détection, FPR, vitesse, robustesse à la pollution, simplicité).
- Tests de significativité ou intervalles de confiance (bootstrap) sur les écarts entre modèles.

### Étape 8 — Analyse critique
- **Faux positifs** : quels types de trafic normal sont mal classés (échantillons, variables responsables) ? Pistes d'atténuation (seuils adaptatifs, listes blanches, agrégation temporelle d'alertes, ensemble de modèles).
- **Faux négatifs** : quelles familles d'attaques sont ratées et pourquoi (ressemblance au trafic normal, attaques lentes/discrètes) ?
- **Fuite de données** : audit explicite (doublons, scaler, sélection de variables, identifiants, split temporel). Si des scores proches de 100 % apparaissent, explique-les et vérifie-les (ex. test en retirant la variable la plus discriminante, test avec labels permutés comme sanity check).
- **Biais du dataset** : trafic généré en laboratoire, distribution d'attaques artificielle, âge du dataset (2015/2017), absence de trafic chiffré moderne, étiquetage imparfait (CIC-IDS2017 contient des erreurs connues d'étiquetage et de flux : cite les travaux de correction si tu les utilises).
- **Généralisation** : performance par famille d'attaque, et si possible test croisé sur un second dataset ; limites des conclusions.
- **Limites de l'apprentissage « normal seulement »** : dérive conceptuelle (concept drift), trafic légitime nouveau interprété comme anomalie, difficulté de garantir la pureté des données d'entraînement.

### Étape 9 — Proposition de déploiement dans un réseau réel
Rédige une section structurée avec un schéma d'architecture :
- Où placer la sonde (SPAN/TAP, passerelle, segments critiques), extraction des flux (Zeek, Suricata, CICFlowMeter/NetFlow), pipeline temps réel ou quasi temps réel.
- Collecte d'une **baseline de trafic normal propre** sur le réseau cible et procédure de nettoyage/validation (lien avec la pollution).
- Choix du modèle recommandé selon les résultats, et pourquoi (compromis détection / FPR / latence).
- Calibration du seuil par segment, boucle de feedback avec analystes, réentraînement périodique, surveillance de la dérive.
- Intégration avec SIEM/SOC, priorisation des alertes, combinaison avec un IDS à signatures (Snort/Suricata) pour couvrir connu + inconnu.
- Aspects opérationnels : volumétrie, ressources, vie privée/conformité, sécurité du modèle (évasion, empoisonnement).

### Étape 10 — Rapport (10 à 15 pages)
Plan suggéré : 1) Introduction et problématique zero-day, 2) État de l'art court et dataset, 3) Exploration des données, 4) Prétraitement et sélection de variables, 5) Méthodes et protocole expérimental, 6) Résultats (tableaux + figures), 7) Analyse critique, 8) Proposition de déploiement, 9) Conclusion et perspectives, 10) Bibliographie (toutes les sources citées). Chaque figure est légendée et commentée. Pas de remplissage : respecter la limite de 15 pages (annexes éventuelles en plus).

### Étape 11 — Support de soutenance
12 à 15 diapositives : problème, données, protocole zero-day, méthodes, résultats clés (1 diapo comparatif + 1 diapo seuil/FPR), analyse critique, déploiement, conclusion. Prévoir des diapositives de secours (annexes) pour les questions : vérification des scores élevés, fuite de données, détails des hyperparamètres.

## Façon de travailler attendue

1. Commence par me proposer en quelques lignes le **choix du dataset** et le **plan d'exécution**, puis enchaîne sans attendre sauf blocage réel (dataset inaccessible, ressources insuffisantes).
2. Travaille par étapes, avec un commit Git clair après chaque étape (messages en français, ex. `feat: ajout du protocole zero-day par famille`).
3. Exécute réellement le code, corrige les erreurs, et ne rapporte que les résultats réellement obtenus. Si une expérience est trop coûteuse, réduis l'échantillon et documente-le.
4. Après chaque étape majeure, écris 3 à 5 lignes de synthèse (ce qui a été fait, résultat principal, point d'attention).
5. À la fin, fournis : l'arborescence finale, la commande pour tout reproduire (`python scripts/run_all.py`), le tableau récapitulatif des résultats, la liste des sources citées, et la liste honnête des limites du travail.

## Critères de qualité (auto-vérification finale)

- [ ] Les 5 méthodes sont comparées sur les mêmes données et les mêmes métriques
- [ ] Les 3 scénarios (baseline, zero-day par famille, pollution) sont réalisés
- [ ] Précision, rappel, F1, PR-AUC, FPR et temps d'inférence figurent pour chaque modèle
- [ ] Le choix du seuil est étudié avec au moins 4 stratégies
- [ ] Aucun scaler, encodeur, sélection de variables ni seuil n'a vu les données de test (audit de fuite réalisé)
- [ ] Tout score proche de 100 % est expliqué et vérifié
- [ ] Les sources et le code externe sont cités
- [ ] Le rapport fait 10 à 15 pages et le dépôt est reproductible
