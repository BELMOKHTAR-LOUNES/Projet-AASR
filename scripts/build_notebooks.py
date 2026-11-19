#!/usr/bin/env python3
"""Cree les quatre notebooks du projet (contenu original, reproductible).

Reference : https://nbformat.readthedocs.io/
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "notebooks"

SETUP = """from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd()  # lancer Jupyter depuis la racine du depôt
sys.path.insert(0, str(ROOT / "src"))
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
SEED = 42
print("Racine du projet :", ROOT)
"""

SHOW = """from IPython.display import Image, display
def show(name):
    p = FIGURES / name
    if p.exists():
        display(Image(str(p), width=900))
    else:
        print("Figure absente :", p)
"""


def write(name: str, cells: list[tuple[str, str]]) -> None:
    nb = nbf.v4.new_notebook()
    nb.cells = [nbf.v4.new_markdown_cell(text) if kind == "md" else nbf.v4.new_code_cell(text)
                for kind, text in cells]
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10+"},
    }
    path = NB / name
    nbf.write(nb, path)
    print("[save]", path)


def main() -> None:
    write("01_exploration.ipynb", [
        ("md", "# 01 — Exploration des données UNSW-NB15\n\n"
               "Objectif : décrire le jeu, repérer les variables suspectes et visualiser "
               "la séparation normal / attaque. Toutes les statistiques sont recalculées "
               "à partir des CSV bruts ; aucune donnée n'est inventée."),
        ("code", SETUP),
        ("code", "from data_loading import load_raw, audit_and_clean\n"
                 "df, audit = audit_and_clean(load_raw(ROOT / 'data' / 'raw'))\n"
                 "print('Lignes après nettoyage :', len(df))\n"
                 "print('Doublons retirés :', audit['duplicate_rows_removed'])\n"
                 "print('Colonnnes constantes retirées :', audit['constant_columns_removed'])\n"
                 "print('Classes :', audit['class_counts'])\n"
                 "df.head()"),
        ("code", "fam = (df.loc[df['label'] == 1, 'attack_cat']\n"
                 "         .value_counts().rename('nombre').to_frame())\n"
                 "fam"),
        ("code", SHOW + "\nshow('01_classes.png')\nshow('02_boxplots.png')"),
        ("code", "show('03_correlation.png')"),
        ("code", "show('04_pca.png')\nshow('05_tsne.png')"),
        ("md", "### Points de vigilance relevés\n\n"
               "- `id` est un identifiant de ligne : supprimé avant tout entraînement.\n"
               "- Les compteurs (`ct_*`) et volumes (`sbytes`, `dbytes`) sont très asymétriques : log1p.\n"
               "- Certaines variables sont fortement corrélées : filtre à 0,95.\n"
               "- Les attaques rares (Worms, Shellcode) rendent la précision fragile."),
    ])

    write("02_preprocessing_features.ipynb", [
        ("md", "# 02 — Prétraitement et sélection de variables\n\n"
               "Règle d'or : scaler, encodeur et sélection sont ajustés **uniquement** sur le "
               "trafic normal d'entraînement. Les categories rares/inconnues sont regroupées."),
        ("code", SETUP),
        ("code", "import json\n"
                 "meta = json.loads((TABLES / 'preprocessing_metadata.json').read_text(encoding='utf-8'))\n"
                 "print('Variables numériques :', len(meta['numeric_cols']))\n"
                 "print('Variables catégorielles :', meta['categorical_cols'])\n"
                 "print('log1p appliqué à :', meta['log_cols'])\n"
                 "print('Catégories conservées (extrait) :',\n"
                 "      {k: v[:8] for k, v in meta['kept_categories'].items()})"),
        ("code", "sel = json.loads((TABLES / 'feature_selection_report.json').read_text(encoding='utf-8'))\n"
                 "print({k: v for k, v in sel.items() if k not in ('dropped_constant', 'dropped_correlated')})\n"
                 "print('Variables éliminées (corrélation) :', sel['dropped_correlated'])"),
        ("code", "imp = pd.read_csv(TABLES / 'feature_importance.csv')\n"
                 "imp.sort_values('rf_importance', ascending=False).head(15)"),
        ("code", SHOW + "\nshow('14_importance_rf.png')\nshow('15_importance_mi.png')"),
        ("md", "### Compromis méthodologique\n\n"
               "L'importance RandomForest et l'information mutuelle utilisent des labels "
               "d'attaques : elles sont présentées comme analyse/benchmark optimiste, jamais "
               "comme sélection officielle du protocole zero-day (où ces labels n'existent pas)."),
    ])

    write("03_modeles_et_evaluation.ipynb", [
        ("md", "# 03 — Modèles et évaluation\n\n"
               "Cinq détecteurs, une interface commune `fit` / `score_samples`. "
               "Les scores et métriques ci-dessous proviennent de l'exécution de "
               "`python scripts/run_all.py`."),
        ("code", SETUP),
        ("code", "s1 = pd.read_csv(TABLES / 's1_metrics.csv')\n"
                 "p99 = s1[s1['threshold_name'] == 'p99']\n"
                 "p99[['model', 'precision', 'recall', 'f1', 'pr_auc', 'roc_auc', 'fpr', 'ms_per_flow']]"),
        ("code", "tf = pd.read_csv(TABLES / 's1_threshold_free_metrics.csv')\n"
                 "tf[['model', 'pr_auc', 'roc_auc', 'fpr', 'false_alerts_per_day', 'train_seconds']]"),
        ("code", "pd.read_csv(TABLES / 'cv_summary.csv')"),
        ("code", SHOW + "\nshow('06_scores.png')\nshow('07_pr_roc.png')\nshow('08_recall_fpr.png')"),
        ("code", "z = np.load(TABLES / 's1_scores.npz', allow_pickle=True)\n"
                 "y = z['y']\n"
                 "print('Taille du test S1 :', len(y), '| prévalence attaques :', round(float(y.mean()), 4))\n"
                 "for name in ['isolation_forest', 'one_class_svm', 'lof', 'autoencoder', 'kmeans']:\n"
                 "    print(name, 'score moyen normal / attaque :',\n"
                 "          round(float(z[name][y == 0].mean()), 4),\n"
                 "          round(float(z[name][y == 1].mean()), 4))"),
        ("md", "### Lecture\n\n"
               "PR-AUC et ROC-AUC sont calculés sur les scores continus (indépendants du seuil). "
               "Les métriques F1/rappel/FPR sont données pour chaque stratégie de seuil dans "
               "`s1_metrics.csv`. Le coût opérationnel suppose 1 000 000 flux/jour et "
               "200 alertes traitables par analyste/jour."),
    ])

    write("04_analyse_critique.ipynb", [
        ("md", "# 04 — Analyse critique\n\n"
               "Fuite de données, faux positifs/négatifs, pollution, biais du dataset et "
               "généralisation. Chaque affirmation est appuyée par une table produite par le code."),
        ("code", SETUP),
        ("code", "import json\n"
                 "audit = json.loads((TABLES / 'audit_nettoyage.json').read_text(encoding='utf-8'))\n"
                 "split = json.loads((TABLES / 'audit_decoupage.json').read_text(encoding='utf-8'))\n"
                 "print('Doublons :', audit['duplicate_rows_removed'])\n"
                 "print('Chevauchements de splits (hachage) :', split['hash_overlaps'])\n"
                 "print('Tailles des jeux :', split['split_sizes'])"),
        ("code", "s2 = pd.read_csv(TABLES / 's2_family_metrics.csv')\n"
                 "p99 = s2[s2['threshold_name'] == 'p99']\n"
                 "p99.pivot(index='family', columns='model', values='recall').round(3)"),
        ("code", SHOW + "\nshow('11_zero_day_families_recall.png')\nshow('12_zero_day_families_pr_auc.png')"),
        ("code", "s3 = pd.read_csv(TABLES / 's3_pollution.csv')\n"
                 "s3.pivot(index='model', columns='pollution_pct', values='recall').round(3)"),
        ("code", "show('13_pollution.png')\nshow('09_threshold_drift.png')"),
        ("code", "perm = pd.read_csv(TABLES / 'sanity_flags.csv')\n"
                 "print('Scores suspects (>0.98 F1 ou >0.99 PR-AUC) :', len(perm))\n"
                 "perm"),
        ("code", "ci = pd.read_csv(TABLES / 'bootstrap_ci.csv')\n"
                 "ci[ci['metric'] == 'f1'][['model', 'mean', 'lo', 'hi']]"),
        ("md", "### Synthèse critique\n\n"
               "- Les familles proches du trafic normal sont les moins bien détectées : cohérent avec un score de distance.\n"
               "- Le FPR mesuré sur le test peut dériver par rapport au FPR visé sur la validation : calibrer par segment.\n"
               "- La pollution dégrade la détection : la pureté de la baseline doit être validée avant déploiement.\n"
               "- Jeu de 2015 généré en laboratoire : pas de trafic chiffré moderne, généralisation limitée.\n"
               "- Aucun résultat n'est présenté sans son audit de fuite et son intervalle de confiance."),
    ])


if __name__ == "__main__":
    main()
