# Détection d'anomalies non supervisée — attaques zero-day (UNSW-NB15)

Projet Master 1 AASR, sujet 2. On entraîne cinq détecteurs sur du **trafic réseau normal uniquement**, puis on mesure leur capacité à détecter des attaques jamais vues.

Méthodes comparées : Isolation Forest, One-Class SVM, LOF, autoencodeur, K-means.

> Tous les chiffres proviennent d'exécutions réelles de `python scripts/run_all.py` (graine 42). Rien n'est codé en dur.

👉 **Créer le rapport professionnel :** donner `report/brief_agent_rapport.md` à un agent IA.
👉 **Les 14 étapes en détail, avec le pourquoi :** `report/etapes_projet_detaillees.pdf` (16 pages).
👉 **Chaque ligne de code expliquée :** `report/guide_code.pdf` (79 pages).

## Installation

Python 3.10+ (testé sur Python 3.14, Windows 11, CPU i5-1135G7, 16 Go RAM).

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py
```

UNSW-NB15 est choisi plutôt que CIC-IDS2017 : CSV légers (~12 Mo), 9 familles d'attaques, étiquetage plus fiable. Les données brutes ne sont pas versionnées (voir `.gitignore`).

## Reproduire

```bash
python scripts/run_all.py
```

Sorties : `results/tables/` (CSV, JSON, synthèse `summary.md`) et `results/figures/` (18 PNG).

Pour un test rapide du pipeline : `python scripts/run_all.py --quick`.

## Protocole

- **S1 — Baseline** : entraînement sur le normal, test sur normal + toutes les attaques.
- **S2 — Zero-day** : une famille d'attaque est totalement cachée, y compris pour le réglage du seuil.
- **S3 — Pollution** : 0/1/5/10 % d'attaques injectées dans le train, avec le seuil du modèle propre.

Découpage : normal 60 % train / 20 % validation / 20 % test ; attaques 10 % réglage / 60 % test / 30 % pollution. Audit par hachage : 0 recouvrement entre les jeux. Scaler, encodeur, sélection de variables et seuils ajustés sans jamais voir le test.

Chaque détecteur expose `fit(X)` et `score_samples(X)` avec la convention **score grand = anomalie**. Quatre stratégies de seuil sont comparées : percentiles 95/99/99,9, F1-max, FPR cible, médiane + k·MAD.

## Résultats clés (seuil p99, 1 % de fausses alertes visé)

| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0.945 | 0.075 | 0.140 | 0.886 | 0.756 | 0.0128 | 0.0130 |
| One-Class SVM | 0.977 | 0.150 | 0.260 | 0.818 | 0.557 | 0.0105 | 0.1000 |
| LOF | 0.980 | 0.200 | 0.333 | **0.947** | 0.874 | 0.0121 | 0.0516 |
| Autoencodeur | 0.984 | 0.229 | **0.371** | 0.929 | 0.808 | 0.0106 | 0.0008 |
| K-means | 0.937 | 0.057 | 0.107 | 0.868 | 0.730 | 0.0112 | 0.0007 |

L'autoencodeur a le meilleur F1 ; le LOF la meilleure PR-AUC. En zero-day, `Generic` est bien détectée (rappel 0,730) alors que `Shellcode` et `Analysis` sont quasi invisibles. À 10 % de pollution, le rappel moyen passe de 0,142 à 0,034. Aucun score ≥ 0,98 de F1 ou ≥ 0,99 de PR-AUC n'a été observé.

Rapport professionnel : `report/rapport.pdf` (14 pages, logo de l'Université de Béjaïa, BELMOKHTAR Lounes, BEN CHERIF Amine, encadrement Dr. CHERIFI, année 2026-2027). Source Markdown : `report/rapport.md`, consignes de rédaction : `report/brief_agent_rapport.md`. Détails complémentaires : `results/tables/summary.md` et `slides/soutenance.pptx` (15 diapositives avec notes de présentation · 14 min 30).

## Structure

```
README.md, requirements.txt, .gitignore
data/raw/, data/processed/   # non versionnés
notebooks/                   # 01 exploration, 02 prétraitement, 03 modèles, 04 analyse critique
src/                         # chargement, prétraitement, sélection, modèles, seuils,
                             # évaluation, expériences, visualisation
scripts/                     # download_data.py, run_all.py
results/figures/, results/tables/
report/                      # rapport.md/pdf + brief_agent_rapport.md (consignes)
                             # + etapes_projet_detaillees.md/pdf
                             # + guide_code.md/pdf + build_pdf.py
slides/                      # soutenance.pptx
scripts/build_code_guide.py  # génère le guide ligne par ligne depuis le code source
```

## Sources

- UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15>
- Classement train/test inversé : <https://github.com/sheatsley/datasets>
- scikit-learn : <https://scikit-learn.org/stable/>
- PyTorch : <https://pytorch.org/docs/stable/>
- ReportLab : <https://www.reportlab.com/docs/reportlab-userguide.pdf>
- python-pptx : <https://python-pptx.readthedocs.io/>

Bibliographie complète (articles originaux) : section 13 du `report/brief_agent_rapport.md`.

## Limites

Le jeu date de 2015 et reste synthétique. À FPR ≈ 1 %, le rappel global plafonne à 0,23 : la précision élevée vient surtout du déséquilibre du test. Les familles rares ont peu d'exemples. Le seuil p99 est un choix opérationnel, pas une vérité. Aucun résultat ne garantit un comportement identique sur du trafic réel chiffré actuel.
