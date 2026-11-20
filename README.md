# Détection d'anomalies non supervisée — attaques zero-day (UNSW-NB15)

Projet universitaire Master 1 **AASR**, sujet 2 : entraîner des détecteurs sur du
trafic **normal uniquement**, puis mesurer leur capacité à détecter des familles
d'attaques jamais vues. Les cinq méthodes comparées sont Isolation Forest,
One-Class SVM, Local Outlier Factor, autoencodeur et K-means.

> Tous les chiffres du rapport, des figures et des slides proviennent d'exécutions
> réelles de `scripts/run_all.py`. Aucun résultat n'est codé en dur.

## 1. Installation

Python 3.10+ (testé sur Python 3.14, Windows 11, CPU i5-1135G7, 16 Go de RAM).

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` fixe les versions exactes des librairies utilisées.

## 2. Données

Le jeu [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) est
téléchargé automatiquement (fichiers CSV déjà découpés, ~12 Mo) :

```bash
python scripts/download_data.py
```

Miroir public utilisé :
<https://github.com/ColdAsYou165/dataset_UNSWNB15/tree/main/%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86>.
Les données brutes ne sont **jamais** versionnées (voir `.gitignore`). Si le
téléchargement automatique échoue, placez les deux fichiers CSV dans `data/raw/`.

**Choix du dataset justifié** :_csv plus légers que CIC-IDS2017 (≥ 1 Go), 9 familles
d'attaques, étiquetage plus fiable (CIC-IDS2017 contient des erreurs connues).

## 3. Reproduction complète

```bash
python scripts/run_all.py            # expériences complètes (quelques dizaines de minutes)
python scripts/run_prevalence.py     # sensibilité à la prévalence (figure 18)
python scripts/build_notebooks.py    # régénère les 4 notebooks d'analyse
python scripts/build_jupyter_guide.py # notebook complet + guide PDF ligne par ligne
python report/build_report_md.py     # rapport Markdown depuis les CSV de résultats
python report/build_pdf.py           # rapport PDF depuis report/rapport.md
python slides/build_slides.py        # support de soutenance PPTX
```

Pour une vérification rapide du pipeline sur de petits échantillons :

```bash
python scripts/run_all.py --quick
```

Une expérience complémentaire mesure l'effet du taux d'attaques dans le test
(1/5/20/50 %) avec le seuil figé :

```bash
python scripts/run_prevalence.py
```

Les résultats sont écrits dans `results/tables/` (CSV, JSON) et
`results/figures/` (PNG). Le fichier `results/tables/summary.md` donne la
synthèse générée automatiquement.

**Travailler soi-même dans Jupyter** : ouvrez
`notebooks/00_projet_complet.ipynb`. Il rejoue tout le projet, cellule par
cellule, avec du code autonome (aucun import de `src/`) et une table qui
explique chaque ligne. Le même contenu est imprimé dans
`report/guide_code.pdf` (21 pages). Ce notebook écrit ses propres résultats
dans `results/jupyter/` pour ne pas écraser l'exécution de référence. Exécuté
avec la graine 42, il reproduit exactement les métriques S1 et S3 du rapport
(vérification : `python scripts/check_notebook.py`). Relancer le générateur
avec `--force` écrase les sorties déjà calculées du notebook.

## 4. Protocole (anti-fuite)

- **S1 — Baseline** : entraînement sur 100 % de trafic normal (partie train),
  test sur normal_test + toutes les attaques.
- **S2 — Zero-day par famille** : pour chaque famille F, test sur normal_test + F,
  F absente du réglage (y compris du seuil F1-max).
- **S3 — Pollution** : 0 %, 1 %, 5 %, 10 % d'attaques injectées dans le train,
  ré-entraînement de tous les modèles, seuil fixé sur le modèle propre.

Découpage : normal 60 % train / 20 % validation / 20 % test ; attaques 60 % test /
10 % réglage / 30 % pollution. Un audit par hachage des lignes vérifie l'absence
de recouvrement (`results/tables/audit_decoupage.json`). Scaler, encodeur,
sélection de variables et seuils sont ajustés uniquement sur le normal du train
ou de la validation.

Chaque détecteur expose `fit(X)` et `score_samples(X)` avec la convention
**score grand = anomalie**, ce qui permet de calculer PR-AUC/ROC-AUC et de
comparer quatre stratégies de seuil (percentiles 95/99/99,9, F1-max, FPR cible,
médiane + k·MAD).

## 5. Structure du dépôt

```
README.md, requirements.txt, .gitignore
data/raw/            # non versionné
data/processed/      # non versionné
notebooks/           # 00 projet complet (Jupyter), 01 exploration, 02 prétraitement,
                     # 03 modèles, 04 analyse critique
src/                 # data_loading, preprocessing, feature_selection, models,
                     # thresholding, evaluation, experiments, visualization
scripts/             # download_data, run_all, run_prevalence, build_notebooks
results/figures/     # figures générées
results/tables/      # métriques CSV + audits JSON + synthèse
report/              # rapport.md/pdf + guide_code.md/pdf + build_report_md.py + build_pdf.py
slides/              # soutenance.pptx + build_slides.py
```

## 6. Résultats clés (exécution réelle, graine 42)

Seuil p99 choisi sur la validation normale (1 % de FPR visé) :

| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0.945 | 0.075 | 0.140 | 0.886 | 0.756 | 0.0128 | 0.0130 |
| One-Class SVM | 0.977 | 0.150 | 0.260 | 0.818 | 0.557 | 0.0105 | 0.1000 |
| LOF | 0.980 | 0.200 | 0.333 | 0.947 | 0.874 | 0.0121 | 0.0516 |
| Autoencodeur | 0.984 | 0.229 | 0.371 | 0.929 | 0.808 | 0.0106 | 0.0008 |
| K-means | 0.937 | 0.057 | 0.107 | 0.868 | 0.730 | 0.0112 | 0.0007 |

Points saillants : l'autoencodeur a le meilleur F1 (0,371) et le débit le plus
élevé, le LOF la meilleure PR-AUC (0,947). Le rappel reste limité à FPR ≈ 1 % —
c'est le compromis opérationnel central. En zero-day par famille, `Generic` est
bien détectée (rappel jusqu'à 0,730) alors que `Shellcode` et `Analysis` sont
quasi invisibles (≤ 0,09). À 10 % de pollution, le rappel moyen passe de
0,142 à 0,034 (-0,108). Aucun score ≥ 0,98 de F1 ou ≥ 0,99 de PR-AUC n'a été
observé.

Détails complets : `results/tables/summary.md`, les CSV de métriques, les
figures et le rapport PDF.

## 7. Sources citées

- UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15>
- Référence du classement train/test inversé : <https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py>
- Documentation scikit-learn (IF, One-Class SVM, LOF, K-means, métriques) : <https://scikit-learn.org/stable/>
- PyTorch : <https://pytorch.org/docs/stable/generated/torch.nn.Module.html>
- ReportLab : <https://www.reportlab.com/docs/reportlab-userguide.pdf>
- python-pptx : <https://python-pptx.readthedocs.io/>

La bibliographie complète (articles originaux inclus) se trouve dans le rapport.
