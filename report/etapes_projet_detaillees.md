# Les étapes du projet, en détail — et pourquoi on les fait

Projet AASR, sujet 2 : détection d'anomalies non supervisée (attaques zero-day) sur UNSW-NB15.

Ce document répond à une question précise : **à chaque étape, qu'est-ce qu'on fait concrètement et pourquoi ?**
Il complète le rapport scientifique (`report/rapport.pdf`, 15 pages) et le guide du code
(`report/guide_code.pdf`, 79 pages, une ligne de code par ligne).

Tous les chiffres cités proviennent des exécutions réelles enregistrées dans `results/tables/`.

Pour chaque étape, la même structure est suivie : **ce qu'on fait**, **comment**, **pourquoi**,
**ce qui se passerait si on ne le faisait pas**, et **la preuve observable dans le dépôt**.

---

## Étape 1 — Choisir le bon jeu de données

**Ce qu'on fait.** On choisit UNSW-NB15 comme jeu principal, et on écarte CIC-IDS2017.

**Comment.** UNSW-NB15 est un jeu de trafic réseau généré en laboratoire en 2015. Il est fourni
sous forme de deux fichiers CSV d'environ 12 Mo au total, avec 44 variables et 9 familles
d'attaques. CIC-IDS2017 est beaucoup plus volumineux (plusieurs gigaoctets) et son étiquetage
contient des erreurs connues, documentées dans la littérature.

**Pourquoi.** Le projet doit tourner sur une machine standard, CPU, 8 à 16 Go de RAM. Avec un
jeu de plusieurs gigaoctets, l'entraînement du One-Class SVM et du LOF deviendrait impossibles
dans le temps imparti. Le choix du jeu n'est donc pas seulement scientifique : il est aussi
une contrainte d'ingénierie. UNSW-NB15 offre en plus un étiquetage par famille, indispensable
pour le scénario S2 (zero-day par famille).

**Si on ne le fait pas.** On risque de passer tout le temps de projet à télécharger et à
préparer les données, et les résultats ne seraient pas reproductibles sur la machine de la prof.

**Preuve.** `README.md`, section « Installation », et `results/tables/run_metadata.json`.

---

## Étape 2 — Télécharger les données sans les mettre dans Git

**Ce qu'on fait.** `scripts/download_data.py` télécharge les deux CSV depuis un miroir public
et les dépose dans `data/raw/`. Une empreinte SHA-256 est calculée et affichée pour chaque
fichier. Les données brutes sont exclues du dépôt par `.gitignore`.

**Comment.** Le script vérifie d'abord si le fichier existe déjà et si sa taille dépasse un
seuil minimal. Si ce n'est pas le cas, il télécharge vers un fichier temporaire `.part`,
vérifie la taille, puis renomme le fichier temporaire en fichier définitif. Le renommage est
une opération atomique : si le téléchargement échoue, on ne laisse pas un fichier corrompu.

**Pourquoi.** Trois raisons. D'abord, versionner des données lourdes gonfle inutilement un
dépôt Git. Ensuite, les conditions de distribution du jeu ne permettent pas forcément de le
redistribuer. Enfin, l'empreinte SHA-256 prouve que tout le monde travaille exactement sur
les mêmes octets : c'est un élément de reproductibilité.

**Si on ne le fait pas.** Le dépôt devient énorme, et une erreur de téléchargement (fichier
HTML au lieu d'un CSV) passerait inaperçue et produirait des résultats absurdes.

**Preuve.** `scripts/download_data.py`, `.gitignore`, dossiers `data/raw/.gitkeep` et
`data/processed/.gitkeep`.

---

## Étape 3 — Fusionner les deux fichiers, car leur découpage est inversé

**Ce qu'on fait.** On lit `UNSW_NB15_training-set.csv` et `UNSW_NB15_testing-set.csv`, puis on
les concatène en un seul tableau.

**Comment.** `load_raw()` dans `src/data_loading.py` parcourt les deux noms de fichiers,
lit chaque CSV avec `pd.read_csv(low_memory=False)`, affiche le nombre de lignes, puis
`pd.concat(..., ignore_index=True)` assemble les deux tableaux.

**Pourquoi.** Le découpage fourni « à l'envers » est un piège bien connu de UNSW-NB15 : le
fichier appelé *training* contient majoritairement des attaques et le fichier appelé
*testing* majoritairement du trafic normal. Si on l'utilisait tel quel, on entraînerait le
détecteur sur des attaques alors qu'on prétend l'entraîner sur du normal, et on mesurerait
les performances sur un jeu qui ne ressemble pas à un déploiement réel. Fusionner puis
recouper soi-même supprime cette ambiguïté.

**Si on ne le fait pas.** Le protocole « entraînement sur normal uniquement » serait faux,
et tous les résultats seraient biaisés.

**Preuve.** 257 673 lignes et 45 colonnes en entrée (`results/tables/audit_nettoyage.json`).

---

## Étape 4 — Nettoyer les données

**Ce qu'on fait.** Quatre opérations : supprimer `id`, éliminer les lignes avec des valeurs
non finies, retirer les doublons exacts, supprimer les colonnes constantes.

**Comment.** Une empreinte 64 bits est calculée pour chaque ligne avec
`pd.util.hash_pandas_object(df, index=False)`. Deux lignes identiques ont la même empreinte :
`hashes.duplicated(keep='first')` repère les copies, et on ne garde que la première.

**Pourquoi.** Chaque opération répond à un risque précis :

- `id` est un identifiant de ligne : une variable quasi-identifiante. Le modèle pourrait
  « mémoriser » l'identifiant au lieu d'apprendre la forme du trafic.
- Une valeur `NaN` ou infinie casse le calcul de distance utilisé par LOF, SVM et K-means.
- Un doublon exact est une fuite de données : la même connexion peut se retrouver dans le
  train et dans le test, ce qui gonfle artificiellement les scores.
- Une colonne constante n'apporte aucune information et ralentit inutilement les calculs.

**Si on ne le fait pas.** Les scores seraient trop élevés pour de mauvaises raisons : on
retomberait exactement dans le cas du « score proche de 100 % » que le sujet demande
d'investiguer.

**Preuve.** 94 928 doublons retirés, 162 745 lignes conservées (85 722 normales, 77 023
attaques), 0 ligne non finie, 0 colonne constante (`audit_nettoyage.json`).

---

## Étape 5 — Découper les jeux sans aucun recouvrement

**Ce qu'on fait.** Le trafic normal est réparti en 60 % apprentissage, 20 % validation,
20 % test. Les attaques sont réparties **famille par famille** en 10 % réglage, 60 % test,
30 % pollution.

**Comment.** La fonction `_stratified_split` fait **une seule permutation** des indices avec
le générateur reproductible, puis découpe cette permutation en tranches consécutives. Par
construction, aucune ligne ne peut appartenir à deux tranches. Un audit final compare les
empreintes de tous les jeux deux à deux.

**Pourquoi.** Il y a trois jeux distincts parce qu'ils ont trois rôles distincts :

- le **train** sert à apprendre la référence « normal » ;
- la **validation** sert à choisir le seuil et à surveiller l'arrêt de l'autoencodeur ;
- le **test** ne sert qu'une fois, à la toute fin, pour mesurer la vraie performance.

Les attaques sont séparées par famille pour que le scénario S2 puisse cacher une famille
entière. Le pool de **pollution** est lui aussi disjoint : on injecte ces attaques dans le
train, jamais des attaques du test.

**Si on ne le fait pas.** Si une attaque de test sert à régler le seuil, la mesure du zero-day
est truquée : le seuil a été choisi pour détecter précisément cette attaque. C'est la fuite
de données la plus fréquente dans ce type de projet.

**Preuve.** `results/tables/audit_decoupage.json` : le champ `hash_overlaps` est vide
(`{}`), donc zéro recouvrement. Tailles : 20 000 normal train, 5 000 validation,
10 000 test ; 29 177 attaques de test, 5 863 de réglage, 23 107 de pollution.

---

## Étape 6 — Préparer les variables sur le normal uniquement

**Ce qu'on fait.** On transforme les variables, puis on ajuste la transformation sur
`normal_train` seulement avant de l'appliquer aux autres jeux.

**Comment.** `src/preprocessing.py` applique `log(1+x)` aux colonnes positives très
asymétriques, centre et réduit avec la **médiane et l'écart interquartile**, borne les valeurs
entre -5 et +5, regroupe les modalités rares en `_RARE_` et encode `proto`, `service`,
`state` en one-hot.

**Pourquoi.** Les détecteurs LOF, SVM et K-means reposent sur des distances : si une colonne
est exprimée en octets (valeurs de plusieurs milliers) et une autre en pourcentage (valeurs
entre 0 et 1), la première écrase complètement la seconde. La mise à l'échelle est donc
indispensable. Le choix de la médiane et des quartiles plutôt que de la moyenne et de
l'écart-type est important : les anomalies que l'on cherche sont précisément des valeurs
extrêmes, et la moyenne serait attirée par elles. Le bornage à ±5 évite qu'une seule valeur
aberrante domine une distance entière.

**Si on ne le fait pas.** D'une part, les modèles à distance donneraient des scores
dominés par une ou deux colonnes. D'autre part, si l'on ajuste le scaler sur **toutes** les
données, y compris le test, des informations sur les attaques fuient dans l'apprentissage.

**Preuve.** `results/tables/preprocessing_metadata.json`.

---

## Étape 7 — Sélectionner les variables sans regarder les étiquettes

**Ce qu'on fait.** On retire les colonnes quasi constantes, puis celles trop corrélées avec
une colonne plus variable.

**Comment.** `src/feature_selection.py` calcule la variance sur le normal d'entraînement,
garde les colonnes de variance supérieure à un seuil, puis calcule la matrice de corrélation
et supprime, pour chaque paire corrélée à plus de 0,95, la colonne la moins variable.
Aucune étiquette d'attaque n'intervient.

**Pourquoi.** Deux colonnes corrélées à 0,99 disent presque la même chose : les garder
ralentit les modèles et rend leurs scores instables. Mais le point le plus important est
l'absence d'étiquettes : utiliser `label` pour choisir les variables reviendrait à donner la
réponse au modèle avant l'exercice.

**Si on ne le fait pas.** À titre d'expérience contrôlée, une sélection supervisée par
importance Random Forest fait monter la PR-AUC de l'autoencodeur à 0,992. Ce score superbe
est une **fuite de données**, pas une amélioration. Il est documenté dans le rapport comme
contre-exemple et n'a jamais été retenu.

**Preuve.** 60 variables en entrée, 51 retenues
(`results/tables/feature_selection_report.json`, `feature_selection_impact.csv`).

---

## Étape 8 — Régler les hyperparamètres sur la validation

**Ce qu'on fait.** On choisit `nu` et `gamma` du SVM, le nombre de voisins du LOF et le
nombre de groupes de K-means avant d'ouvrir le test.

**Comment.** Une grille est évaluée sur un jeu de réglage composé de 3 000 flux normaux de
validation et de 3 000 attaques du pool *tuning*. Le critère est l'ROC-AUC pour SVM et LOF,
la silhouette pour K-means. Le SVM est entraîné sur 10 000 points pour limiter le coût CPU.

**Pourquoi.** Les hyperparamètres doivent être fixés une fois pour toutes avant la mesure
finale. Le sous-échantillonnage du SVM est justifié et documenté : avec un noyau RBF, le
coût croît vite avec le nombre de points, et 10 000 points suffisent à stabiliser la
frontière. L'autoencodeur, lui, utilise un **arrêt anticipé** : on surveille l'erreur sur la
validation normale et on s'arrête après 5 époques sans progrès, pour éviter de sur-apprendre.

**Si on ne le fait pas.** Choisir les paramètres « parce que ça marche mieux sur le test »
est une triche, et le rapport ne pourrait plus prétendre à une mesure honnête.

**Preuve.** `results/tables/best_hyperparameters.json` : `nu = 0,05`, `gamma = 0,05`,
50 voisins, 4 groupes. `run_metadata.json` : 40 époques maximum, 5 plis de CV, 200 tirages
bootstrap, 991,5 secondes au total.

---

## Étape 9 — Construire les cinq détecteurs avec une interface commune

**Ce qu'on fait.** On écrit cinq détecteurs qui exposent tous `fit(X)` et
`score_samples(X)`, avec la convention **score grand = suspect**.

**Comment.**

- **Isolation Forest** : 200 arbres, 256 points par arbre. Une anomalie est isolée avec peu
  de coupures aléatoires. On prend l'opposé du score scikit-learn, car scikit-learn donne
  un score plus grand pour le normal.
- **One-Class SVM** : noyau RBF, une bulle souple entoure le normal. On prend l'opposé de
  `decision_function` pour la même raison.
- **LOF** : 50 voisins, `novelty=True` est obligatoire pour pouvoir scorer de nouveaux flux.
- **Autoencodeur** : réseau 51 → 64 → 32 → 16 → 32 → 64 → 51. L'erreur de reconstruction
  (MSE par flux) est le score.
- **K-means** : 4 groupes. Le score est la distance au centre le plus proche, divisée par
  le rayon médian du groupe.

**Pourquoi.** La comparaison n'est possible que si les cinq méthodes parlent le même langage.
PR-AUC et ROC-AUC ont besoin d'un **score continu**, pas d'une décision binaire : on peut
ainsi classer tous les seuils possibles sans refaire l'entraînement. La convention « grand =
suspect » uniformise les cinq sorties, même quand les librairies font l'inverse.

**Si on ne le fait pas.** On ne pourrait pas comparer les modèles avec les mêmes métriques,
et le choix du seuil serait différent pour chaque méthode.

**Preuve.** `src/models.py` (245 lignes), classe `BaseDetector` et ses cinq implémentations.

---

## Étape 10 — Choisir le seuil de décision

**Ce qu'on fait.** On transforme le score continu en décision : au-dessus du seuil, on
déclenche une alerte. Quatre stratégies sont comparées, et le **99e percentile** est retenu.

**Comment.** `src/thresholding.py` calcule les percentiles 95, 99 et 99,9 des scores du
normal de validation, un seuil visant un FPR cible de 1 % et 0,1 %, un seuil médiane + 3 × MAD,
et un seuil maximisant le F1 sur un jeu contenant des attaques de réglage.

**Pourquoi.** Le seuil n'est pas un détail mathématique : c'est une **décision opérationnelle**.
Un seuil bas détecte plus d'attaques mais noie les analystes sous les fausses alertes ; un
seuil haut est propre mais laisse passer les attaques discrètes. Le p99 est retenu parce
qu'il vise explicitement 1 % de fausses alertes, ce qui donne un budget compréhensible.
La stratégie F1-max est présentée mais signalée comme **optimiste** : elle utilise des
attaques connues, ce qui n'arrive jamais en zero-day. Le MAD est une mesure de dispersion
résistante aux valeurs extrêmes, donc adaptée à une distribution d'anomalies.

**Si on ne le fait pas.** On pourrait afficher une précision de 98 % avec un seuil qui
produit 100 000 fausses alertes par jour, et le modèle serait inutilisable en production.

**Preuve.** Sur un million de flux par jour, un FPR de 1 % donne 10 500 à 12 800 fausses
alertes, soit 52 à 64 journées d'analyste par jour (`s1_threshold_free_metrics.csv`,
`09_threshold_drift.png`).

---

## Étape 11 — Exécuter les trois scénarios S1, S2 et S3

**Ce qu'on fait.** On répond à trois questions différentes avec trois protocoles différents.

### S1 — La baseline

On entraîne sur le normal du train et on teste sur 10 000 flux normaux plus 29 177 attaques.

**Pourquoi.** C'est le point de référence : dans les meilleures conditions possibles, quel
est le compromis détection / fausses alertes ? Sans cette référence, on ne peut pas mesurer
l'effet du zero-day ou de la pollution.

**Résultat.** Meilleur F1 : autoencodeur 0,371. Meilleure PR-AUC : LOF 0,947. Rappel maximal
0,229 : à 1 % de fausses alertes, on rate encore trois attaques sur quatre.

### S2 — Zero-day, une famille cachée à la fois

On teste chaque famille comme si elle n'avait jamais existé. Les modèles ne sont pas
réentraînés : on réutilise les scores de S1. Le seuil F1-max est **recalculé sans la famille
testée**.

**Pourquoi.** C'est la vraie question du sujet. Si on laissait la famille cachée dans le
réglage du seuil, le seuil serait optimisé pour elle et le résultat ne serait plus du
zero-day. Recalculer le seuil sans elle garantit que l'évaluation est honnête.

**Résultat.** `Generic` : rappel 0,730. `Shellcode` : 0,014. `Analysis` : 0,090.
La détection dépend fortement de la famille : les attaques discrètes, proches du normal,
échappent aux méthodes de distance.

### S3 — Pollution de l'apprentissage

On injecte 0, 1, 5 puis 10 % d'attaques du pool de pollution dans le train, on réentraîne
les cinq modèles, mais on **garde le seuil du modèle propre**.

**Pourquoi.** Un détecteur non supervisé fait une hypothèse forte : son jeu d'entraînement
est réellement normal. On teste cette hypothèse. Le seuil est volontairement figé pour que
la baisse de performance vienne uniquement de l'apprentissage, pas d'un nouveau réglage.

**Résultat.** Rappel moyen 0,142 à 0 %, 0,034 à 10 %. Pour l'autoencodeur : 0,229 → 0,043.

**Preuve.** `s1_metrics.csv`, `s2_family_metrics.csv`, `s3_pollution.csv`.

---

## Étape 12 — Vérifier la fuite de données et les scores suspects

**Ce qu'on fait.** On audite les doublons, on vérifie l'absence de recouvrement, on fait un
test avec les étiquettes permutées et un test en retirant la variable la plus discriminante
(`ct_state_ttl`).

**Pourquoi.** Le sujet impose qu'un score proche de 100 % soit expliqué, pas affiché
aveuglément. Ici, aucun modèle n'atteint 0,98 de F1 ni 0,99 de PR-AUC dans le protocole
retenu, et le fichier `sanity_flags.csv` est vide. La seule valeur proche de 0,99 (PR-AUC
0,992 avec sélection supervisée) a été identifiée comme une fuite et rejetée. L'ablation
de `ct_state_ttl` confirme que le résultat ne dépend pas d'une seule variable trompeuse.

**Si on ne le fait pas.** On pourrait publier un score remarquable sans se rendre compte
qu'il vient d'un identifiant, d'un doublon ou d'une variable quasi-identifiante.

**Preuve.** `audit_decoupage.json`, `sanity_flags.csv` (vide), `sanity_ablation.csv`,
`paired_bootstrap.csv`.

---

## Étape 13 — Produire les figures, le rapport et les slides

**Ce qu'on fait.** `src/visualization.py` génère 18 figures PNG dans `results/figures/`.
Les 23 fichiers de `results/tables/` alimentent le rapport de 15 pages
(`report/rapport.pdf`) et les 15 diapositives (`slides/soutenance.pptx`).

**Pourquoi.** Un résultat non communiqué n'existe pas. Chaque figure est légendée et
commentée dans le rapport : on n'ajoute pas une image « pour faire joli », on l'utilise
pour démontrer un point précis (dérive du FPR, inégalité entre familles, effet de la
pollution). Les slides contiennent des notes de présentation avec le texte exact à dire et
un timing de 14 min 30.

**Si on ne le fait pas.** Le jury ne peut pas vérifier le travail, et la soutenance devient
une lecture de tableaux.

**Preuve.** `results/figures/01_classes.png` à `18_prevalence.png`, `report/rapport.md`,
`slides/soutenance.pptx`.

---

## Étape 14 — Proposer un déploiement réaliste

**Ce qu'on fait.** On décrit une architecture : sonde sur un port SPAN ou TAP, extraction
avec Zeek ou Suricata, baseline collectée sur le réseau cible, autoencodeur recommandé avec
le LOF en second avis, alertes vers le SIEM et le SOC, surveillance de la dérive.

**Pourquoi.** C'est la traduction opérationnelle des résultats. Les trois limites du projet
trouvent ici leur réponse : les faux positifs sont gérés par calibration par segment et
agrégation des alertes, les faux négatifs par des features temporelles, et la pollution par
une collecte et une validation strictes de la baseline avant apprentissage. Un IDS à
signatures couvre le connu, le détecteur d'anomalies couvre l'inconnu : les deux sont
complémentaires, pas concurrents.

**Si on ne le fait pas.** Le projet reste une expérience de laboratoire sans réponse à la
question « et maintenant, en production ? ».

**Preuve.** Figure `16_deploiement.png`, section 9 du rapport, diapositive 13 des slides.

---

## Ce qu'il faut retenir

1. **Chaque étape supprime un risque précis** : le choix du jeu supprime le risque de budget,
   le nettoyage supprime les doublons et identifiants, le découpage supprime la fuite, le
   prétraitement supprime l'effet d'échelle, la sélection supprime la redondance.
2. **La règle la plus importante est l'anti-fuite** : le test ne sert jamais à préparer,
   régler ou choisir quoi que ce soit.
3. **Le seuil est une décision métier**, pas un hyperparamètre comme les autres : c'est lui
   qui fixe le nombre d'alertes que les analystes devront traiter.
4. **Les résultats sont modestes et c'est honnête** : F1 maximal 0,371, rappel zero-day très
   inégal selon la famille, effondrement sous pollution. Le projet montre un compromis
   mesuré, pas un score parfait.
5. **Tout est reproductible** : une graine (42), une commande (`python scripts/run_all.py`),
   des audits écrits dans `results/tables/`.
