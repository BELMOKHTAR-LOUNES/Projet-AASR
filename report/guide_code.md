# Guide du code — projet AASR, détection d'anomalies zero-day

Ce PDF explique **toutes les étapes du projet** et, ensuite, **chaque ligne du code source exécutable** (`scripts/*.py` et `src/*.py`) : ce que la ligne fait et pourquoi elle est là.

Les explications sont générées depuis le code lui-même : les docstrings sont extraites avec le module Python `ast`, et chaque instruction est décodée selon sa nature (import, fonction, boucle, test, appel de bibliothèque…). Aucun chiffre n'est inventé : les résultats cités viennent des CSV de `results/tables/`.

**Convention à retenir partout :** `score_samples(X)` renvoie une note continue ; plus elle est grande, plus le flux est suspect. C'est cette convention commune qui permet de comparer PR-AUC, ROC-AUC et seuils entre cinq méthodes très différentes.

\newpage

# Partie 1 — Les étapes du projet, simplement

## Étape 1 — Télécharger le jeu de données
`scripts/download_data.py` récupère les deux CSV UNSW-NB15 depuis un miroir public et les place dans `data/raw/`. Les données brutes ne sont pas versionnées dans Git : elles sont trop volumineuses. UNSW-NB15 est choisi plutôt que CIC-IDS2017 car ses fichiers sont légers et son étiquetage plus fiable.

## Étape 2 — Lancer toute l'expérience
`scripts/run_all.py` est le seul point d'entrée. Il lit les options de la ligne de commande (`--quick`, `--seed`, `--finalize`), construit un objet `Config`, puis appelle `run_all(cfg)`. Travailler avec une graine unique (42) garantit que les mêmes chiffres sortent à chaque exécution.

## Étape 3 — Charger, nettoyer, découper
`src/data_loading.py` fusionne les deux CSV (leur découpage d'origine est inversé), supprime la colonne `id`, élimine 94 928 doublons détectés par empreinte et vérifie que les lignes restantes (162 745) sont réparties sans recouvrement. Le trafic normal est découpé 60/20/20 ; les attaques sont réparties par famille en 10 % réglage, 60 % test, 30 % pollution.

## Étape 4 — Préparer les variables sans fuite
`src/preprocessing.py` applique `log(1+x)` aux colonnes asymétriques, centre et réduit avec médiane et écart interquartile, borne les valeurs à ±5, puis encode les colonnes texte en one-hot. Tout est ajusté sur le **normal d'entraînement uniquement**. C'est la règle anti-fuite : aucune information du test ne peut influencer la préparation.

## Étape 5 — Sélectionner les variables
`src/feature_selection.py` retire les colonnes quasi constantes puis celles corrélées à plus de 0,95 avec une autre colonne. On passe de 60 à 51 variables. Cette sélection utilise uniquement le trafic normal : aucun label d'attaque n'est consulté.

## Étape 6 — Construire les cinq détecteurs
`src/models.py` définit Isolation Forest, One-Class SVM, LOF, autoencodeur PyTorch et K-means. Tous héritent de `BaseDetector` et exposent `fit` et `score_samples`. L'interface commune est ce qui rend la comparaison possible.

## Étape 7 — Choisir le seuil
`src/thresholding.py` compare quatre stratégies : percentiles 95/99/99,9, taux de fausses alertes cible, médiane + 3 MAD, et F1-max sur un jeu de réglage. Le seuil p99 est retenu dans les tableaux : il vise 1 % de fausses alertes sur la validation.

## Étape 8 — Mesurer la qualité
`src/evaluation.py` calcule précision, rappel, F1, PR-AUC, ROC-AUC, FPR, FNR, la matrice de confusion, le temps par flux et le nombre de journées-analyste consommées par les fausses alertes. Le bootstrap à 200 tirages donne des intervalles de confiance.

## Étape 9 — Exécuter S1, S2, S3
`src/experiments.py` orchestre tout : réglage des hyperparamètres, baseline S1, zero-day S2 (une famille cachée à la fois), pollution S3 (0/1/5/10 %), validation croisée et audits de fuite.

## Étape 10 — Produire les figures
`src/visualization.py` génère les 18 PNG de `results/figures/`. Chaque figure commentée dans le rapport provient de cette étape.

## Étape 11 — Lire les résultats
Résultats officiels (seuil p99). L'autoencodeur a le meilleur F1 (0,371) et le LOF la meilleure PR-AUC (0,947). En zero-day, `Generic` atteint 0,730 de rappel contre 0,014 pour `Shellcode`. À 10 % de pollution, le rappel moyen passe de 0,142 à 0,034. Aucun score ≥ 0,98 de F1 ni ≥ 0,99 de PR-AUC n'a été observé dans le protocole retenu.

## Étape 12 — Rendre le projet
Le dossier contient le rapport (15 pages), les slides (15 diapositives avec notes), les 10 fichiers Python commentés, 4 notebooks d'analyse, 18 figures et 23 tables. La commande `python scripts/run_all.py` régénère tous les résultats.

\newpage

# Partie 2 — Le code source, ligne par ligne

Chaque tableau se lit ainsi : **N°** = numéro réel de la ligne dans le fichier, **instruction** = le code exact, **Ce que fait la ligne et pourquoi** = son rôle. Les lignes blanches sont omises mais la numérotation reste celle du fichier.

## Étape 1 — Télécharger les données

Fichier : `scripts/download_data.py` — **71 lignes**.

**À quoi sert ce fichier :** Telechargement des fichiers CSV deja decoupes du jeu UNSW-NB15.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `#!/usr/bin/env python3` | Indique au système l'interpréteur Python à utiliser. |
| 2 | `"""Telechargement des fichiers CSV deja decoupes du jeu UNSW-NB15.` | Documentation : Telechargement des fichiers CSV deja decoupes du jeu UNSW-NB15. — elle explique le but, pas une action. |
| 4 | `Source des donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset` | Documentation : Source des donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset — elle explique le but, pas une action. |
| 5 | `Miroir public utilise (fichiers CSV separes) :` | Documentation : Miroir public utilise (fichiers CSV separes) : — elle explique le but, pas une action. |
| 6 | `https://github.com/ColdAsYou165/dataset_UNSWNB15/tree/main/%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86` | Documentation : https://github.com/ColdAsYou165/dataset_UNSWNB15/tree/main/%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86 — elle explique le but, pas une action. |
| 7 | `Le lien direct a ete recense dans le logiciel mlds (module unswnb15) :` | Documentation : Le lien direct a ete recense dans le logiciel mlds (module unswnb15) : — elle explique le but, pas une action. |
| 8 | `https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py` | Documentation : https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py — elle explique le but, pas une action. |
| 10 | `Attention : dans ce miroir, le fichier appele ''testing-set.csv'' contient en` | Documentation : Attention : dans ce miroir, le fichier appele ``testing-set.csv`` contient en — elle explique le but, pas une action. |
| 11 | `realite la grande partition (175 341 lignes) et ''training-set.csv'' la petite` | Documentation : realite la grande partition (175 341 lignes) et ``training-set.csv`` la petite — elle explique le but, pas une action. |
| 12 | `(82 332 lignes). Les noms sont historiquement inverses ; le code verifie la` | Documentation : (82 332 lignes). Les noms sont historiquement inverses ; le code verifie la — elle explique le but, pas une action. |
| 13 | `taille reelle et n'utilise aucune hypothese sur ces noms.` | Documentation : taille reelle et n'utilise aucune hypothese sur ces noms. — elle explique le but, pas une action. |
| 15 | `Usage :` | Documentation : Usage : — elle explique le but, pas une action. |
| 16 | `python scripts/download_data.py [--data-dir data/raw] [--force]` | Documentation : python scripts/download_data.py [--data-dir data/raw] [--force] — elle explique le but, pas une action. |
| 17 | `"""` | Délimite la documentation de la fonction ou du module. |
| 19 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 21 | `import argparse` | Importe `argparse` : rend ses fonctions disponibles avec le préfixe `argparse`. |
| 22 | `import hashlib` | Importe `hashlib` : rend ses fonctions disponibles avec le préfixe `hashlib`. |
| 23 | `import urllib.request` | Importe `urllib.request` : rend ses fonctions disponibles avec le préfixe `urllib.request`. |
| 24 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 26 | `BASE_URL = (` | Stocke le résultat de droite dans `BASE_URL`. |
| 27 | `"https://raw.githubusercontent.com/ColdAsYou165/dataset_UNSWNB15/main/"` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 28 | `"%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86/"` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 29 | `)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 30 | `FILES = {` | Stocke le résultat de droite dans `FILES`. |
| 31 | `"UNSW_NB15_training-set.csv": BASE_URL + "UNSW_NB15_training-set.csv",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 32 | `"UNSW_NB15_testing-set.csv": BASE_URL + "UNSW_NB15_testing-set.csv",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 33 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 34 | `# Tailles attendues (octets) : controle d'integrite minimal apres telechargement.` | Commentaire : Tailles attendues (octets) : controle d'integrite minimal apres telechargement — il documente une intention. |
| 35 | `MIN_BYTES = {"UNSW_NB15_training-set.csv": 3_000_000,` | Stocke le résultat de droite dans `MIN_BYTES`. |
| 36 | `"UNSW_NB15_testing-set.csv": 7_000_000}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 39 | `def sha256(path: Path) -> str:` | Définit la fonction `sha256`. |
| 40 | `h = hashlib.sha256()` | Stocke le résultat de droite dans `h`. |
| 41 | `with path.open("rb") as fh:` | Gestion propre d'une ressource (`path.open("rb") as fh`) : elle sera fermée automatiquement. |
| 42 | `for chunk in iter(lambda: fh.read(1 << 20), b""):` | Boucle : pour chaque élément de `iter(lambda: fh.read(1 << 20), b"")`, place-le dans `chunk` et exécute le bloc indenté. |
| 43 | `h.update(chunk)` | Met à jour l'empreinte cryptographique avec un nouveau morceau de données. |
| 44 | `return h.hexdigest()` | Convertit l'empreinte binaire en texte hexadécimal lisible. |
| 47 | `def main() -> None:` | Définit la fonction `main`. |
| 48 | `parser = argparse.ArgumentParser(description=__doc__)` | Stocke le résultat de droite dans `parser`. |
| 49 | `parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 50 | `parser.add_argument("--force", action="store_true")` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 51 | `args = parser.parse_args()` | Appelle `parse_args` : lit les options données par l'utilisateur. |
| 52 | `args.data_dir.mkdir(parents=True, exist_ok=True)` | Crée le dossier de sortie avec ses parents si nécessaire. |
| 54 | `for name, url in FILES.items():` | Boucle : pour chaque élément de `FILES.items()`, place-le dans `name, url` et exécute le bloc indenté. |
| 55 | `dest = args.data_dir / name` | Stocke le résultat de droite dans `dest`. |
| 56 | `if dest.exists() and dest.stat().st_size >= MIN_BYTES[name] and not args.force:` | Condition : le bloc indenté ne s'exécute que si `dest.exists() and dest.stat().st_size >= MIN_BYTES[name] and not args.force` est vrai. |
| 57 | `print(f"[present] {dest} ({dest.stat().st_size:,} octets)")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 58 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 59 | `print(f"[download] {name} <- {url}")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 60 | `tmp = dest.with_suffix(".csv.part")` | Stocke le résultat de droite dans `tmp`. |
| 61 | `urllib.request.urlretrieve(url, tmp)` | Télécharge le fichier depuis l'URL indiquée vers un fichier temporaire. |
| 62 | `size = tmp.stat().st_size` | Stocke le résultat de droite dans `size`. |
| 63 | `if size < MIN_BYTES[name]:` | Condition : le bloc indenté ne s'exécute que si `size < MIN_BYTES[name]` est vrai. |
| 64 | `tmp.unlink(missing_ok=True)` | Supprime le fichier temporaire devenu inutile ou invalide. |
| 65 | `raise RuntimeError(f"Fichier trop court pour {name} : {size} octets")` | Signale une erreur bloquante avec un message clair : le programme s'arrête. |
| 66 | `tmp.replace(dest)` | Renomme le fichier temporaire en fichier final : l'opération est atomique, donc sûre. |
| 67 | `print(f"[ok] {dest} ({size:,} octets, sha256={sha256(dest)[:16]}...)")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 70 | `if __name__ == "__main__":` | Condition : le bloc indenté ne s'exécute que si `__name__ == "__main__"` est vrai. |
| 71 | `main()` | Lance la fonction principale : c'est le point d'entrée du script. |

\newpage

## Étape 2 — Le point d'entrée unique

Fichier : `scripts/run_all.py` — **43 lignes**.

**À quoi sert ce fichier :** Reproduit l'integralite des experiences du projet.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `#!/usr/bin/env python3` | Indique au système l'interpréteur Python à utiliser. |
| 2 | `"""Reproduit l'integralite des experiences du projet.` | Documentation : Reproduit l'integralite des experiences du projet. — elle explique le but, pas une action. |
| 4 | `Usage :` | Documentation : Usage : — elle explique le but, pas une action. |
| 5 | `python scripts/run_all.py                 # experience complete` | Documentation : python scripts/run_all.py                 # experience complete — elle explique le but, pas une action. |
| 6 | `python scripts/run_all.py --quick         # verification rapide (petits echantillons)` | Documentation : python scripts/run_all.py --quick         # verification rapide (petits echantillons) — elle explique le but, pas une action. |
| 7 | `python scripts/run_all.py --seed 123      # autre graine` | Documentation : python scripts/run_all.py --seed 123      # autre graine — elle explique le but, pas une action. |
| 9 | `Les donnees brutes doivent etre presentes dans data/raw/ (voir download_data.py).` | Documentation : Les donnees brutes doivent etre presentes dans data/raw/ (voir download_data.py). — elle explique le but, pas une action. |
| 10 | `"""` | Délimite la documentation de la fonction ou du module. |
| 12 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 14 | `import argparse` | Importe `argparse` : rend ses fonctions disponibles avec le préfixe `argparse`. |
| 15 | `import sys` | Importe `sys` : rend ses fonctions disponibles avec le préfixe `sys`. |
| 16 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 18 | `ROOT = Path(__file__).resolve().parent.parent` | Stocke le résultat de droite dans `ROOT`. |
| 19 | `sys.path.insert(0, str(ROOT / "src"))` | Ajoute le dossier `src` au chemin de recherche Python : le script peut importer les modules du projet. |
| 21 | `from experiments import Config, finalize, run_all  # noqa: E402` | Importe Config, finalize, run_all  # noqa: E402 depuis `experiments` : on l'utilise directement, sans préfixe. |
| 24 | `def main() -> None:` | Définit la fonction `main`. |
| 25 | `parser = argparse.ArgumentParser(description=__doc__)` | Stocke le résultat de droite dans `parser`. |
| 26 | `parser.add_argument("--quick", action="store_true",` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 27 | `help="Petits echantillons pour valider le pipeline")` | Stocke le résultat de droite dans `help`. |
| 28 | `parser.add_argument("--finalize", action="store_true",` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 29 | `help="Regenere uniquement figure de synthese, summary et metadata")` | Stocke le résultat de droite dans `help`. |
| 30 | `parser.add_argument("--seed", type=int, default=42)` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 31 | `parser.add_argument("--data-dir", default=str(ROOT / "data" / "raw"))` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 32 | `parser.add_argument("--out-dir", default=str(ROOT / "results"))` | Appelle `add_argument` : décrit une option de la ligne de commande. |
| 33 | `args = parser.parse_args()` | Appelle `parse_args` : lit les options données par l'utilisateur. |
| 34 | `cfg = Config(seed=args.seed, data_dir=args.data_dir,` | Stocke le résultat de droite dans `cfg`, c'est-à-dire la configuration de l'expérience (graine, dossiers, tailles). |
| 35 | `out_dir=args.out_dir, quick=args.quick)` | Stocke le résultat de droite dans `out_dir`. |
| 36 | `if args.finalize:` | Condition : le bloc indenté ne s'exécute que si `args.finalize` est vrai. |
| 37 | `finalize(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 38 | `else:` | Cas par défaut : exécuté quand aucune condition précédente n'était vraie. |
| 39 | `run_all(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 42 | `if __name__ == "__main__":` | Condition : le bloc indenté ne s'exécute que si `__name__ == "__main__"` est vrai. |
| 43 | `main()` | Lance la fonction principale : c'est le point d'entrée du script. |

\newpage

## Étape 3 — Charger, nettoyer et découper

Fichier : `src/data_loading.py` — **166 lignes**.

**À quoi sert ce fichier :** Chargement, audit et decoupage du jeu UNSW-NB15.

**Fonctions et classes définies ici :**

- `load_raw` — Concatene les deux fichiers CSV fournis par le miroir public.
- `hash_frame` — Empreinte 64 bits de chaque ligne (apres nettoyage).
- `audit_and_clean` — Nettoyage explicite : identifiants, valeurs non finies, doublons, colonnes constantes.
- `_stratified_split` — Decoupage aleatoire stratifie par famille, sans recouvrement.
- `build_splits` — Cree les jeux normal_train/val/test et les pools d'attaques disjoints.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Chargement, audit et decoupage du jeu UNSW-NB15.` | Documentation : Chargement, audit et decoupage du jeu UNSW-NB15. — elle explique le but, pas une action. |
| 3 | `Sources :` | Documentation : Sources : — elle explique le but, pas une action. |
| 4 | `- Jeu de donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset` | Documentation : - Jeu de donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset — elle explique le but, pas une action. |
| 5 | `- Miroir CSV : https://github.com/ColdAsYou165/dataset_UNSWNB15` | Documentation : - Miroir CSV : https://github.com/ColdAsYou165/dataset_UNSWNB15 — elle explique le but, pas une action. |
| 6 | `- Detection des doublons : pandas.util.hash_pandas_object` | Documentation : - Detection des doublons : pandas.util.hash_pandas_object — elle explique le but, pas une action. |
| 7 | `https://pandas.pydata.org/docs/reference/api/pandas.util.hash_pandas_object.html` | Documentation : https://pandas.pydata.org/docs/reference/api/pandas.util.hash_pandas_object.html — elle explique le but, pas une action. |
| 9 | `Regle fondamentale : toute la detecteur est entraine sur du trafic NORMAL.` | Documentation : Regle fondamentale : toute la detecteur est entraine sur du trafic NORMAL. — elle explique le but, pas une action. |
| 10 | `Les familles d'attaques sont partitionnees en trois pools disjoints :` | Documentation : Les familles d'attaques sont partitionnees en trois pools disjoints : — elle explique le but, pas une action. |
| 11 | `* ''test''      : evaluation (jamais vue, y compris pour le seuil),` | Documentation : * ``test``      : evaluation (jamais vue, y compris pour le seuil), — elle explique le but, pas une action. |
| 12 | `* ''tuning''    : reglage des hyperparametres / seuil F1-max (hors famille testee en zero-day),` | Documentation : * ``tuning``    : reglage des hyperparametres / seuil F1-max (hors famille testee en zero-day), — elle explique le but, pas une action. |
| 13 | `* ''pollution'' : injection volontaire dans le train (scenario S3).` | Documentation : * ``pollution`` : injection volontaire dans le train (scenario S3). — elle explique le but, pas une action. |
| 14 | `"""` | Délimite la documentation de la fonction ou du module. |
| 16 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 18 | `import json` | Importe `json` : rend ses fonctions disponibles avec le préfixe `json`. |
| 19 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 20 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 22 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 23 | `import pandas as pd` | Importe `pandas` : rend ses fonctions disponibles avec le préfixe `pandas`. |
| 25 | `RAW_FILES = ("UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv")` | Stocke le résultat de droite dans `RAW_FILES`. |
| 26 | `DROP_COLUMNS = ("id",)  # identifiant de ligne : quasi-identifiant interdit` | Stocke le résultat de droite dans `DROP_COLUMNS`. |
| 27 | `LABEL_COL = "label"` | Stocke le résultat de droite dans `LABEL_COL`. |
| 28 | `FAMILY_COL = "attack_cat"` | Stocke le résultat de droite dans `FAMILY_COL`. |
| 31 | `def load_raw(data_dir: str ¦ Path = "data/raw") -> pd.DataFrame:` | Définit la fonction `load_raw` : Concatene les deux fichiers CSV fournis par le miroir public. |
| 32 | `"""Concatene les deux fichiers CSV fournis par le miroir public."""` | Documentation : Concatene les deux fichiers CSV fournis par le miroir public. — elle explique le but, pas une action. |
| 33 | `data_dir = Path(data_dir)` | Stocke le résultat de droite dans `data_dir`. |
| 34 | `frames = []` | Stocke le résultat de droite dans `frames`. |
| 35 | `for name in RAW_FILES:` | Boucle : pour chaque élément de `RAW_FILES`, place-le dans `name` et exécute le bloc indenté. |
| 36 | `path = data_dir / name` | Stocke le résultat de droite dans `path`. |
| 37 | `if not path.exists():` | Condition : le bloc indenté ne s'exécute que si `not path.exists()` est vrai. |
| 38 | `raise FileNotFoundError(` | Signale une erreur bloquante avec un message clair : le programme s'arrête. |
| 39 | `f"{path} introuvable. Lancez d'abord : python scripts/download_data.py"` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 40 | `)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 41 | `frames.append(pd.read_csv(path, low_memory=False))` | Appelle `append` : ajoute un élément à une liste. |
| 42 | `print(f"[load] {name}: {len(frames[-1]):,} lignes, {frames[-1].shape[1]} colonnes")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 43 | `df = pd.concat(frames, ignore_index=True)` | Appelle `concat` : assemble plusieurs tableaux en un seul. |
| 44 | `return df` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df). |
| 47 | `def hash_frame(df: pd.DataFrame) -> pd.Series:` | Définit la fonction `hash_frame` : Empreinte 64 bits de chaque ligne (apres nettoyage). |
| 48 | `"""Empreinte 64 bits de chaque ligne (apres nettoyage)."""` | Documentation : Empreinte 64 bits de chaque ligne (apres nettoyage). — elle explique le but, pas une action. |
| 49 | `return pd.util.hash_pandas_object(df, index=False)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (pd.util.hash_pandas_object(df, index=False)). |
| 52 | `def audit_and_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:` | Définit la fonction `audit_and_clean` : Nettoyage explicite : identifiants, valeurs non finies, doublons, colonnes constantes. |
| 53 | `"""Nettoyage explicite : identifiants, valeurs non finies, doublons, colonnes constantes."""` | Documentation : Nettoyage explicite : identifiants, valeurs non finies, doublons, colonnes constantes. — elle explique le but, pas une action. |
| 54 | `audit: dict[str, Any] = {"rows_in": int(len(df)), "cols_in": int(df.shape[1])}` | Stocke le résultat de droite dans `audit`, c'est-à-dire le dictionnaire qui consigne chaque vérification. |
| 55 | `df = df.drop(columns=[c for c in DROP_COLUMNS if c in df.columns]).copy()` | Appelle `drop` : supprime des colonnes ou des lignes inutiles. |
| 56 | `audit["dropped_id_columns"] = list(DROP_COLUMNS)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 58 | `if FAMILY_COL in df.columns:` | Condition : le bloc indenté ne s'exécute que si `FAMILY_COL in df.columns` est vrai. |
| 59 | `df[FAMILY_COL] = df[FAMILY_COL].astype(str).str.strip()` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 60 | `numeric = df.select_dtypes(include=[np.number]).columns.tolist()` | Stocke le résultat de droite dans `numeric`. |
| 61 | `non_finite = ~np.isfinite(df[numeric].to_numpy(dtype=float, na_value=np.nan)).all(axis=1)` | Appelle `isfinite` : vérifie qu'aucune valeur n'est infinie ou manquante. |
| 62 | `audit["non_finite_rows"] = int(non_finite.sum())` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 63 | `df = df.loc[~non_finite].copy()` | Appelle `copy` : copie le tableau pour éviter de modifier l'original. |
| 65 | `hashes = hash_frame(df)` | Appelle `hash_frame` : Empreinte 64 bits de chaque ligne (apres nettoyage). |
| 66 | `duplicated = hashes.duplicated(keep="first")` | Appelle `duplicated` : repère les lignes déjà vues (doublons). |
| 67 | `audit["duplicate_rows_removed"] = int(duplicated.sum())` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 68 | `df = df.loc[~duplicated].copy()` | Appelle `copy` : copie le tableau pour éviter de modifier l'original. |
| 70 | `constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]` | Appelle `nunique` : compte les valeurs distinctes. |
| 71 | `audit["constant_columns_removed"] = constant` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 72 | `df = df.drop(columns=constant)` | Appelle `drop` : supprime des colonnes ou des lignes inutiles. |
| 74 | `audit["rows_out"] = int(len(df))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 75 | `audit["cols_out"] = int(df.shape[1])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 76 | `audit["class_counts"] = {` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 77 | `str(k): int(v) for k, v in df[LABEL_COL].value_counts().sort_index().items()` | Appelle `value_counts` : compte la fréquence de chaque modalité. |
| 78 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 79 | `audit["family_counts"] = {` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 80 | `str(k): int(v) for k, v in df[FAMILY_COL].value_counts().items()` | Appelle `value_counts` : compte la fréquence de chaque modalité. |
| 81 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 82 | `return df.reset_index(drop=True), audit` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df.reset_index(drop=True), audit). |
| 85 | `def _stratified_split(idx: np.ndarray, fractions: dict[str, float], rng: np.random.Generator):` | Définit la fonction `_stratified_split` : Decoupage aleatoire stratifie par famille, sans recouvrement. |
| 86 | `"""Decoupage aleatoire stratifie par famille, sans recouvrement."""` | Documentation : Decoupage aleatoire stratifie par famille, sans recouvrement. — elle explique le but, pas une action. |
| 87 | `out: dict[str, list[int]] = {k: [] for k in fractions}` | Stocke le résultat de droite dans `out`, c'est-à-dire le dictionnaire de résultats renvoyé. |
| 88 | `# Une seule permutation, puis des tranches successives : aucun recouvrement possible.` | Commentaire : Une seule permutation, puis des tranches successives : aucun recouvrement possible — il documente une intention. |
| 89 | `perm = rng.permutation(idx)` | Appelle `permutation` : mélange aléatoirement les indices (une seule fois). |
| 90 | `cursor = 0` | Stocke le résultat de droite dans `cursor`. |
| 91 | `total = len(perm)` | Stocke le résultat de droite dans `total`. |
| 92 | `names = list(fractions)` | Stocke le résultat de droite dans `names`. |
| 93 | `cumulative = 0.0` | Stocke le résultat de droite dans `cumulative`. |
| 94 | `for j, name in enumerate(names):` | Boucle : pour chaque élément de `enumerate(names)`, place-le dans `j, name` et exécute le bloc indenté. |
| 95 | `if j == len(names) - 1:` | Condition : le bloc indenté ne s'exécute que si `j == len(names) - 1` est vrai. |
| 96 | `end = total` | Stocke le résultat de droite dans `end`. |
| 97 | `else:` | Cas par défaut : exécuté quand aucune condition précédente n'était vraie. |
| 98 | `cumulative += fractions[name]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 99 | `end = int(round(cumulative * total))` | Stocke le résultat de droite dans `end`. |
| 100 | `out[name].extend(perm[cursor:end].tolist())` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 101 | `cursor = end` | Stocke le résultat de droite dans `cursor`. |
| 102 | `return {k: np.array(v, dtype=int) for k, v in out.items()}` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({k: np.array(v, dtype=int) for k, v in out.items()}). |
| 105 | `def build_splits(` | Définit la fonction `build_splits` : Cree les jeux normal_train/val/test et les pools d'attaques disjoints. |
| 106 | `df: pd.DataFrame,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 107 | `seed: int = 42,` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 108 | `caps: dict[str, int] ¦ None = None,` | Stocke le résultat de droite dans `caps`. |
| 109 | `) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 110 | `"""Cree les jeux normal_train/val/test et les pools d'attaques disjoints.` | Documentation : Cree les jeux normal_train/val/test et les pools d'attaques disjoints. — elle explique le but, pas une action. |
| 112 | `Les tailles maximales (caps) servent a la fois a la reproductibilite et au` | Documentation : Les tailles maximales (caps) servent a la fois a la reproductibilite et au — elle explique le but, pas une action. |
| 113 | `cout CPU des modeles (One-Class SVM, LOF). Le sous-echantillonnage est` | Documentation : cout CPU des modeles (One-Class SVM, LOF). Le sous-echantillonnage est — elle explique le but, pas une action. |
| 114 | `aleatoire et stratifie par famille.` | Documentation : aleatoire et stratifie par famille. — elle explique le but, pas une action. |
| 115 | `"""` | Délimite la documentation de la fonction ou du module. |
| 116 | `caps = caps or {}` | Stocke le résultat de droite dans `caps`. |
| 117 | `rng = np.random.default_rng(seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 118 | `report: dict[str, Any] = {"seed": seed, "caps": caps}` | Stocke le résultat de droite dans `report`. |
| 120 | `normal_idx = np.flatnonzero(df[LABEL_COL].to_numpy() == 0)` | Appelle `flatnonzero` : récupère les positions des éléments vrais. |
| 121 | `attack_idx = np.flatnonzero(df[LABEL_COL].to_numpy() == 1)` | Appelle `flatnonzero` : récupère les positions des éléments vrais. |
| 122 | `normal_parts = _stratified_split(normal_idx, {"train": 0.60, "val": 0.20, "test": 0.20}, rng)` | Appelle `_stratified_split` : Decoupage aleatoire stratifie par famille, sans recouvrement. |
| 123 | `for name, cap in (("train", caps.get("normal_train")), ("val", caps.get("normal_val")),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 124 | `("test", caps.get("normal_test"))):` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 125 | `if cap is not None and len(normal_parts[name]) > cap:` | Condition : le bloc indenté ne s'exécute que si `cap is not None and len(normal_parts[name]) > cap` est vrai. |
| 126 | `normal_parts[name] = rng.permutation(normal_parts[name])[:cap]` | Appelle `permutation` : mélange aléatoirement les indices (une seule fois). |
| 128 | `splits: dict[str, pd.DataFrame] = {}` | Stocke le résultat de droite dans `splits`, c'est-à-dire les six jeux de données (normal et attaques). |
| 129 | `for name, idx in normal_parts.items():` | Boucle : pour chaque élément de `normal_parts.items()`, place-le dans `name, idx` et exécute le bloc indenté. |
| 130 | `splits[f"normal_{name}"] = df.iloc[idx].reset_index(drop=True)` | Appelle `reset_index` : réinitialise la numérotation des lignes. |
| 132 | `# Attaques : 10 % reglage, 60 % test, 30 % pollution (stratifie par famille).` | Commentaire : Attaques : 10 % reglage, 60 % test, 30 % pollution (stratifie par famille) — il documente une intention. |
| 133 | `family_parts: dict[str, dict[str, np.ndarray]] = {}` | Stocke le résultat de droite dans `family_parts`. |
| 134 | `for family, group in df.loc[attack_idx].groupby(FAMILY_COL, sort=True):` | Boucle : pour chaque élément de `df.loc[attack_idx].groupby(FAMILY_COL, sort=True)`, place-le dans `family, group` et exécute le bloc indenté. |
| 135 | `idx = group.index.to_numpy()` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 136 | `parts = _stratified_split(idx, {"tuning": 0.10, "test": 0.60, "pollution": 0.30}, rng)` | Appelle `_stratified_split` : Decoupage aleatoire stratifie par famille, sans recouvrement. |
| 137 | `cap_test = caps.get("attack_test_per_family")` | Stocke le résultat de droite dans `cap_test`. |
| 138 | `if cap_test is not None and len(parts["test"]) > cap_test:` | Condition : le bloc indenté ne s'exécute que si `cap_test is not None and len(parts["test"]) > cap_test` est vrai. |
| 139 | `parts["test"] = rng.permutation(parts["test"])[:cap_test]` | Appelle `permutation` : mélange aléatoirement les indices (une seule fois). |
| 140 | `cap_tune = caps.get("attack_tuning_per_family")` | Stocke le résultat de droite dans `cap_tune`. |
| 141 | `if cap_tune is not None and len(parts["tuning"]) > cap_tune:` | Condition : le bloc indenté ne s'exécute que si `cap_tune is not None and len(parts["tuning"]) > cap_tune` est vrai. |
| 142 | `parts["tuning"] = rng.permutation(parts["tuning"])[:cap_tune]` | Appelle `permutation` : mélange aléatoirement les indices (une seule fois). |
| 143 | `family_parts[str(family)] = parts` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 145 | `for pool in ("test", "tuning", "pollution"):` | Boucle : pour chaque élément de `("test", "tuning", "pollution")`, place-le dans `pool` et exécute le bloc indenté. |
| 146 | `idx = np.concatenate([p[pool] for p in family_parts.values()])` | Stocke le résultat de droite dans `idx`. |
| 147 | `splits[f"attack_{pool}"] = df.iloc[idx].reset_index(drop=True)` | Appelle `reset_index` : réinitialise la numérotation des lignes. |
| 149 | `# Verifications d'etancheite par empreinte des lignes.` | Commentaire : Verifications d'etancheite par empreinte des lignes — il documente une intention. |
| 150 | `hashes = {name: set(hash_frame(part)) for name, part in splits.items()}` | Appelle `hash_frame` : Empreinte 64 bits de chaque ligne (apres nettoyage). |
| 151 | `overlaps = {}` | Stocke le résultat de droite dans `overlaps`. |
| 152 | `names = list(splits)` | Stocke le résultat de droite dans `names`. |
| 153 | `for i, a in enumerate(names):` | Boucle : pour chaque élément de `enumerate(names)`, place-le dans `i, a` et exécute le bloc indenté. |
| 154 | `for b in names[i + 1:]:` | Boucle : pour chaque élément de `names[i + 1:]`, place-le dans `b` et exécute le bloc indenté. |
| 155 | `common = hashes[a] & hashes[b]` | Stocke le résultat de droite dans `common`. |
| 156 | `if common:` | Condition : le bloc indenté ne s'exécute que si `common` est vrai. |
| 157 | `overlaps[f"{a}¦{b}"] = len(common)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 158 | `report["split_sizes"] = {k: int(len(v)) for k, v in splits.items()}` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 159 | `report["family_split_sizes"] = {` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 160 | `fam: {p: int(len(v[p])) for p in ("tuning", "test", "pollution")}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 161 | `for fam, v in family_parts.items()` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 162 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 163 | `report["hash_overlaps"] = overlaps` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 164 | `if overlaps:` | Condition : le bloc indenté ne s'exécute que si `overlaps` est vrai. |
| 165 | `raise RuntimeError(f"Fuite de donnees detectee entre splits : {overlaps}")` | Signale une erreur bloquante avec un message clair : le programme s'arrête. |
| 166 | `return splits, report` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (splits, report). |

\newpage

## Étape 4 — Préparer les variables sans fuite

Fichier : `src/preprocessing.py` — **120 lignes**.

**À quoi sert ce fichier :** Pretraitement anti-fuite : tout est ajuste sur le trafic NORMAL d'entrainement.

**Fonctions et classes définies ici :**

- `NormalOnlyPreprocessor` — log1p + normalisation robuste + one-hot, ajustes sur le normal uniquement.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Pretraitement anti-fuite : tout est ajuste sur le trafic NORMAL d'entrainement.` | Documentation : Pretraitement anti-fuite : tout est ajuste sur le trafic NORMAL d'entrainement. — elle explique le but, pas une action. |
| 3 | `References :` | Documentation : References : — elle explique le but, pas une action. |
| 4 | `- Feuilles de caracteristiques UNSW-NB15 :` | Documentation : - Feuilles de caracteristiques UNSW-NB15 : — elle explique le but, pas une action. |
| 5 | `https://research.unsw.edu.au/projects/unsw-nb15-dataset` | Documentation : https://research.unsw.edu.au/projects/unsw-nb15-dataset — elle explique le but, pas une action. |
| 6 | `- RobustScaler : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.RobustScaler.html` | Documentation : - RobustScaler : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.RobustScaler.html — elle explique le but, pas une action. |
| 7 | `- OneHotEncoder : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html` | Documentation : - OneHotEncoder : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html — elle explique le but, pas une action. |
| 8 | `"""` | Délimite la documentation de la fonction ou du module. |
| 10 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 12 | `import json` | Importe `json` : rend ses fonctions disponibles avec le préfixe `json`. |
| 13 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 14 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 16 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 17 | `import pandas as pd` | Importe `pandas` : rend ses fonctions disponibles avec le préfixe `pandas`. |
| 18 | `from scipy.stats import skew` | Importe skew depuis `scipy.stats` : on l'utilise directement, sans préfixe. |
| 19 | `from sklearn.preprocessing import OneHotEncoder` | Importe OneHotEncoder depuis `sklearn.preprocessing` : on l'utilise directement, sans préfixe. |
| 22 | `class NormalOnlyPreprocessor:` | Définit la classe `NormalOnlyPreprocessor` : log1p + normalisation robuste + one-hot, ajustes sur le normal uniquement. |
| 23 | `"""log1p + normalisation robuste + one-hot, ajustes sur le normal uniquement.` | Documentation : log1p + normalisation robuste + one-hot, ajustes sur le normal uniquement. — elle explique le but, pas une action. |
| 25 | `Les categories rares (< ''min_frequency'' occurrences dans le normal` | Documentation : Les categories rares (< ``min_frequency`` occurrences dans le normal — elle explique le but, pas une action. |
| 26 | `d'entrainement) sont regroupees en ''_RARE_'' ; les categories inconnues au` | Documentation : d'entrainement) sont regroupees en ``_RARE_`` ; les categories inconnues au — elle explique le but, pas une action. |
| 27 | `test sont traitees de la meme maniere (''handle_unknown='ignore''').` | Documentation : test sont traitees de la meme maniere (``handle_unknown='ignore'``). — elle explique le but, pas une action. |
| 28 | `"""` | Délimite la documentation de la fonction ou du module. |
| 30 | `def __init__(self, skew_threshold: float = 2.0, min_frequency: int = 10,` | Définit la fonction `__init__`. |
| 31 | `clip: float = 5.0) -> None:` | Stocke le résultat de droite dans `clip`. |
| 32 | `self.skew_threshold = skew_threshold` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 33 | `self.min_frequency = min_frequency` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 34 | `self.clip = clip` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 35 | `self.numeric_cols: list[str] = []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 36 | `self.categorical_cols: list[str] = []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 37 | `self.log_cols: list[str] = []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 38 | `self.medians: dict[str, float] = {}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 39 | `self.scales: dict[str, float] = {}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 40 | `self.kept_categories: dict[str, list[str]] = {}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 41 | `self.encoder: OneHotEncoder ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 42 | `self.n_features_in_: int = 0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 44 | `def fit(self, X: pd.DataFrame) -> "NormalOnlyPreprocessor":` | Définit la fonction `fit`. |
| 45 | `self.categorical_cols = [c for c in X.columns` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 46 | `if not pd.api.types.is_numeric_dtype(X[c])]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 47 | `self.numeric_cols = [c for c in X.columns if c not in self.categorical_cols]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 48 | `num = X[self.numeric_cols].astype(float)` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 49 | `self.log_cols = [c for c in self.numeric_cols` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 50 | `if np.nanmin(num[c].to_numpy()) >= 0` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 51 | `and abs(float(skew(num[c].to_numpy(), nan_policy="omit")))` | Appelle `abs` : valeur absolue. |
| 52 | `> self.skew_threshold]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 53 | `transformed = self._transform_numeric(X)` | Stocke le résultat de droite dans `transformed`. |
| 54 | `self.medians = {c: float(np.median(transformed[:, j]))` | Appelle `median` : médiane : résistante aux valeurs extrêmes. |
| 55 | `for j, c in enumerate(self.numeric_cols)}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 56 | `self.scales = {}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 57 | `for j, c in enumerate(self.numeric_cols):` | Boucle : pour chaque élément de `enumerate(self.numeric_cols)`, place-le dans `j, c` et exécute le bloc indenté. |
| 58 | `q25, q75 = np.percentile(transformed[:, j], [25, 75])` | Appelle `percentile` : calcule les quartiles pour une mise à l'échelle robuste. |
| 59 | `iqr = q75 - q25` | Stocke le résultat de droite dans `iqr`. |
| 60 | `self.scales[c] = float(iqr) if iqr > 1e-12 else 1.0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 62 | `mapped = pd.DataFrame(index=X.index)` | Stocke le résultat de droite dans `mapped`. |
| 63 | `for c in self.categorical_cols:` | Boucle : pour chaque élément de `self.categorical_cols`, place-le dans `c` et exécute le bloc indenté. |
| 64 | `values = X[c].astype(str)` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 65 | `counts = values.value_counts()` | Appelle `value_counts` : compte la fréquence de chaque modalité. |
| 66 | `kept = sorted(counts[counts >= self.min_frequency].index)` | Stocke le résultat de droite dans `kept`. |
| 67 | `self.kept_categories[c] = kept` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 68 | `mapped[c] = values.where(values.isin(kept), "_RARE_")` | Appelle `where` : remplace les valeurs selon une condition. |
| 69 | `self.encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 70 | `dtype=np.float32)` | Stocke le résultat de droite dans `dtype`. |
| 71 | `self.encoder.fit(mapped[self.categorical_cols])` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 72 | `self.n_features_in_ = X.shape[1]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 73 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 75 | `def _transform_numeric(self, X: pd.DataFrame) -> np.ndarray:` | Définit la fonction `_transform_numeric`. |
| 76 | `num = X[self.numeric_cols].astype(float).to_numpy()` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 77 | `for j, c in enumerate(self.numeric_cols):` | Boucle : pour chaque élément de `enumerate(self.numeric_cols)`, place-le dans `j, c` et exécute le bloc indenté. |
| 78 | `if c in self.log_cols:` | Condition : le bloc indenté ne s'exécute que si `c in self.log_cols` est vrai. |
| 79 | `num[:, j] = np.log1p(np.maximum(num[:, j], 0.0))` | Appelle `log1p` : remplace x par log(1+x) : comprime les grandes valeurs. |
| 80 | `return np.nan_to_num(num, nan=0.0, posinf=self.clip, neginf=-self.clip)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (np.nan_to_num(num, nan=0.0, posinf=self.clip, neginf=-self.clip)). |
| 82 | `def transform(self, X: pd.DataFrame) -> np.ndarray:` | Définit la fonction `transform`. |
| 83 | `if self.encoder is None:` | Condition : le bloc indenté ne s'exécute que si `self.encoder is None` est vrai. |
| 84 | `raise RuntimeError("Le preprocesseur doit d'abord etre ajuste (fit).")` | Signale une erreur bloquante avec un message clair : le programme s'arrête. |
| 85 | `num = self._transform_numeric(X)` | Stocke le résultat de droite dans `num`. |
| 86 | `for j, c in enumerate(self.numeric_cols):` | Boucle : pour chaque élément de `enumerate(self.numeric_cols)`, place-le dans `j, c` et exécute le bloc indenté. |
| 87 | `num[:, j] = (num[:, j] - self.medians[c]) / self.scales[c]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 88 | `num = np.clip(np.nan_to_num(num, nan=0.0, posinf=self.clip,` | Appelle `clip` : borne les valeurs entre deux limites. |
| 89 | `neginf=-self.clip), -self.clip, self.clip)` | Stocke le résultat de droite dans `neginf`. |
| 90 | `mapped = pd.DataFrame(index=X.index)` | Stocke le résultat de droite dans `mapped`. |
| 91 | `for c in self.categorical_cols:` | Boucle : pour chaque élément de `self.categorical_cols`, place-le dans `c` et exécute le bloc indenté. |
| 92 | `values = X[c].astype(str)` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 93 | `mapped[c] = values.where(values.isin(self.kept_categories[c]), "_RARE_")` | Appelle `where` : remplace les valeurs selon une condition. |
| 94 | `cat = self.encoder.transform(mapped[self.categorical_cols])` | Appelle `transform` : applique au nouveau jeu ce qui a été appris sur le train. |
| 95 | `return np.hstack([num, cat]).astype(np.float32)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (np.hstack([num, cat]).astype(np.float32)). |
| 97 | `def feature_names(self) -> list[str]:` | Définit la fonction `feature_names`. |
| 98 | `cat_names = []` | Stocke le résultat de droite dans `cat_names`. |
| 99 | `if self.encoder is not None:` | Condition : le bloc indenté ne s'exécute que si `self.encoder is not None` est vrai. |
| 100 | `cat_names = [f"{c}={v}" for c, cats in` | Stocke le résultat de droite dans `cat_names`. |
| 101 | `zip(self.categorical_cols, self.encoder.categories_)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 102 | `for v in cats]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 103 | `return self.numeric_cols + cat_names` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self.numeric_cols + cat_names). |
| 105 | `def to_dict(self) -> dict[str, Any]:` | Définit la fonction `to_dict`. |
| 106 | `return {` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({). |
| 107 | `"skew_threshold": self.skew_threshold,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 108 | `"min_frequency": self.min_frequency,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 109 | `"clip": self.clip,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 110 | `"numeric_cols": self.numeric_cols,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 111 | `"categorical_cols": self.categorical_cols,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 112 | `"log_cols": self.log_cols,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 113 | `"medians": self.medians,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 114 | `"scales": self.scales,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 115 | `"kept_categories": self.kept_categories,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 116 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 118 | `def save_metadata(self, path: str ¦ Path) -> None:` | Définit la fonction `save_metadata`. |
| 119 | `Path(path).write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False),` | Appelle `write_text` : écrit un fichier texte (tableau Markdown, synthèse). |
| 120 | `encoding="utf-8")` | Stocke le résultat de droite dans `encoding`. |

\newpage

## Étape 5 — Choisir les variables utiles

Fichier : `src/feature_selection.py` — **95 lignes**.

**À quoi sert ce fichier :** Selection de variables compatible avec le cadre « normal seulement ».

**Fonctions et classes définies ici :**

- `variance_correlation_select` — Filtre de variance puis elimination des paires trop correlees.
- `pca_2d` — Projection 2D ; ``fit_X`` permet d'ajuster la PCA sur le normal uniquement.
- `supervised_importance` — Importance RF : biaisee vers les attaques PRESENTES, donc non zero-day.
- `mutual_information_importance` — Information mutuelle (analyse seulement), calculee sur un sous-echantillon.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Selection de variables compatible avec le cadre « normal seulement ».` | Documentation : Selection de variables compatible avec le cadre « normal seulement ». — elle explique le but, pas une action. |
| 3 | `References :` | Documentation : References : — elle explique le but, pas une action. |
| 4 | `- RandomForestClassifier (importance utilisee UNIQUEMENT pour analyse) :` | Documentation : - RandomForestClassifier (importance utilisee UNIQUEMENT pour analyse) : — elle explique le but, pas une action. |
| 5 | `https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html` | Documentation : https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html — elle explique le but, pas une action. |
| 6 | `- mutual_info_classif :` | Documentation : - mutual_info_classif : — elle explique le but, pas une action. |
| 7 | `https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.mutual_info_classif.html` | Documentation : https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.mutual_info_classif.html — elle explique le but, pas une action. |
| 8 | `- PCA / t-SNE :` | Documentation : - PCA / t-SNE : — elle explique le but, pas une action. |
| 9 | `https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html` | Documentation : https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html — elle explique le but, pas une action. |
| 10 | `https://scikit-learn.org/stable/modules/generated/sklearn.manifold.TSNE.html` | Documentation : https://scikit-learn.org/stable/modules/generated/sklearn.manifold.TSNE.html — elle explique le but, pas une action. |
| 12 | `Avertissement methodologique : l'importance RandomForest et l'information` | Documentation : Avertissement methodologique : l'importance RandomForest et l'information — elle explique le but, pas une action. |
| 13 | `mutuelle utilisent les labels. Elles servent a l'analyse et a un benchmark` | Documentation : mutuelle utilisent les labels. Elles servent a l'analyse et a un benchmark — elle explique le but, pas une action. |
| 14 | `« optimiste », jamais au protocole zero-day principal : la selection retenue` | Documentation : « optimiste », jamais au protocole zero-day principal : la selection retenue — elle explique le but, pas une action. |
| 15 | `est calculee uniquement sur le trafic normal d'entrainement.` | Documentation : est calculee uniquement sur le trafic normal d'entrainement. — elle explique le but, pas une action. |
| 16 | `"""` | Délimite la documentation de la fonction ou du module. |
| 18 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 20 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 22 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 23 | `from sklearn.decomposition import PCA` | Importe PCA depuis `sklearn.decomposition` : on l'utilise directement, sans préfixe. |
| 24 | `from sklearn.ensemble import RandomForestClassifier` | Importe RandomForestClassifier depuis `sklearn.ensemble` : on l'utilise directement, sans préfixe. |
| 25 | `from sklearn.feature_selection import mutual_info_classif` | Importe mutual_info_classif depuis `sklearn.feature_selection` : on l'utilise directement, sans préfixe. |
| 26 | `from sklearn.manifold import TSNE` | Importe TSNE depuis `sklearn.manifold` : on l'utilise directement, sans préfixe. |
| 29 | `def variance_correlation_select(X: np.ndarray, names: list[str],` | Définit la fonction `variance_correlation_select` : Filtre de variance puis elimination des paires trop correlees. |
| 30 | `var_threshold: float = 1e-6,` | Stocke le résultat de droite dans `var_threshold`. |
| 31 | `corr_threshold: float = 0.95) -> tuple[np.ndarray, list[str], dict[str, Any]]:` | Stocke le résultat de droite dans `corr_threshold`. |
| 32 | `"""Filtre de variance puis elimination des paires trop correlees.` | Documentation : Filtre de variance puis elimination des paires trop correlees. — elle explique le but, pas une action. |
| 34 | `Toutes les statistiques sont calculees sur X = trafic normal d'entrainement.` | Documentation : Toutes les statistiques sont calculees sur X = trafic normal d'entrainement. — elle explique le but, pas une action. |
| 35 | `"""` | Délimite la documentation de la fonction ou du module. |
| 36 | `variances = np.nanvar(X, axis=0)` | Stocke le résultat de droite dans `variances`. |
| 37 | `keep = np.flatnonzero(variances > var_threshold)` | Appelle `flatnonzero` : récupère les positions des éléments vrais. |
| 38 | `dropped_var = [names[i] for i in range(len(names)) if i not in set(keep)]` | Stocke le résultat de droite dans `dropped_var`. |
| 39 | `sub = X[:, keep]` | Stocke le résultat de droite dans `sub`. |
| 40 | `corr = np.corrcoef(sub, rowvar=False)` | Appelle `corrcoef` : calcule la matrice de corrélation entre variables. |
| 41 | `corr = np.nan_to_num(corr, nan=0.0)` | Appelle `nan_to_num` : remplace NaN et infinis par des valeurs finies. |
| 42 | `order = list(np.argsort(-variances[keep]))` | Appelle `argsort` : classe les positions du plus grand au plus petit. |
| 43 | `removed: set[int] = set()` | Stocke le résultat de droite dans `removed`. |
| 44 | `for pos, i in enumerate(order):` | Boucle : pour chaque élément de `enumerate(order)`, place-le dans `pos, i` et exécute le bloc indenté. |
| 45 | `if i in removed:` | Condition : le bloc indenté ne s'exécute que si `i in removed` est vrai. |
| 46 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 47 | `for j in order[pos + 1:]:` | Boucle : pour chaque élément de `order[pos + 1:]`, place-le dans `j` et exécute le bloc indenté. |
| 48 | `if j in removed:` | Condition : le bloc indenté ne s'exécute que si `j in removed` est vrai. |
| 49 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 50 | `if abs(corr[i, j]) > corr_threshold:` | Condition : le bloc indenté ne s'exécute que si `abs(corr[i, j]) > corr_threshold` est vrai. |
| 51 | `removed.add(int(j))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 52 | `final_positions = [i for i in order if i not in removed]` | Stocke le résultat de droite dans `final_positions`. |
| 53 | `indices = keep[final_positions]` | Stocke le résultat de droite dans `indices`. |
| 54 | `selected_names = [names[i] for i in indices]` | Stocke le résultat de droite dans `selected_names`. |
| 55 | `report = {` | Stocke le résultat de droite dans `report`. |
| 56 | `"n_input": X.shape[1],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 57 | `"n_after_variance": len(keep),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 58 | `"n_final": len(indices),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 59 | `"dropped_constant": dropped_var,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 60 | `"dropped_correlated": [names[keep[i]] for i in sorted(removed)],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 61 | `"corr_threshold": corr_threshold,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 62 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 63 | `return indices, selected_names, report` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (indices, selected_names, report). |
| 66 | `def pca_2d(X: np.ndarray, seed: int = 42,` | Définit la fonction `pca_2d` : Projection 2D ; ``fit_X`` permet d'ajuster la PCA sur le normal uniquement. |
| 67 | `fit_X: np.ndarray ¦ None = None) -> tuple[np.ndarray, np.ndarray]:` | Stocke le résultat de droite dans `fit_X`. |
| 68 | `"""Projection 2D ; ''fit_X'' permet d'ajuster la PCA sur le normal uniquement."""` | Documentation : Projection 2D ; ``fit_X`` permet d'ajuster la PCA sur le normal uniquement. — elle explique le but, pas une action. |
| 69 | `pca = PCA(n_components=2, random_state=seed)` | Stocke le résultat de droite dans `pca`. |
| 70 | `pca.fit(fit_X if fit_X is not None else X)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 71 | `return pca.transform(X), pca.explained_variance_ratio_` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (pca.transform(X), pca.explained_variance_ratio_). |
| 74 | `def tsne_2d(X: np.ndarray, seed: int = 42, perplexity: float = 30.0) -> np.ndarray:` | Définit la fonction `tsne_2d`. |
| 75 | `return TSNE(n_components=2, perplexity=perplexity, init="pca",` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (TSNE(n_components=2, perplexity=perplexity, init="pca",). |
| 76 | `learning_rate="auto", random_state=seed).fit_transform(X)` | Appelle `fit_transform` : apprend puis applique immédiatement la transformation. |
| 79 | `def supervised_importance(X: np.ndarray, y: np.ndarray, names: list[str],` | Définit la fonction `supervised_importance` : Importance RF : biaisee vers les attaques PRESENTES, donc non zero-day. |
| 80 | `seed: int = 42, n_estimators: int = 150) -> np.ndarray:` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 81 | `"""Importance RF : biaisee vers les attaques PRESENTES, donc non zero-day."""` | Documentation : Importance RF : biaisee vers les attaques PRESENTES, donc non zero-day. — elle explique le but, pas une action. |
| 82 | `clf = RandomForestClassifier(n_estimators=n_estimators, max_depth=12,` | Stocke le résultat de droite dans `clf`. |
| 83 | `class_weight="balanced_subsample", n_jobs=-1,` | Stocke le résultat de droite dans `class_weight`. |
| 84 | `random_state=seed)` | Stocke le résultat de droite dans `random_state`. |
| 85 | `clf.fit(X, y)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 86 | `return clf.feature_importances_` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (clf.feature_importances_). |
| 89 | `def mutual_information_importance(X: np.ndarray, y: np.ndarray, seed: int = 42,` | Définit la fonction `mutual_information_importance` : Information mutuelle (analyse seulement), calculee sur un sous-echantillon. |
| 90 | `sample_size: int = 6000) -> np.ndarray:` | Stocke le résultat de droite dans `sample_size`. |
| 91 | `"""Information mutuelle (analyse seulement), calculee sur un sous-echantillon."""` | Documentation : Information mutuelle (analyse seulement), calculee sur un sous-echantillon. — elle explique le but, pas une action. |
| 92 | `rng = np.random.default_rng(seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 93 | `idx = rng.choice(len(X), size=min(sample_size, len(X)), replace=False)` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 94 | `return mutual_info_classif(X[idx], y[idx], discrete_features=False,` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (mutual_info_classif(X[idx], y[idx], discrete_features=False,). |
| 95 | `random_state=seed, n_neighbors=5)` | Stocke le résultat de droite dans `random_state`. |

\newpage

## Étape 6 — Les cinq détecteurs

Fichier : `src/models.py` — **245 lignes**.

**À quoi sert ce fichier :** Cinq detecteurs non supervises avec une interface commune.

**Fonctions et classes définies ici :**

- `BaseDetector` — Interface commune fit / score_samples.
- `IsolationForestDetector` — Score = -score_samples (score_samples est plus grand pour le normal).
- `OneClassSVMDetector` — Noyau RBF ; le score est l'oppose de decision_function.
- `LOFDetector` — LOF avec novelty=True (obligatoire pour scorer des flux nouveaux).
- `KMeansDetector` — Score = distance au centroide le plus proche, normalisee par le rayon du cluster.
- `AutoencoderDetector` — Autoencodeur dense symmetrique ; score = erreur de reconstruction MSE.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Cinq detecteurs non supervises avec une interface commune.` | Documentation : Cinq detecteurs non supervises avec une interface commune. — elle explique le but, pas une action. |
| 3 | `Convention : ''score_samples(X)'' renvoie un score CONTINU ou une valeur plus` | Documentation : Convention : ``score_samples(X)`` renvoie un score CONTINU ou une valeur plus — elle explique le but, pas une action. |
| 4 | `grande signifie « plus anomalie ». Cela permet de calculer PR-AUC / ROC-AUC et` | Documentation : grande signifie « plus anomalie ». Cela permet de calculer PR-AUC / ROC-AUC et — elle explique le but, pas une action. |
| 5 | `de choisir un seuil, independamment de la methode.` | Documentation : de choisir un seuil, independamment de la methode. — elle explique le but, pas une action. |
| 7 | `References :` | Documentation : References : — elle explique le but, pas une action. |
| 8 | `- Isolation Forest : https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html` | Documentation : - Isolation Forest : https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html — elle explique le but, pas une action. |
| 9 | `- One-Class SVM : https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html` | Documentation : - One-Class SVM : https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html — elle explique le but, pas une action. |
| 10 | `- LOF novelty : https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html` | Documentation : - LOF novelty : https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html — elle explique le but, pas une action. |
| 11 | `- KMeans : https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html` | Documentation : - KMeans : https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html — elle explique le but, pas une action. |
| 12 | `- Autoencodeur PyTorch : https://pytorch.org/docs/stable/generated/torch.nn.Module.html` | Documentation : - Autoencodeur PyTorch : https://pytorch.org/docs/stable/generated/torch.nn.Module.html — elle explique le but, pas une action. |
| 13 | `"""` | Délimite la documentation de la fonction ou du module. |
| 15 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 17 | `import copy` | Importe `copy` : rend ses fonctions disponibles avec le préfixe `copy`. |
| 18 | `import time` | Importe `time` : rend ses fonctions disponibles avec le préfixe `time`. |
| 19 | `from abc import ABC, abstractmethod` | Importe ABC, abstractmethod depuis `abc` : on l'utilise directement, sans préfixe. |
| 20 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 22 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 23 | `import torch` | Importe `torch` : rend ses fonctions disponibles avec le préfixe `torch`. |
| 24 | `from torch import nn` | Importe nn depuis `torch` : on l'utilise directement, sans préfixe. |
| 25 | `from torch.utils.data import DataLoader, TensorDataset` | Importe DataLoader, TensorDataset depuis `torch.utils.data` : on l'utilise directement, sans préfixe. |
| 26 | `from sklearn.cluster import KMeans` | Importe KMeans depuis `sklearn.cluster` : on l'utilise directement, sans préfixe. |
| 27 | `from sklearn.ensemble import IsolationForest` | Importe IsolationForest depuis `sklearn.ensemble` : on l'utilise directement, sans préfixe. |
| 28 | `from sklearn.neighbors import LocalOutlierFactor` | Importe LocalOutlierFactor depuis `sklearn.neighbors` : on l'utilise directement, sans préfixe. |
| 29 | `from sklearn.svm import OneClassSVM` | Importe OneClassSVM depuis `sklearn.svm` : on l'utilise directement, sans préfixe. |
| 32 | `class BaseDetector(ABC):` | Définit la classe `BaseDetector` : Interface commune fit / score_samples. |
| 33 | `"""Interface commune fit / score_samples."""` | Documentation : Interface commune fit / score_samples. — elle explique le but, pas une action. |
| 35 | `name = "base"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 37 | `def __init__(self, seed: int = 42) -> None:` | Définit la fonction `__init__`. |
| 38 | `self.seed = seed` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 39 | `self.fit_seconds = 0.0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 40 | `self.params: dict[str, Any] = {}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 42 | `@abstractmethod` | Décorateur `abstractmethod` : modifie le comportement de la fonction définie juste après. |
| 43 | `def fit(self, X: np.ndarray, X_val: np.ndarray ¦ None = None) -> "BaseDetector":` | Définit la fonction `fit`. |
| 44 | `...` | Corps volontairement vide : la classe ou la fonction sera définie plus loin. |
| 46 | `@abstractmethod` | Décorateur `abstractmethod` : modifie le comportement de la fonction définie juste après. |
| 47 | `def score_samples(self, X: np.ndarray) -> np.ndarray:` | Définit la fonction `score_samples`. |
| 48 | `...` | Corps volontairement vide : la classe ou la fonction sera définie plus loin. |
| 50 | `def timed_fit(self, X: np.ndarray, X_val: np.ndarray ¦ None = None) -> "BaseDetector":` | Définit la fonction `timed_fit`. |
| 51 | `t0 = time.perf_counter()` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 52 | `self.fit(X, X_val)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 53 | `self.fit_seconds = time.perf_counter() - t0` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 54 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 57 | `class IsolationForestDetector(BaseDetector):` | Définit la classe `IsolationForestDetector` : Score = -score_samples (score_samples est plus grand pour le normal). |
| 58 | `"""Score = -score_samples (score_samples est plus grand pour le normal)."""` | Documentation : Score = -score_samples (score_samples est plus grand pour le normal). — elle explique le but, pas une action. |
| 60 | `name = "isolation_forest"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 62 | `def __init__(self, n_estimators: int = 200, max_samples: int = 256,` | Définit la fonction `__init__`. |
| 63 | `seed: int = 42) -> None:` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 64 | `super().__init__(seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 65 | `self.params = {"n_estimators": n_estimators, "max_samples": max_samples}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 66 | `self.model: IsolationForest ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 68 | `def fit(self, X, X_val=None):` | Définit la fonction `fit`. |
| 69 | `self.model = IsolationForest(n_estimators=self.params["n_estimators"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 70 | `max_samples=self.params["max_samples"],` | Stocke le résultat de droite dans `max_samples`. |
| 71 | `n_jobs=-1, random_state=self.seed)` | Stocke le résultat de droite dans `n_jobs`. |
| 72 | `self.model.fit(X)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 73 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 75 | `def score_samples(self, X):` | Définit la fonction `score_samples`. |
| 76 | `return -self.model.score_samples(X)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (-self.model.score_samples(X)). |
| 79 | `class OneClassSVMDetector(BaseDetector):` | Définit la classe `OneClassSVMDetector` : Noyau RBF ; le score est l'oppose de decision_function. |
| 80 | `"""Noyau RBF ; le score est l'oppose de decision_function."""` | Documentation : Noyau RBF ; le score est l'oppose de decision_function. — elle explique le but, pas une action. |
| 82 | `name = "one_class_svm"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 84 | `def __init__(self, nu: float = 0.01, gamma: Any = "scale", seed: int = 42) -> None:` | Définit la fonction `__init__`. |
| 85 | `super().__init__(seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 86 | `self.params = {"nu": nu, "gamma": gamma, "kernel": "rbf"}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 87 | `self.model: OneClassSVM ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 89 | `def fit(self, X, X_val=None):` | Définit la fonction `fit`. |
| 90 | `self.model = OneClassSVM(nu=self.params["nu"], gamma=self.params["gamma"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 91 | `kernel="rbf")` | Stocke le résultat de droite dans `kernel`. |
| 92 | `self.model.fit(X)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 93 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 95 | `def score_samples(self, X):` | Définit la fonction `score_samples`. |
| 96 | `return -self.model.decision_function(X)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (-self.model.decision_function(X)). |
| 99 | `class LOFDetector(BaseDetector):` | Définit la classe `LOFDetector` : LOF avec novelty=True (obligatoire pour scorer des flux nouveaux). |
| 100 | `"""LOF avec novelty=True (obligatoire pour scorer des flux nouveaux)."""` | Documentation : LOF avec novelty=True (obligatoire pour scorer des flux nouveaux). — elle explique le but, pas une action. |
| 102 | `name = "lof"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 104 | `def __init__(self, n_neighbors: int = 20, seed: int = 42) -> None:` | Définit la fonction `__init__`. |
| 105 | `super().__init__(seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 106 | `self.params = {"n_neighbors": n_neighbors, "novelty": True}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 107 | `self.model: LocalOutlierFactor ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 109 | `def fit(self, X, X_val=None):` | Définit la fonction `fit`. |
| 110 | `self.model = LocalOutlierFactor(n_neighbors=self.params["n_neighbors"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 111 | `novelty=True, n_jobs=-1)` | Stocke le résultat de droite dans `novelty`. |
| 112 | `self.model.fit(X)` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 113 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 115 | `def score_samples(self, X):` | Définit la fonction `score_samples`. |
| 116 | `# score_samples = -negative_outlier_factor : grand = normal.` | Commentaire : score_samples = -negative_outlier_factor : grand = normal — il documente une intention. |
| 117 | `return -self.model.score_samples(X)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (-self.model.score_samples(X)). |
| 120 | `class KMeansDetector(BaseDetector):` | Définit la classe `KMeansDetector` : Score = distance au centroide le plus proche, normalisee par le rayon du cluster. |
| 121 | `"""Score = distance au centroide le plus proche, normalisee par le rayon du cluster."""` | Documentation : Score = distance au centroide le plus proche, normalisee par le rayon du cluster. — elle explique le but, pas une action. |
| 123 | `name = "kmeans"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 125 | `def __init__(self, n_clusters: int = 8, normalize: bool = True, seed: int = 42) -> None:` | Définit la fonction `__init__`. |
| 126 | `super().__init__(seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 127 | `self.params = {"n_clusters": n_clusters, "n_init": 10,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 128 | `"radius_normalized": normalize}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 129 | `self.normalize = normalize` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 130 | `self.model: KMeans ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 131 | `self.radii: np.ndarray ¦ None = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 133 | `def fit(self, X, X_val=None):` | Définit la fonction `fit`. |
| 134 | `self.model = KMeans(n_clusters=self.params["n_clusters"], n_init=10,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 135 | `random_state=self.seed)` | Stocke le résultat de droite dans `random_state`. |
| 136 | `labels = self.model.fit_predict(X)` | Stocke le résultat de droite dans `labels`. |
| 137 | `dists = np.linalg.norm(X - self.model.cluster_centers_[labels], axis=1)` | Stocke le résultat de droite dans `dists`. |
| 138 | `self.radii = np.array([` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 139 | `np.median(dists[labels == k]) if np.any(labels == k) else 1.0` | Appelle `median` : médiane : résistante aux valeurs extrêmes. |
| 140 | `for k in range(self.params["n_clusters"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 141 | `])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 142 | `self.radii = np.maximum(self.radii, 1e-6)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 143 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 145 | `def score_samples(self, X):` | Définit la fonction `score_samples`. |
| 146 | `dists = self.model.transform(X)` | Appelle `transform` : applique au nouveau jeu ce qui a été appris sur le train. |
| 147 | `nearest = np.argmin(dists, axis=1)` | Stocke le résultat de droite dans `nearest`. |
| 148 | `d = dists[np.arange(len(X)), nearest]` | Stocke le résultat de droite dans `d`. |
| 149 | `return d / self.radii[nearest] if self.normalize else d` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (d / self.radii[nearest] if self.normalize else d). |
| 152 | `class AutoencoderDetector(BaseDetector):` | Définit la classe `AutoencoderDetector` : Autoencodeur dense symmetrique ; score = erreur de reconstruction MSE. |
| 153 | `"""Autoencodeur dense symmetrique ; score = erreur de reconstruction MSE.` | Documentation : Autoencodeur dense symmetrique ; score = erreur de reconstruction MSE. — elle explique le but, pas une action. |
| 155 | `Architecture par defaut : d -> 64 -> 32 -> 16 -> 32 -> 64 -> d, ReLU,` | Documentation : Architecture par defaut : d -> 64 -> 32 -> 16 -> 32 -> 64 -> d, ReLU, — elle explique le but, pas une action. |
| 156 | `perte MSE, early stopping sur la validation NORMALE. La variante avec` | Documentation : perte MSE, early stopping sur la validation NORMALE. La variante avec — elle explique le but, pas une action. |
| 157 | `dropout est etudiee comme ablation dans les experiences.` | Documentation : dropout est etudiee comme ablation dans les experiences. — elle explique le but, pas une action. |
| 158 | `"""` | Délimite la documentation de la fonction ou du module. |
| 160 | `name = "autoencoder"` | Stocke le résultat de droite dans `name`, c'est-à-dire le nom lisible du modèle. |
| 162 | `def __init__(self, input_dim: int, hidden: tuple[int, ...] = (64, 32, 16),` | Définit la fonction `__init__`. |
| 163 | `epochs: int = 40, batch_size: int = 512, lr: float = 1e-3,` | Stocke le résultat de droite dans `epochs`. |
| 164 | `dropout: float = 0.0, weight_decay: float = 1e-6,` | Stocke le résultat de droite dans `dropout`. |
| 165 | `clip: float = 5.0, patience: int = 5, seed: int = 42) -> None:` | Stocke le résultat de droite dans `clip`. |
| 166 | `super().__init__(seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 167 | `self.params = {"input_dim": input_dim, "hidden": hidden, "epochs": epochs,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 168 | `"batch_size": batch_size, "lr": lr, "dropout": dropout,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 169 | `"weight_decay": weight_decay, "clip": clip,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 170 | `"patience": patience}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 171 | `self.net = None` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 172 | `self.history: list[float] = []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 173 | `self.epochs_run = 0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 175 | `def _build(self):` | Définit la fonction `_build`. |
| 176 | `dims = [self.params["input_dim"]] + list(self.params["hidden"])` | Stocke le résultat de droite dans `dims`. |
| 177 | `modules: list[Any] = []` | Stocke le résultat de droite dans `modules`. |
| 178 | `for i in range(len(dims) - 1):` | Boucle : pour chaque élément de `range(len(dims) - 1)`, place-le dans `i` et exécute le bloc indenté. |
| 179 | `modules += [nn.Linear(dims[i], dims[i + 1]), nn.ReLU()]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 180 | `if self.params["dropout"] > 0:` | Condition : le bloc indenté ne s'exécute que si `self.params["dropout"] > 0` est vrai. |
| 181 | `modules.append(nn.Dropout(self.params["dropout"]))` | Appelle `append` : ajoute un élément à une liste. |
| 182 | `for i in reversed(range(len(dims) - 1)):` | Boucle : pour chaque élément de `reversed(range(len(dims) - 1))`, place-le dans `i` et exécute le bloc indenté. |
| 183 | `modules += [nn.Linear(dims[i + 1], dims[i]),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 184 | `nn.ReLU() if i > 0 else nn.Identity()]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 185 | `return nn.Sequential(*modules)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (nn.Sequential(*modules)). |
| 187 | `def fit(self, X, X_val=None):` | Définit la fonction `fit`. |
| 188 | `# Petit MLP dense : 1 thread est nettement plus rapide que 4 sur ce cas` | Commentaire : Petit MLP dense : 1 thread est nettement plus rapide que 4 sur ce cas — il documente une intention. |
| 189 | `# (overhead de parallelisation superieur au gain, mesure sur la machine cible).` | Commentaire : (overhead de parallelisation superieur au gain, mesure sur la machine cible) — il documente une intention. |
| 190 | `torch.set_num_threads(1)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 191 | `torch.manual_seed(self.seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 192 | `np.random.seed(self.seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 193 | `self.net = self._build()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 194 | `Xt = torch.from_numpy(np.clip(np.asarray(X, dtype=np.float32),` | Appelle `clip` : borne les valeurs entre deux limites. |
| 195 | `-self.params["clip"], self.params["clip"]))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 196 | `loader = DataLoader(TensorDataset(Xt, Xt),` | Stocke le résultat de droite dans `loader`. |
| 197 | `batch_size=self.params["batch_size"], shuffle=True,` | Stocke le résultat de droite dans `batch_size`. |
| 198 | `generator=torch.Generator().manual_seed(self.seed))` | Stocke le résultat de droite dans `generator`. |
| 199 | `Xv = None` | Stocke le résultat de droite dans `Xv`. |
| 200 | `if X_val is not None:` | Condition : le bloc indenté ne s'exécute que si `X_val is not None` est vrai. |
| 201 | `Xv = torch.from_numpy(np.clip(np.asarray(X_val, dtype=np.float32),` | Appelle `clip` : borne les valeurs entre deux limites. |
| 202 | `-self.params["clip"], self.params["clip"]))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 203 | `optimizer = torch.optim.Adam(self.net.parameters(), lr=self.params["lr"],` | Stocke le résultat de droite dans `optimizer`. |
| 204 | `weight_decay=self.params["weight_decay"])` | Stocke le résultat de droite dans `weight_decay`. |
| 205 | `best, best_state, bad = float("inf"), None, 0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 206 | `self.history = []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 207 | `for epoch in range(self.params["epochs"]):` | Boucle : pour chaque élément de `range(self.params["epochs"])`, place-le dans `epoch` et exécute le bloc indenté. |
| 208 | `self.net.train()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 209 | `total = 0.0` | Stocke le résultat de droite dans `total`. |
| 210 | `for xb, _ in loader:` | Boucle : pour chaque élément de `loader`, place-le dans `xb, _` et exécute le bloc indenté. |
| 211 | `recon = self.net(xb)` | Stocke le résultat de droite dans `recon`. |
| 212 | `loss = ((recon - xb) ** 2).mean()` | Appelle `mean` : moyenne des valeurs. |
| 213 | `optimizer.zero_grad()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 214 | `loss.backward()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 215 | `optimizer.step()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 216 | `total += float(loss.detach()) * len(xb)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 217 | `train_loss = total / len(Xt)` | Stocke le résultat de droite dans `train_loss`. |
| 218 | `val_loss = self._mse_torch(Xv) if Xv is not None else train_loss` | Stocke le résultat de droite dans `val_loss`. |
| 219 | `self.history.append(float(val_loss))` | Appelle `append` : ajoute un élément à une liste. |
| 220 | `if val_loss < best - 1e-7:` | Condition : le bloc indenté ne s'exécute que si `val_loss < best - 1e-7` est vrai. |
| 221 | `best, best_state, bad = val_loss, copy.deepcopy(self.net.state_dict()), 0` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 222 | `else:` | Cas par défaut : exécuté quand aucune condition précédente n'était vraie. |
| 223 | `bad += 1` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 224 | `if bad >= self.params["patience"]:` | Condition : le bloc indenté ne s'exécute que si `bad >= self.params["patience"]` est vrai. |
| 225 | `break` | Sort de la boucle en cours dès que la condition est remplie. |
| 226 | `if best_state is not None:` | Condition : le bloc indenté ne s'exécute que si `best_state is not None` est vrai. |
| 227 | `self.net.load_state_dict(best_state)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 228 | `self.epochs_run = len(self.history)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 229 | `return self` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (self). |
| 231 | `def _mse_torch(self, Xt):` | Définit la fonction `_mse_torch`. |
| 232 | `self.net.eval()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 233 | `with torch.no_grad():` | Gestion propre d'une ressource (`torch.no_grad()`) : elle sera fermée automatiquement. |
| 234 | `return float(((self.net(Xt) - Xt) ** 2).mean())` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (float(((self.net(Xt) - Xt) ** 2).mean())). |
| 236 | `def score_samples(self, X):` | Définit la fonction `score_samples`. |
| 237 | `self.net.eval()` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 238 | `Xt = torch.from_numpy(np.clip(np.asarray(X, dtype=np.float32),` | Appelle `clip` : borne les valeurs entre deux limites. |
| 239 | `-self.params["clip"], self.params["clip"]))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 240 | `out = []` | Stocke le résultat de droite dans `out`, c'est-à-dire le dictionnaire de résultats renvoyé. |
| 241 | `with torch.no_grad():` | Gestion propre d'une ressource (`torch.no_grad()`) : elle sera fermée automatiquement. |
| 242 | `for start in range(0, len(Xt), 4096):` | Boucle : pour chaque élément de `range(0, len(Xt), 4096)`, place-le dans `start` et exécute le bloc indenté. |
| 243 | `xb = Xt[start:start + 4096]` | Stocke le résultat de droite dans `xb`. |
| 244 | `out.append(((self.net(xb) - xb) ** 2).mean(dim=1).numpy())` | Appelle `append` : ajoute un élément à une liste. |
| 245 | `return np.concatenate(out).astype(np.float64)` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (np.concatenate(out).astype(np.float64)). |

\newpage

## Étape 7 — Choisir le seuil de décision

Fichier : `src/thresholding.py` — **80 lignes**.

**À quoi sert ce fichier :** Quatre strategies de choix du seuil d'anomalie (point de vigilance n°1).

**Fonctions et classes définies ici :**

- `percentile_threshold` — q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte).
- `f1_optimal_threshold` — Seuil maximisant F1 sur un jeu de validation contenant des attaques.
- `select_thresholds` — Renvoie les seuils des 4 strategies (plusieurs percentiles).
- `threshold_drift` — FPR reelle sur la validation et sur le test pour chaque seuil.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Quatre strategies de choix du seuil d'anomalie (point de vigilance n°1).` | Documentation : Quatre strategies de choix du seuil d'anomalie (point de vigilance n°1). — elle explique le but, pas une action. |
| 3 | `References :` | Documentation : References : — elle explique le but, pas une action. |
| 4 | `- Precision/recall et courbes ROC/PR :` | Documentation : - Precision/recall et courbes ROC/PR : — elle explique le but, pas une action. |
| 5 | `https://scikit-learn.org/stable/modules/model_evaluation.html` | Documentation : https://scikit-learn.org/stable/modules/model_evaluation.html — elle explique le but, pas une action. |
| 6 | `- Estimateur MAD : https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_abs_deviation.html` | Documentation : - Estimateur MAD : https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_abs_deviation.html — elle explique le but, pas une action. |
| 8 | `Rappel : seuil = quantile des scores sur la validation NORMALE pour les` | Documentation : Rappel : seuil = quantile des scores sur la validation NORMALE pour les — elle explique le but, pas une action. |
| 9 | `strategies 1/3/4. La strategie 2 (F1-max) utilise un petit jeu d'attaques de` | Documentation : strategies 1/3/4. La strategie 2 (F1-max) utilise un petit jeu d'attaques de — elle explique le but, pas une action. |
| 10 | `reglage ; elle est volontairement optimiste en zero-day et presentee comme tel.` | Documentation : reglage ; elle est volontairement optimiste en zero-day et presentee comme tel. — elle explique le but, pas une action. |
| 11 | `"""` | Délimite la documentation de la fonction ou du module. |
| 13 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 15 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 17 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 18 | `from sklearn.metrics import precision_recall_curve, roc_curve` | Importe precision_recall_curve, roc_curve depuis `sklearn.metrics` : on l'utilise directement, sans préfixe. |
| 21 | `def percentile_threshold(scores_normal: np.ndarray, q: float) -> float:` | Définit la fonction `percentile_threshold` : q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte). |
| 22 | `"""q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte)."""` | Documentation : q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte). — elle explique le but, pas une action. |
| 23 | `return float(np.quantile(scores_normal, q / 100.0))` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (float(np.quantile(scores_normal, q / 100.0))). |
| 26 | `def fpr_target_threshold(scores_normal: np.ndarray, target_fpr: float) -> float:` | Définit la fonction `fpr_target_threshold`. |
| 27 | `return float(np.quantile(scores_normal, 1.0 - target_fpr))` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (float(np.quantile(scores_normal, 1.0 - target_fpr))). |
| 30 | `def mad_threshold(scores_normal: np.ndarray, k: float = 3.0) -> float:` | Définit la fonction `mad_threshold`. |
| 31 | `med = float(np.median(scores_normal))` | Appelle `median` : médiane : résistante aux valeurs extrêmes. |
| 32 | `mad = float(np.median(np.abs(scores_normal - med)))` | Appelle `median` : médiane : résistante aux valeurs extrêmes. |
| 33 | `return med + k * 1.4826 * mad` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (med + k * 1.4826 * mad). |
| 36 | `def f1_optimal_threshold(scores: np.ndarray, y_true: np.ndarray,` | Définit la fonction `f1_optimal_threshold` : Seuil maximisant F1 sur un jeu de validation contenant des attaques. |
| 37 | `n_candidates: int = 300) -> float:` | Stocke le résultat de droite dans `n_candidates`. |
| 38 | `"""Seuil maximisant F1 sur un jeu de validation contenant des attaques.` | Documentation : Seuil maximisant F1 sur un jeu de validation contenant des attaques. — elle explique le but, pas une action. |
| 40 | `En cas d'egalite, le seuil le plus eleve est choisi (moins de faux positifs).` | Documentation : En cas d'egalite, le seuil le plus eleve est choisi (moins de faux positifs). — elle explique le but, pas une action. |
| 41 | `"""` | Délimite la documentation de la fonction ou du module. |
| 42 | `precision, recall, thresholds = precision_recall_curve(y_true, scores)` | Appelle `precision_recall_curve` : calcule la courbe précision/rappel pour tous les seuils. |
| 43 | `denom = precision[:-1] + recall[:-1]` | Stocke le résultat de droite dans `denom`. |
| 44 | `f1 = np.divide(2 * precision[:-1] * recall[:-1], denom,` | Stocke le résultat de droite dans `f1`. |
| 45 | `out=np.zeros_like(denom), where=denom > 0)` | Stocke le résultat de droite dans `out`, c'est-à-dire le dictionnaire de résultats renvoyé. |
| 46 | `best = np.flatnonzero(np.isclose(f1, f1.max()))` | Appelle `flatnonzero` : récupère les positions des éléments vrais. |
| 47 | `# precision_recall_curve trie les seuils par ordre croissant : le dernier` | Commentaire : precision_recall_curve trie les seuils par ordre croissant : le dernier — il documente une intention. |
| 48 | `# argmax donne le seuil le plus eleve, donc le moins de faux positifs.` | Commentaire : argmax donne le seuil le plus eleve, donc le moins de faux positifs — il documente une intention. |
| 49 | `return float(thresholds[best[-1]])` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (float(thresholds[best[-1]])). |
| 52 | `def select_thresholds(scores_val_normal: np.ndarray,` | Définit la fonction `select_thresholds` : Renvoie les seuils des 4 strategies (plusieurs percentiles). |
| 53 | `scores_val_attacks: np.ndarray ¦ None = None,` | Stocke le résultat de droite dans `scores_val_attacks`. |
| 54 | `attacker_labels: np.ndarray ¦ None = None) -> dict[str, float]:` | Stocke le résultat de droite dans `attacker_labels`. |
| 55 | `"""Renvoie les seuils des 4 strategies (plusieurs percentiles)."""` | Documentation : Renvoie les seuils des 4 strategies (plusieurs percentiles). — elle explique le but, pas une action. |
| 56 | `thresholds = {` | Stocke le résultat de droite dans `thresholds`, c'est-à-dire les seuils des quatre stratégies. |
| 57 | `"p95": percentile_threshold(scores_val_normal, 95.0),` | Appelle `percentile_threshold` : q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte). |
| 58 | `"p99": percentile_threshold(scores_val_normal, 99.0),` | Appelle `percentile_threshold` : q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte). |
| 59 | `"p99.9": percentile_threshold(scores_val_normal, 99.9),` | Appelle `percentile_threshold` : q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte). |
| 60 | `"fpr_1pct": fpr_target_threshold(scores_val_normal, 0.01),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 61 | `"fpr_0.1pct": fpr_target_threshold(scores_val_normal, 0.001),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 62 | `"mad3": mad_threshold(scores_val_normal, 3.0),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 63 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 64 | `if scores_val_attacks is not None and attacker_labels is not None:` | Condition : le bloc indenté ne s'exécute que si `scores_val_attacks is not None and attacker_labels is not None` est vrai. |
| 65 | `scores = np.concatenate([scores_val_normal, scores_val_attacks])` | Stocke le résultat de droite dans `scores`. |
| 66 | `y = np.concatenate([np.zeros(len(scores_val_normal), dtype=int), attacker_labels])` | Appelle `zeros` : crée un tableau de zères. |
| 67 | `thresholds["f1_max"] = f1_optimal_threshold(scores, y)` | Appelle `f1_optimal_threshold` : Seuil maximisant F1 sur un jeu de validation contenant des attaques. |
| 68 | `return thresholds` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (thresholds). |
| 71 | `def threshold_drift(thresholds: dict[str, float], scores_val_normal: np.ndarray,` | Définit la fonction `threshold_drift` : FPR reelle sur la validation et sur le test pour chaque seuil. |
| 72 | `scores_test_normal: np.ndarray) -> dict[str, dict[str, float]]:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 73 | `"""FPR reelle sur la validation et sur le test pour chaque seuil."""` | Documentation : FPR reelle sur la validation et sur le test pour chaque seuil. — elle explique le but, pas une action. |
| 74 | `out = {}` | Stocke le résultat de droite dans `out`, c'est-à-dire le dictionnaire de résultats renvoyé. |
| 75 | `for name, thr in thresholds.items():` | Boucle : pour chaque élément de `thresholds.items()`, place-le dans `name, thr` et exécute le bloc indenté. |
| 76 | `fpr_val = float(np.mean(scores_val_normal >= thr))` | Appelle `mean` : moyenne des valeurs. |
| 77 | `fpr_test = float(np.mean(scores_test_normal >= thr))` | Appelle `mean` : moyenne des valeurs. |
| 78 | `out[name] = {"threshold": thr, "fpr_val": fpr_val, "fpr_test": fpr_test,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 79 | `"drift": fpr_test - fpr_val}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 80 | `return out` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (out). |

\newpage

## Étape 8 — Mesurer la qualité et le coût

Fichier : `src/evaluation.py` — **114 lignes**.

**À quoi sert ce fichier :** Metriques orientees securite et cout operationnel des faux positifs.

**Fonctions et classes définies ici :**

- `measure_inference_time` — Temps d'inférence sur le meme materiel ; on garde le meilleur tirage.
- `bootstrap_ci` — Intervalles de confiance bootstrap percentile (niveau 95 %).
- `paired_bootstrap_diff` — IC 95 % de la difference (A - B) pour un meme echantillon bootstrap.
- `operational_cost` — Exemple chiffre : volume d'alertes fausses et charge SOC theorique.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Metriques orientees securite et cout operationnel des faux positifs.` | Documentation : Metriques orientees securite et cout operationnel des faux positifs. — elle explique le but, pas une action. |
| 3 | `References :` | Documentation : References : — elle explique le but, pas une action. |
| 4 | `- https://scikit-learn.org/stable/modules/model_evaluation.html` | Documentation : - https://scikit-learn.org/stable/modules/model_evaluation.html — elle explique le but, pas une action. |
| 5 | `- average_precision_score (PR-AUC) :` | Documentation : - average_precision_score (PR-AUC) : — elle explique le but, pas une action. |
| 6 | `https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html` | Documentation : https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html — elle explique le but, pas une action. |
| 7 | `"""` | Délimite la documentation de la fonction ou du module. |
| 9 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 11 | `import time` | Importe `time` : rend ses fonctions disponibles avec le préfixe `time`. |
| 12 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 14 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 15 | `from sklearn.metrics import (accuracy_score, average_precision_score,` | Importe (accuracy_score, average_precision_score, depuis `sklearn.metrics` : on l'utilise directement, sans préfixe. |
| 16 | `confusion_matrix, f1_score, precision_score,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 17 | `recall_score, roc_auc_score)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 20 | `def binary_metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, Any]:` | Définit la fonction `binary_metrics`. |
| 21 | `pred = (scores >= threshold).astype(int)` | Appelle `astype` : convertit le type des valeurs (texte, flottant, entier…). |
| 22 | `tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()` | Appelle `confusion_matrix` : compte TP, FP, TN, FN. |
| 23 | `return {` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({). |
| 24 | `"threshold": float(threshold),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 25 | `"precision": float(precision_score(y_true, pred, zero_division=0)),` | Appelle `precision_score` : part des alertes qui sont de vraies attaques. |
| 26 | `"recall": float(recall_score(y_true, pred, zero_division=0)),` | Appelle `recall_score` : part des attaques réellement détectées. |
| 27 | `"f1": float(f1_score(y_true, pred, zero_division=0)),` | Appelle `f1_score` : moyenne harmonique précision / rappel. |
| 28 | `"accuracy": float(accuracy_score(y_true, pred)),` | Appelle `accuracy_score` : part des flux bien classés (trompeuse ici). |
| 29 | `"pr_auc": float(average_precision_score(y_true, scores)),` | Appelle `average_precision_score` : PR-AUC : aire sous la courbe précision-rappel. |
| 30 | `"roc_auc": float(roc_auc_score(y_true, scores)),` | Appelle `roc_auc_score` : qualité du classement normal / attaque (indépendante du seuil). |
| 31 | `"fpr": float(fp / (fp + tn)) if (fp + tn) else 0.0,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 32 | `"fnr": float(fn / (fn + tp)) if (fn + tp) else 0.0,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 33 | `"tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 34 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 37 | `def threshold_free_scores(y_true: np.ndarray, scores: np.ndarray) -> dict[str, float]:` | Définit la fonction `threshold_free_scores`. |
| 38 | `return {` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({). |
| 39 | `"pr_auc": float(average_precision_score(y_true, scores)),` | Appelle `average_precision_score` : PR-AUC : aire sous la courbe précision-rappel. |
| 40 | `"roc_auc": float(roc_auc_score(y_true, scores)),` | Appelle `roc_auc_score` : qualité du classement normal / attaque (indépendante du seuil). |
| 41 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 44 | `def measure_inference_time(detector, X: np.ndarray, repeats: int = 3) -> dict[str, float]:` | Définit la fonction `measure_inference_time` : Temps d'inférence sur le meme materiel ; on garde le meilleur tirage. |
| 45 | `"""Temps d'inférence sur le meme materiel ; on garde le meilleur tirage."""` | Documentation : Temps d'inférence sur le meme materiel ; on garde le meilleur tirage. — elle explique le but, pas une action. |
| 46 | `detector.score_samples(X[:64])  # mise en chauffe` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 47 | `elapsed = []` | Stocke le résultat de droite dans `elapsed`. |
| 48 | `for _ in range(repeats):` | Boucle : pour chaque élément de `range(repeats)`, place-le dans `_` et exécute le bloc indenté. |
| 49 | `t0 = time.perf_counter()` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 50 | `detector.score_samples(X)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 51 | `elapsed.append(time.perf_counter() - t0)` | Appelle `append` : ajoute un élément à une liste. |
| 52 | `best = min(elapsed)` | Stocke le résultat de droite dans `best`. |
| 53 | `return {"ms_per_flow": 1000.0 * best / len(X),` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({"ms_per_flow": 1000.0 * best / len(X),). |
| 54 | `"flows_per_second": len(X) / best,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 55 | `"n_flows_timed": int(len(X))}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 58 | `def bootstrap_ci(y_true: np.ndarray, scores: np.ndarray, threshold: float,` | Définit la fonction `bootstrap_ci` : Intervalles de confiance bootstrap percentile (niveau 95 %). |
| 59 | `n_boot: int = 200, seed: int = 42,` | Stocke le résultat de droite dans `n_boot`. |
| 60 | `metrics: tuple[str, ...] = ("f1", "precision", "recall", "pr_auc")) -> dict[str, Any]:` | Stocke le résultat de droite dans `metrics`. |
| 61 | `"""Intervalles de confiance bootstrap percentile (niveau 95 %)."""` | Documentation : Intervalles de confiance bootstrap percentile (niveau 95 %). — elle explique le but, pas une action. |
| 62 | `rng = np.random.default_rng(seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 63 | `y_true = np.asarray(y_true)` | Stocke le résultat de droite dans `y_true`. |
| 64 | `scores = np.asarray(scores)` | Stocke le résultat de droite dans `scores`. |
| 65 | `samples: dict[str, list[float]] = {m: [] for m in metrics}` | Stocke le résultat de droite dans `samples`. |
| 66 | `n = len(y_true)` | Stocke le résultat de droite dans `n`. |
| 67 | `for _ in range(n_boot):` | Boucle : pour chaque élément de `range(n_boot)`, place-le dans `_` et exécute le bloc indenté. |
| 68 | `idx = rng.integers(0, n, size=n)` | Stocke le résultat de droite dans `idx`. |
| 69 | `yb, sb = y_true[idx], scores[idx]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 70 | `if len(np.unique(yb)) < 2:` | Condition : le bloc indenté ne s'exécute que si `len(np.unique(yb)) < 2` est vrai. |
| 71 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 72 | `m = binary_metrics(yb, sb, threshold)` | Stocke le résultat de droite dans `m`. |
| 73 | `for key in metrics:` | Boucle : pour chaque élément de `metrics`, place-le dans `key` et exécute le bloc indenté. |
| 74 | `samples[key].append(m[key])` | Appelle `append` : ajoute un élément à une liste. |
| 75 | `out: dict[str, Any] = {"n_boot": n_boot, "n_valid": len(samples[metrics[0]])}` | Stocke le résultat de droite dans `out`, c'est-à-dire le dictionnaire de résultats renvoyé. |
| 76 | `for key in metrics:` | Boucle : pour chaque élément de `metrics`, place-le dans `key` et exécute le bloc indenté. |
| 77 | `vals = samples[key]` | Stocke le résultat de droite dans `vals`. |
| 78 | `out[key] = {"mean": float(np.mean(vals)) if vals else None,` | Appelle `mean` : moyenne des valeurs. |
| 79 | `"lo": float(np.quantile(vals, 0.025)) if vals else None,` | Appelle `quantile` : calcule un percentile des scores (ex. 99 = seuil p99). |
| 80 | `"hi": float(np.quantile(vals, 0.975)) if vals else None}` | Appelle `quantile` : calcule un percentile des scores (ex. 99 = seuil p99). |
| 81 | `return out` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (out). |
| 84 | `def paired_bootstrap_diff(y_true: np.ndarray, scores_a: np.ndarray,` | Définit la fonction `paired_bootstrap_diff` : IC 95 % de la difference (A - B) pour un meme echantillon bootstrap. |
| 85 | `scores_b: np.ndarray, thr_a: float, thr_b: float,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 86 | `metric: str = "f1", n_boot: int = 200,` | Stocke le résultat de droite dans `metric`. |
| 87 | `seed: int = 42) -> dict[str, Any]:` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 88 | `"""IC 95 % de la difference (A - B) pour un meme echantillon bootstrap."""` | Documentation : IC 95 % de la difference (A - B) pour un meme echantillon bootstrap. — elle explique le but, pas une action. |
| 89 | `rng = np.random.default_rng(seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 90 | `y_true = np.asarray(y_true)` | Stocke le résultat de droite dans `y_true`. |
| 91 | `diffs = []` | Stocke le résultat de droite dans `diffs`. |
| 92 | `for _ in range(n_boot):` | Boucle : pour chaque élément de `range(n_boot)`, place-le dans `_` et exécute le bloc indenté. |
| 93 | `idx = rng.integers(0, len(y_true), size=len(y_true))` | Stocke le résultat de droite dans `idx`. |
| 94 | `if len(np.unique(y_true[idx])) < 2:` | Condition : le bloc indenté ne s'exécute que si `len(np.unique(y_true[idx])) < 2` est vrai. |
| 95 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 96 | `a = binary_metrics(y_true[idx], scores_a[idx], thr_a)[metric]` | Stocke le résultat de droite dans `a`. |
| 97 | `b = binary_metrics(y_true[idx], scores_b[idx], thr_b)[metric]` | Stocke le résultat de droite dans `b`. |
| 98 | `diffs.append(a - b)` | Appelle `append` : ajoute un élément à une liste. |
| 99 | `return {"metric": metric, "mean_diff": float(np.mean(diffs)),` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({"metric": metric, "mean_diff": float(np.mean(diffs)),). |
| 100 | `"lo": float(np.quantile(diffs, 0.025)),` | Appelle `quantile` : calcule un percentile des scores (ex. 99 = seuil p99). |
| 101 | `"hi": float(np.quantile(diffs, 0.975)),` | Appelle `quantile` : calcule un percentile des scores (ex. 99 = seuil p99). |
| 102 | `"n_valid": len(diffs)}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 105 | `def operational_cost(fpr: float, flows_per_day: int = 1_000_000,` | Définit la fonction `operational_cost` : Exemple chiffre : volume d'alertes fausses et charge SOC theorique. |
| 106 | `alerts_per_analyst_day: int = 200) -> dict[str, float]:` | Stocke le résultat de droite dans `alerts_per_analyst_day`. |
| 107 | `"""Exemple chiffre : volume d'alertes fausses et charge SOC theorique."""` | Documentation : Exemple chiffre : volume d'alertes fausses et charge SOC theorique. — elle explique le but, pas une action. |
| 108 | `false_alerts = fpr * flows_per_day` | Stocke le résultat de droite dans `false_alerts`. |
| 109 | `return {` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({). |
| 110 | `"flows_per_day": float(flows_per_day),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 111 | `"fpr": float(fpr),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 112 | `"false_alerts_per_day": float(false_alerts),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 113 | `"analyst_days_per_day": float(false_alerts / alerts_per_analyst_day),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 114 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |

\newpage

## Étape 9 — Orchestrer S1, S2 et S3

Fichier : `src/experiments.py` — **612 lignes**.

**À quoi sert ce fichier :** Orchestration reproductible des experiences S1 / S2 / S3, CV et audits.

**Fonctions et classes définies ici :**

- `finalize` — Regenere uniquement les produits finaux a partir des tables deja calculees.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Orchestration reproductible des experiences S1 / S2 / S3, CV et audits.` | Documentation : Orchestration reproductible des experiences S1 / S2 / S3, CV et audits. — elle explique le but, pas une action. |
| 3 | `Tous les resultats sont ecrits dans ''results/tables'' (CSV/JSON) et` | Documentation : Tous les resultats sont ecrits dans ``results/tables`` (CSV/JSON) et — elle explique le but, pas une action. |
| 4 | `''results/figures'' (PNG). Aucun chiffre n'est code en dur : tout provient de` | Documentation : ``results/figures`` (PNG). Aucun chiffre n'est code en dur : tout provient de — elle explique le but, pas une action. |
| 5 | `l'execution effective des modeles.` | Documentation : l'execution effective des modeles. — elle explique le but, pas une action. |
| 6 | `"""` | Délimite la documentation de la fonction ou du module. |
| 8 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 10 | `import json` | Importe `json` : rend ses fonctions disponibles avec le préfixe `json`. |
| 11 | `import time` | Importe `time` : rend ses fonctions disponibles avec le préfixe `time`. |
| 12 | `from dataclasses import asdict, dataclass, field` | Importe asdict, dataclass, field depuis `dataclasses` : on l'utilise directement, sans préfixe. |
| 13 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 14 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 16 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 17 | `import pandas as pd` | Importe `pandas` : rend ses fonctions disponibles avec le préfixe `pandas`. |
| 18 | `from sklearn.metrics import roc_auc_score, silhouette_score` | Importe roc_auc_score, silhouette_score depuis `sklearn.metrics` : on l'utilise directement, sans préfixe. |
| 19 | `from sklearn.model_selection import KFold` | Importe KFold depuis `sklearn.model_selection` : on l'utilise directement, sans préfixe. |
| 21 | `from data_loading import FAMILY_COL, LABEL_COL, audit_and_clean, build_splits, load_raw` | Importe FAMILY_COL, LABEL_COL, audit_and_clean, build_splits, load_raw depuis `data_loading` : on l'utilise directement, sans préfixe. |
| 22 | `from evaluation import (binary_metrics, bootstrap_ci, measure_inference_time,` | Importe (binary_metrics, bootstrap_ci, measure_inference_time, depuis `evaluation` : on l'utilise directement, sans préfixe. |
| 23 | `operational_cost, paired_bootstrap_diff,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 24 | `threshold_free_scores)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 25 | `from feature_selection import (mutual_information_importance,` | Importe (mutual_information_importance, depuis `feature_selection` : on l'utilise directement, sans préfixe. |
| 26 | `pca_2d, supervised_importance,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 27 | `tsne_2d, variance_correlation_select)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 28 | `from models import (AutoencoderDetector, BaseDetector, IsolationForestDetector,` | Importe (AutoencoderDetector, BaseDetector, IsolationForestDetector, depuis `models` : on l'utilise directement, sans préfixe. |
| 29 | `KMeansDetector, LOFDetector, OneClassSVMDetector)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 30 | `from preprocessing import NormalOnlyPreprocessor` | Importe NormalOnlyPreprocessor depuis `preprocessing` : on l'utilise directement, sans préfixe. |
| 31 | `from thresholding import (f1_optimal_threshold, percentile_threshold,` | Importe (f1_optimal_threshold, percentile_threshold, depuis `thresholding` : on l'utilise directement, sans préfixe. |
| 32 | `select_thresholds, threshold_drift)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 33 | `from visualization import (plot_class_distribution, plot_correlation_heatmap,` | Importe (plot_class_distribution, plot_correlation_heatmap, depuis `visualization` : on l'utilise directement, sans préfixe. |
| 34 | `plot_deployment_diagram, plot_family_heatmap, plot_feature_boxplots,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 35 | `plot_split_diagram,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 36 | `plot_feature_importance, plot_pr_roc,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 37 | `plot_projection, plot_pollution,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 38 | `plot_recall_fpr, plot_score_distributions,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 39 | `plot_threshold_drift, plot_time_f1)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 42 | `@dataclass` | Décorateur `dataclass` : modifie le comportement de la fonction définie juste après. |
| 43 | `class Config:` | Définit la classe `Config`. |
| 44 | `seed: int = 42` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 45 | `data_dir: str = "data/raw"` | Stocke le résultat de droite dans `data_dir`. |
| 46 | `out_dir: str = "results"` | Stocke le résultat de droite dans `out_dir`. |
| 47 | `quick: bool = False` | Stocke le résultat de droite dans `quick`. |
| 48 | `caps: dict[str, int] = field(default_factory=lambda: {` | Stocke le résultat de droite dans `caps`. |
| 49 | `"normal_train": 20_000, "normal_val": 5_000, "normal_test": 10_000,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 50 | `"attack_test_per_family": 6_000, "attack_tuning_per_family": 1_500,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 51 | `})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 52 | `epochs: int = 40` | Stocke le résultat de droite dans `epochs`. |
| 53 | `cv_folds: int = 5` | Stocke le résultat de droite dans `cv_folds`. |
| 54 | `n_boot: int = 200` | Stocke le résultat de droite dans `n_boot`. |
| 56 | `def __post_init__(self) -> None:` | Définit la fonction `__post_init__`. |
| 57 | `if self.quick:` | Condition : le bloc indenté ne s'exécute que si `self.quick` est vrai. |
| 58 | `self.caps = {"normal_train": 4_000, "normal_val": 1_200,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 59 | `"normal_test": 2_500, "attack_test_per_family": 1_200,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 60 | `"attack_tuning_per_family": 500}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 61 | `self.epochs, self.cv_folds, self.n_boot = 6, 2, 40` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 64 | `def _dirs(cfg: Config) -> tuple[Path, Path]:` | Définit la fonction `_dirs`. |
| 65 | `tables = Path(cfg.out_dir) / "tables"` | Stocke le résultat de droite dans `tables`. |
| 66 | `figures = Path(cfg.out_dir) / "figures"` | Stocke le résultat de droite dans `figures`. |
| 67 | `tables.mkdir(parents=True, exist_ok=True)` | Crée le dossier de sortie avec ses parents si nécessaire. |
| 68 | `figures.mkdir(parents=True, exist_ok=True)` | Crée le dossier de sortie avec ses parents si nécessaire. |
| 69 | `return tables, figures` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (tables, figures). |
| 72 | `def _csv(rows: list[dict[str, Any]], path: Path) -> pd.DataFrame:` | Définit la fonction `_csv`. |
| 73 | `df = pd.DataFrame(rows)` | Stocke le résultat de droite dans `df`, c'est-à-dire le tableau complet des connexions réseau. |
| 74 | `df.to_csv(path, index=False, float_format="%.6g")` | Appelle `to_csv` : écrit le tableau dans un fichier CSV (résultat réutilisable). |
| 75 | `print(f"[save] {path} ({len(df)} lignes)")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 76 | `return df` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df). |
| 79 | `def _json(obj: Any, path: Path) -> None:` | Définit la fonction `_json`. |
| 80 | `path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str),` | Appelle `write_text` : écrit un fichier texte (tableau Markdown, synthèse). |
| 81 | `encoding="utf-8")` | Stocke le résultat de droite dans `encoding`. |
| 82 | `print(f"[save] {path}")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 85 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 86 | `# Preparation des donnees et selection de variables` | Commentaire : Preparation des donnees et selection de variables — il documente une intention. |
| 87 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 88 | `def prepare(cfg: Config) -> dict[str, Any]:` | Définit la fonction `prepare`. |
| 89 | `tables, _ = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 90 | `t0 = time.perf_counter()` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 91 | `raw = load_raw(cfg.data_dir)` | Stocke le résultat de droite dans `raw`, c'est-à-dire le tableau brut avant nettoyage. |
| 92 | `df, audit = audit_and_clean(raw)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 93 | `_json(audit, tables / "audit_nettoyage.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 95 | `splits, split_report = build_splits(df, seed=cfg.seed, caps=cfg.caps)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 96 | `_json(split_report, tables / "audit_decoupage.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 98 | `pre = NormalOnlyPreprocessor()` | Stocke le résultat de droite dans `pre`. |
| 99 | `pre.fit(splits["normal_train"])  # Anti-fuite : ajustement sur le NORMAL du train.` | Appelle `fit` : apprend les paramètres du modèle sur le trafic normal. |
| 100 | `pre.save_metadata(tables / "preprocessing_metadata.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 101 | `X_raw = {k: pre.transform(v) for k, v in splits.items()}` | Appelle `transform` : applique au nouveau jeu ce qui a été appris sur le train. |
| 102 | `names = pre.feature_names()` | Stocke le résultat de droite dans `names`. |
| 104 | `idx, sel_names, sel_report = variance_correlation_select(` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 105 | `X_raw["normal_train"], names)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 106 | `_json(sel_report, tables / "feature_selection_report.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 107 | `X = {k: v[:, idx] for k, v in X_raw.items()}` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 108 | `y = {k: splits[k][LABEL_COL].to_numpy(dtype=int) for k in splits}` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 109 | `fam = {k: splits[k][FAMILY_COL].to_numpy() for k in splits}` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 111 | `plot_class_distribution(audit["family_counts"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 112 | `Path(cfg.out_dir) / "figures" / "01_classes.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 113 | `plot_feature_boxplots(df, Path(cfg.out_dir) / "figures" / "02_boxplots.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 114 | `plot_correlation_heatmap(df, Path(cfg.out_dir) / "figures" / "03_correlation.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 116 | `rng = np.random.default_rng(cfg.seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 117 | `sample_idx = rng.choice(len(X["normal_test"]),` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 118 | `size=min(2000, len(X["normal_test"])), replace=False)` | Stocke le résultat de droite dans `size`. |
| 119 | `atk_idx = rng.choice(len(X["attack_test"]),` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 120 | `size=min(2000, len(X["attack_test"])), replace=False)` | Stocke le résultat de droite dans `size`. |
| 121 | `Xp = np.vstack([X["normal_test"][sample_idx], X["attack_test"][atk_idx]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 122 | `yp = np.r_[np.zeros(len(sample_idx), dtype=int), np.ones(len(atk_idx), dtype=int)]` | Appelle `zeros` : crée un tableau de zères. |
| 123 | `Z, evr = pca_2d(Xp, cfg.seed, fit_X=X["normal_train"][:min(5000, len(X["normal_train"]))])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 124 | `plot_projection(Z, yp, Path(cfg.out_dir) / "figures" / "04_pca.png",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 125 | `"Projection PCA (normal vs attaque)", evr)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 126 | `small = rng.choice(len(Xp), size=min(1200, len(Xp)), replace=False)` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 127 | `Zt = tsne_2d(Xp[small], cfg.seed)` | Stocke le résultat de droite dans `Zt`. |
| 128 | `plot_projection(Zt, yp[small], Path(cfg.out_dir) / "figures" / "05_tsne.png",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 129 | `"Projection t-SNE (echantillon)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 131 | `meta = {"X": X, "X_raw": X_raw, "y": y, "fam": fam, "names": sel_names,` | Stocke le résultat de droite dans `meta`. |
| 132 | `"all_names": names, "preprocessor": pre, "audit": audit,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 133 | `"split_report": split_report, "selected_indices": idx,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 134 | `"prepare_seconds": time.perf_counter() - t0}` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 135 | `print(f"[prepare] {time.perf_counter() - t0:.1f}s - {X['normal_train'].shape[1]} variables retenues")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 136 | `return meta` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (meta). |
| 139 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 140 | `# Reglage des hyperparametres (sans aucune famille de test)` | Commentaire : Reglage des hyperparametres (sans aucune famille de test) — il documente une intention. |
| 141 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 142 | `def tune(cfg: Config, meta: dict[str, Any]) -> dict[str, Any]:` | Définit la fonction `tune`. |
| 143 | `tables, _ = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 144 | `X, y = meta["X"], meta["y"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 145 | `rng = np.random.default_rng(cfg.seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 146 | `val_idx = rng.choice(len(X["normal_val"]), size=min(3000, len(X["normal_val"])),` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 147 | `replace=False)` | Stocke le résultat de droite dans `replace`. |
| 148 | `atk_idx = rng.choice(len(X["attack_tuning"]), size=min(3000, len(X["attack_tuning"])),` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 149 | `replace=False)` | Stocke le résultat de droite dans `replace`. |
| 150 | `Xt = np.vstack([X["normal_val"][val_idx], X["attack_tuning"][atk_idx]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 151 | `yt = np.r_[np.zeros(len(val_idx), dtype=int), np.ones(len(atk_idx), dtype=int)]` | Appelle `zeros` : crée un tableau de zères. |
| 152 | `train = X["normal_train"]` | Stocke le résultat de droite dans `train`. |
| 153 | `small_train = train[:min(10_000, len(train))]` | Stocke le résultat de droite dans `small_train`. |
| 154 | `rows: list[dict[str, Any]] = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 156 | `for nu in (0.005, 0.01, 0.05):` | Boucle : pour chaque élément de `(0.005, 0.01, 0.05)`, place-le dans `nu` et exécute le bloc indenté. |
| 157 | `for gamma in ("scale", 0.05):` | Boucle : pour chaque élément de `("scale", 0.05)`, place-le dans `gamma` et exécute le bloc indenté. |
| 158 | `det = OneClassSVMDetector(nu=nu, gamma=gamma, seed=cfg.seed).timed_fit(small_train)` | Stocke le résultat de droite dans `det`. |
| 159 | `auc = roc_auc_score(yt, det.score_samples(Xt))` | Appelle `roc_auc_score` : qualité du classement normal / attaque (indépendante du seuil). |
| 160 | `rows.append({"model": "one_class_svm", "param": f"nu={nu},gamma={gamma}",` | Appelle `append` : ajoute un élément à une liste. |
| 161 | `"criterion": "roc_auc", "value": auc,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 162 | `"fit_seconds": det.fit_seconds})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 163 | `ocsvm_best = max((r for r in rows if r["model"] == "one_class_svm"),` | Stocke le résultat de droite dans `ocsvm_best`. |
| 164 | `key=lambda r: r["value"])["param"]` | Stocke le résultat de droite dans `key`. |
| 165 | `# L'ordre est nu puis gamma dans le libelle.` | Commentaire : L'ordre est nu puis gamma dans le libelle — il documente une intention. |
| 166 | `parts = ocsvm_best.split(",")` | Stocke le résultat de droite dans `parts`. |
| 167 | `nu = float(parts[0].split("=")[1])` | Stocke le résultat de droite dans `nu`. |
| 168 | `gamma = parts[1].split("=")[1]` | Stocke le résultat de droite dans `gamma`. |
| 169 | `gamma = gamma if gamma == "scale" else float(gamma)` | Stocke le résultat de droite dans `gamma`. |
| 171 | `for k in (10, 20, 50):` | Boucle : pour chaque élément de `(10, 20, 50)`, place-le dans `k` et exécute le bloc indenté. |
| 172 | `det = LOFDetector(n_neighbors=k, seed=cfg.seed).timed_fit(train)` | Stocke le résultat de droite dans `det`. |
| 173 | `auc = roc_auc_score(yt, det.score_samples(Xt))` | Appelle `roc_auc_score` : qualité du classement normal / attaque (indépendante du seuil). |
| 174 | `rows.append({"model": "lof", "param": f"n_neighbors={k}",` | Appelle `append` : ajoute un élément à une liste. |
| 175 | `"criterion": "roc_auc", "value": auc,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 176 | `"fit_seconds": det.fit_seconds})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 177 | `lof_best = max((r for r in rows if r["model"] == "lof"), key=lambda r: r["value"])["param"]` | Stocke le résultat de droite dans `lof_best`. |
| 178 | `n_neighbors = int(lof_best.split("=")[1])` | Stocke le résultat de droite dans `n_neighbors`. |
| 180 | `sil_rows = []` | Stocke le résultat de droite dans `sil_rows`. |
| 181 | `sample = train[:min(5000, len(train))]` | Stocke le résultat de droite dans `sample`. |
| 182 | `for k in (4, 8, 16):` | Boucle : pour chaque élément de `(4, 8, 16)`, place-le dans `k` et exécute le bloc indenté. |
| 183 | `det = KMeansDetector(n_clusters=k, seed=cfg.seed).timed_fit(sample)` | Stocke le résultat de droite dans `det`. |
| 184 | `score = silhouette_score(sample, det.model.labels_)` | Appelle `silhouette_score` : mesure la compacité des groupes K-means. |
| 185 | `rows.append({"model": "kmeans", "param": f"k={k}",` | Appelle `append` : ajoute un élément à une liste. |
| 186 | `"criterion": "silhouette", "value": score,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 187 | `"fit_seconds": det.fit_seconds})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 188 | `sil_rows.append((k, score))` | Appelle `append` : ajoute un élément à une liste. |
| 189 | `k_best = max(sil_rows, key=lambda t: t[1])[0]` | Stocke le résultat de droite dans `k_best`. |
| 191 | `_csv(rows, tables / "hyperparameter_tuning.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 192 | `best = {"nu": nu, "gamma": gamma, "n_neighbors": n_neighbors, "k": k_best}` | Stocke le résultat de droite dans `best`. |
| 193 | `_json(best, tables / "best_hyperparameters.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 194 | `return best` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (best). |
| 197 | `def build_detectors(cfg: Config, best: dict[str, Any], input_dim: int) -> dict[str, BaseDetector]:` | Définit la fonction `build_detectors`. |
| 198 | `return {` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({). |
| 199 | `"isolation_forest": IsolationForestDetector(seed=cfg.seed),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 200 | `"one_class_svm": OneClassSVMDetector(nu=best["nu"], gamma=best["gamma"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 201 | `seed=cfg.seed),` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 202 | `"lof": LOFDetector(n_neighbors=best["n_neighbors"], seed=cfg.seed),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 203 | `"autoencoder": AutoencoderDetector(input_dim=input_dim, epochs=cfg.epochs,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 204 | `seed=cfg.seed),` | Stocke le résultat de droite dans `seed`, c'est-à-dire la graine qui garantit les mêmes tirages. |
| 205 | `"kmeans": KMeansDetector(n_clusters=best["k"], seed=cfg.seed),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 206 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 209 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 210 | `# S1 - Baseline` | Commentaire : S1 - Baseline — il documente une intention. |
| 211 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 212 | `def run_s1(cfg: Config, meta: dict[str, Any], best: dict[str, Any]) -> dict[str, Any]:` | Définit la fonction `run_s1`. |
| 213 | `tables, figures = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 214 | `X, y, fam = meta["X"], meta["y"], meta["fam"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 215 | `dets = build_detectors(cfg, best, X["normal_train"].shape[1])` | Stocke le résultat de droite dans `dets`, c'est-à-dire les détecteurs entraînés. |
| 216 | `print("[S1] entrainement sur le trafic normal uniquement...")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 217 | `for name, det in dets.items():` | Boucle : pour chaque élément de `dets.items()`, place-le dans `name, det` et exécute le bloc indenté. |
| 218 | `det.timed_fit(X["normal_train"], X["normal_val"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 219 | `print(f"  {name}: {det.fit_seconds:.1f}s")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 221 | `Xte = np.vstack([X["normal_test"], X["attack_test"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 222 | `yte = np.r_[y["normal_test"], y["attack_test"]]` | Stocke le résultat de droite dans `yte`. |
| 223 | `s_val_n = {n: d.score_samples(X["normal_val"]) for n, d in dets.items()}` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 224 | `s_val_a = {n: d.score_samples(X["attack_tuning"]) for n, d in dets.items()}` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 225 | `s_test = {n: d.score_samples(Xte) for n, d in dets.items()}` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 226 | `thresholds = {n: select_thresholds(s_val_n[n], s_val_a[n], y["attack_tuning"])` | Stocke le résultat de droite dans `thresholds`, c'est-à-dire les seuils des quatre stratégies. |
| 227 | `for n in dets}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 229 | `rows, thr_free_rows, timing_rows, drift_rows = [], [], [], []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 230 | `for name, det in dets.items():` | Boucle : pour chaque élément de `dets.items()`, place-le dans `name, det` et exécute le bloc indenté. |
| 231 | `for th_name, thr in thresholds[name].items():` | Boucle : pour chaque élément de `thresholds[name].items()`, place-le dans `th_name, thr` et exécute le bloc indenté. |
| 232 | `m = binary_metrics(yte, s_test[name], thr)` | Stocke le résultat de droite dans `m`. |
| 233 | `rows.append({"model": name, "scenario": "S1", "threshold_name": th_name,` | Appelle `append` : ajoute un élément à une liste. |
| 234 | `"train_seconds": det.fit_seconds, **m})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 235 | `tf = threshold_free_scores(yte, s_test[name])` | Stocke le résultat de droite dans `tf`. |
| 236 | `timing = measure_inference_time(det, Xte[:min(10_000, len(Xte))], repeats=2)` | Stocke le résultat de droite dans `timing`. |
| 237 | `cost = operational_cost(binary_metrics(yte, s_test[name],` | Stocke le résultat de droite dans `cost`. |
| 238 | `thresholds[name]["p99"])["fpr"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 239 | `thr_free_rows.append({"model": name, **tf, **timing, **cost,` | Appelle `append` : ajoute un élément à une liste. |
| 240 | `"train_seconds": det.fit_seconds,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 241 | `"n_test": len(yte), "prevalence": float(yte.mean())})` | Appelle `mean` : moyenne des valeurs. |
| 242 | `drift = threshold_drift(thresholds[name], s_val_n[name],` | Stocke le résultat de droite dans `drift`. |
| 243 | `s_test[name][:len(X["normal_test"])])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 244 | `for th_name, d in drift.items():` | Boucle : pour chaque élément de `drift.items()`, place-le dans `th_name, d` et exécute le bloc indenté. |
| 245 | `drift_rows.append({"model": name, "threshold_name": th_name, **d})` | Appelle `append` : ajoute un élément à une liste. |
| 246 | `print(f"  {name}: PR-AUC={tf['pr_auc']:.3f}, "` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 247 | `f"F1(p99)={binary_metrics(yte, s_test[name], thresholds[name]['p99'])['f1']:.3f}, "` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 248 | `f"{timing['ms_per_flow']:.4f} ms/flux")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 250 | `_csv(rows, tables / "s1_metrics.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 251 | `_csv(thr_free_rows, tables / "s1_threshold_free_metrics.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 252 | `_csv(drift_rows, tables / "s1_threshold_drift.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 253 | `np.savez_compressed(tables / "s1_scores.npz",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 254 | `y=yte, family=np.asarray(` | Stocke le résultat de droite dans `y`, c'est-à-dire les étiquettes 0 = normal, 1 = attaque. |
| 255 | `np.r_[np.full(len(y["normal_test"]), "Normal"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 256 | `fam["attack_test"]], dtype=str),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 257 | `**s_test)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 259 | `# Figures S1.` | Commentaire : Figures S1 — il documente une intention. |
| 260 | `plot_score_distributions(s_test, yte, figures / "06_scores.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 261 | `plot_pr_roc(yte, s_test, figures / "07_pr_roc.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 262 | `fpr_tpr = {}` | Stocke le résultat de droite dans `fpr_tpr`. |
| 263 | `for name, s in s_test.items():` | Boucle : pour chaque élément de `s_test.items()`, place-le dans `name, s` et exécute le bloc indenté. |
| 264 | `from sklearn.metrics import roc_curve` | Importe roc_curve depuis `sklearn.metrics` : on l'utilise directement, sans préfixe. |
| 265 | `fpr, tpr, _ = roc_curve(yte, s)` | Appelle `roc_curve` : calcule la courbe ROC pour tous les seuils. |
| 266 | `fpr_tpr[name] = (fpr, tpr)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 267 | `plot_recall_fpr(fpr_tpr, figures / "08_recall_fpr.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 268 | `drift_plot = {n: {t: d for t, d in` | Stocke le résultat de droite dans `drift_plot`. |
| 269 | `[(r["threshold_name"], r) for r in drift_rows if r["model"] == n]}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 270 | `for n in dets}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 271 | `plot_threshold_drift(drift_plot, figures / "09_threshold_drift.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 273 | `summary = pd.DataFrame(thr_free_rows)` | Stocke le résultat de droite dans `summary`. |
| 274 | `summary = summary.merge(pd.DataFrame([r for r in rows if r["threshold_name"] == "p99"])` | Stocke le résultat de droite dans `summary`. |
| 275 | `[["model", "f1", "recall", "fpr"]], on="model")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 276 | `plot_time_f1(summary, figures / "10_time_f1.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 277 | `return {"dets": dets, "s_test": s_test, "s_val_n": s_val_n, "s_val_a": s_val_a,` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({"dets": dets, "s_test": s_test, "s_val_n": s_val_n, "s_val_a": s_val_a,). |
| 278 | `"s_test_normal": {n: s[:len(X["normal_test"])] for n, s in s_test.items()},` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 279 | `"s_test_attack": {n: s[len(X["normal_test"]):] for n, s in s_test.items()},` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 280 | `"thresholds": thresholds, "yte": yte, "summary": summary}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 283 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 284 | `# S2 - Zero-day par famille (leave-one-family-out)` | Commentaire : S2 - Zero-day par famille (leave-one-family-out) — il documente une intention. |
| 285 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 286 | `def run_s2(cfg: Config, meta: dict[str, Any], s1: dict[str, Any]) -> pd.DataFrame:` | Définit la fonction `run_s2`. |
| 287 | `tables, figures = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 288 | `X, y, fam = meta["X"], meta["y"], meta["fam"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 289 | `normal_scores = s1["s_test_normal"]` | Stocke le résultat de droite dans `normal_scores`. |
| 290 | `attack_scores = s1["s_test_attack"]` | Stocke le résultat de droite dans `attack_scores`. |
| 291 | `val_n, val_a = s1["s_val_n"], s1["s_val_a"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 292 | `n_normal = len(X["normal_test"])` | Stocke le résultat de droite dans `n_normal`. |
| 293 | `rows = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 295 | `for family in sorted(set(fam["attack_test"])):` | Boucle : pour chaque élément de `sorted(set(fam["attack_test"]))`, place-le dans `family` et exécute le bloc indenté. |
| 296 | `sel = fam["attack_test"] == family` | Stocke le résultat de droite dans `sel`. |
| 297 | `yte = np.r_[np.zeros(n_normal, dtype=int), np.ones(int(sel.sum()), dtype=int)]` | Appelle `zeros` : crée un tableau de zères. |
| 298 | `keep = fam["attack_tuning"] != family  # la famille testee ne sert pas au seuil F1-max` | Stocke le résultat de droite dans `keep`. |
| 299 | `for name in s1["dets"]:` | Boucle : pour chaque élément de `s1["dets"]`, place-le dans `name` et exécute le bloc indenté. |
| 300 | `ths = dict(s1["thresholds"][name])` | Stocke le résultat de droite dans `ths`. |
| 301 | `ths["f1_max"] = f1_optimal_threshold(` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 302 | `np.r_[val_n[name], val_a[name][keep]],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 303 | `np.r_[np.zeros(len(val_n[name]), dtype=int),` | Appelle `zeros` : crée un tableau de zères. |
| 304 | `np.ones(int(keep.sum()), dtype=int)])` | Appelle `ones` : crée un tableau de uns. |
| 305 | `s = np.r_[normal_scores[name], attack_scores[name][sel]]` | Stocke le résultat de droite dans `s`. |
| 306 | `for th_name, thr in ths.items():` | Boucle : pour chaque élément de `ths.items()`, place-le dans `th_name, thr` et exécute le bloc indenté. |
| 307 | `m = binary_metrics(yte, s, thr)` | Stocke le résultat de droite dans `m`. |
| 308 | `rows.append({"model": name, "family": family, "threshold_name": th_name,` | Appelle `append` : ajoute un élément à une liste. |
| 309 | `"scenario": "S2", "n_attacks": int(sel.sum()), **m})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 310 | `df = _csv(rows, tables / "s2_family_metrics.csv")` | Stocke le résultat de droite dans `df`, c'est-à-dire le tableau complet des connexions réseau. |
| 311 | `p99 = df[df["threshold_name"] == "p99"]` | Stocke le résultat de droite dans `p99`. |
| 312 | `plot_family_heatmap(p99, figures / "11_zero_day_families_recall.png", "recall")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 313 | `plot_family_heatmap(p99, figures / "12_zero_day_families_pr_auc.png", "pr_auc")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 314 | `return df` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df). |
| 317 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 318 | `# S3 - Pollution de l'entrainement` | Commentaire : S3 - Pollution de l'entrainement — il documente une intention. |
| 319 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 320 | `def run_s3(cfg: Config, meta: dict[str, Any], best: dict[str, Any],` | Définit la fonction `run_s3`. |
| 321 | `s1: dict[str, Any]) -> pd.DataFrame:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 322 | `tables, figures = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 323 | `X, y, fam = meta["X"], meta["y"], meta["fam"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 324 | `Xte = np.vstack([X["normal_test"], X["attack_test"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 325 | `yte = np.r_[y["normal_test"], y["attack_test"]]` | Stocke le résultat de droite dans `yte`. |
| 326 | `rows = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 327 | `n_normal = len(X["normal_train"])` | Stocke le résultat de droite dans `n_normal`. |
| 328 | `for p in (0, 1, 5, 10):` | Boucle : pour chaque élément de `(0, 1, 5, 10)`, place-le dans `p` et exécute le bloc indenté. |
| 329 | `n_att = int(round(p / 100.0 * n_normal))` | Stocke le résultat de droite dans `n_att`. |
| 330 | `rng = np.random.default_rng(cfg.seed + p)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 331 | `if n_att:` | Condition : le bloc indenté ne s'exécute que si `n_att` est vrai. |
| 332 | `# Pollution stratifiee par famille, tiree d'un pool disjoint du test.` | Commentaire : Pollution stratifiee par famille, tiree d'un pool disjoint du test — il documente une intention. |
| 333 | `chosen = []` | Stocke le résultat de droite dans `chosen`. |
| 334 | `for family in sorted(set(fam["attack_pollution"])):` | Boucle : pour chaque élément de `sorted(set(fam["attack_pollution"]))`, place-le dans `family` et exécute le bloc indenté. |
| 335 | `idx = np.flatnonzero(fam["attack_pollution"] == family)` | Appelle `flatnonzero` : récupère les positions des éléments vrais. |
| 336 | `k = max(1, round(n_att * len(idx) / len(X["attack_pollution"])))` | Stocke le résultat de droite dans `k`. |
| 337 | `chosen.append(rng.choice(idx, size=min(k, len(idx)), replace=False))` | Appelle `append` : ajoute un élément à une liste. |
| 338 | `idx_att = np.concatenate(chosen)` | Stocke le résultat de droite dans `idx_att`. |
| 339 | `Xtrain = np.vstack([X["normal_train"], X["attack_pollution"][idx_att]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 340 | `else:` | Cas par défaut : exécuté quand aucune condition précédente n'était vraie. |
| 341 | `Xtrain = X["normal_train"]` | Stocke le résultat de droite dans `Xtrain`. |
| 342 | `dets = build_detectors(cfg, best, Xtrain.shape[1])` | Stocke le résultat de droite dans `dets`, c'est-à-dire les détecteurs entraînés. |
| 343 | `print(f"[S3] pollution {p}% ({len(Xtrain) - n_normal} flux malveillants)...")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 344 | `for name, det in dets.items():` | Boucle : pour chaque élément de `dets.items()`, place-le dans `name, det` et exécute le bloc indenté. |
| 345 | `det.timed_fit(Xtrain, X["normal_val"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 346 | `scores = det.score_samples(Xte)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 347 | `# Seuil FIXE du modele propre : on isole l'effet de la pollution.` | Commentaire : Seuil FIXE du modele propre : on isole l'effet de la pollution — il documente une intention. |
| 348 | `thr = s1["thresholds"][name]["p99"]` | Stocke le résultat de droite dans `thr`. |
| 349 | `m = binary_metrics(yte, scores, thr)` | Stocke le résultat de droite dans `m`. |
| 350 | `m.update(threshold_free_scores(yte, scores))` | Met à jour l'empreinte cryptographique avec un nouveau morceau de données. |
| 351 | `rows.append({"model": name, "pollution_pct": p, "scenario": "S3",` | Appelle `append` : ajoute un élément à une liste. |
| 352 | `"threshold_name": "p99_clean", "n_polluted_flows": len(Xtrain) - n_normal,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 353 | `"train_seconds": det.fit_seconds, **m})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 354 | `print(f"  {name}: rappel={m['recall']:.3f}, FPR={m['fpr']:.4f}, "` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 355 | `f"PR-AUC={m['pr_auc']:.3f}")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 356 | `df = _csv(rows, tables / "s3_pollution.csv")` | Stocke le résultat de droite dans `df`, c'est-à-dire le tableau complet des connexions réseau. |
| 357 | `plot_pollution(df, figures / "13_pollution.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 358 | `return df` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df). |
| 361 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 362 | `# Validation croisee 5 plis sur le trafic normal` | Commentaire : Validation croisee 5 plis sur le trafic normal — il documente une intention. |
| 363 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 364 | `def run_cv(cfg: Config, meta: dict[str, Any], best: dict[str, Any]) -> pd.DataFrame:` | Définit la fonction `run_cv`. |
| 365 | `tables, _ = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 366 | `X, y = meta["X"], meta["y"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 367 | `normal = X["normal_train"]` | Stocke le résultat de droite dans `normal`. |
| 368 | `kf = KFold(n_splits=cfg.cv_folds, shuffle=True, random_state=cfg.seed)` | Stocke le résultat de droite dans `kf`. |
| 369 | `rng = np.random.default_rng(cfg.seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 370 | `idx_att = rng.choice(len(X["attack_tuning"]),` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 371 | `size=min(2000, len(X["attack_tuning"])), replace=False)` | Stocke le résultat de droite dans `size`. |
| 372 | `rows = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 373 | `for fold, (tr, va) in enumerate(kf.split(normal), start=1):` | Boucle : pour chaque élément de `enumerate(kf.split(normal), start=1)`, place-le dans `fold, (tr, va)` et exécute le bloc indenté. |
| 374 | `Xv = np.vstack([normal[va], X["attack_tuning"][idx_att]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 375 | `yv = np.r_[np.zeros(len(va), dtype=int), np.ones(len(idx_att), dtype=int)]` | Appelle `zeros` : crée un tableau de zères. |
| 376 | `dets = build_detectors(cfg, best, normal.shape[1])` | Stocke le résultat de droite dans `dets`, c'est-à-dire les détecteurs entraînés. |
| 377 | `for name, det in dets.items():` | Boucle : pour chaque élément de `dets.items()`, place-le dans `name, det` et exécute le bloc indenté. |
| 378 | `det.timed_fit(normal[tr], normal[va])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 379 | `scores = det.score_samples(Xv)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 380 | `thr = percentile_threshold(det.score_samples(normal[va]), 99.0)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 381 | `m = binary_metrics(yv, scores, thr)` | Stocke le résultat de droite dans `m`. |
| 382 | `m.update(threshold_free_scores(yv, scores))` | Met à jour l'empreinte cryptographique avec un nouveau morceau de données. |
| 383 | `rows.append({"model": name, "fold": fold, "threshold_name": "p99", **m})` | Appelle `append` : ajoute un élément à une liste. |
| 384 | `print(f"[CV] pli {fold}/{cfg.cv_folds} termine")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 385 | `df = _csv(rows, tables / "cv_metrics.csv")` | Stocke le résultat de droite dans `df`, c'est-à-dire le tableau complet des connexions réseau. |
| 386 | `agg = df.groupby("model").agg(` | Appelle `groupby` : regroupe les lignes par famille ou par catégorie. |
| 387 | `f1_mean=("f1", "mean"), f1_std=("f1", "std"),` | Stocke le résultat de droite dans `f1_mean`. |
| 388 | `recall_mean=("recall", "mean"), recall_std=("recall", "std"),` | Stocke le résultat de droite dans `recall_mean`. |
| 389 | `fpr_mean=("fpr", "mean"), fpr_std=("fpr", "std"),` | Stocke le résultat de droite dans `fpr_mean`. |
| 390 | `pr_auc_mean=("pr_auc", "mean"), pr_auc_std=("pr_auc", "std"),` | Stocke le résultat de droite dans `pr_auc_mean`. |
| 391 | `roc_auc_mean=("roc_auc", "mean"), roc_auc_std=("roc_auc", "std"),` | Stocke le résultat de droite dans `roc_auc_mean`. |
| 392 | `).reset_index()` | Appelle `reset_index` : réinitialise la numérotation des lignes. |
| 393 | `_csv(agg.to_dict("records"), tables / "cv_summary.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 394 | `return df` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (df). |
| 397 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 398 | `# Impact de la selection de variables (avant / apres, temps d'inference)` | Commentaire : Impact de la selection de variables (avant / apres, temps d'inference) — il documente une intention. |
| 399 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 400 | `def run_feature_impact(cfg: Config, meta: dict[str, Any], best: dict[str, Any],` | Définit la fonction `run_feature_impact`. |
| 401 | `s1: dict[str, Any]) -> pd.DataFrame:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 402 | `tables, _ = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 403 | `Xr, y = meta["X_raw"], meta["y"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 404 | `n_sel = len(meta["selected_indices"])` | Stocke le résultat de droite dans `n_sel`. |
| 405 | `Xrf = np.vstack([Xr["normal_train"], Xr["attack_tuning"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 406 | `yrf = np.r_[np.zeros(len(Xr["normal_train"]), dtype=int), y["attack_tuning"]]` | Appelle `zeros` : crée un tableau de zères. |
| 407 | `imp = supervised_importance(Xrf, yrf, meta["all_names"], cfg.seed)` | Stocke le résultat de droite dans `imp`. |
| 408 | `rf_idx = np.sort(np.argsort(-imp)[:n_sel])` | Appelle `argsort` : classe les positions du plus grand au plus petit. |
| 409 | `sets = {` | Stocke le résultat de droite dans `sets`. |
| 410 | `"all_features": np.arange(Xr["normal_train"].shape[1]),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 411 | `"rf_top_analyse": rf_idx,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 412 | `"normal_only_retenu": np.sort(meta["selected_indices"]),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 413 | `}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 414 | `Xte = np.vstack([Xr["normal_test"], Xr["attack_test"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 415 | `yte = np.r_[y["normal_test"], y["attack_test"]]` | Stocke le résultat de droite dans `yte`. |
| 416 | `s1p = pd.read_csv(tables / "s1_metrics.csv")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 417 | `s1tf = pd.read_csv(tables / "s1_threshold_free_metrics.csv")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 418 | `rows = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 419 | `for label, idx in sets.items():` | Boucle : pour chaque élément de `sets.items()`, place-le dans `label, idx` et exécute le bloc indenté. |
| 420 | `for name in s1["dets"]:` | Boucle : pour chaque élément de `s1["dets"]`, place-le dans `name` et exécute le bloc indenté. |
| 421 | `if label == "normal_only_retenu":` | Condition : le bloc indenté ne s'exécute que si `label == "normal_only_retenu"` est vrai. |
| 422 | `r = s1p[(s1p["model"] == name) &` | Stocke le résultat de droite dans `r`. |
| 423 | `(s1p["threshold_name"] == "p99")].iloc[0]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 424 | `t = s1tf[s1tf["model"] == name].iloc[0]` | Stocke le résultat de droite dans `t`. |
| 425 | `rows.append({"model": name, "feature_set": label, "n_features": len(idx),` | Appelle `append` : ajoute un élément à une liste. |
| 426 | `"f1": r["f1"], "recall": r["recall"], "fpr": r["fpr"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 427 | `"pr_auc": r["pr_auc"], "roc_auc": r["roc_auc"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 428 | `"ms_per_flow": t["ms_per_flow"]})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 429 | `continue` | Passe à l'itération suivante sans exécuter la fin du bloc. |
| 430 | `det = build_detectors(cfg, best, len(idx))[name]` | Stocke le résultat de droite dans `det`. |
| 431 | `det.timed_fit(Xr["normal_train"][:, idx], Xr["normal_val"][:, idx])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 432 | `scores = det.score_samples(Xte[:, idx])` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 433 | `thr = percentile_threshold(det.score_samples(Xr["normal_val"][:, idx]), 99.0)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 434 | `m = binary_metrics(yte, scores, thr)` | Stocke le résultat de droite dans `m`. |
| 435 | `m.update(threshold_free_scores(yte, scores))` | Met à jour l'empreinte cryptographique avec un nouveau morceau de données. |
| 436 | `timing = measure_inference_time(det, Xte[:min(10_000, len(Xte))][:, idx],` | Stocke le résultat de droite dans `timing`. |
| 437 | `repeats=2)` | Stocke le résultat de droite dans `repeats`. |
| 438 | `rows.append({"model": name, "feature_set": label, "n_features": len(idx),` | Appelle `append` : ajoute un élément à une liste. |
| 439 | `"f1": m["f1"], "recall": m["recall"], "fpr": m["fpr"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 440 | `"pr_auc": m["pr_auc"], "roc_auc": m["roc_auc"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 441 | `"ms_per_flow": timing["ms_per_flow"]})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 442 | `print(f"[selection] jeu '{label}' ({len(idx)} variables) evalue")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 443 | `return _csv(rows, tables / "feature_selection_impact.csv")` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit (_csv(rows, tables / "feature_selection_impact.csv")). |
| 446 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 447 | `# Audits : fuite, permutation des labels, ablation, significativite` | Commentaire : Audits : fuite, permutation des labels, ablation, significativite — il documente une intention. |
| 448 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 449 | `def run_sanity(cfg: Config, meta: dict[str, Any], best: dict[str, Any],` | Définit la fonction `run_sanity`. |
| 450 | `s1: dict[str, Any]) -> dict[str, Any]:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 451 | `tables, figures = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 452 | `X, y = meta["X"], meta["y"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 453 | `yte = s1["yte"]` | Stocke le résultat de droite dans `yte`. |
| 454 | `rows = []` | Stocke le résultat de droite dans `rows`, c'est-à-dire les lignes du futur tableau de résultats. |
| 455 | `rng = np.random.default_rng(cfg.seed)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 456 | `y_perm = rng.permutation(yte)` | Appelle `permutation` : mélange aléatoirement les indices (une seule fois). |
| 457 | `for name, s in s1["s_test"].items():` | Boucle : pour chaque élément de `s1["s_test"].items()`, place-le dans `name, s` et exécute le bloc indenté. |
| 458 | `rows.append({"model": name, "check": "label_permutation",` | Appelle `append` : ajoute un élément à une liste. |
| 459 | `"pr_auc": threshold_free_scores(y_perm, s)["pr_auc"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 460 | `"baseline_prevalence": float(yte.mean())})` | Appelle `mean` : moyenne des valeurs. |
| 462 | `# Importance supervisee : analyse seulement, jamais utilisee pour le protocole principal.` | Commentaire : Importance supervisee : analyse seulement, jamais utilisee pour le protocole principal — il documente une intention. |
| 463 | `Xrf = np.vstack([X["normal_train"], X["attack_tuning"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 464 | `yrf = np.r_[np.zeros(len(X["normal_train"]), dtype=int), y["attack_tuning"]]` | Appelle `zeros` : crée un tableau de zères. |
| 465 | `rf_imp = supervised_importance(Xrf, yrf, meta["names"], cfg.seed)` | Stocke le résultat de droite dans `rf_imp`. |
| 466 | `mi_imp = mutual_information_importance(Xrf, yrf, cfg.seed)` | Stocke le résultat de droite dans `mi_imp`. |
| 467 | `plot_feature_importance(meta["names"], rf_imp, figures / "14_importance_rf.png",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 468 | `"Importance RandomForest (analyse, labels connus)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 469 | `plot_feature_importance(meta["names"], mi_imp, figures / "15_importance_mi.png",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 470 | `"Information mutuelle (analyse, labels connus)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 471 | `_csv([{"feature": n, "rf_importance": a, "mutual_information": b}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 472 | `for n, a, b in zip(meta["names"], rf_imp, mi_imp)],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 473 | `tables / "feature_importance.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 475 | `# Ablation : on retire la variable la plus discriminante et on re-entraine tout.` | Commentaire : Ablation : on retire la variable la plus discriminante et on re-entraine tout — il documente une intention. |
| 476 | `drop = int(np.argmax(rf_imp))` | Stocke le résultat de droite dans `drop`. |
| 477 | `Xa = {k: np.delete(v, drop, axis=1) for k, v in X.items()}` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 478 | `Xte = np.vstack([Xa["normal_test"], Xa["attack_test"]])` | Appelle `vstack` : empile deux matrices l'une sous l'autre. |
| 479 | `yte_a = np.r_[y["normal_test"], y["attack_test"]]` | Stocke le résultat de droite dans `yte_a`. |
| 480 | `ablation_rows = []` | Stocke le résultat de droite dans `ablation_rows`. |
| 481 | `dets = build_detectors(cfg, best, Xa["normal_train"].shape[1])` | Stocke le résultat de droite dans `dets`, c'est-à-dire les détecteurs entraînés. |
| 482 | `for name, det in dets.items():` | Boucle : pour chaque élément de `dets.items()`, place-le dans `name, det` et exécute le bloc indenté. |
| 483 | `det.timed_fit(Xa["normal_train"], Xa["normal_val"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 484 | `s = det.score_samples(Xte)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 485 | `thr = percentile_threshold(det.score_samples(Xa["normal_val"]), 99.0)` | Appelle `score_samples` : donne une note continue : grande = suspect. |
| 486 | `m = binary_metrics(yte_a, s, thr)` | Stocke le résultat de droite dans `m`. |
| 487 | `m.update(threshold_free_scores(yte_a, s))` | Met à jour l'empreinte cryptographique avec un nouveau morceau de données. |
| 488 | `ablation_rows.append({"model": name, "dropped_feature": meta["names"][drop],` | Appelle `append` : ajoute un élément à une liste. |
| 489 | `"threshold_name": "p99", **m})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 490 | `_csv(ablation_rows, tables / "sanity_ablation.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 492 | `# IC bootstrap et tests apparies (S1, seuil p99).` | Commentaire : IC bootstrap et tests apparies (S1, seuil p99) — il documente une intention. |
| 493 | `ci_rows, diff_rows = [], []` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 494 | `p99 = {r["model"]: r["threshold"] for r in` | Stocke le résultat de droite dans `p99`. |
| 495 | `pd.read_csv(tables / "s1_metrics.csv").query("threshold_name == 'p99'").to_dict("records")}` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 496 | `for name, s in s1["s_test"].items():` | Boucle : pour chaque élément de `s1["s_test"].items()`, place-le dans `name, s` et exécute le bloc indenté. |
| 497 | `ci = bootstrap_ci(yte, s, p99[name], n_boot=cfg.n_boot, seed=cfg.seed)` | Stocke le résultat de droite dans `ci`. |
| 498 | `for metric in ("f1", "precision", "recall", "pr_auc"):` | Boucle : pour chaque élément de `("f1", "precision", "recall", "pr_auc")`, place-le dans `metric` et exécute le bloc indenté. |
| 499 | `ci_rows.append({"model": name, "metric": metric, **ci[metric]})` | Appelle `append` : ajoute un élément à une liste. |
| 500 | `models = list(s1["s_test"])` | Stocke le résultat de droite dans `models`. |
| 501 | `for i in range(len(models)):` | Boucle : pour chaque élément de `range(len(models))`, place-le dans `i` et exécute le bloc indenté. |
| 502 | `for j in range(i + 1, len(models)):` | Boucle : pour chaque élément de `range(i + 1, len(models))`, place-le dans `j` et exécute le bloc indenté. |
| 503 | `a, b = models[i], models[j]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 504 | `d = paired_bootstrap_diff(yte, s1["s_test"][a], s1["s_test"][b],` | Stocke le résultat de droite dans `d`. |
| 505 | `p99[a], p99[b], n_boot=cfg.n_boot, seed=cfg.seed)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 506 | `diff_rows.append({"model_a": a, "model_b": b, **d})` | Appelle `append` : ajoute un élément à une liste. |
| 507 | `_csv(ci_rows, tables / "bootstrap_ci.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 508 | `_csv(diff_rows, tables / "paired_bootstrap.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 510 | `# Signalement honnete des scores suspects.` | Commentaire : Signalement honnete des scores suspects — il documente une intention. |
| 511 | `flags = []` | Stocke le résultat de droite dans `flags`. |
| 512 | `base = pd.read_csv(tables / "s1_metrics.csv").query("threshold_name == 'p99'")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 513 | `for _, row in base.iterrows():` | Boucle : pour chaque élément de `base.iterrows()`, place-le dans `_, row` et exécute le bloc indenté. |
| 514 | `if row["f1"] > 0.98 or row["pr_auc"] > 0.99:` | Condition : le bloc indenté ne s'exécute que si `row["f1"] > 0.98 or row["pr_auc"] > 0.99` est vrai. |
| 515 | `flags.append({"model": row["model"], "f1": row["f1"],` | Appelle `append` : ajoute un élément à une liste. |
| 516 | `"pr_auc": row["pr_auc"],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 517 | `"investigation": "doublons, constantes, id, fuite de scaling, "` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 518 | `"ablation et permutation verifiees (voir tables)"})` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 519 | `_csv(flags, tables / "sanity_flags.csv")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 520 | `return {"permutation": rows, "ablation": ablation_rows,` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({"permutation": rows, "ablation": ablation_rows,). |
| 521 | `"dropped_feature": meta["names"][drop]}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 524 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 525 | `# Synthese` | Commentaire : Synthese — il documente une intention. |
| 526 | `# ---------------------------------------------------------------------------` | Commentaire : --------------------------------------------------------------------------- — il documente une intention. |
| 527 | `def write_summary(cfg: Config, s1: dict[str, Any], s2: pd.DataFrame,` | Définit la fonction `write_summary`. |
| 528 | `s3: pd.DataFrame, sanity: dict[str, Any]) -> None:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 529 | `tables, _ = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 530 | `s1m = pd.read_csv(tables / "s1_metrics.csv")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 531 | `p99 = s1m[s1m["threshold_name"] == "p99"]` | Stocke le résultat de droite dans `p99`. |
| 532 | `tf = pd.read_csv(tables / "s1_threshold_free_metrics.csv")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 533 | `cv = pd.read_csv(tables / "cv_summary.csv")` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 534 | `lines = ["# Synthese des resultats (generee par 'scripts/run_all.py')\n",` | Stocke le résultat de droite dans `lines`. |
| 535 | `"Tous les chiffres proviennent d'une execution reelle.\n",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 536 | `"## S1 - Baseline (seuil p99 sur la validation normale)\n",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 537 | `"¦ Modele ¦ Precision ¦ Rappel ¦ F1 ¦ PR-AUC ¦ ROC-AUC ¦ FPR ¦ ms/flux ¦",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 538 | `"¦---¦---:¦---:¦---:¦---:¦---:¦---:¦---:¦"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 539 | `for _, r in p99.iterrows():` | Boucle : pour chaque élément de `p99.iterrows()`, place-le dans `_, r` et exécute le bloc indenté. |
| 540 | `t = tf[tf["model"] == r["model"]].iloc[0]` | Stocke le résultat de droite dans `t`. |
| 541 | `lines.append(f"¦ {r['model']} ¦ {r['precision']:.3f} ¦ {r['recall']:.3f} ¦ "` | Appelle `append` : ajoute un élément à une liste. |
| 542 | `f"{r['f1']:.3f} ¦ {r['pr_auc']:.3f} ¦ {r['roc_auc']:.3f} ¦ "` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 543 | `f"{r['fpr']:.4f} ¦ {t['ms_per_flow']:.4f} ¦")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 544 | `lines += ["\n## Validation croisee (moyenne +/- ecart-type, F1)\n"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 545 | `for _, r in cv.iterrows():` | Boucle : pour chaque élément de `cv.iterrows()`, place-le dans `_, r` et exécute le bloc indenté. |
| 546 | `lines.append(f"- {r['model']} : {r['f1_mean']:.3f} +/- {r['f1_std']:.3f} "` | Appelle `append` : ajoute un élément à une liste. |
| 547 | `f"(PR-AUC {r['pr_auc_mean']:.3f} +/- {r['pr_auc_std']:.3f})")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 548 | `lines += ["\n## S2 - Zero-day par famille (rappel, seuil p99)\n",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 549 | `"¦ Famille ¦ " + " ¦ ".join(sorted(s2["model"].unique())) + " ¦",` | Appelle `unique` : liste les valeurs distinctes. |
| 550 | `"¦---¦" + "---:¦" * len(s2["model"].unique())]` | Appelle `unique` : liste les valeurs distinctes. |
| 551 | `piv = s2[s2["threshold_name"] == "p99"].pivot(index="family", columns="model", values="recall")` | Appelle `pivot` : réorganise le tableau en grille (modèles × métriques). |
| 552 | `for fam, row in piv.iterrows():` | Boucle : pour chaque élément de `piv.iterrows()`, place-le dans `fam, row` et exécute le bloc indenté. |
| 553 | `lines.append(f"¦ {fam} ¦ " + " ¦ ".join(f"{v:.3f}" for v in row.values) + " ¦")` | Appelle `append` : ajoute un élément à une liste. |
| 554 | `lines += ["\n## S3 - Pollution (rappel / FPR / PR-AUC au seuil p99 propre)\n",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 555 | `"¦ Modele ¦ 0 % ¦ 1 % ¦ 5 % ¦ 10 % ¦", "¦---¦---:¦---:¦---:¦---:¦"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 556 | `for model, g in s3.groupby("model"):` | Boucle : pour chaque élément de `s3.groupby("model")`, place-le dans `model, g` et exécute le bloc indenté. |
| 557 | `g = g.set_index("pollution_pct")` | Appelle `set_index` : choisit une colonne comme index du tableau. |
| 558 | `lines.append(f"¦ {model} ¦ " + " ¦ ".join(` | Appelle `append` : ajoute un élément à une liste. |
| 559 | `f"{g.loc[p, 'recall']:.3f} / {g.loc[p, 'fpr']:.4f} / {g.loc[p, 'pr_auc']:.3f}"` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 560 | `if p in g.index else "-" for p in (0, 1, 5, 10)) + " ¦")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 561 | `lines += ["\n## Audits\n",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 562 | `f"- Variable la plus discriminante retiree en ablation : "` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 563 | `f"'{sanity['dropped_feature']}'",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 564 | `"- Test de permutation des labels : voir 'bootstrap_ci.csv' / 'sanity_flags.csv'.",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 565 | `"- Doublons, identifiants et recouvrements de splits : voir 'audit_*.json'.\n"]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 566 | `(tables / "summary.md").write_text("\n".join(lines), encoding="utf-8")` | Appelle `write_text` : écrit un fichier texte (tableau Markdown, synthèse). |
| 567 | `print("[save]", tables / "summary.md")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 570 | `def finalize(cfg: Config) -> None:` | Définit la fonction `finalize` : Regenere uniquement les produits finaux a partir des tables deja calculees. |
| 571 | `"""Regenere uniquement les produits finaux a partir des tables deja calculees.` | Documentation : Regenere uniquement les produits finaux a partir des tables deja calculees. — elle explique le but, pas une action. |
| 573 | `Utile si la derniere etape de 'run_all' a ete interrompue : aucune experience` | Documentation : Utile si la derniere etape de `run_all` a ete interrompue : aucune experience — elle explique le but, pas une action. |
| 574 | `n'est refaite, aucun chiffre n'est modifie.` | Documentation : n'est refaite, aucun chiffre n'est modifie. — elle explique le but, pas une action. |
| 575 | `"""` | Délimite la documentation de la fonction ou du module. |
| 576 | `tables, figures = _dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 577 | `split_report = json.loads((tables / "audit_decoupage.json").read_text(encoding="utf-8"))` | Appelle `read_text` : lit un fichier texte. |
| 578 | `best = json.loads((tables / "best_hyperparameters.json").read_text(encoding="utf-8"))` | Appelle `read_text` : lit un fichier texte. |
| 579 | `plot_deployment_diagram(figures / "16_deploiement.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 580 | `plot_split_diagram(figures / "17_decoupage.png", split_report["split_sizes"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 581 | `sanity = {"dropped_feature": pd.read_csv(tables / "sanity_ablation.csv").iloc[0]["dropped_feature"]}` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 582 | `write_summary(cfg, None, pd.read_csv(tables / "s2_family_metrics.csv"),` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 583 | `pd.read_csv(tables / "s3_pollution.csv"), sanity)` | Appelle `read_csv` : lit le CSV et le transforme en tableau pandas. |
| 584 | `stamps = [p.stat().st_mtime for p in tables.iterdir() if p.is_file()]` | Stocke le résultat de droite dans `stamps`. |
| 585 | `elapsed = max(stamps) - min(stamps) if stamps else 0.0` | Stocke le résultat de droite dans `elapsed`. |
| 586 | `_json({"config": asdict(cfg), "total_seconds": elapsed,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 587 | `"best_hyperparameters": best}, tables / "run_metadata.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 590 | `def run_all(cfg: Config ¦ None = None) -> dict[str, Any]:` | Définit la fonction `run_all`. |
| 591 | `cfg = cfg or Config()` | Stocke le résultat de droite dans `cfg`, c'est-à-dire la configuration de l'expérience (graine, dossiers, tailles). |
| 592 | `_dirs(cfg)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 593 | `t0 = time.perf_counter()` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 594 | `meta = prepare(cfg)` | Stocke le résultat de droite dans `meta`. |
| 595 | `best = tune(cfg, meta)` | Stocke le résultat de droite dans `best`. |
| 596 | `s1 = run_s1(cfg, meta, best)` | Stocke le résultat de droite dans `s1`, c'est-à-dire les résultats du scénario baseline. |
| 597 | `s2 = run_s2(cfg, meta, s1)` | Stocke le résultat de droite dans `s2`, c'est-à-dire les résultats du scénario zero-day. |
| 598 | `s3 = run_s3(cfg, meta, best, s1)` | Stocke le résultat de droite dans `s3`, c'est-à-dire les résultats du scénario pollution. |
| 599 | `impact = run_feature_impact(cfg, meta, best, s1)` | Stocke le résultat de droite dans `impact`. |
| 600 | `cv = run_cv(cfg, meta, best)` | Stocke le résultat de droite dans `cv`. |
| 601 | `sanity = run_sanity(cfg, meta, best, s1)` | Stocke le résultat de droite dans `sanity`. |
| 602 | `plot_deployment_diagram(Path(cfg.out_dir) / "figures" / "16_deploiement.png")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 603 | `plot_split_diagram(Path(cfg.out_dir) / "figures" / "17_decoupage.png",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 604 | `meta["split_report"]["split_sizes"])` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 605 | `write_summary(cfg, s1, s2, s3, sanity)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 606 | `_json({"config": asdict(cfg), "total_seconds": time.perf_counter() - t0,` | Appelle `perf_counter` : chronomètre précis pour mesurer le temps d'inférence. |
| 607 | `"best_hyperparameters": best}, Path(cfg.out_dir) / "tables" / "run_metadata.json")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 608 | `print(f"[done] {time.perf_counter() - t0:.1f}s")` | Affiche une information de suivi dans la console pour contrôler l'exécution. |
| 609 | `return {"config": cfg, "meta": {k: v for k, v in meta.items()` | Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit ({"config": cfg, "meta": {k: v for k, v in meta.items()). |
| 610 | `if k not in ("X", "X_raw")},` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 611 | `"s1": s1, "s2": s2, "s3": s3, "impact": impact, "cv": cv,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 612 | `"sanity": sanity}` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |

\newpage

## Étape 10 — Produire les figures

Fichier : `src/visualization.py` — **291 lignes**.

**À quoi sert ce fichier :** Figures reproductibles : toutes les figures sont sauvegardees dans results/figures.

**Fonctions et classes définies ici :**

- `plot_split_diagram` — Schema du decoupage normal / attaques et des trois scenarios.
- `plot_deployment_diagram` — Schema d'architecture de deploiement (boites et fleches).
- `plot_prevalence` — Effet du ratio d'attaques dans le test sur precision, rappel et PR-AUC.

### Explication de chaque ligne

| N° | instruction | Ce que fait la ligne et pourquoi |
|---|---|---|
| 1 | `"""Figures reproductibles : toutes les figures sont sauvegardees dans results/figures."""` | Documentation : Figures reproductibles : toutes les figures sont sauvegardees dans results/figures. — elle explique le but, pas une action. |
| 3 | `from __future__ import annotations` | Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas. |
| 5 | `from pathlib import Path` | Importe Path depuis `pathlib` : on l'utilise directement, sans préfixe. |
| 6 | `from typing import Any` | Importe Any depuis `typing` : on l'utilise directement, sans préfixe. |
| 8 | `import matplotlib` | Importe `matplotlib` : rend ses fonctions disponibles avec le préfixe `matplotlib`. |
| 9 | `matplotlib.use("Agg")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 10 | `import matplotlib.pyplot as plt` | Importe `matplotlib.pyplot` : rend ses fonctions disponibles avec le préfixe `matplotlib.pyplot`. |
| 11 | `import numpy as np` | Importe `numpy` : rend ses fonctions disponibles avec le préfixe `numpy`. |
| 12 | `import pandas as pd` | Importe `pandas` : rend ses fonctions disponibles avec le préfixe `pandas`. |
| 13 | `from sklearn.metrics import precision_recall_curve, roc_curve` | Importe precision_recall_curve, roc_curve depuis `sklearn.metrics` : on l'utilise directement, sans préfixe. |
| 15 | `COLORS = {"normal": "#2b7bba", "attack": "#d1495b"}` | Stocke le résultat de droite dans `COLORS`. |
| 18 | `def _save(fig, path: str ¦ Path) -> None:` | Définit la fonction `_save`. |
| 19 | `Path(path).parent.mkdir(parents=True, exist_ok=True)` | Crée le dossier de sortie avec ses parents si nécessaire. |
| 20 | `fig.savefig(path, dpi=150, bbox_inches="tight")` | Appelle `savefig` : enregistre la figure en PNG dans results/figures. |
| 21 | `plt.close(fig)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 24 | `def plot_class_distribution(family_counts: dict[str, int], path: str ¦ Path) -> None:` | Définit la fonction `plot_class_distribution`. |
| 25 | `families = {k: v for k, v in family_counts.items() if k != "Normal"}` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 26 | `labels = ["Normal"] + sorted(families, key=families.get, reverse=True)` | Stocke le résultat de droite dans `labels`. |
| 27 | `values = [family_counts.get("Normal", 0)] + [families[k] for k in labels[1:]]` | Stocke le résultat de droite dans `values`. |
| 28 | `fig, ax = plt.subplots(figsize=(9, 4.5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 29 | `bars = ax.bar(labels, values, color=[COLORS["normal"]] + [COLORS["attack"]] * len(families))` | Stocke le résultat de droite dans `bars`. |
| 30 | `ax.set_yscale("log")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 31 | `ax.set_ylabel("Nombre de flux (echelle log)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 32 | `ax.set_title("Composition du jeu UNSW-NB15 apres nettoyage")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 33 | `ax.tick_params(axis="x", rotation=35)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 34 | `for b, v in zip(bars, values):` | Boucle : pour chaque élément de `zip(bars, values)`, place-le dans `b, v` et exécute le bloc indenté. |
| 35 | `ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=8)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 36 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 37 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 40 | `def plot_feature_boxplots(df: pd.DataFrame, path: str ¦ Path) -> None:` | Définit la fonction `plot_feature_boxplots`. |
| 41 | `features = ["sbytes", "dbytes", "dur", "rate", "sttl", "dttl", "sload", "ct_dst_ltm"]` | Stocke le résultat de droite dans `features`. |
| 42 | `is_attack = df["label"].to_numpy() == 1` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 43 | `fig, axes = plt.subplots(2, 4, figsize=(14, 7))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 44 | `rng = np.random.default_rng(42)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 45 | `sample = rng.choice(len(df), size=min(4000, len(df)), replace=False)` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 46 | `for ax, col in zip(axes.ravel(), features):` | Boucle : pour chaque élément de `zip(axes.ravel(), features)`, place-le dans `ax, col` et exécute le bloc indenté. |
| 47 | `vals = pd.to_numeric(df[col], errors="coerce").to_numpy()[sample]` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 48 | `log_vals = np.log1p(np.maximum(np.nan_to_num(vals), 0))` | Appelle `log1p` : remplace x par log(1+x) : comprime les grandes valeurs. |
| 49 | `ax.boxplot([log_vals[~is_attack[sample]], log_vals[is_attack[sample]]],` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 50 | `tick_labels=["Normal", "Attaque"], showfliers=False)` | Stocke le résultat de droite dans `tick_labels`. |
| 51 | `ax.set_title(f"{col} (log1p)")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 52 | `fig.suptitle("Distributions normal / attaque pour quelques variables cles")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 53 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 54 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 57 | `def plot_correlation_heatmap(df: pd.DataFrame, path: str ¦ Path) -> None:` | Définit la fonction `plot_correlation_heatmap`. |
| 58 | `num = df.select_dtypes(include=[np.number]).drop(columns=["label"], errors="ignore")` | Appelle `drop` : supprime des colonnes ou des lignes inutiles. |
| 59 | `rng = np.random.default_rng(42)` | Appelle `default_rng` : crée un générateur aléatoire avec une graine fixe. |
| 60 | `idx = rng.choice(len(num), size=min(6000, len(num)), replace=False)` | Appelle `choice` : tire des indices au hasard de façon reproductible. |
| 61 | `corr = num.iloc[idx].corr()` | Stocke le résultat de droite dans `corr`. |
| 62 | `fig, ax = plt.subplots(figsize=(11, 9))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 63 | `im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)` | Stocke le résultat de droite dans `im`. |
| 64 | `ax.set_xticks(range(len(corr.columns)))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 65 | `ax.set_yticks(range(len(corr.columns)))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 66 | `ax.set_xticklabels(corr.columns, rotation=90, fontsize=6)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 67 | `ax.set_yticklabels(corr.columns, fontsize=6)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 68 | `fig.colorbar(im, ax=ax, shrink=0.8)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 69 | `ax.set_title("Matrice de correlation (echantillon normal+attaque, 6 000 flux)")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 70 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 71 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 74 | `def plot_projection(Z: np.ndarray, y: np.ndarray, path: str ¦ Path,` | Définit la fonction `plot_projection`. |
| 75 | `title: str, evr: np.ndarray ¦ None = None) -> None:` | Stocke le résultat de droite dans `title`. |
| 76 | `fig, ax = plt.subplots(figsize=(7, 6))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 77 | `for cls, color, label in ((0, COLORS["normal"], "Normal"), (1, COLORS["attack"], "Attaque")):` | Boucle : pour chaque élément de `((0, COLORS["normal"], "Normal"), (1, COLORS["attack"], "Attaque"))`, place-le dans `cls, color, label` et exécute le bloc indenté. |
| 78 | `sel = y == cls` | Stocke le résultat de droite dans `sel`. |
| 79 | `ax.scatter(Z[sel, 0], Z[sel, 1], s=4, alpha=0.35, c=color, label=label)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 80 | `suffix = ""` | Stocke le résultat de droite dans `suffix`. |
| 81 | `if evr is not None:` | Condition : le bloc indenté ne s'exécute que si `evr is not None` est vrai. |
| 82 | `suffix = f" ({100 * evr[0]:.1f} % + {100 * evr[1]:.1f} % de variance)"` | Stocke le résultat de droite dans `suffix`. |
| 83 | `ax.set_title(title + suffix)` | Appelle `set_title` : donne un titre lisible au graphique. |
| 84 | `ax.set_xlabel("Composante 1")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 85 | `ax.set_ylabel("Composante 2")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 86 | `ax.legend(markerscale=3)` | Appelle `legend` : affiche la légende des courbes. |
| 87 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 88 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 91 | `def plot_score_distributions(scores: dict[str, np.ndarray], y: np.ndarray,` | Définit la fonction `plot_score_distributions`. |
| 92 | `path: str ¦ Path) -> None:` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 93 | `fig, axes = plt.subplots(1, len(scores), figsize=(4 * len(scores), 3.6), sharey=True)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 94 | `if len(scores) == 1:` | Condition : le bloc indenté ne s'exécute que si `len(scores) == 1` est vrai. |
| 95 | `axes = [axes]` | Stocke le résultat de droite dans `axes`. |
| 96 | `for ax, (name, s) in zip(axes, scores.items()):` | Boucle : pour chaque élément de `zip(axes, scores.items())`, place-le dans `ax, (name, s)` et exécute le bloc indenté. |
| 97 | `for cls, color, label in ((0, COLORS["normal"], "Normal"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 98 | `(1, COLORS["attack"], "Attaque")):` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 99 | `vals = np.clip(s[y == cls], np.quantile(s, 0.001), np.quantile(s, 0.999))` | Appelle `clip` : borne les valeurs entre deux limites. |
| 100 | `ax.hist(vals, bins=60, density=True, alpha=0.55, color=color, label=label)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 101 | `ax.set_title(name)` | Appelle `set_title` : donne un titre lisible au graphique. |
| 102 | `ax.set_xlabel("Score d'anomalie")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 103 | `axes[0].set_ylabel("Densite")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 104 | `axes[0].legend(fontsize=8)` | Appelle `legend` : affiche la légende des courbes. |
| 105 | `fig.suptitle("Distribution des scores (bornes 0,1 % - 99,9 %)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 106 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 107 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 110 | `def plot_pr_roc(y: np.ndarray, scores: dict[str, np.ndarray], path: str ¦ Path) -> None:` | Définit la fonction `plot_pr_roc`. |
| 111 | `fig, axes = plt.subplots(1, 2, figsize=(12, 5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 112 | `for name, s in scores.items():` | Boucle : pour chaque élément de `scores.items()`, place-le dans `name, s` et exécute le bloc indenté. |
| 113 | `p, r, _ = precision_recall_curve(y, s)` | Appelle `precision_recall_curve` : calcule la courbe précision/rappel pour tous les seuils. |
| 114 | `fpr, tpr, _ = roc_curve(y, s)` | Appelle `roc_curve` : calcule la courbe ROC pour tous les seuils. |
| 115 | `axes[0].plot(r, p, lw=1.6, label=name)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 116 | `axes[1].plot(fpr, tpr, lw=1.6, label=name)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 117 | `axes[0].set(xlabel="Rappel", ylabel="Precision", title="Courbes Precision-Rappel",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 118 | `xlim=(0, 1), ylim=(0, 1.02))` | Stocke le résultat de droite dans `xlim`. |
| 119 | `axes[1].set(xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 120 | `title="Courbes ROC", xlim=(0, 1), ylim=(0, 1.02))` | Stocke le résultat de droite dans `title`. |
| 121 | `for ax in axes:` | Boucle : pour chaque élément de `axes`, place-le dans `ax` et exécute le bloc indenté. |
| 122 | `ax.plot([0, 1], [0, 1], "--", color="grey", lw=0.8)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 123 | `ax.legend(fontsize=8)` | Appelle `legend` : affiche la légende des courbes. |
| 124 | `ax.grid(alpha=0.25)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 125 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 126 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 129 | `def plot_recall_fpr(fpr_tpr: dict[str, tuple[np.ndarray, np.ndarray]], path: str ¦ Path) -> None:` | Définit la fonction `plot_recall_fpr`. |
| 130 | `fig, ax = plt.subplots(figsize=(7.5, 5.5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 131 | `for name, (fpr, tpr) in fpr_tpr.items():` | Boucle : pour chaque élément de `fpr_tpr.items()`, place-le dans `name, (fpr, tpr)` et exécute le bloc indenté. |
| 132 | `ax.plot(fpr, tpr, lw=1.6, label=name)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 133 | `ax.set(xlabel="Taux de faux positifs (FPR)", ylabel="Rappel (TPR)",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 134 | `title="Rappel en fonction du FPR - compromis operationnel",` | Stocke le résultat de droite dans `title`. |
| 135 | `xscale="log", ylim=(0, 1.02))` | Stocke le résultat de droite dans `xscale`. |
| 136 | `ax.grid(alpha=0.3, which="both")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 137 | `ax.legend(fontsize=8)` | Appelle `legend` : affiche la légende des courbes. |
| 138 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 139 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 142 | `def plot_threshold_drift(drift: dict[str, dict[str, dict[str, float]]], path: str ¦ Path) -> None:` | Définit la fonction `plot_threshold_drift`. |
| 143 | `names = ["p95", "p99", "p99.9", "fpr_1pct", "fpr_0.1pct", "mad3"]` | Stocke le résultat de droite dans `names`. |
| 144 | `fig, ax = plt.subplots(figsize=(10, 5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 145 | `x = np.arange(len(names))` | Stocke le résultat de droite dans `x`. |
| 146 | `width = 0.8 / max(len(drift), 1)` | Stocke le résultat de droite dans `width`. |
| 147 | `for i, (model, d) in enumerate(drift.items()):` | Boucle : pour chaque élément de `enumerate(drift.items())`, place-le dans `i, (model, d)` et exécute le bloc indenté. |
| 148 | `vals = [100 * d[n]["fpr_test"] for n in names if n in d]` | Stocke le résultat de droite dans `vals`. |
| 149 | `ax.bar(x + i * width - 0.4 + width / 2, vals, width, label=model)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 150 | `ax.set_xticks(x)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 151 | `ax.set_xticklabels(names)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 152 | `ax.set_ylabel("FPR reel sur le test (%)")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 153 | `ax.set_title("Transfert du seuil validation -> test (derive du FPR)")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 154 | `ax.legend(fontsize=8)` | Appelle `legend` : affiche la légende des courbes. |
| 155 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 156 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 159 | `def plot_family_heatmap(df: pd.DataFrame, path: str ¦ Path,` | Définit la fonction `plot_family_heatmap`. |
| 160 | `metric: str = "recall") -> None:` | Stocke le résultat de droite dans `metric`. |
| 161 | `pivot = df.pivot(index="family", columns="model", values=metric)` | Appelle `pivot` : réorganise le tableau en grille (modèles × métriques). |
| 162 | `fig, ax = plt.subplots(figsize=(9, 6))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 163 | `im = ax.imshow(pivot.to_numpy(), cmap="RdYlGn", vmin=0, vmax=1)` | Appelle `to_numpy` : convertit le tableau pandas en matrice numpy. |
| 164 | `ax.set_xticks(range(len(pivot.columns)))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 165 | `ax.set_yticks(range(len(pivot.index)))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 166 | `ax.set_xticklabels(pivot.columns, rotation=35, ha="right", fontsize=8)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 167 | `ax.set_yticklabels(pivot.index, fontsize=9)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 168 | `for i in range(pivot.shape[0]):` | Boucle : pour chaque élément de `range(pivot.shape[0])`, place-le dans `i` et exécute le bloc indenté. |
| 169 | `for j in range(pivot.shape[1]):` | Boucle : pour chaque élément de `range(pivot.shape[1])`, place-le dans `j` et exécute le bloc indenté. |
| 170 | `ax.text(j, i, f"{pivot.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 171 | `fig.colorbar(im, ax=ax, shrink=0.8)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 172 | `ax.set_title(f"Zero-day par famille - {metric} (seuil p99 sur le normal)")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 173 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 174 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 177 | `def plot_pollution(df: pd.DataFrame, path: str ¦ Path) -> None:` | Définit la fonction `plot_pollution`. |
| 178 | `metrics = ["recall", "fpr", "pr_auc"]` | Stocke le résultat de droite dans `metrics`. |
| 179 | `fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 180 | `for ax, metric in zip(axes, metrics):` | Boucle : pour chaque élément de `zip(axes, metrics)`, place-le dans `ax, metric` et exécute le bloc indenté. |
| 181 | `for model, g in df.groupby("model"):` | Boucle : pour chaque élément de `df.groupby("model")`, place-le dans `model, g` et exécute le bloc indenté. |
| 182 | `g = g.sort_values("pollution_pct")` | Appelle `sort_values` : trie les lignes selon une colonne. |
| 183 | `ax.plot(g["pollution_pct"], g[metric], marker="o", lw=1.6, label=model)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 184 | `ax.set(xlabel="Pollution du train (% d'attaques)", ylabel=metric,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 185 | `title=f"Effet de la pollution - {metric}")` | Stocke le résultat de droite dans `title`. |
| 186 | `ax.grid(alpha=0.25)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 187 | `ax.legend(fontsize=7)` | Appelle `legend` : affiche la légende des courbes. |
| 188 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 189 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 192 | `def plot_feature_importance(names: list[str], importances: np.ndarray,` | Définit la fonction `plot_feature_importance`. |
| 193 | `path: str ¦ Path, title: str, top: int = 15) -> None:` | Stocke le résultat de droite dans `path`. |
| 194 | `order = np.argsort(-importances)[:top]` | Appelle `argsort` : classe les positions du plus grand au plus petit. |
| 195 | `fig, ax = plt.subplots(figsize=(8, 6))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 196 | `ax.barh([names[i] for i in order][::-1], importances[order][::-1], color="#457b9d")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 197 | `ax.set_xlabel("Importance relative")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 198 | `ax.set_title(title)` | Appelle `set_title` : donne un titre lisible au graphique. |
| 199 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 200 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 203 | `def plot_split_diagram(path: str ¦ Path, sizes: dict[str, int] ¦ None = None) -> None:` | Définit la fonction `plot_split_diagram` : Schema du decoupage normal / attaques et des trois scenarios. |
| 204 | `"""Schema du decoupage normal / attaques et des trois scenarios."""` | Documentation : Schema du decoupage normal / attaques et des trois scenarios. — elle explique le but, pas une action. |
| 205 | `fig, ax = plt.subplots(figsize=(11, 5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 206 | `ax.set_xlim(0, 11)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 207 | `ax.set_ylim(0, 5)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 208 | `ax.axis("off")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 209 | `blocks = [` | Stocke le résultat de droite dans `blocks`. |
| 210 | `(0.3, 3.3, 3.0, 1.0, "Trafic NORMAL", "#dce6f1"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 211 | `(4.0, 3.9, 2.0, 0.8, "Train 60 %\n(ajustements)", "#c9e4d0"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 212 | `(6.2, 3.9, 2.0, 0.8, "Validation 20 %\n(seuils)", "#fff0c2"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 213 | `(8.4, 3.9, 2.0, 0.8, "Test 20 %\n(evaluation)", "#f8d7da"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 214 | `(0.3, 1.4, 3.0, 1.0, "ATTAQUES", "#f8d7da"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 215 | `(4.0, 1.0, 2.0, 0.8, "Test 60 %\n(S1, S2)", "#f8d7da"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 216 | `(6.2, 1.0, 2.0, 0.8, "Reglage 10 %\n(seuil F1-max)", "#fff0c2"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 217 | `(8.4, 1.0, 2.0, 0.8, "Pollution 30 %\n(S3)", "#f4c7c3"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 218 | `]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 219 | `for x, y, w, h, label, color in blocks:` | Boucle : pour chaque élément de `blocks`, place-le dans `x, y, w, h, label, color` et exécute le bloc indenté. |
| 220 | `ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=color,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 221 | `edgecolor="#1d3557", lw=1.2))` | Stocke le résultat de droite dans `edgecolor`. |
| 222 | `ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 223 | `for x1, x2, y in ((3.3, 4.0, 4.3), (6.0, 6.2, 4.3), (8.2, 8.4, 4.3),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 224 | `(3.3, 4.0, 1.4), (6.0, 6.2, 1.4), (8.2, 8.4, 1.4)):` | Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble. |
| 225 | `ax.annotate("", xy=(x2, y), xytext=(x1, y),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 226 | `arrowprops=dict(arrowstyle="->", color="#1d3557", lw=1.2))` | Stocke le résultat de droite dans `arrowprops`. |
| 227 | `if sizes:` | Condition : le bloc indenté ne s'exécute que si `sizes` est vrai. |
| 228 | `txt = " ¦ ".join(f"{k}: {v:,}" for k, v in sizes.items()` | Appelle `items` : parcourt les paires clé/valeur d'un dictionnaire. |
| 229 | `if k in ("normal_train", "normal_val", "normal_test",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 230 | `"attack_test", "attack_tuning", "attack_pollution"))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 231 | `ax.text(5.5, 0.25, txt, ha="center", fontsize=8, color="#555555")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 232 | `ax.set_title("Decoupage etanche : aucun echantillon partage entre les jeux")` | Appelle `set_title` : donne un titre lisible au graphique. |
| 233 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 236 | `def plot_deployment_diagram(path: str ¦ Path) -> None:` | Définit la fonction `plot_deployment_diagram` : Schema d'architecture de deploiement (boites et fleches). |
| 237 | `"""Schema d'architecture de deploiement (boites et fleches)."""` | Documentation : Schema d'architecture de deploiement (boites et fleches). — elle explique le but, pas une action. |
| 238 | `fig, ax = plt.subplots(figsize=(12, 4.5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 239 | `ax.set_xlim(0, 12)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 240 | `ax.set_ylim(0, 4.5)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 241 | `ax.axis("off")` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 242 | `boxes = [` | Stocke le résultat de droite dans `boxes`. |
| 243 | `(0.2, 1.4, 1.9, 1.6, "Reseau\n(SPAN/TAP)"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 244 | `(2.6, 1.4, 2.0, 1.6, "Sonde\nZeek / Suricata"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 245 | `(5.2, 1.4, 2.0, 1.6, "Pipeline\nfeatures + score"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 246 | `(7.8, 1.4, 1.9, 1.6, "Seuil + alertes\nSIEM / SOC"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 247 | `(10.3, 1.4, 1.5, 1.6, "Feedback\nrecalibrage"),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 248 | `]` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 249 | `for x, y, w, h, label in boxes:` | Boucle : pour chaque élément de `boxes`, place-le dans `x, y, w, h, label` et exécute le bloc indenté. |
| 250 | `ax.add_patch(plt.Rectangle((x, y), w, h, fill=True,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 251 | `facecolor="#dce6f1", edgecolor="#2b7bba", lw=1.5))` | Stocke le résultat de droite dans `facecolor`. |
| 252 | `ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 253 | `for i in range(len(boxes) - 1):` | Boucle : pour chaque élément de `range(len(boxes) - 1)`, place-le dans `i` et exécute le bloc indenté. |
| 254 | `x1 = boxes[i][0] + boxes[i][2]` | Stocke le résultat de droite dans `x1`. |
| 255 | `x2 = boxes[i + 1][0]` | Stocke le résultat de droite dans `x2`. |
| 256 | `ax.annotate("", xy=(x2 - 0.05, 2.2), xytext=(x1 + 0.05, 2.2),` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 257 | `arrowprops=dict(arrowstyle="->", color="#1d3557", lw=1.5))` | Stocke le résultat de droite dans `arrowprops`. |
| 258 | `ax.text(6, 3.7, "Architecture proposee : connection unique du connu (signatures) et de l'inconnu (anomalies)",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 259 | `ha="center", fontsize=11, color="#1d3557")` | Stocke le résultat de droite dans `ha`. |
| 260 | `ax.text(6, 0.6, "Baseline normale validee -> calibration par segment -> surveillance de la derive",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 261 | `ha="center", fontsize=9, color="#555555")` | Stocke le résultat de droite dans `ha`. |
| 262 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 265 | `def plot_prevalence(df: pd.DataFrame, path: str ¦ Path) -> None:` | Définit la fonction `plot_prevalence` : Effet du ratio d'attaques dans le test sur precision, rappel et PR-AUC. |
| 266 | `"""Effet du ratio d'attaques dans le test sur precision, rappel et PR-AUC."""` | Documentation : Effet du ratio d'attaques dans le test sur precision, rappel et PR-AUC. — elle explique le but, pas une action. |
| 267 | `fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 268 | `for ax, metric in zip(axes, ("precision", "recall", "pr_auc")):` | Boucle : pour chaque élément de `zip(axes, ("precision", "recall", "pr_auc"))`, place-le dans `ax, metric` et exécute le bloc indenté. |
| 269 | `for model, g in df.groupby("model"):` | Boucle : pour chaque élément de `df.groupby("model")`, place-le dans `model, g` et exécute le bloc indenté. |
| 270 | `g = g.sort_values("real_prevalence")` | Appelle `sort_values` : trie les lignes selon une colonne. |
| 271 | `ax.plot(100 * g["real_prevalence"], g[metric], marker="o", lw=1.5,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 272 | `label=model)` | Stocke le résultat de droite dans `label`. |
| 273 | `ax.set(xlabel="Prevalence reelle d'attaques (%)", ylabel=metric,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 274 | `title=f"Impact du desequilibre : {metric}")` | Stocke le résultat de droite dans `title`. |
| 275 | `ax.grid(alpha=0.25)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 276 | `axes[0].legend(fontsize=7)` | Appelle `legend` : affiche la légende des courbes. |
| 277 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 278 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 281 | `def plot_time_f1(df: pd.DataFrame, path: str ¦ Path) -> None:` | Définit la fonction `plot_time_f1`. |
| 282 | `fig, ax = plt.subplots(figsize=(8, 5))` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 283 | `for _, row in df.iterrows():` | Boucle : pour chaque élément de `df.iterrows()`, place-le dans `_, row` et exécute le bloc indenté. |
| 284 | `ax.scatter(row["ms_per_flow"], row["f1"], s=110)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 285 | `ax.annotate(row["model"], (row["ms_per_flow"], row["f1"]), fontsize=8,` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 286 | `xytext=(4, 4), textcoords="offset points")` | Stocke le résultat de droite dans `xytext`. |
| 287 | `ax.set(xscale="log", xlabel="Temps d'inférence (ms/flux, echelle log)",` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 288 | `ylabel="F1 (seuil p99)", title="Compromis detection / latence (scenario S1)")` | Stocke le résultat de droite dans `ylabel`. |
| 289 | `ax.grid(alpha=0.25)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |
| 290 | `fig.tight_layout()` | Appelle `tight_layout` : ajuste les marges pour éviter les texts coupés. |
| 291 | `_save(fig, path)` | Exécute cette instruction dans l'ordre du programme : elle prépare ou finalise une étape du calcul. |

\newpage

# Ce qu'il faut retenir du code

- Le point d'entrée est unique : `scripts/run_all.py`.
- Les cinq détecteurs sont interchangeables grâce à `fit` / `score_samples`.
- Le prétraitement et les seuils sont ajustés sur le normal, jamais sur le test.
- Les trois scénarios S1/S2/S3 répondent à trois questions distinctes.
- Tous les chiffres sont écrits dans `results/tables/` par le code : rien n'est saisi à la main.
