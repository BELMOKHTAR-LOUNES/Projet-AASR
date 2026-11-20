<!-- layout: pro -->
<!-- footer: Rapport de projet AASR | BELMOKHTAR Lounes, BEN CHERIF Amine | Encadrement : Dr. CHERIFI -->
<!-- COVER -->
@logo@assets/univ_logo.png
@space@10
@small@Tasdawit n Bgayet
@small@Université de Béjaïa
@space@8
@center@RÉPUBLIQUE ALGÉRIENNE DÉMOCRATIQUE ET POPULAIRE
@center@MINISTÈRE DE L'ENSEIGNEMENT SUPÉRIEUR
@space@10
@bold@UNIVERSITÉ A. MIRA DE BÉJAÏA
@center@Faculté des Sciences Exactes
@center@Département d'Informatique
@space@16
@rule@
@space@12
@title@Rapport de projet
@center@Master 1 — Architecture et Administration des Systèmes et Réseaux (AASR)
@space@18
@bold@Thème
@theme@Détection d'anomalies non supervisée
@theme@Attaques zero-day sur trafic réseau (UNSW-NB15)
@space@20
@bold@Réalisé par
@center@M. BELMOKHTAR Lounes
@center@M. BEN CHERIF Amine
@space@14
@bold@Encadré par
@center@Dr. CHERIFI
@space@22
@center@Année universitaire 2026 / 2027
<!-- /COVER -->

# 1. Introduction et problématique

Un réseau d'entreprise reçoit chaque jour des millions de connexions. La sécurité repose
encore largement sur des **systèmes de détection d'intrusion à signatures** : ils reconnaissent
des attaques déjà connues et décrites dans des bases de règles. Or un attaquant qui modifie
son code, ou qui exploite une vulnérabilité inédite, ne correspond à aucune signature. Il existe
donc toujours un délai entre l'apparition d'une attaque et sa détection. Ce rapport s'intéresse
à la question suivante : **peut-on détecter une attaque jamais vue sans l'avoir vue à l'entraînement ?**

La réponse étudiée est la **détection d'anomalies non supervisée**. Au lieu d'apprendre la
différence entre « normal » et « attaquant », on apprend uniquement la forme du trafic normal.
Tout ce qui s'en écarte suffisamment reçoit une note de suspicion et déclenche une alerte au-delà
d'un seuil. Cette approche est séduisante parce qu'elle ne nécessite aucune étiquette d'attaque,
mais elle pose trois difficultés que ce projet mesure explicitement.

Premièrement, le **seuil de décision** n'est pas un détail mathématique : il fixe le nombre
d'alertes envoyées aux analystes. Deuxièmement, les **faux positifs** — des connexions normales
classées comme suspectes — sont le vrai problème opérationnel : quelques milliers d'alertes
inutiles par jour suffisent à rendre un détecteur inutilisable. Troisièmement, l'hypothèse
fondamentale est que le jeu d'apprentissage est réellement normal. Si des attaques s'y sont
glissées, la « référence » apprise est contaminée.

Pour répondre à ces questions, cinq détecteurs sont comparés sur le même jeu de données :
Isolation Forest, One-Class SVM, Local Outlier Factor (LOF), autoencodeur et K-means. Trois
scénarios sont évalués : la baseline (S1), la détection d'une famille d'attaques totalement
inconnue (S2) et la pollution de l'apprentissage (S3). Tous les chiffres présentés proviennent
d'exécutions réelles du pipeline, reproductibles avec la graine 42 et la commande
`python scripts/run_all.py`.

La suite du rapport est organisée ainsi : le glossaire (section 2) lève l'ambiguïté des
abréviations ; les sections 3 à 5 décrivent le jeu de données, l'exploration et le
prétraitement ; la section 6 présente les méthodes et le protocole ; la section 7 donne les
résultats ; les sections 8 et 9 discutent les limites et proposent un déploiement ; la
conclusion (section 10) et la bibliographie (section 11) referment le document.

# 2. Glossaire des abréviations

| Abréviation | Signification | Explication simple |
|---|---|---|
| AASR | Architecture et Administration des Systèmes et Réseaux | Formation suivie dans ce projet |
| UNSW-NB15 | UNSW Network-Based 2015 | Jeu de trafic réseau de laboratoire utilisé ici |
| CIC-IDS2017 | Canadian Institute for Cybersecurity IDS 2017 | Autre jeu de données, écarté pour sa taille |
| IF | Isolation Forest | Détecteur par arbres aléatoires d'isolement |
| SVM | Support Vector Machine | Méthode de séparation entre classes |
| OCSVM | One-Class SVM | SVM entraîné sur une seule classe : le normal |
| LOF | Local Outlier Factor | Anomalie = densité plus faible que celle des voisins |
| AE | Autoencoder | Réseau qui recopie son entrée ; erreur de recopie = anomalie |
| K-means | K-moyennes | Regroupement en k groupes ; éloignement = anomalie |
| RBF | Radial Basis Function | Noyau gaussien utilisé par le SVM |
| ReLU | Rectified Linear Unit | Fonction d'activation `max(0, x)` |
| MSE | Mean Squared Error | Erreur quadratique moyenne, utilisée comme score AE |
| MLP | Multi-Layer Perceptron | Réseau de neurones fully connected |
| PCA | Principal Component Analysis | Projection linéaire qui résume la variance |
| t-SNE | t-distributed Stochastic Neighbor Embedding | Projection non linéaire pour visualiser des groupes |
| TP | True Positive | Attaque correctement détectée |
| FP | False Positive | Alerte sur du trafic normal |
| TN | True Negative | Normal correctement accepté |
| FN | False Negative | Attaque manquée |
| TPR | True Positive Rate | Rappel : proportion d'attaques détectées |
| FPR | False Positive Rate | Proportion de trafic normal alerté |
| FNR | False Negative Rate | Proportion d'attaques manquées |
| F1 | Score F1 | Moyenne harmonique de précision et de rappel |
| ROC | Receiver Operating Characteristic | Courbe du rappel selon le FPR |
| AUC | Area Under Curve | Aire sous une courbe |
| ROC-AUC | Aire sous la courbe ROC | Qualité du classement selon le seuil |
| PR-AUC | Aire sous la courbe Précision-Rappel | Métrique sensible aux classes rares |
| CV | Cross-Validation | Validation croisée |
| MAD | Median Absolute Deviation | Dispersion robuste autour de la médiane |
| IQR | InterQuartile Range | Écart entre les quartiles 25 % et 75 % |
| log1p | log(1 + x) | Transformation qui comprime les grandes valeurs |
| CPU | Central Processing Unit | Processeur |
| RAM | Random Access Memory | Mémoire vive |
| CSV | Comma-Separated Values | Fichier de données tabulées |
| JSON | JavaScript Object Notation | Fichier de configuration ou d'audit |
| PDF | Portable Document Format | Format du rapport |
| PPTX | PowerPoint Open XML | Format des diapositives |
| IDS | Intrusion Detection System | Système de détection d'intrusion |
| IPS | Intrusion Prevention System | Système qui bloque automatiquement |
| SIEM | Security Information and Event Management | Centralisation des journaux de sécurité |
| SOC | Security Operations Center | Équipe d'analystes en cybersécurité |
| SPAN | Switched Port Analyzer | Port réseau qui copie le trafic |
| TAP | Test Access Point | Dérivation physique du trafic |
| IP | Internet Protocol | Protocole d'adressage réseau |
| TCP | Transmission Control Protocol | Protocole de transport fiable |
| UDP | User Datagram Protocol | Protocole de transport sans connexion |

# 3. État de l'art et jeu de données

## 3.1 Travaux et méthodes de référence

La détection d'anomalies en réseau est un domaine ancien. Liu, Ting et Zhou (2008) proposent
**Isolation Forest** : une anomalie est un point qui peut être isolé avec peu de coupures
aléatoires, donc avec peu d'arbres. Schölkopf et al. (2001) introduisent le **One-Class SVM**,
qui construit une frontière souple autour des données d'apprentissage. Breunig et al. (2000)
définissent le **Local Outlier Factor**, qui compare la densité locale d'un point à celle de
ses voisins. Les **autoencodeurs**, popularisés par Goodfellow et al. (2016), apprennent à
reconstituer leur entrée : un flux atypique est mal reconstitué. Enfin, le **K-means** peut
être détourné comme détecteur en mesurant la distance d'un flux au centre de son groupe.

Ces méthodes ont en commun de n'utiliser que le trafic normal pendant l'apprentissage. Elles
different en revanche fortement par leur coût de calcul et par leur sensibilité à l'échelle des
variables : les méthodes de distance (SVM, LOF, K-means) exigent un prétraitement soigné, contrairement
aux arbres aléatoires.

## 3.2 Choix d'UNSW-NB15

Le jeu principal est **UNSW-NB15**, produit en 2015 par l'Université de Nouvelle-Galles du Sud
dans un environnement de laboratoire. Il a été préféré à CIC-IDS2017 pour deux raisons
d'ingénierie. D'une part, ses deux fichiers CSV totalisent environ 12 Mo, ce qui permet
d'entraîner les cinq modèles sur un CPU standard avec 8 à 16 Go de RAM. D'autre part, son
étiquetage par famille est exploitable pour le scénario zero-day, alors que CIC-IDS2017,
beaucoup plus volumineux, présente des erreurs d'étiquetage documentées.

Les deux fichiers fournis sont découpés « à l'envers » : le fichier nommé *training* contient
surtout des attaques et celui nommé *testing* surtout du trafic normal. Le pipeline les
fusionne donc puis reconstruit son propre découpage. Le Tableau 1 résume le nettoyage.

**Tableau 1 — Nettoyage des données (source : audit_nettoyage.json).**

| Opération | Résultat |
|---|---|
| Lignes brutes | 257 673 |
| Colonnes en entrée | 45 |
| Identifiant `id` supprimé | 1 colonne |
| Lignes non finies | 0 |
| Doublons exacts supprimés | 94 928 |
| Lignes conservées | 162 745 |
| Colonnes conservées | 44 |
| Trafic normal | 85 722 |
| Attaques | 77 023 |

Les 94 928 doublons ne sont pas anodins : une même connexion présente à la fois dans
l'apprentissage et dans le test gonflerait artificiellement les scores. Leur suppression est
donc une mesure anti-fuite, avant même d'être une opération de qualité de données.

**Tableau 2 — Effectifs par famille après nettoyage.**

| Famille | Effectif | Famille | Effectif |
|---|---:|---|---:|
| Normal | 85 722 | DoS | 5 500 |
| Exploits | 27 434 | Analysis | 2 032 |
| Fuzzers | 20 960 | Backdoor | 1 880 |
| Reconnaissance | 9 991 | Shellcode | 1 456 |
| Generic | 7 599 | Worms | 171 |

L'inégalité est extrême : `Worms` ne compte que 171 exemples contre 27 434 pour `Exploits`.
Ce déséquilibre explique en grande partie les résultats très différents observés par famille
en scénario zero-day.

![Répartition des classes et des familles d'attaques après nettoyage.](../results/figures/01_classes.png)
*Figure 1 — La classe normale représente un peu plus de la moitié des flux ; les familles rares sont presque invisibles à cette échelle. C'est précisément pour cela que le rappel doit être commenté famille par famille et pas seulement en moyenne.*

## 3.3 Découpage sans recouvrement

Le trafic normal est réparti en 60 % apprentissage, 20 % validation et 20 % test. Les attaques
sont séparées **famille par famille** en 10 % de réglage, 60 % de test et 30 % de pollution.
Les plafonds sont de 20 000 flux normaux pour l'apprentissage, 5 000 pour la validation,
10 000 pour le test, 6 000 attaques par famille en test et 1 500 par famille en réglage.
Les tailles finales sont : 20 000 / 5 000 / 10 000 flux normaux, 29 177 attaques de test,
5 863 de réglage et 23 107 de pollution.

Une seule permutation des indices est effectuée, puis des tranches consécutives en sont
extraites. Un audit par empreinte de ligne compare tous les jeux deux à deux : le champ
`hash_overlaps` du fichier `audit_decoupage.json` est vide, ce qui signifie **zéro recouvrement**.
Les attaques injectées lors de la pollution du scénario S3 proviennent
exclusivement du pool dédié, jamais du test.

![Schéma du découpage et des trois pools d'attaques.](../results/figures/17_decoupage.png)
*Figure 2 — Le jeu de test n'alimente ni le réglage des hyperparamètres, ni le choix du seuil, ni le pool de pollution. Cette séparation est la condition d'une mesure honnête du zero-day.*

# 4. Exploration des données

L'exploration a porté sur la distribution des variables, leurs corrélations et la
séparabilité visuelle des classes. Les variables continues sont très asymétriques : certaines
colonnes de nombre d'octets couvrent plusieurs ordres de grandeur, tandis que des indicateurs
restent compris entre 0 et 1. Une transformation logarithmique est donc nécessaire avant
toute mesure de distance.

Les familles d'attaques ne forment pas des groupes compacts et bien séparés. Les projections
PCA et t-SNE (figures non retenues dans ce rapport pour limiter sa longueur, mais disponibles
dans `results/figures/`) montrent un recouvrement important entre le trafic normal et plusieurs
familles discrètes, notamment `Shellcode`, `Analysis` et `Reconnaissance`. Ce constat est
central : si les flux attaquants se superposent au normal dans l'espace des variables, aucun
détecteur géométrique ne pourra les identifier sans informations supplémentaires.

La matrice de corrélation fait apparaître des redondances fortes entre compteurs réseau.
Conserver deux variables corrélées à plus de 0,95 n'apporte pas d'information nouvelle et
rend les distances instables. Cette observation motive la sélection décrite à la section 5.

# 5. Prétraitement et sélection de variables

Le prétraitement est appliqué dans un ordre précis, et surtout ajusté sur le seul jeu
`normal_train` :

1. transformation `log(1 + x)` des colonnes positives très asymétriques ;
2. centrage-réduction par la **médiane et l'écart interquartile**, puis bornage des valeurs
   entre -5 et +5 ;
3. regroupement des modalités rares en `_RARE_` pour les variables catégorielles ;
4. encodage one-hot de `proto`, `service` et `state`.

La médiane et les quartiles sont préférés à la moyenne et à l'écart-type parce que les
valeurs que l'on cherche à détecter sont précisément des extrêmes : une moyenne serait attirée
par elles et masquerait leur caractère exceptionnel. Le bornage à ±5 empêche une seule valeur
aberrante de dominer une distance entière. L'ajustement sur le normal uniquement garantit
qu'aucune information du test ne fuite dans l'apprentissage.

La sélection de variables est elle aussi **non supervisée** : elle n'utilise jamais
l'étiquette `label`. Les colonnes quasi constantes sont d'abord écartées, puis, pour chaque
paire corrélée à plus de 0,95, la colonne la moins variable est supprimée. Le nombre de
variables passe de **60 à 51**.

**Tableau 3 — Effet du choix des variables sur l'autoencodeur (feature_selection_impact.csv).**

| Jeu de variables | Nombre | F1 | Rappel | PR-AUC |
|---|---:|---:|---:|---:|
| Toutes les variables | 60 | 0,622 | 0,453 | 0,990 |
| Sélection supervisée (importance Random Forest) | 51 | 0,734 | 0,582 | 0,992 |
| Sélection non supervisée retenue | 51 | 0,371 | 0,229 | 0,929 |

La deuxième ligne est un **contre-exemple volontairement conservé dans les résultats** : la
PR-AUC de 0,992 semble excellente, mais les étiquettes ont servi à choisir les variables.
C'est une fuite de données. Elle est citée ici pour montrer qu'un score proche de 1 peut être
le signe d'une erreur de protocole, pas d'un bon modèle. Le protocole retenu est la troisième
ligne.

# 6. Méthodes et protocole expérimental

## 6.1 Cinq détecteurs, une interface commune

Chaque détecteur expose `fit(X)` et `score_samples(X)` avec la convention **score grand = suspect**.
Quand scikit-learn renvoie l'inverse, le code prend l'opposé du score. Cette
uniformisation est indispensable pour comparer des méthodes très différentes avec les mêmes
métriques : PR-AUC et ROC-AUC balayent tous les seuils possibles à partir d'un score continu.

**Tableau 4 — Détecteurs et réglages retenus (best_hyperparameters.json).**

| Méthode | Principe | Réglages |
|---|---|---|
| Isolation Forest | Peu de coupures suffisent à isoler une anomalie | 200 arbres, 256 points par arbre |
| One-Class SVM | Bulle souple autour du normal, noyau RBF | `nu = 0,05`, `gamma = 0,05` |
| LOF | Densité locale plus faible que celle des voisins | 50 voisins, `novelty = True` |
| Autoencodeur | Erreur de reconstruction d'un flux | 51→64→32→16→32→64→51, 40 époques max |
| K-means | Distance au centre du groupe, normalisée | 4 groupes, rayon médian |

Les hyperparamètres sont choisis sur le jeu de réglage, jamais sur le test : 3 000 flux
normaux de validation et 3 000 attaques du pool *tuning*. Le SVM est limité à 10 000 points
d'entraînement pour contenir le coût CPU du noyau RBF. L'autoencodeur utilise un arrêt
anticipé après 5 époques sans amélioration de l'erreur de validation.

## 6.2 Choix du seuil

Quatre stratégies sont comparées : les percentiles 95, 99 et 99,9 des scores du normal de
validation ; le seuil qui maximise le F1 sur un jeu contenant des attaques connues ; un seuil
visant un FPR cible de 1 % et 0,1 % ; enfin la médiane plus trois fois le MAD. Le seuil
**p99** est retenu dans les tableaux : il vise explicitement 1 % de fausses alertes, ce qui
donne un budget opérationnel compréhensible. La stratégie F1-max est signalée comme
optimiste, car elle suppose de connaître des attaques au moment du réglage — ce qui n'est pas
le cas en zero-day.

## 6.3 Les trois scénarios

**Tableau 5 — Protocole des scénarios.**

| Scénario | Question posée | Protocole |
|---|---|---|
| S1 — Baseline | Quel est le compromis dans les meilleures conditions ? | Entraînement sur le normal, test sur normal + attaques |
| S2 — Zero-day | Détecte-t-on une famille jamais vue ? | Une famille cachée à la fois, y compris pour le seuil F1-max ; modèles non réentraînés |
| S3 — Pollution | Que se passe-t-il si le train est contaminé ? | Injection de 0, 1, 5 et 10 % d'attaques ; seuil figé au modèle propre |

En S2, le seuil est recalculé **sans la famille testée**. Sans cette précaution, le seuil
serait ajusté précisément sur l'attaque que l'on prétend ne pas connaître. En S3, le seuil est
volontairement figé pour que la dégradation observée provienne uniquement de
l'apprentissage pollué.

Les métriques rapportées sont la précision, le rappel, le F1, la PR-AUC, la ROC-AUC, le FPR
et le coût par flux. La validation croisée comporte 5 plis et le bootstrap 200 tirages avec
intervalles à 95 %. L'exécution complète dure **991,5 secondes** sur un CPU i5-1135G7 avec
16 Go de RAM.

# 7. Résultats

## 7.1 Scénario S1 — baseline

**Tableau 6 — Résultats S1 au seuil p99 (source : s1_metrics.csv).**

| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

L'autoencodeur obtient le meilleur F1 (0,371) et le LOF la meilleure PR-AUC (0,947). Le
rappel plafonne cependant à 0,229 : même dans les meilleures conditions, environ trois
attaques sur quatre échappent au détecteur. La précision élevée (jusqu'à 0,984) ne doit pas
être lue seule : le jeu de test contient 29 177 attaques pour 10 000 flux normaux, soit une
prévalence de 74 %, très éloignée d'un réseau réel.

![Courbes précision-rappel et ROC des cinq détecteurs.](../results/figures/07_pr_roc.png)
*Figure 3 — Le LOF domine le classement global des scores, mais l'autoencodeur offre le meilleur compromis au seuil opérationnel p99. Les deux conclusions ne sont pas contradictoires : elles répondent à des questions différentes.*

## 7.2 Seuil, FPR et charge des analystes

**Tableau 7 — Coût opérationnel pour un million de flux par jour (s1_threshold_free_metrics.csv).**

| Modèle | FPR | Fausses alertes / jour | Journées-analyste / jour |
|---|---:|---:|---:|
| Isolation Forest | 0,0128 | 12 800 | 64 |
| One-Class SVM | 0,0105 | 10 500 | 52,5 |
| LOF | 0,0121 | 12 100 | 60,5 |
| Autoencodeur | 0,0106 | 10 600 | 53 |
| K-means | 0,0112 | 11 200 | 56 |

En supposant 200 alertes traitables par analyste et par jour, un FPR d'environ 1 %
consomme entre 52 et 64 journées-analyste **chaque jour**. Ce chiffre est probablement le
résultat le plus important du rapport : il montre qu'un modèle statistiquement correct peut
être opérationnellement impossible.

![Dérive du FPR entre la validation et le test.](../results/figures/09_threshold_drift.png)
*Figure 4 — Le seuil calibré sur la validation ne produit pas exactement le FPR visé sur le test. Une calibration unique est donc insuffisante en production ; il faut prévoir un retour des analystes et un réglage par segment.*

## 7.3 Stabilité : validation croisée et bootstrap

Les F1 moyens sur 5 plis sont : autoencodeur 0,324 ; LOF 0,308 ; One-Class SVM 0,251 ;
K-means 0,089 ; Isolation Forest 0,044. Ces valeurs plus faibles qu'en S1 sont attendues :
les découpages successifs modifient la composition des jeux.

**Tableau 8 — Intervalles de confiance bootstrap à 95 % du F1 (bootstrap_ci.csv).**

| Modèle | Moyenne | Borne basse | Borne haute |
|---|---:|---:|---:|
| Isolation Forest | 0,139 | 0,134 | 0,145 |
| One-Class SVM | 0,260 | 0,254 | 0,265 |
| LOF | 0,333 | 0,326 | 0,339 |
| Autoencodeur | 0,372 | 0,366 | 0,378 |
| K-means | 0,107 | 0,102 | 0,112 |

Les intervalles ne se recouvrent pas entre l'autoencodeur et le LOF : l'ordre des deux
meilleures méthodes est stable. Le fichier `paired_bootstrap.csv` confirme ce résultat par
des différences appariées.

## 7.4 Scénario S2 — zero-day par famille

**Tableau 9 — Rappel au seuil p99 quand la famille indiquée est inconnue (s2_family_metrics.csv).**

| Famille cachée | AE | IF | LOF | OCSVM | K-means |
|---|---:|---:|---:|---:|---:|
| Generic | **0,730** | 0,468 | 0,687 | 0,537 | 0,238 |
| Exploits | 0,303 | 0,002 | 0,260 | 0,160 | 0,016 |
| DoS | 0,202 | 0,004 | 0,169 | 0,130 | 0,045 |
| Worms | 0,184 | 0,010 | 0,136 | 0,155 | 0,010 |
| Backdoor | 0,172 | 0,004 | 0,126 | 0,084 | 0,059 |
| Analysis | 0,090 | 0,002 | 0,064 | 0,057 | 0,028 |
| Reconnaissance | 0,050 | 0,001 | 0,037 | 0,024 | 0,012 |
| Fuzzers | 0,039 | 0,005 | 0,021 | 0,034 | 0,026 |
| Shellcode | 0,014 | 0,000 | 0,018 | 0,010 | 0,000 |

La famille `Generic` est bien détectée (rappel 0,730 avec l'autoencodeur) parce que ses flux
sont très éloignés du normal. À l'inverse, `Shellcode` (0,014), `Analysis` (0,090) et
`Reconnaissance` (0,050) sont quasi invisibles. La capacité zero-day n'est donc pas une
propriété globale du détecteur : elle dépend fortement de la nature de l'attaque.

![Rappel par famille en scénario zero-day.](../results/figures/11_zero_day_families_recall.png)
*Figure 5 — L'écart entre la meilleure et la pire famille dépasse 0,70 de rappel. Un seul chiffre moyen masquerait ce problème et conduirait à une conclusion trompeuse.*

## 7.5 Scénario S3 — pollution de l'apprentissage

**Tableau 10 — Rappel selon le pourcentage d'attaques injectées (s3_pollution.csv).**

| Modèle | 0 % | 1 % | 5 % | 10 % |
|---|---:|---:|---:|---:|
| Autoencodeur | 0,229 | 0,175 | 0,070 | 0,043 |
| Isolation Forest | 0,075 | 0,035 | 0,031 | 0,044 |
| K-means | 0,057 | 0,049 | 0,023 | 0,008 |
| LOF | 0,200 | 0,145 | 0,055 | 0,033 |
| One-Class SVM | 0,150 | 0,127 | 0,053 | 0,041 |

Le rappel moyen passe de **0,142 à 0 % à 0,034 à 10 %**. Pour l'autoencodeur, la chute est de
0,229 à 0,043. Une pollution d'un seul pourcent suffit déjà à dégrader sensiblement la
référence apprise. Ce résultat valide l'inquiétude formulée en introduction : la qualité de la
baseline est une condition de succès aussi importante que le choix de l'algorithme.

![Dégradation du rappel sous pollution.](../results/figures/13_pollution.png)
*Figure 6 — La dégradation est rapide et monotone pour la plupart des modèles. Le seuil étant figé, elle ne peut pas être compensée par un nouveau réglage.*

## 7.6 Vérification des scores élevés

Le sujet demande d'expliquer tout score proche de 100 %. Dans le protocole retenu, **aucun modèle n'atteint 0,98 de F1 ni 0,99 de PR-AUC**, et le fichier `sanity_flags.csv` est vide.
Plusieurs contrôles ont été réalisés : suppression de l'identifiant `id`, retrait de 94 928
doublons, audit de recouvrement à zéro, test avec étiquettes permutées et ablation de la
variable la plus discriminante `ct_state_ttl` (`sanity_ablation.csv`). Les résultats restent du
même ordre de grandeur après ablation, ce qui montre qu'ils ne reposent pas sur une seule
variable trompeuse.

La seule valeur proche de 0,99 — la PR-AUC de 0,992 de la section 5 — a été identifiée comme
une fuite et rejetée. Elle est conservée dans les fichiers de résultats comme avertissement
pédagogique, jamais comme performance revendiquée.

# 8. Analyse critique

**Faux positifs.** À 1 % de FPR, environ 10 000 connexions normales sur un million déclenchent
une alerte. La figure 4 montre que le FPR dérive entre validation et test : un seuil unique
calibré une fois pour toutes n'est pas réaliste. Les pistes sont la calibration par segment
de réseau, les listes blanches, l'agrégation temporelle des alertes et la combinaison de
plusieurs modèles en second avis.

**Faux négatifs.** `Shellcode`, `Analysis` et `Reconnaissance` sont les familles les moins
bien détectées. Leurs flux sont discrets ou très proches du normal : une méthode purement
géométrique ne les distingue pas. L'ajout de features temporelles multi-flux et d'une
agrégation sur plusieurs connexions serait nécessaire pour progresser.

**Biais du jeu de données.** UNSW-NB15 date de 2015, est synthétique, ne contient pas de
trafic chiffré moderne et sa distribution d'attaques est artificielle. La famille `Worms` ne
compte que 171 exemples après nettoyage, ce qui rend son évaluation peu fiable. Les bons
résultats sur `Generic` ne garantissent aucunement un comportement identique sur une autre
famille.

**Généralisation.** Le test croisé sur un second jeu de données n'a pas été réalisé, faute de
temps de calcul : c'est une limite assumée. Le passage à un trafic réel chiffré (QUIC, TLS 1.3)
modifierait probablement fortement les distributions de variables.

![Sensibilité des métriques à la prévalence d'attaques.](../results/figures/18_prevalence.png)
*Figure 7 — À prévalence faible, la précision chute même si le FPR reste constant. C'est la raison pour laquelle la précision de 0,98 observée sur notre test à 74 % d'attaques ne peut pas être transférée telle quelle à un réseau d'entreprise.*

# 9. Proposition de déploiement

Une architecture réaliste peut être déduite de ces résultats. Un port **SPAN** ou une sonde
**TAP** copie le trafic en sortie de passerelle ou sur un segment critique. Les flux sont
extraits avec **Zeek** ou **Suricata**, puis agrégés. Une baseline normale est collectée sur le
réseau cible, nettoyée et **validée manuellement avant apprentissage** : cette étape répond
directement au problème de pollution identifié en S3.

Le détecteur recommandé est l'**autoencodeur**, meilleur F1 et très rapide en inférence
(0,0008 ms par flux), avec le **LOF** en second avis pour sa PR-AUC de 0,947. Les seuils sont
calibrés par segment et ajustés avec le retour des analystes du **SOC**. Les alertes
priorisées alimentent le **SIEM**. Un IDS à signatures de type Snort ou Suricata couvre le
connu, tandis que le détecteur d'anomalies couvre l'inconnu : les deux outils sont
complémentaires, pas concurrents.

La surveillance de la dérive déclenche un réentraînement uniquement après validation de la
nouvelle baseline. Les points de vigilance restent le coût des faux positifs, la vie privée
lors de la collecte, et le risque d'évasion ou d'empoisonnement par un attaquant adaptatif.

![Architecture de déploiement proposée.](../results/figures/16_deploiement.png)
*Figure 8 — La collecte, la validation de la baseline et le retour analyste sont aussi importants que le modèle lui-même. Le détecteur s'insère dans un dispositif plus large, il ne le remplace pas.*

# 10. Conclusion et perspectives

Ce projet a comparé cinq détecteurs non supervisés sur UNSW-NB15 avec un protocole strictement
anti-fuite. Les résultats sont modestes et doivent être présentés comme tels : le meilleur F1
est de **0,371**, la meilleure PR-AUC de **0,947**, le rappel zero-day varie de **0,014** à **0,730**
selon la famille, et une pollution de 10 % réduit le rappel moyen de **0,142 à 0,034**.
Aucun score proche de 100 % n'a été obtenu dans le protocole retenu ; la seule
valeur de 0,992 a été identifiée comme une fuite de données et rejetée.

Les apports principaux sont méthodologiques. D'abord, la démonstration que la précision est
une métrique trompeuse sans le FPR et la charge analyste associée. Ensuite, la mesure de
l'effet zero-day famille par famille, qui empêche de conclure trop vite à l'efficacité d'un
détecteur. Enfin, la quantification de la sensibilité à la pollution, souvent absente des
évaluations de détection d'anomalies.

Les perspectives sont au nombre de trois. Ajouter des features temporelles pour les familles
discrètes ; valider le pipeline sur un second jeu ou sur du trafic réel ; et remplacer le seuil
fixe par une calibration adaptative par segment avec retour des analystes. Ces pistes
amélioreraient la généralisation sans sacrifier l'exigence de reproductibilité qui a guidé
tout ce travail.

# 11. Bibliographie

- Breunig, M., Kriegel, H.-P., Ng, R. et Sander, J. (2000). *LOF: Identifying Density-Based Local Outliers*. SIGMOD.
- Goodfellow, I., Bengio, Y. et Courville, A. (2016). *Deep Learning*, chapitre sur les autoencodeurs. MIT Press.
- Liu, F. T., Ting, K. M. et Zhou, Z.-H. (2008). *Isolation Forest*. IEEE ICDM.
- Moustafa, N. et Slay, J. (2015). *UNSW-NB15: a comprehensive data set for network intrusion detection systems*. MILCOM. <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Schölkopf, B., Platt, J., Shawe-Taylor, J., Smola, A. et Williamson, R. (2001). *Estimating the Support of a High-Dimensional Distribution*. Neural Computation.
- Documentation scikit-learn : <https://scikit-learn.org/stable/>
- Documentation PyTorch : <https://pytorch.org/docs/stable/>
- Documentation ReportLab : <https://www.reportlab.com/docs/reportlab-userguide.pdf>
- Jeu UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir des CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15>
- Classement inversé des partitions : <https://github.com/sheatsley/datasets>
