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
python scripts/build_notebooks.py    # régénère les 4 notebooks
python report/build_pdf.py           # rapport PDF depuis report/rapport.md
python slides/build_slides.py        # support de soutenance PPTX
```

Pour une vérification rapide du pipeline sur de petits échantillons :

```bash
python scripts/run_all.py --quick
```

Les résultats sont écrits dans `results/tables/` (CSV, JSON) et
`results/figures/` (PNG). Le fichier `results/tables/summary.md` donne la
synthèse générée automatiquement.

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
notebooks/           # 01 exploration, 02 prétraitement, 03 modèles, 04 analyse critique
src/                 # data_loading, preprocessing, feature_selection, models,
                     # thresholding, evaluation, experiments, visualization
scripts/             # download_data, run_all, build_notebooks
results/figures/     # figures générées
results/tables/      # métriques CSV + audits JSON + synthèse
report/              # rapport.md + rapport.pdf + build_pdf.py
slides/              # soutenance.pptx + build_slides.py
```

## 6. Résultats clés

Voir `results/tables/summary.md` (généré à partir des exécutions) et le rapport
`report/rapport.pdf`. Le tableau final comparatif, les courbes de dégradation par
pollution et les intervalles de confiance bootstrap y sont reportés.

## 7. Sources citées

- UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15>
- Référence du classement train/test inversé : <https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py>
- Documentation scikit-learn (IF, One-Class SVM, LOF, K-means, métriques) : <https://scikit-learn.org/stable/>
- PyTorch : <https://pytorch.org/docs/stable/generated/torch.nn.Module.html>
- ReportLab : <https://www.reportlab.com/docs/reportlab-userguide.pdf>
- python-pptx : <https://python-pptx.readthedocs.io/>

La bibliographie complète (articles originaux inclus) se trouve dans le rapport.
