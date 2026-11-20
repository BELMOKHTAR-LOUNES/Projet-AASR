# Guide du code — projet AASR, détection d'anomalies zero-day

Ce document commente **chaque ligne de code** du notebook 
`notebooks/00_projet_complet.ipynb`. Le notebook et ce guide sont générés ensemble par 
`scripts/build_jupyter_guide.py` à partir de la même source : ils ne peuvent pas se contredire.

Convention utilisée partout : `score_samples(X)` renvoie une note continue où 
**plus la note est grande, plus le flux est suspect**. Cela permet de calculer PR-AUC / ROC-AUC 
et de comparer les cinq méthodes avec un seuil choisi sans fuite de données.

\newpage

# Partie 1 — Poser le décor

## Cellule 1 — Imports, graine et dossiers

On commence par importer les bibliothèques et définir la graine aléatoire. Sans graine, les mêmes cellules donneraient des résultats différents à chaque exécution : la reproductibilité est la première exigence d'un projet de détection d'anomalies. Les sorties du notebook vont dans `results/jupyter/` pour ne pas écraser les résultats officiels de `scripts/run_all.py`.

### Le code

```python
from pathlib import Path                         # Donne une API simple pour construire les chemins du projet
import json                                      # Permettra de sauvegarder des métadonnées lisibles
import time                                      # Sert à chronométrer l'entraînement des modèles
import warnings                                  # Donne la main sur les avertissements des librairies
warnings.filterwarnings('ignore')                # Masque les avertissements non bloquants pour garder un notebook lisible
import numpy as np                               # Bibliothèque de calcul sur tableaux, base de tous les modèles
import pandas as pd                              # Bibliothèque pour manipuler les données en tableaux étiquetés
import matplotlib.pyplot as plt                  # Bibliothèque de tracé pour les figures
import torch                                     # Bibliothèque de réseau de neurones (autoencodeur)
from torch import nn                             # Fournit les couches Linear/ReLU du réseau
from sklearn.ensemble import IsolationForest     # Premier détecteur : forêt d'isolation
from sklearn.svm import OneClassSVM              # Deuxième détecteur : SVM une classe
from sklearn.neighbors import LocalOutlierFactor # Troisième détecteur : facteur d'anomalie local
from sklearn.cluster import KMeans               # Cinquième détecteur : regroupement par centres
from sklearn.preprocessing import OneHotEncoder  # Transforme les colonnes texte en colonnes numériques
from scipy.stats import skew                     # Mesure l'asymétrie d'une distribution
from sklearn.metrics import average_precision_score, roc_auc_score, confusion_matrix, precision_recall_curve, f1_score, precision_score, recall_score  # Toutes les métriques dont on aura besoin
SEED = 42                                        # Graine unique : mêmes tirages à chaque exécution
ROOT = Path.cwd().resolve()                      # Récupère le dossier depuis lequel Jupyter a été lancé
if ROOT.name == 'notebooks':                     # Si on a ouvert le notebook depuis le dossier notebooks/
    ROOT = ROOT.parent                           # On remonte d'un niveau pour tomber à la racine du dépôt
DATA = ROOT / 'data' / 'raw'                     # Dossier contenant les deux CSV bruts
OUT = ROOT / 'results' / 'jupyter'               # Dossier de sortie réservé à ce notebook
OUT.mkdir(parents=True, exist_ok=True)           # Crée le dossier et ses parents s'ils n'existent pas
TABLES = OUT / 'tables'                          # Sous-dossier des tableaux CSV
FIGURES = OUT / 'figures'                        # Sous-dossier des images PNG
TABLES.mkdir(exist_ok=True)                      # Crée le sous-dossier tables
FIGURES.mkdir(exist_ok=True)                     # Crée le sous-dossier figures
torch.manual_seed(SEED)                          # Initialise les poids aléatoires du réseau
torch.set_num_threads(1)                         # Un seul thread : plus rapide sur ce petit réseau
plt.rcParams['figure.dpi'] = 110                 # Résolution des figures affichées dans le notebook
print('Racine du projet :', ROOT)                # Vérification visible dès l'exécution
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `from pathlib import Path` | Donne une API simple pour construire les chemins du projet |
| 2 | `import json` | Permettra de sauvegarder des métadonnées lisibles |
| 3 | `import time` | Sert à chronométrer l'entraînement des modèles |
| 4 | `import warnings` | Donne la main sur les avertissements des librairies |
| 5 | `warnings.filterwarnings('ignore')` | Masque les avertissements non bloquants pour garder un notebook lisible |
| 6 | `import numpy as np` | Bibliothèque de calcul sur tableaux, base de tous les modèles |
| 7 | `import pandas as pd` | Bibliothèque pour manipuler les données en tableaux étiquetés |
| 8 | `import matplotlib.pyplot as plt` | Bibliothèque de tracé pour les figures |
| 9 | `import torch` | Bibliothèque de réseau de neurones (autoencodeur) |
| 10 | `from torch import nn` | Fournit les couches Linear/ReLU du réseau |
| 11 | `from sklearn.ensemble import IsolationForest` | Premier détecteur : forêt d'isolation |
| 12 | `from sklearn.svm import OneClassSVM` | Deuxième détecteur : SVM une classe |
| 13 | `from sklearn.neighbors import LocalOutlierFactor # Troisième détecteur : facteur d'anomalie local` | — |
| 14 | `from sklearn.cluster import KMeans` | Cinquième détecteur : regroupement par centres |
| 15 | `from sklearn.preprocessing import OneHotEncoder` | Transforme les colonnes texte en colonnes numériques |
| 16 | `from scipy.stats import skew` | Mesure l'asymétrie d'une distribution |
| 17 | `from sklearn.metrics import average_precision_score, roc_auc_score, confusion_matrix, precision_recall_curve, f1_score, precision_score, recall_score` | Toutes les métriques dont on aura besoin |
| 18 | `SEED = 42` | Graine unique : mêmes tirages à chaque exécution |
| 19 | `ROOT = Path.cwd().resolve()` | Récupère le dossier depuis lequel Jupyter a été lancé |
| 20 | `if ROOT.name == 'notebooks':` | Si on a ouvert le notebook depuis le dossier notebooks/ |
| 21 | `    ROOT = ROOT.parent` | On remonte d'un niveau pour tomber à la racine du dépôt |
| 22 | `DATA = ROOT / 'data' / 'raw'` | Dossier contenant les deux CSV bruts |
| 23 | `OUT = ROOT / 'results' / 'jupyter'` | Dossier de sortie réservé à ce notebook |
| 24 | `OUT.mkdir(parents=True, exist_ok=True)` | Crée le dossier et ses parents s'ils n'existent pas |
| 25 | `TABLES = OUT / 'tables'` | Sous-dossier des tableaux CSV |
| 26 | `FIGURES = OUT / 'figures'` | Sous-dossier des images PNG |
| 27 | `TABLES.mkdir(exist_ok=True)` | Crée le sous-dossier tables |
| 28 | `FIGURES.mkdir(exist_ok=True)` | Crée le sous-dossier figures |
| 29 | `torch.manual_seed(SEED)` | Initialise les poids aléatoires du réseau |
| 30 | `torch.set_num_threads(1)` | Un seul thread : plus rapide sur ce petit réseau |
| 31 | `plt.rcParams['figure.dpi'] = 110` | Résolution des figures affichées dans le notebook |
| 32 | `print('Racine du projet :', ROOT)` | Vérification visible dès l'exécution |

**À quoi ça sert :** fixer le point de départ de tous les tirages (mélange des données, poids du réseau, échantillons bootstrap) et créer un espace de travail propre. La ligne `torch.set_num_threads(1)` est un choix mesuré sur cette machine : sur un petit réseau, lancer 4 threads coûte plus cher en synchronisation que le gain de calcul.

# Partie 1 — Poser le décor

## Cellule 2 — Charger et nettoyer les données

Les deux fichiers UNSW-NB15 fournis sont découpés « à l'envers » : le fichier `training` contient surtout des attaques et le fichier `testing` surtout du normal. On les fusionne donc, puis on refait notre propre découpage. On retire aussi l'identifiant `id`, les lignes invalides et les doublons exacts détectés par hachage.

### Le code

```python
files = [DATA / 'UNSW_NB15_training-set.csv', DATA / 'UNSW_NB15_testing-set.csv']  # Les deux fichiers fournis par le miroir public
frames = [pd.read_csv(f, low_memory=False) for f in files]  # Lecture de chaque CSV sans deviner les types
raw = pd.concat(frames, ignore_index=True)      # Fusion : on annule le découpage d'origine inverti
print('Lignes brutes :', len(raw))               # Contrôle du volume initial
df = raw.drop(columns=['id']).copy()             # Suppression de l'identifiant de ligne
df['attack_cat'] = df['attack_cat'].astype(str).str.strip()  # Nettoie le texte des noms de familles
num_cols_raw = df.select_dtypes(include=[np.number]).columns  # Repérage des colonnes numériques
finite = np.isfinite(df[num_cols_raw].to_numpy(dtype=float, na_value=np.nan)).all(axis=1)  # Vrai si toutes les valeurs sont finies
df = df.loc[finite].copy()                       # On garde seulement les lignes valides
hashes = pd.util.hash_pandas_object(df, index=False)  # Une empreinte 64 bits par ligne
df = df.loc[~hashes.duplicated(keep='first')].copy()  # Suppression des doublons, premier conservé
constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]  # Colonnes constantes inutiles
df = df.drop(columns=constant)                   # Suppression de ces colonnes
df = df.reset_index(drop=True)                   # Réindexation de 0 à n-1 pour éviter les trous
print('Lignes après nettoyage :', len(df))        # Contrôle du volume final
print('Répartition :', df['label'].value_counts().to_dict())  # 0 = normal, 1 = attaque
print('Familles :', df.loc[df.label == 1, 'attack_cat'].nunique())  # Nombre de familles d'attaques
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `files = [DATA / 'UNSW_NB15_training-set.csv', DATA / 'UNSW_NB15_testing-set.csv']` | Les deux fichiers fournis par le miroir public |
| 2 | `frames = [pd.read_csv(f, low_memory=False) for f in files]` | Lecture de chaque CSV sans deviner les types |
| 3 | `raw = pd.concat(frames, ignore_index=True)` | Fusion : on annule le découpage d'origine inverti |
| 4 | `print('Lignes brutes :', len(raw))` | Contrôle du volume initial |
| 5 | `df = raw.drop(columns=['id']).copy()` | Suppression de l'identifiant de ligne |
| 6 | `df['attack_cat'] = df['attack_cat'].astype(str).str.strip()` | Nettoie le texte des noms de familles |
| 7 | `num_cols_raw = df.select_dtypes(include=[np.number]).columns` | Repérage des colonnes numériques |
| 8 | `finite = np.isfinite(df[num_cols_raw].to_numpy(dtype=float, na_value=np.nan)).all(axis=1)` | Vrai si toutes les valeurs sont finies |
| 9 | `df = df.loc[finite].copy()` | On garde seulement les lignes valides |
| 10 | `hashes = pd.util.hash_pandas_object(df, index=False)` | Une empreinte 64 bits par ligne |
| 11 | `df = df.loc[~hashes.duplicated(keep='first')].copy()` | Suppression des doublons, premier conservé |
| 12 | `constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]` | Colonnes constantes inutiles |
| 13 | `df = df.drop(columns=constant)` | Suppression de ces colonnes |
| 14 | `df = df.reset_index(drop=True)` | Réindexation de 0 à n-1 pour éviter les trous |
| 15 | `print('Lignes après nettoyage :', len(df))` | Contrôle du volume final |
| 16 | `print('Répartition :', df['label'].value_counts().to_dict())` | 0 = normal, 1 = attaque |
| 17 | `print('Familles :', df.loc[df.label == 1, 'attack_cat'].nunique())` | Nombre de familles d'attaques |

**À quoi ça sert :** éviter la fuite de données la plus triviale — une même connexion présente à la fois dans l'entraînement et dans le test. Le hachage transforme chaque ligne en empreinte unique : deux lignes identiques ont la même empreinte.

# Partie 1 — Poser le décor

## Cellule 3 — Découper sans recouvrement

Le trafic normal est séparé en 60 % entraînement / 20 % validation / 20 % test. Les attaques sont séparées par famille en 10 % réglage / 60 % test / 30 % pollution. La fonction `cut` mélange une seule fois puis découpe en tranches consécutives : aucune ligne ne peut appartenir à deux tranches.

### Le code

```python
rng = np.random.default_rng(SEED)                # Générateur aléatoire reproductible
NORMAL = np.flatnonzero(df['label'].to_numpy() == 0)  # Indices des connexions normales
ATTACK = np.flatnonzero(df['label'].to_numpy() == 1)  # Indices des connexions attaquantes
def cut(idx, parts):                             # Découpe un tableau d'indices en tranches proportionnelles
    perm = rng.permutation(idx)                  # Un seul mélange : les tranches sont disjointes par construction
    out, cursor, cum = {}, 0, 0.0                # Résultat, position courante, somme des fractions
    names = list(parts)                          # Noms des tranches dans l'ordre voulu
    for j, name in enumerate(names):             # Parcours des tranches
        cum += parts[name]                       # Ajout de la fraction courante au cumul
        end = len(perm) if j == len(names) - 1 else int(round(cum * len(perm)))  # Fin de la tranche
        out[name] = perm[cursor:end]             # Extraction de la tranche
        cursor = end                             # La prochaine commence là où celle-ci s'arrête
    return out                                   # Renvoie le dictionnaire des tranches
caps = {'normal_train': 20000, 'normal_val': 5000, 'normal_test': 10000, 'attack_test': 6000, 'attack_tuning': 1500}  # Tailles maximales pour le coût CPU
nparts = cut(NORMAL, {'train': 0.6, 'val': 0.2, 'test': 0.2})  # Découpage 60/20/20 du trafic normal
for key, name in [('train', 'normal_train'), ('val', 'normal_val'), ('test', 'normal_test')]:  # Parcours des trois jeux normaux
    if len(nparts[key]) > caps[name]:            # Si le jeu dépasse le plafond
        nparts[key] = rng.permutation(nparts[key])[:caps[name]]  # On tire un sous-échantillon aléatoire
splits = {f'normal_{k}': df.iloc[v].reset_index(drop=True) for k, v in nparts.items()}  # Création des trois DataFrames normaux
aparts = {p: [] for p in ('tuning', 'test', 'pollution')}  # Trois pools d'attaques vides
for family, group in df.loc[ATTACK].groupby('attack_cat', sort=True):  # Pour chaque famille, séparément
    parts = cut(group.index.to_numpy(), {'tuning': 0.1, 'test': 0.6, 'pollution': 0.3})  # Découpage 10/60/30 de la famille
    for pool, cap_name in [('test', 'attack_test'), ('tuning', 'attack_tuning')]:  # Les deux pools plafonnés
        if len(parts[pool]) > caps[cap_name]:    # Si le pool est trop gros
            parts[pool] = rng.permutation(parts[pool])[:caps[cap_name]]  # Sous-échantillonnage aléatoire
    for pool in aparts:                          # Pour chacun des trois pools
        aparts[pool].append(parts[pool])         # On ajoute les indices de cette famille
for pool, idx in aparts.items():                 # Création des DataFrames d'attaques
    splits[f'attack_{pool}'] = df.iloc[np.concatenate(idx)].reset_index(drop=True)  # Concaténation de toutes les familles
hashes = {k: set(pd.util.hash_pandas_object(v, index=False)) for k, v in splits.items()}  # Empreintes de chaque jeu
overlap = {(a, b): len(hashes[a] & hashes[b]) for i, a in enumerate(splits) for b in list(splits)[i + 1:] if hashes[a] & hashes[b]}  # Recherche d'intersections
assert not overlap, f'Fuite detectee : {overlap}'  # Arrêt immédiat en cas de fuite
for k, v in splits.items():                      # Parcours des jeux créés
    print(f'{k:20s} {len(v):6d} lignes')           # Affichage des tailles
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `rng = np.random.default_rng(SEED)` | Générateur aléatoire reproductible |
| 2 | `NORMAL = np.flatnonzero(df['label'].to_numpy() == 0)` | Indices des connexions normales |
| 3 | `ATTACK = np.flatnonzero(df['label'].to_numpy() == 1)` | Indices des connexions attaquantes |
| 4 | `def cut(idx, parts):` | Découpe un tableau d'indices en tranches proportionnelles |
| 5 | `    perm = rng.permutation(idx)` | Un seul mélange : les tranches sont disjointes par construction |
| 6 | `    out, cursor, cum = {}, 0, 0.0` | Résultat, position courante, somme des fractions |
| 7 | `    names = list(parts)` | Noms des tranches dans l'ordre voulu |
| 8 | `    for j, name in enumerate(names):` | Parcours des tranches |
| 9 | `        cum += parts[name]` | Ajout de la fraction courante au cumul |
| 10 | `        end = len(perm) if j == len(names) - 1 else int(round(cum * len(perm)))` | Fin de la tranche |
| 11 | `        out[name] = perm[cursor:end]` | Extraction de la tranche |
| 12 | `        cursor = end` | La prochaine commence là où celle-ci s'arrête |
| 13 | `    return out` | Renvoie le dictionnaire des tranches |
| 14 | `caps = {'normal_train': 20000, 'normal_val': 5000, 'normal_test': 10000, 'attack_test': 6000, 'attack_tuning': 1500}` | Tailles maximales pour le coût CPU |
| 15 | `nparts = cut(NORMAL, {'train': 0.6, 'val': 0.2, 'test': 0.2})` | Découpage 60/20/20 du trafic normal |
| 16 | `for key, name in [('train', 'normal_train'), ('val', 'normal_val'), ('test', 'normal_test')]:` | Parcours des trois jeux normaux |
| 17 | `    if len(nparts[key]) > caps[name]:` | Si le jeu dépasse le plafond |
| 18 | `        nparts[key] = rng.permutation(nparts[key])[:caps[name]]` | On tire un sous-échantillon aléatoire |
| 19 | `splits = {f'normal_{k}': df.iloc[v].reset_index(drop=True) for k, v in nparts.items()}` | Création des trois DataFrames normaux |
| 20 | `aparts = {p: [] for p in ('tuning', 'test', 'pollution')}` | Trois pools d'attaques vides |
| 21 | `for family, group in df.loc[ATTACK].groupby('attack_cat', sort=True):` | Pour chaque famille, séparément |
| 22 | `    parts = cut(group.index.to_numpy(), {'tuning': 0.1, 'test': 0.6, 'pollution': 0.3})` | Découpage 10/60/30 de la famille |
| 23 | `    for pool, cap_name in [('test', 'attack_test'), ('tuning', 'attack_tuning')]:` | Les deux pools plafonnés |
| 24 | `        if len(parts[pool]) > caps[cap_name]:` | Si le pool est trop gros |
| 25 | `            parts[pool] = rng.permutation(parts[pool])[:caps[cap_name]]` | Sous-échantillonnage aléatoire |
| 26 | `    for pool in aparts:` | Pour chacun des trois pools |
| 27 | `        aparts[pool].append(parts[pool])` | On ajoute les indices de cette famille |
| 28 | `for pool, idx in aparts.items():` | Création des DataFrames d'attaques |
| 29 | `    splits[f'attack_{pool}'] = df.iloc[np.concatenate(idx)].reset_index(drop=True)` | Concaténation de toutes les familles |
| 30 | `hashes = {k: set(pd.util.hash_pandas_object(v, index=False)) for k, v in splits.items()}` | Empreintes de chaque jeu |
| 31 | `overlap = {(a, b): len(hashes[a] & hashes[b]) for i, a in enumerate(splits) for b in list(splits)[i + 1:] if hashes[a] & hashes[b]}` | Recherche d'intersections |
| 32 | `assert not overlap, f'Fuite detectee : {overlap}'` | Arrêt immédiat en cas de fuite |
| 33 | `for k, v in splits.items():` | Parcours des jeux créés |
| 34 | `    print(f'{k:20s} {len(v):6d} lignes')` | Affichage des tailles |

**À quoi ça sert :** le jeu de réglage sert à choisir les hyperparamètres et le seuil F1-max, mais **jamais** le test. Le pool pollution servira uniquement au scénario S3. L'assertion finale vérifie, empreintes à l'appui, qu'il n'y a aucune fuite.

# Partie 2 — Préparer les variables

## Cellule 4 — Prétraitement ajusté sur le normal uniquement

On transforme les colonnes asymétriques avec `log1p`, puis on centre et réduit avec des statistiques **robustes** (médiane et écart interquartile). Les colonnes texte passent en one-hot. Tout est ajusté sur `normal_train` seulement, puis appliqué aux autres jeux : c'est la règle anti-fuite.

### Le code

```python
train_df = splits['normal_train']                # Seul ce jeu sert à régler le prétraitement
cat_cols = [c for c in train_df.columns if not pd.api.types.is_numeric_dtype(train_df[c])]  # Colonnes texte
num_cols = [c for c in train_df.columns if c not in cat_cols]  # Colonnes numériques
num_train = train_df[num_cols].astype(float)    # Conversion en nombres décimaux
log_cols = [c for c in num_cols if num_train[c].min() >= 0 and abs(skew(num_train[c])) > 2]  # Colonnes très asymétriques et positives
def numeric(X):                                  # Transformation des colonnes numériques
    z = X[num_cols].astype(float).to_numpy()     # Extraction sous forme de matrice numpy
    for j, c in enumerate(num_cols):             # Parcours des colonnes
        if c in log_cols:                        # Si la colonne est très asymétrique
            z[:, j] = np.log1p(np.maximum(z[:, j], 0))  # log(1+x) : comprime les grandes valeurs
    return np.nan_to_num(z, nan=0.0, posinf=5.0, neginf=-5.0)  # Remplace les valeurs manquantes ou infinies
z0 = numeric(train_df)                           # Valeurs numériques de référence sur le normal
med = np.median(z0, axis=0)                      # Médiane par colonne, résistante aux outliers
q25, q75 = np.percentile(z0, [25, 75], axis=0)   # Quartiles 25 et 75 par colonne
scale = np.where((q75 - q25) > 1e-12, q75 - q25, 1.0)  # Écart interquartile, ou 1 s'il est nul
mapped = pd.DataFrame(index=train_df.index)      # Table temporaire pour les catégories regroupées
kept = {}                                        # Dictionnaire des catégories conservées
for c in cat_cols:                               # Par colonne catégorielle
    counts = train_df[c].astype(str).value_counts()  # Fréquence de chaque modalité sur le normal
    kept[c] = sorted(counts[counts >= 10].index)  # On garde les modalités apparues au moins 10 fois
    s = train_df[c].astype(str)                  # Série de texte
    mapped[c] = s.where(s.isin(kept[c]), '_RARE_')  # Les modalités rares sont regroupées
encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False, dtype=np.float32)  # Encodeur one-hot
encoder.fit(mapped[cat_cols])                    # Ajusté uniquement sur le normal d'entraînement
names = num_cols + [f'{c}={v}' for c, cats in zip(cat_cols, encoder.categories_) for v in cats]  # Noms des variables finales
def transform(X):                                # Applique le même traitement à n'importe quel jeu
    z = numeric(X)                               # Étape log1p + nettoyage
    z = np.clip((z - med) / scale, -5, 5)         # Centrage-réduction robuste puis bornage
    m = pd.DataFrame(index=X.index)              # Table temporaire pour ce jeu
    for c in cat_cols:                           # Par colonne catégorielle
        s = X[c].astype(str)                     # Modalités texte
        m[c] = s.where(s.isin(kept[c]), '_RARE_')  # Une modalité inconnue devient _RARE_
    return np.hstack([z, encoder.transform(m[cat_cols])]).astype(np.float32)  # Assemblage numérique + one-hot
X = {k: transform(v) for k, v in splits.items()}  # Transformation des six jeux de données
print('Variables après prétraitement :', X['normal_train'].shape[1])  # Contrôle
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `train_df = splits['normal_train']` | Seul ce jeu sert à régler le prétraitement |
| 2 | `cat_cols = [c for c in train_df.columns if not pd.api.types.is_numeric_dtype(train_df[c])]` | Colonnes texte |
| 3 | `num_cols = [c for c in train_df.columns if c not in cat_cols]` | Colonnes numériques |
| 4 | `num_train = train_df[num_cols].astype(float)` | Conversion en nombres décimaux |
| 5 | `log_cols = [c for c in num_cols if num_train[c].min() >= 0 and abs(skew(num_train[c])) > 2]` | Colonnes très asymétriques et positives |
| 6 | `def numeric(X):` | Transformation des colonnes numériques |
| 7 | `    z = X[num_cols].astype(float).to_numpy()` | Extraction sous forme de matrice numpy |
| 8 | `    for j, c in enumerate(num_cols):` | Parcours des colonnes |
| 9 | `        if c in log_cols:` | Si la colonne est très asymétrique |
| 10 | `            z[:, j] = np.log1p(np.maximum(z[:, j], 0))` | log(1+x) : comprime les grandes valeurs |
| 11 | `    return np.nan_to_num(z, nan=0.0, posinf=5.0, neginf=-5.0)` | Remplace les valeurs manquantes ou infinies |
| 12 | `z0 = numeric(train_df)` | Valeurs numériques de référence sur le normal |
| 13 | `med = np.median(z0, axis=0)` | Médiane par colonne, résistante aux outliers |
| 14 | `q25, q75 = np.percentile(z0, [25, 75], axis=0)` | Quartiles 25 et 75 par colonne |
| 15 | `scale = np.where((q75 - q25) > 1e-12, q75 - q25, 1.0)` | Écart interquartile, ou 1 s'il est nul |
| 16 | `mapped = pd.DataFrame(index=train_df.index)` | Table temporaire pour les catégories regroupées |
| 17 | `kept = {}` | Dictionnaire des catégories conservées |
| 18 | `for c in cat_cols:` | Par colonne catégorielle |
| 19 | `    counts = train_df[c].astype(str).value_counts()` | Fréquence de chaque modalité sur le normal |
| 20 | `    kept[c] = sorted(counts[counts >= 10].index)` | On garde les modalités apparues au moins 10 fois |
| 21 | `    s = train_df[c].astype(str)` | Série de texte |
| 22 | `    mapped[c] = s.where(s.isin(kept[c]), '_RARE_')` | Les modalités rares sont regroupées |
| 23 | `encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False, dtype=np.float32)` | Encodeur one-hot |
| 24 | `encoder.fit(mapped[cat_cols])` | Ajusté uniquement sur le normal d'entraînement |
| 25 | `names = num_cols + [f'{c}={v}' for c, cats in zip(cat_cols, encoder.categories_) for v in cats]` | Noms des variables finales |
| 26 | `def transform(X):` | Applique le même traitement à n'importe quel jeu |
| 27 | `    z = numeric(X)` | Étape log1p + nettoyage |
| 28 | `    z = np.clip((z - med) / scale, -5, 5)` | Centrage-réduction robuste puis bornage |
| 29 | `    m = pd.DataFrame(index=X.index)` | Table temporaire pour ce jeu |
| 30 | `    for c in cat_cols:` | Par colonne catégorielle |
| 31 | `        s = X[c].astype(str)` | Modalités texte |
| 32 | `        m[c] = s.where(s.isin(kept[c]), '_RARE_')` | Une modalité inconnue devient _RARE_ |
| 33 | `    return np.hstack([z, encoder.transform(m[cat_cols])]).astype(np.float32)` | Assemblage numérique + one-hot |
| 34 | `X = {k: transform(v) for k, v in splits.items()}` | Transformation des six jeux de données |
| 35 | `print('Variables après prétraitement :', X['normal_train'].shape[1])` | Contrôle |

**À quoi ça sert :** les modèles à base de distance (LOF, K-means, SVM) sont très sensibles à l'échelle des variables. Sans cette étape, une colonne exprimée en octets dominerait une colonne exprimée en pourcentage. Le bornage à ±5 évite qu'une valeur extrême écrase tout le reste.

# Partie 2 — Préparer les variables

## Cellule 5 — Sélection de variables sans regarder les étiquettes

On retire les colonnes quasi constantes puis, parmi les colonnes restantes, toutes celles qui sont corrélées à plus de 0,95 avec une colonne plus variable. Les statistiques sont calculées sur le normal d'entraînement : aucun label d'attaque n'est utilisé ici.

### Le code

```python
var = np.nanvar(X['normal_train'], axis=0)       # Variance de chaque colonne sur le normal
keep = np.flatnonzero(var > 1e-6)                 # Indices des colonnes réellement variables
sub = X['normal_train'][:, keep]                 # Matrice réduite aux colonnes variables
corr = np.nan_to_num(np.corrcoef(sub, rowvar=False))  # Matrice de corrélation entre colonnes
order = list(np.argsort(-var[keep]))             # Colonnes classées de la plus à la moins variable
removed = set()                                  # Indices des colonnes à éliminer
for i, pos in enumerate(order):                  # Pour chaque colonne, du plus variable au moins variable
    for j in order[i + 1:]:                      # Pour toutes les colonnes moins variables
        if j not in removed and abs(corr[pos, j]) > 0.95:  # Si corrélation trop forte
            removed.add(j)                       # On retire la moins variable des deux
idx = keep[[p for p in order if p not in removed]]  # Indices finaux après les deux filtres
X = {k: v[:, idx] for k, v in X.items()}          # Application de la sélection à tous les jeux
names = [names[i] for i in idx]                  # Mise à jour des noms de colonnes
y = {k: splits[k]['label'].to_numpy(dtype=int) for k in splits}  # Étiquettes 0/1 par jeu
fam = {k: splits[k]['attack_cat'].to_numpy() for k in splits}  # Famille d'attaque par jeu
print('Variables retenues :', len(idx))           # Doit afficher 51
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `var = np.nanvar(X['normal_train'], axis=0)` | Variance de chaque colonne sur le normal |
| 2 | `keep = np.flatnonzero(var > 1e-6)` | Indices des colonnes réellement variables |
| 3 | `sub = X['normal_train'][:, keep]` | Matrice réduite aux colonnes variables |
| 4 | `corr = np.nan_to_num(np.corrcoef(sub, rowvar=False))` | Matrice de corrélation entre colonnes |
| 5 | `order = list(np.argsort(-var[keep]))` | Colonnes classées de la plus à la moins variable |
| 6 | `removed = set()` | Indices des colonnes à éliminer |
| 7 | `for i, pos in enumerate(order):` | Pour chaque colonne, du plus variable au moins variable |
| 8 | `    for j in order[i + 1:]:` | Pour toutes les colonnes moins variables |
| 9 | `        if j not in removed and abs(corr[pos, j]) > 0.95:` | Si corrélation trop forte |
| 10 | `            removed.add(j)` | On retire la moins variable des deux |
| 11 | `idx = keep[[p for p in order if p not in removed]]` | Indices finaux après les deux filtres |
| 12 | `X = {k: v[:, idx] for k, v in X.items()}` | Application de la sélection à tous les jeux |
| 13 | `names = [names[i] for i in idx]` | Mise à jour des noms de colonnes |
| 14 | `y = {k: splits[k]['label'].to_numpy(dtype=int) for k in splits}` | Étiquettes 0/1 par jeu |
| 15 | `fam = {k: splits[k]['attack_cat'].to_numpy() for k in splits}` | Famille d'attaque par jeu |
| 16 | `print('Variables retenues :', len(idx))` | Doit afficher 51 |

**À quoi ça sert :** réduire la redondance (deux colonnes qui disent la même chose) et le bruit. Cela accélère les modèles et rend leurs scores plus stables. On garde 51 variables sur 60 — le détail est dans `feature_selection_report.json` du projet principal.

# Partie 3 — Les cinq détecteurs

## Cellule 6 — Écrire les cinq modèles avec la même interface

Les cinq détecteurs exposent tous `fit(X, X_val)` et `score_samples(X)`. Cette interface commune est ce qui permet de les comparer : chaque modèle renvoie une note continue où **une note grande signifie « suspect »**.

### Le code

```python
class IF:                                        # Détecteur 1 : Isolation Forest
    def __init__(self):                           # Constructeur sans hyperparamètre à régler ici
        self.m = IsolationForest(n_estimators=200, max_samples=256, n_jobs=-1, random_state=SEED)  # 200 arbres, 256 points par arbre
    def fit(self, X, Xv=None):                    # Apprentissage sur le trafic normal
        self.m.fit(X)                             # Construit les arbres
        return self                               # Renvoie l'objet pour chaîner les appels
    def score_samples(self, X):                   # Calcule la note d'anomalie
        return -self.m.score_samples(X)           # Opposé : grand = suspect (convention commune)

class OCSVM:                                      # Détecteur 2 : One-Class SVM
    def __init__(self, nu, gamma):                # nu = tolérance aux erreurs, gamma = largeur du noyau
        self.m = OneClassSVM(nu=nu, gamma=gamma, kernel='rbf')  # Noyau RBF pour une frontière souple
    def fit(self, X, Xv=None):                    # Apprentissage sur le normal
        self.m.fit(X)                             # Trace la bulle autour du normal
        return self                               # Renvoie l'objet
    def score_samples(self, X):                   # Calcule la note
        return -self.m.decision_function(X)       # Opposé de la distance signée à la frontière

class LOF:                                        # Détecteur 3 : Local Outlier Factor
    def __init__(self, k):                        # k = nombre de voisins
        self.m = LocalOutlierFactor(n_neighbors=k, novelty=True, n_jobs=-1)  # novelty=True indispensable pour scorer de nouveaux flux
    def fit(self, X, Xv=None):                    # Apprentissage sur le normal
        self.m.fit(X)                             # Mémorise les densités locales du normal
        return self                               # Renvoie l'objet
    def score_samples(self, X):                   # Calcule la note
        return -self.m.score_samples(X)           # Opposé du facteur de densité : grand = suspect

class KM:                                         # Détecteur 5 : K-means
    def __init__(self, k):                        # k = nombre de groupes
        self.k = k                                # On garde k pour dimensionner le tableau des rayons
        self.m = KMeans(n_clusters=k, n_init=10, random_state=SEED)  # 10 initialisations, meilleure retenue
    def fit(self, X, Xv=None):                    # Apprentissage sur le normal
        self.m.fit(X)                             # Place les centres des groupes
        lab = self.m.predict(X)                   # Groupe de chaque point du train
        d = np.linalg.norm(X - self.m.cluster_centers_[lab], axis=1)  # Distance au centre attribué
        self.r = np.array([np.median(d[lab == j]) if np.any(lab == j) else 1.0 for j in range(self.k)])  # Rayon médian de chaque groupe
        self.r = np.maximum(self.r, 1e-6)         # Évite une division par zéro
        return self                               # Renvoie l'objet
    def score_samples(self, X):                   # Calcule la note
        d = self.m.transform(X)                   # Distance aux k centres pour chaque flux
        j = np.argmin(d, axis=1)                  # Index du centre le plus proche
        return d[np.arange(len(X)), j] / self.r[j]  # Distance divisée par le rayon du groupe

class AE(nn.Module):                              # Détecteur 4 : réseau autoencodeur (PyTorch)
    def __init__(self, d):                        # d = nombre de variables en entrée
        super().__init__()                        # Initialise la classe parente nn.Module
        self.net = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 32), nn.ReLU(), nn.Linear(32, 64), nn.ReLU(), nn.Linear(64, d))  # Entonnoir 51→64→32→16 puis retour symétrique
    def forward(self, x):                         # Passage avant dans le réseau
        return self.net(x)                        # Renvoie la recopie de l'entrée

class AEModel:                                    # Enveloppe pour donner à AE l'interface commune
    def __init__(self, d):                        # d = dimension d'entrée
        torch.manual_seed(SEED)                   # Poids initiaux reproductibles
        self.net = AE(d)                          # Création du réseau
        self.opt = torch.optim.Adam(self.net.parameters(), lr=1e-3, weight_decay=1e-6)  # Optimiseur Adam avec régularisation
    def fit(self, X, Xv=None):                    # Apprentissage sur le normal
        xt = torch.from_numpy(np.clip(X, -5, 5))  # Tensor d'entraînement borné
        xv = torch.from_numpy(np.clip(Xv, -5, 5)) # Tensor de validation borné
        gen = torch.Generator().manual_seed(SEED) # Générateur pour le mélange des mini-lots
        loader = torch.utils.data.DataLoader(xt, batch_size=512, shuffle=True, generator=gen)  # Découpage en mini-lots de 512
        best, bad = float('inf'), 0               # Meilleure perte vue et compteur d'époques sans progrès
        for ep in range(40):                      # Jusqu'à 40 époques
            self.net.train()                      # Active le mode entraînement
            for xb in loader:                     # Pour chaque mini-lot
                loss = ((self.net(xb) - xb) ** 2).mean()  # Erreur de reconstruction au carré
                self.opt.zero_grad()              # Efface les gradients de l'itération précédente
                loss.backward()                   # Calcule les gradients par rétropropagation
                self.opt.step()                   # Met à jour les poids
            self.net.eval()                       # Passe en mode évaluation
            with torch.no_grad():                 # Désactive le calcul des gradients
                vl = ((self.net(xv) - xv) ** 2).mean().item()  # Perte sur la validation normale
            if vl < best - 1e-7:                  # Si la validation s'améliore
                best, bad = vl, 0                 # On mémorise et on réinitialise le compteur
            else:                                 # Sinon
                bad += 1                          # Une époque de plus sans progrès
                if bad >= 5:                      # Après 5 époques sans progrès
                    break                         # Arrêt anticipé : early stopping
        return self                               # Renvoie l'objet entraîné
    def score_samples(self, X):                   # Calcule la note
        self.net.eval()                           # Mode évaluation (désactive dropout éventuel)
        xt = torch.from_numpy(np.clip(X, -5, 5))  # Tensor borné
        with torch.no_grad():                     # Pas besoin de gradients pour inférer
            return ((self.net(xt) - xt) ** 2).mean(dim=1).numpy()  # MSE par flux = erreur de recopie
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `class IF:` | Détecteur 1 : Isolation Forest |
| 2 | `    def __init__(self):` | Constructeur sans hyperparamètre à régler ici |
| 3 | `        self.m = IsolationForest(n_estimators=200, max_samples=256, n_jobs=-1, random_state=SEED)` | 200 arbres, 256 points par arbre |
| 4 | `    def fit(self, X, Xv=None):` | Apprentissage sur le trafic normal |
| 5 | `        self.m.fit(X)` | Construit les arbres |
| 6 | `        return self` | Renvoie l'objet pour chaîner les appels |
| 7 | `    def score_samples(self, X):` | Calcule la note d'anomalie |
| 8 | `        return -self.m.score_samples(X)` | Opposé : grand = suspect (convention commune) |
| 10 | `class OCSVM:` | Détecteur 2 : One-Class SVM |
| 11 | `    def __init__(self, nu, gamma):` | nu = tolérance aux erreurs, gamma = largeur du noyau |
| 12 | `        self.m = OneClassSVM(nu=nu, gamma=gamma, kernel='rbf')` | Noyau RBF pour une frontière souple |
| 13 | `    def fit(self, X, Xv=None):` | Apprentissage sur le normal |
| 14 | `        self.m.fit(X)` | Trace la bulle autour du normal |
| 15 | `        return self` | Renvoie l'objet |
| 16 | `    def score_samples(self, X):` | Calcule la note |
| 17 | `        return -self.m.decision_function(X)` | Opposé de la distance signée à la frontière |
| 19 | `class LOF:` | Détecteur 3 : Local Outlier Factor |
| 20 | `    def __init__(self, k):` | k = nombre de voisins |
| 21 | `        self.m = LocalOutlierFactor(n_neighbors=k, novelty=True, n_jobs=-1)` | novelty=True indispensable pour scorer de nouveaux flux |
| 22 | `    def fit(self, X, Xv=None):` | Apprentissage sur le normal |
| 23 | `        self.m.fit(X)` | Mémorise les densités locales du normal |
| 24 | `        return self` | Renvoie l'objet |
| 25 | `    def score_samples(self, X):` | Calcule la note |
| 26 | `        return -self.m.score_samples(X)` | Opposé du facteur de densité : grand = suspect |
| 28 | `class KM:` | Détecteur 5 : K-means |
| 29 | `    def __init__(self, k):` | k = nombre de groupes |
| 30 | `        self.k = k` | On garde k pour dimensionner le tableau des rayons |
| 31 | `        self.m = KMeans(n_clusters=k, n_init=10, random_state=SEED)` | 10 initialisations, meilleure retenue |
| 32 | `    def fit(self, X, Xv=None):` | Apprentissage sur le normal |
| 33 | `        self.m.fit(X)` | Place les centres des groupes |
| 34 | `        lab = self.m.predict(X)` | Groupe de chaque point du train |
| 35 | `        d = np.linalg.norm(X - self.m.cluster_centers_[lab], axis=1)` | Distance au centre attribué |
| 36 | `        self.r = np.array([np.median(d[lab == j]) if np.any(lab == j) else 1.0 for j in range(self.k)])` | Rayon médian de chaque groupe |
| 37 | `        self.r = np.maximum(self.r, 1e-6)` | Évite une division par zéro |
| 38 | `        return self` | Renvoie l'objet |
| 39 | `    def score_samples(self, X):` | Calcule la note |
| 40 | `        d = self.m.transform(X)` | Distance aux k centres pour chaque flux |
| 41 | `        j = np.argmin(d, axis=1)` | Index du centre le plus proche |
| 42 | `        return d[np.arange(len(X)), j] / self.r[j]` | Distance divisée par le rayon du groupe |
| 44 | `class AE(nn.Module):` | Détecteur 4 : réseau autoencodeur (PyTorch) |
| 45 | `    def __init__(self, d):` | d = nombre de variables en entrée |
| 46 | `        super().__init__()` | Initialise la classe parente nn.Module |
| 47 | `        self.net = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 32), nn.ReLU(), nn.Linear(32, 64), nn.ReLU(), nn.Linear(64, d))` | Entonnoir 51→64→32→16 puis retour symétrique |
| 48 | `    def forward(self, x):` | Passage avant dans le réseau |
| 49 | `        return self.net(x)` | Renvoie la recopie de l'entrée |
| 51 | `class AEModel:` | Enveloppe pour donner à AE l'interface commune |
| 52 | `    def __init__(self, d):` | d = dimension d'entrée |
| 53 | `        torch.manual_seed(SEED)` | Poids initiaux reproductibles |
| 54 | `        self.net = AE(d)` | Création du réseau |
| 55 | `        self.opt = torch.optim.Adam(self.net.parameters(), lr=1e-3, weight_decay=1e-6)` | Optimiseur Adam avec régularisation |
| 56 | `    def fit(self, X, Xv=None):` | Apprentissage sur le normal |
| 57 | `        xt = torch.from_numpy(np.clip(X, -5, 5))` | Tensor d'entraînement borné |
| 58 | `        xv = torch.from_numpy(np.clip(Xv, -5, 5)) # Tensor de validation borné` | — |
| 59 | `        gen = torch.Generator().manual_seed(SEED) # Générateur pour le mélange des mini-lots` | — |
| 60 | `        loader = torch.utils.data.DataLoader(xt, batch_size=512, shuffle=True, generator=gen)` | Découpage en mini-lots de 512 |
| 61 | `        best, bad = float('inf'), 0` | Meilleure perte vue et compteur d'époques sans progrès |
| 62 | `        for ep in range(40):` | Jusqu'à 40 époques |
| 63 | `            self.net.train()` | Active le mode entraînement |
| 64 | `            for xb in loader:` | Pour chaque mini-lot |
| 65 | `                loss = ((self.net(xb) - xb) ** 2).mean()` | Erreur de reconstruction au carré |
| 66 | `                self.opt.zero_grad()` | Efface les gradients de l'itération précédente |
| 67 | `                loss.backward()` | Calcule les gradients par rétropropagation |
| 68 | `                self.opt.step()` | Met à jour les poids |
| 69 | `            self.net.eval()` | Passe en mode évaluation |
| 70 | `            with torch.no_grad():` | Désactive le calcul des gradients |
| 71 | `                vl = ((self.net(xv) - xv) ** 2).mean().item()` | Perte sur la validation normale |
| 72 | `            if vl < best - 1e-7:` | Si la validation s'améliore |
| 73 | `                best, bad = vl, 0` | On mémorise et on réinitialise le compteur |
| 74 | `            else:` | Sinon |
| 75 | `                bad += 1` | Une époque de plus sans progrès |
| 76 | `                if bad >= 5:` | Après 5 époques sans progrès |
| 77 | `                    break` | Arrêt anticipé : early stopping |
| 78 | `        return self` | Renvoie l'objet entraîné |
| 79 | `    def score_samples(self, X):` | Calcule la note |
| 80 | `        self.net.eval()` | Mode évaluation (désactive dropout éventuel) |
| 81 | `        xt = torch.from_numpy(np.clip(X, -5, 5))` | Tensor borné |
| 82 | `        with torch.no_grad():` | Pas besoin de gradients pour inférer |
| 83 | `            return ((self.net(xt) - xt) ** 2).mean(dim=1).numpy()` | MSE par flux = erreur de recopie |

**À quoi ça sert :** résumer l'idée de chaque méthode en quelques lignes lisibles.

- **IF** : moins il faut de coupures aléatoires pour isoler un point, plus il est suspect.
- **OCSVM** : une bulle souple entoure le normal ; plus on est loin dehors, plus c'est suspect.
- **LOF** : une anomalie est dans un quartier moins dense que celui de ses voisins.
- **AE** : un réseau apprend à recopier le normal ; une attaque est mal recopiée.
- **K-means** : une attaque est loin du centre de son groupe habituel.

# Partie 3 — Les cinq détecteurs

## Cellule 7 — Régler les hyperparamètres sur la validation

Trois modèles ont un paramètre important : `nu`/`gamma` pour le SVM, le nombre de voisins pour le LOF, le nombre de groupes pour K-means. On les choisit sur un jeu de réglage fait de normal de validation et d'attaques du pool `tuning` — jamais sur le test. Le critère est l'ROC-AUC pour SVM/LOF, la silhouette pour K-means.

### Le code

```python
vi = rng.choice(len(X['normal_val']), size=3000, replace=False)  # 3000 flux normaux de validation
ai = rng.choice(len(X['attack_tuning']), size=3000, replace=False)  # 3000 attaques de réglage
Xt = np.vstack([X['normal_val'][vi], X['attack_tuning'][ai]])  # Jeu de réglage combiné
yt = np.r_[np.zeros(3000, dtype=int), np.ones(3000, dtype=int)]  # Étiquettes : 0 normal, 1 attaque
small = X['normal_train'][:10000]                 # Sous-échantillon pour accélérer le SVM
grid = {}                                         # Dictionnaire des résultats de la grille
for nu in (0.005, 0.01, 0.05):                    # Trois valeurs de nu à essayer
    for gamma in ('scale', 0.05):                 # Deux valeurs de gamma à essayer
        d = OCSVM(nu, gamma).fit(small)           # Entraînement du SVM sur le normal
        grid[('svm', nu, gamma)] = roc_auc_score(yt, d.score_samples(Xt))  # ROC-AUC sur le jeu de réglage
best_svm = max((k for k in grid if k[0] == 'svm'), key=grid.get)  # Meilleure paire (nu, gamma)
for k in (10, 20, 50):                            # Trois voisinages à essayer
    d = LOF(k).fit(X['normal_train'])             # Entraînement du LOF sur tout le normal
    grid[('lof', k)] = roc_auc_score(yt, d.score_samples(Xt))  # ROC-AUC sur le jeu de réglage
best_lof = max((k for k in grid if k[0] == 'lof'), key=grid.get)[1]  # Meilleur nombre de voisins
from sklearn.metrics import silhouette_score     # Import local : utilisé une seule fois
for k in (4, 8, 16):                              # Trois nombres de groupes à essayer
    m = KM(k).fit(X['normal_train'][:5000])       # K-means sur un échantillon du normal
    grid[('km', k)] = silhouette_score(X['normal_train'][:5000], m.m.labels_)  # Compacité des groupes
best_km = max((k for k in grid if k[0] == 'km'), key=grid.get)[1]  # Meilleur nombre de groupes
print('Réglages retenus :', best_svm, best_lof, best_km)  # Contrôle des valeurs trouvées
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `vi = rng.choice(len(X['normal_val']), size=3000, replace=False)` | 3000 flux normaux de validation |
| 2 | `ai = rng.choice(len(X['attack_tuning']), size=3000, replace=False)` | 3000 attaques de réglage |
| 3 | `Xt = np.vstack([X['normal_val'][vi], X['attack_tuning'][ai]])` | Jeu de réglage combiné |
| 4 | `yt = np.r_[np.zeros(3000, dtype=int), np.ones(3000, dtype=int)]` | Étiquettes : 0 normal, 1 attaque |
| 5 | `small = X['normal_train'][:10000]` | Sous-échantillon pour accélérer le SVM |
| 6 | `grid = {}` | Dictionnaire des résultats de la grille |
| 7 | `for nu in (0.005, 0.01, 0.05):` | Trois valeurs de nu à essayer |
| 8 | `    for gamma in ('scale', 0.05):` | Deux valeurs de gamma à essayer |
| 9 | `        d = OCSVM(nu, gamma).fit(small)` | Entraînement du SVM sur le normal |
| 10 | `        grid[('svm', nu, gamma)] = roc_auc_score(yt, d.score_samples(Xt))` | ROC-AUC sur le jeu de réglage |
| 11 | `best_svm = max((k for k in grid if k[0] == 'svm'), key=grid.get)` | Meilleure paire (nu, gamma) |
| 12 | `for k in (10, 20, 50):` | Trois voisinages à essayer |
| 13 | `    d = LOF(k).fit(X['normal_train'])` | Entraînement du LOF sur tout le normal |
| 14 | `    grid[('lof', k)] = roc_auc_score(yt, d.score_samples(Xt))` | ROC-AUC sur le jeu de réglage |
| 15 | `best_lof = max((k for k in grid if k[0] == 'lof'), key=grid.get)[1]` | Meilleur nombre de voisins |
| 16 | `from sklearn.metrics import silhouette_score` | Import local : utilisé une seule fois |
| 17 | `for k in (4, 8, 16):` | Trois nombres de groupes à essayer |
| 18 | `    m = KM(k).fit(X['normal_train'][:5000])` | K-means sur un échantillon du normal |
| 19 | `    grid[('km', k)] = silhouette_score(X['normal_train'][:5000], m.m.labels_)` | Compacité des groupes |
| 20 | `best_km = max((k for k in grid if k[0] == 'km'), key=grid.get)[1]` | Meilleur nombre de groupes |
| 21 | `print('Réglages retenus :', best_svm, best_lof, best_km)` | Contrôle des valeurs trouvées |

**À quoi ça sert :** fixer les réglages avant d'ouvrir le jeu de test. Les valeurs retenues par l'exécution de référence sont `nu=0,05`, `gamma=0,05`, 50 voisins et 4 groupes. Ce notebook doit retrouver les mêmes valeurs.

# Partie 3 — Les cinq détecteurs

## Cellule 8 — Seuils et métriques : les deux briques d'évaluation

Une note continue ne dit pas encore « attaque » ou « normale ». La fonction `thresholds` fixe la frontière selon quatre stratégies ; la fonction `metrics` transforme les notes et le seuil en indicateurs de sécurité.

### Le code

```python
def thresholds(sn, sa=None, ya=None):             # Calcule les stratégies de seuil
    med_sn = np.median(sn)                        # Médiane des scores normaux
    mad = np.median(np.abs(sn - med_sn))          # Écart absolu médian, résistant aux outliers
    t = {'p95': np.quantile(sn, 0.95), 'p99': np.quantile(sn, 0.99), 'p99.9': np.quantile(sn, 0.999), 'fpr_1pct': np.quantile(sn, 0.99), 'mad3': med_sn + 3 * 1.4826 * mad}  # Seuils sans étiquette
    if sa is not None:                            # Si des attaques de réglage sont fournies
        s = np.r_[sn, sa]                         # Concaténation des scores normaux et attaquants
        yy = np.r_[np.zeros(len(sn), dtype=int), ya]  # Étiquettes correspondantes
        p, r, th = precision_recall_curve(yy, s)  # Courbe précision/rappel
        den = p[:-1] + r[:-1]                     # Dénominateur du F1
        f = np.divide(2 * p[:-1] * r[:-1], den, out=np.zeros(len(th)), where=den > 0)  # F1 pour chaque seuil
        t['f1_max'] = th[np.flatnonzero(np.isclose(f, f.max()))[-1]]  # Meilleur F1, seuil le plus élevé en cas d'égalité
    return t                                      # Renvoie le dictionnaire des seuils
def metrics(yy, s, thr):                          # Calcule les métriques pour un seuil donné
    pred = (s >= thr).astype(int)                 # 1 = alerte, 0 = pas d'alerte
    tn, fp, fn, tp = confusion_matrix(yy, pred, labels=[0, 1]).ravel()  # Matrice de confusion
    return dict(precision=precision_score(yy, pred, zero_division=0), recall=recall_score(yy, pred, zero_division=0), f1=f1_score(yy, pred, zero_division=0), pr_auc=average_precision_score(yy, s), roc_auc=roc_auc_score(yy, s), fpr=fp / (fp + tn), fnr=fn / (fn + tp), tp=int(tp), fp=int(fp), tn=int(tn), fn=int(fn))  # Toutes les métriques utiles
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `def thresholds(sn, sa=None, ya=None):` | Calcule les stratégies de seuil |
| 2 | `    med_sn = np.median(sn)` | Médiane des scores normaux |
| 3 | `    mad = np.median(np.abs(sn - med_sn))` | Écart absolu médian, résistant aux outliers |
| 4 | `    t = {'p95': np.quantile(sn, 0.95), 'p99': np.quantile(sn, 0.99), 'p99.9': np.quantile(sn, 0.999), 'fpr_1pct': np.quantile(sn, 0.99), 'mad3': med_sn + 3 * 1.4826 * mad}` | Seuils sans étiquette |
| 5 | `    if sa is not None:` | Si des attaques de réglage sont fournies |
| 6 | `        s = np.r_[sn, sa]` | Concaténation des scores normaux et attaquants |
| 7 | `        yy = np.r_[np.zeros(len(sn), dtype=int), ya]` | Étiquettes correspondantes |
| 8 | `        p, r, th = precision_recall_curve(yy, s)` | Courbe précision/rappel |
| 9 | `        den = p[:-1] + r[:-1]` | Dénominateur du F1 |
| 10 | `        f = np.divide(2 * p[:-1] * r[:-1], den, out=np.zeros(len(th)), where=den > 0)` | F1 pour chaque seuil |
| 11 | `        t['f1_max'] = th[np.flatnonzero(np.isclose(f, f.max()))[-1]]` | Meilleur F1, seuil le plus élevé en cas d'égalité |
| 12 | `    return t` | Renvoie le dictionnaire des seuils |
| 13 | `def metrics(yy, s, thr):` | Calcule les métriques pour un seuil donné |
| 14 | `    pred = (s >= thr).astype(int)` | 1 = alerte, 0 = pas d'alerte |
| 15 | `    tn, fp, fn, tp = confusion_matrix(yy, pred, labels=[0, 1]).ravel()` | Matrice de confusion |
| 16 | `    return dict(precision=precision_score(yy, pred, zero_division=0), recall=recall_score(yy, pred, zero_division=0), f1=f1_score(yy, pred, zero_division=0), pr_auc=average_precision_score(yy, s), roc_auc=roc_auc_score(yy, s), fpr=fp / (fp + tn), fnr=fn / (fn + tp), tp=int(tp), fp=int(fp), tn=int(tn), fn=int(fn))` | Toutes les métriques utiles |

**À quoi ça sert :** séparer le choix du seuil (décision métier) de la mesure de qualité. Les courbes PR-AUC et ROC-AUC sont calculées sur les scores continus : elles ne dépendent donc d'aucun seuil. Les 4 stratégies sont : percentiles 95/99/99,9 (1 % de fausses alertes visé avec p99), FPR cible, médiane + 3 MAD, et F1-max sur le jeu de réglage.

# Partie 4 — Les trois scénarios

## Cellule 9 — Scénario S1 : entraînement propre et baseline

On entraîne les cinq détecteurs sur le normal du train, on calcule leurs scores sur la validation et sur le test, puis on évalue chaque stratégie de seuil. Le tableau `s1` est la référence à laquelle on comparera la zero-day et la pollution.

### Le code

```python
def build():                                      # Fabrique cinq détecteurs neufs avec les réglages choisis
    return {'isolation_forest': IF(), 'one_class_svm': OCSVM(best_svm[1], best_svm[2]), 'lof': LOF(best_lof), 'autoencoder': AEModel(X['normal_train'].shape[1]), 'kmeans': KM(best_km)}  # Dictionnaire nom → modèle
dets = build()                                    # Instanciation des cinq modèles
for n, d in dets.items():                         # Entraînement un par un
    t0 = time.perf_counter()                      # Début du chronomètre
    d.fit(X['normal_train'], X['normal_val'])     # Apprentissage sur le normal seulement
    print(f'{n:18s} {time.perf_counter() - t0:6.1f} s')  # Affichage du temps d'entraînement
Xte = np.vstack([X['normal_test'], X['attack_test']])  # Test = normal suivi des attaques
yte = np.r_[y['normal_test'], y['attack_test']]   # Étiquettes alignées avec Xte
sn = {n: d.score_samples(X['normal_val']) for n, d in dets.items()}  # Scores sur la validation normale
sa = {n: d.score_samples(X['attack_tuning']) for n, d in dets.items()}  # Scores sur les attaques de réglage
st = {n: d.score_samples(Xte) for n, d in dets.items()}  # Scores sur le jeu de test
th = {n: thresholds(sn[n], sa[n], y['attack_tuning']) for n in dets}  # Seuils par modèle
rows = []                                         # Liste des lignes du tableau S1
for n in dets:                                    # Pour chaque modèle
    for tn, val in th[n].items():                 # Pour chaque stratégie de seuil
        rows.append(dict(model=n, threshold=tn, **metrics(yte, st[n], val)))  # Évaluation et ajout de la ligne
s1 = pd.DataFrame(rows)                           # Conversion en DataFrame
s1.to_csv(TABLES / 's1_metrics.csv', index=False)  # Sauvegarde CSV
p99 = s1[s1['threshold'] == 'p99']                # Vue avec le seuil opérationnel p99
print(p99[['model', 'precision', 'recall', 'f1', 'pr_auc', 'roc_auc', 'fpr']].round(3))  # Tableau lisible
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `def build():` | Fabrique cinq détecteurs neufs avec les réglages choisis |
| 2 | `    return {'isolation_forest': IF(), 'one_class_svm': OCSVM(best_svm[1], best_svm[2]), 'lof': LOF(best_lof), 'autoencoder': AEModel(X['normal_train'].shape[1]), 'kmeans': KM(best_km)}` | Dictionnaire nom → modèle |
| 3 | `dets = build()` | Instanciation des cinq modèles |
| 4 | `for n, d in dets.items():` | Entraînement un par un |
| 5 | `    t0 = time.perf_counter()` | Début du chronomètre |
| 6 | `    d.fit(X['normal_train'], X['normal_val'])` | Apprentissage sur le normal seulement |
| 7 | `    print(f'{n:18s} {time.perf_counter() - t0:6.1f} s')` | Affichage du temps d'entraînement |
| 8 | `Xte = np.vstack([X['normal_test'], X['attack_test']])` | Test = normal suivi des attaques |
| 9 | `yte = np.r_[y['normal_test'], y['attack_test']]` | Étiquettes alignées avec Xte |
| 10 | `sn = {n: d.score_samples(X['normal_val']) for n, d in dets.items()}` | Scores sur la validation normale |
| 11 | `sa = {n: d.score_samples(X['attack_tuning']) for n, d in dets.items()}` | Scores sur les attaques de réglage |
| 12 | `st = {n: d.score_samples(Xte) for n, d in dets.items()}` | Scores sur le jeu de test |
| 13 | `th = {n: thresholds(sn[n], sa[n], y['attack_tuning']) for n in dets}` | Seuils par modèle |
| 14 | `rows = []` | Liste des lignes du tableau S1 |
| 15 | `for n in dets:` | Pour chaque modèle |
| 16 | `    for tn, val in th[n].items():` | Pour chaque stratégie de seuil |
| 17 | `        rows.append(dict(model=n, threshold=tn, **metrics(yte, st[n], val)))` | Évaluation et ajout de la ligne |
| 18 | `s1 = pd.DataFrame(rows)` | Conversion en DataFrame |
| 19 | `s1.to_csv(TABLES / 's1_metrics.csv', index=False)` | Sauvegarde CSV |
| 20 | `p99 = s1[s1['threshold'] == 'p99']` | Vue avec le seuil opérationnel p99 |
| 21 | `print(p99[['model', 'precision', 'recall', 'f1', 'pr_auc', 'roc_auc', 'fpr']].round(3))` | Tableau lisible |

**À quoi ça sert :** mesurer le compromis détection / fausses alertes dans les meilleures conditions possibles. Le jeu de test contient 10 000 flux normaux et environ 54 000 attaques : la précision élevée doit donc toujours être lue avec le rappel et le FPR.

# Partie 4 — Les trois scénarios

## Cellule 10 — Scénario S2 : zero-day, une famille cachée à la fois

Les modèles ne sont pas ré-entraînés : ce sont leurs scores de S1 qui sont réutilisés. Pour chaque famille, on ne garde que ses attaques dans le test, et on l'exclut du jeu de réglage utilisé pour le seuil F1-max. On simule ainsi une famille totalement inconnue au moment de la décision.

### Le code

```python
s2 = []                                           # Liste des lignes du tableau S2
n0 = len(X['normal_test'])                        # Nombre de flux normaux dans le test
for family in sorted(set(fam['attack_test'])):     # Pour chaque famille d'attaque, une par une
    sel = fam['attack_test'] == family            # Masque qui isole cette famille
    yy = np.r_[np.zeros(n0, dtype=int), np.ones(int(sel.sum()), dtype=int)]  # Étiquettes normal + famille
    keep = fam['attack_tuning'] != family         # Exclut la famille testée du réglage du seuil
    for n in dets:                                # Pour chaque modèle
        local = dict(th[n])                       # Copie des seuils pour ne pas modifier S1
        local['f1_max'] = thresholds(sn[n], sa[n][keep], np.ones(int(keep.sum()), dtype=int))['f1_max']  # Seuil F1-max sans la famille
        s = np.r_[st[n][:n0], st[n][n0:][sel]]    # Scores normaux + scores de cette famille
        for tn, val in local.items():             # Pour chaque stratégie de seuil
            s2.append(dict(model=n, family=family, threshold=tn, **metrics(yy, s, val)))  # Ajout de la ligne
s2 = pd.DataFrame(s2)                             # Conversion en DataFrame
s2.to_csv(TABLES / 's2_family_metrics.csv', index=False)  # Sauvegarde CSV
z2 = s2[s2['threshold'] == 'p99'].pivot(index='family', columns='model', values='recall')  # Tableau des rappels p99
print(z2.round(3))                                # Affichage de la heatmap numérique
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `s2 = []` | Liste des lignes du tableau S2 |
| 2 | `n0 = len(X['normal_test'])` | Nombre de flux normaux dans le test |
| 3 | `for family in sorted(set(fam['attack_test'])):` | Pour chaque famille d'attaque, une par une |
| 4 | `    sel = fam['attack_test'] == family` | Masque qui isole cette famille |
| 5 | `    yy = np.r_[np.zeros(n0, dtype=int), np.ones(int(sel.sum()), dtype=int)]` | Étiquettes normal + famille |
| 6 | `    keep = fam['attack_tuning'] != family` | Exclut la famille testée du réglage du seuil |
| 7 | `    for n in dets:` | Pour chaque modèle |
| 8 | `        local = dict(th[n])` | Copie des seuils pour ne pas modifier S1 |
| 9 | `        local['f1_max'] = thresholds(sn[n], sa[n][keep], np.ones(int(keep.sum()), dtype=int))['f1_max']` | Seuil F1-max sans la famille |
| 10 | `        s = np.r_[st[n][:n0], st[n][n0:][sel]]` | Scores normaux + scores de cette famille |
| 11 | `        for tn, val in local.items():` | Pour chaque stratégie de seuil |
| 12 | `            s2.append(dict(model=n, family=family, threshold=tn, **metrics(yy, s, val)))` | Ajout de la ligne |
| 13 | `s2 = pd.DataFrame(s2)` | Conversion en DataFrame |
| 14 | `s2.to_csv(TABLES / 's2_family_metrics.csv', index=False)` | Sauvegarde CSV |
| 15 | `z2 = s2[s2['threshold'] == 'p99'].pivot(index='family', columns='model', values='recall')` | Tableau des rappels p99 |
| 16 | `print(z2.round(3))` | Affichage de la heatmap numérique |

**À quoi ça sert :** répondre à la vraie question du projet — que se passe-t-il face à une attaque jamais vue ? Les résultats sont très inégaux selon la famille : certaines ressemblent au normal et restent invisibles.

# Partie 4 — Les trois scénarios

## Cellule 11 — Scénario S3 : pollution de l'entraînement

On injecte maintenant 0, 1, 5 puis 10 % d'attaques dans le jeu d'entraînement, en les prélevant dans le pool `pollution` (disjoint du test). Les cinq modèles sont ré-entraînés à chaque niveau, mais le seuil reste celui du modèle propre : on isole ainsi l'effet de la pollution sur la qualité de la baseline.

### Le code

```python
s3 = []                                           # Liste des lignes du tableau S3
for p in (0, 1, 5, 10):                           # Quatre niveaux de pollution
    n_att = int(round(p / 100 * len(X['normal_train'])))  # Nombre d'attaques à injecter
    rp = np.random.default_rng(SEED + p)          # Tirage reproductible propre au niveau p
    if n_att:                                     # S'il y a des attaques à injecter
        chosen = []                               # Liste des index tirés, par famille
        for family in sorted(set(fam['attack_pollution'])):  # Pour chaque famille du pool pollution
            ii = np.flatnonzero(fam['attack_pollution'] == family)  # Index des attaques de cette famille
            k = max(1, round(n_att * len(ii) / len(X['attack_pollution'])))  # Quote-part proportionnelle
            chosen.append(rp.choice(ii, size=min(k, len(ii)), replace=False))  # Tirage sans remise
        ia = np.concatenate(chosen)               # Tous les index retenus
        Xtr = np.vstack([X['normal_train'], X['attack_pollution'][ia]])  # Jeu d'entraînement pollué
    else:                                         # Cas p = 0
        Xtr = X['normal_train']                   # Jeu d'entraînement propre
    for n, maker in build().items():               # On recrée cinq modèles neufs à chaque niveau
        m = maker.fit(Xtr, X['normal_val'])       # Ré-entraînement avec la pollution
        score = m.score_samples(Xte)              # Scores sur le même jeu de test
        row = metrics(yte, score, th[n]['p99'])   # Métriques au seuil du modèle PROPRE
        row['pr_auc'] = average_precision_score(yte, score)  # PR-AUC indépendante du seuil
        s3.append(dict(model=n, pollution=p, **row))  # Ajout de la ligne
s3 = pd.DataFrame(s3)                             # Conversion en DataFrame
s3.to_csv(TABLES / 's3_pollution.csv', index=False)  # Sauvegarde CSV
print(s3.pivot(index='model', columns='pollution', values='recall').round(3))  # Affichage du rappel
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `s3 = []` | Liste des lignes du tableau S3 |
| 2 | `for p in (0, 1, 5, 10):` | Quatre niveaux de pollution |
| 3 | `    n_att = int(round(p / 100 * len(X['normal_train'])))` | Nombre d'attaques à injecter |
| 4 | `    rp = np.random.default_rng(SEED + p)` | Tirage reproductible propre au niveau p |
| 5 | `    if n_att:` | S'il y a des attaques à injecter |
| 6 | `        chosen = []` | Liste des index tirés, par famille |
| 7 | `        for family in sorted(set(fam['attack_pollution'])):` | Pour chaque famille du pool pollution |
| 8 | `            ii = np.flatnonzero(fam['attack_pollution'] == family)` | Index des attaques de cette famille |
| 9 | `            k = max(1, round(n_att * len(ii) / len(X['attack_pollution'])))` | Quote-part proportionnelle |
| 10 | `            chosen.append(rp.choice(ii, size=min(k, len(ii)), replace=False))` | Tirage sans remise |
| 11 | `        ia = np.concatenate(chosen)` | Tous les index retenus |
| 12 | `        Xtr = np.vstack([X['normal_train'], X['attack_pollution'][ia]])` | Jeu d'entraînement pollué |
| 13 | `    else:` | Cas p = 0 |
| 14 | `        Xtr = X['normal_train']` | Jeu d'entraînement propre |
| 15 | `    for n, maker in build().items():` | On recrée cinq modèles neufs à chaque niveau |
| 16 | `        m = maker.fit(Xtr, X['normal_val'])` | Ré-entraînement avec la pollution |
| 17 | `        score = m.score_samples(Xte)` | Scores sur le même jeu de test |
| 18 | `        row = metrics(yte, score, th[n]['p99'])` | Métriques au seuil du modèle PROPRE |
| 19 | `        row['pr_auc'] = average_precision_score(yte, score)` | PR-AUC indépendante du seuil |
| 20 | `        s3.append(dict(model=n, pollution=p, **row))` | Ajout de la ligne |
| 21 | `s3 = pd.DataFrame(s3)` | Conversion en DataFrame |
| 22 | `s3.to_csv(TABLES / 's3_pollution.csv', index=False)` | Sauvegarde CSV |
| 23 | `print(s3.pivot(index='model', columns='pollution', values='recall').round(3))` | Affichage du rappel |

**À quoi ça sert :** montrer qu'un détecteur non supervisé suppose que son jeu d'entraînement est réellement normal. Une pollution même faible déplace la bulle / la densité de référence et fait chuter le rappel.

# Partie 5 — Visualiser et conclure

## Cellule 12 — Figures de synthèse et lecture critique

On termine par deux figures : l'effet des stratégies de seuil sur le F1, et la dégradation du rappel quand la pollution augmente. Le notebook écrit ses propres CSV dans `results/jupyter/tables/`.

### Le code

```python
fig, ax = plt.subplots(1, 2, figsize=(12, 4))      # Deux graphiques côte à côte
s1.pivot(index='model', columns='threshold', values='f1').plot(kind='bar', ax=ax[0], title='F1 par strategie de seuil')  # Comparaison visuelle des seuils
s3.pivot(index='pollution', columns='model', values='recall').plot(marker='o', ax=ax[1], title='Effet de la pollution')  # Courbes de dégradation
ax[0].tick_params(axis='x', rotation=30)          # Inclinaison des étiquettes pour la lisibilité
ax[1].set_xlabel('Pollution du train (%)')        # Légende de l'axe horizontal
for a in ax:                                      # Pour chaque graphique
    a.grid(alpha=0.25)                            # Grille discrète
    a.legend(fontsize=6)                          # Légende compacte
plt.tight_layout()                                # Ajuste les marges automatiquement
plt.savefig(FIGURES / 'resume_jupyter.png', dpi=150)  # Sauvegarde de la figure
plt.show()                                        # Affichage dans le notebook
print('Fin du notebook. Resultats :', TABLES)     # Message final avec l'emplacement des CSV
```

### Explication ligne par ligne

| Ligne | Instruction | Ce que fait la ligne / pourquoi |
|---|---|---|
| 1 | `fig, ax = plt.subplots(1, 2, figsize=(12, 4))` | Deux graphiques côte à côte |
| 2 | `s1.pivot(index='model', columns='threshold', values='f1').plot(kind='bar', ax=ax[0], title='F1 par strategie de seuil')` | Comparaison visuelle des seuils |
| 3 | `s3.pivot(index='pollution', columns='model', values='recall').plot(marker='o', ax=ax[1], title='Effet de la pollution')` | Courbes de dégradation |
| 4 | `ax[0].tick_params(axis='x', rotation=30)` | Inclinaison des étiquettes pour la lisibilité |
| 5 | `ax[1].set_xlabel('Pollution du train (%)')` | Légende de l'axe horizontal |
| 6 | `for a in ax:` | Pour chaque graphique |
| 7 | `    a.grid(alpha=0.25)` | Grille discrète |
| 8 | `    a.legend(fontsize=6)` | Légende compacte |
| 9 | `plt.tight_layout()` | Ajuste les marges automatiquement |
| 10 | `plt.savefig(FIGURES / 'resume_jupyter.png', dpi=150)` | Sauvegarde de la figure |
| 11 | `plt.show()` | Affichage dans le notebook |
| 12 | `print('Fin du notebook. Resultats :', TABLES)` | Message final avec l'emplacement des CSV |

**À quoi ça sert :** transformer des tableaux en évidence visuelle, puis garder une conclusion honnête : le meilleur F1 reste modeste, la détection zero-day dépend de la famille, et la pollution coûte cher. Ces chiffres sont ceux du notebook ; le rapport officiel reste généré par `scripts/run_all.py`.

\newpage

## Ce qu'il faut retenir

- Les six premières cellules préparent des données propres et comparables ; aucune étiquette d'attaque n'y est utilisée pour construire les variables.
- Les cellules 6 à 8 définissent les cinq détecteurs et les règles de décision (seuils et métriques).
- Les cellules 9 à 11 répondent aux trois questions S1 (baseline), S2 (zero-day) et S3 (pollution).
- La cellule 12 synthétise visuellement les résultats et rappelle les limites : F1 modeste, familles inégales, sensibilité à la pollution.

Le rapport scientifique complet se trouve dans `report/rapport.pdf`. Les chiffres officiels proviennent de `python scripts/run_all.py` ; ce notebook écrit les siens dans `results/jupyter/`.
