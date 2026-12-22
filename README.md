# Détection d'anomalies non supervisée — attaques zero-day (UNSW-NB15)

**Projet de fin de cycle — Master 1 AASR (sujet 2)**
Réalisé par **BELMOKHTAR Lounes** et **BEN CHERIF Amine** · Encadré par **Dr. CHERIFI** · Année universitaire **2026-2027**

On entraîne cinq détecteurs sur du **trafic réseau normal uniquement**, puis on mesure leur capacité à repérer des attaques jamais vues à l'entraînement, sans signature ni étiquette d'attaque.

> **Règle de transparence :** tous les chiffres de ce dépôt proviennent d'une exécution réelle de `python scripts/run_all.py` (graine 42, durée 991,5 s). Aucun résultat n'est estimé ni codé en dur.

---

## 1. Ce que le lecteur doit comprendre du projet

### 1.1 Le problème
Un IDS à signatures ne reconnaît que les attaques déjà connues. Une attaque inédite (*zero-day*) ne correspond à aucune règle. La détection d'anomalies non supervisée propose une autre approche : **apprendre la forme du trafic normal** et signaler tout ce qui s'en écarte. On ne cherche donc pas à classifier des familles d'attaques, mais à répondre à une question binaire : *« ce flux est-il suspect ? »*.

### 1.2 Le jeu de données et le nettoyage
**UNSW-NB15** est retenu plutôt que CIC-IDS2017 : CSV légers, 9 familles d'attaques, étiquetage plus fiable. Les deux CSV officiels (257 673 lignes) sont fusionnés, puis :

- suppression de la colonne `id` (identifiant non prédictif) et de **94 928 doublons** → **162 745 lignes** (85 722 normales, 77 023 attaques) ;
- transformation `log(1 + x)` des variables numériques très asymétriques, centrage-réduction par médiane / écart interquartile, bornage à ±5, regroupement des modalités rares, encodage one-hot ;
- sélection de variables sans regarder les étiquettes d'attaque : **60 → 51 variables** (variance et corrélation > 0,95).

**Piège important documenté :** le découpage officiel des CSV UNSW-NB15 est inversé (le fichier « testing » contient une grande partie du train). Le code ne s'y fie pas : il fusionne les deux fichiers et refait son propre découpage.

### 1.3 Le protocole anti-fuite (point central)
Pour qu'un résultat zero-day soit crédible, aucune information sur les attaques de test ne doit fuir dans l'entraînement :

- **normal** : 60 % train / 20 % validation / 20 % test (plafonds 20 000 / 5 000 / 10 000) ;
- **attaques** : 10 % pour le réglage des seuils, 60 % pour le test, 30 % pour la pollution ; répartition **famille par famille** ;
- **audit par hachage** : `hash_overlaps = {}` (aucun recouvrement entre les jeux) ;
- le scaler, l'encodeur, la sélection de variables et les seuils sont ajustés **uniquement sur `normal_train` / validation**.

### 1.4 Les trois scénarios et les cinq détecteurs
| Scénario | Question posée | Montage |
|---|---|---|
| **S1 — Baseline** | La détection fonctionne-t-elle sur des attaques connues ? | Entraînement sur le normal, test sur normal + toutes les attaques |
| **S2 — Zero-day** | Détecte-t-on une famille totalement inconnue ? | Une famille est retirée du train **et** du réglage ; le seuil est recalculé par F1-max sans elle |
| **S3 — Pollution** | Que se passe-t-il si des attaques se glissent dans le train ? | 0 / 1 / 5 / 10 % d'attaques injectées, seuil figé à celui du modèle propre |

Cinq détecteurs partagent la même interface `fit(X)` / `score_samples(X)` avec la convention **score élevé = suspect** : **Isolation Forest**, **One-Class SVM**, **LOF**, **autoencodeur** (PyTorch, 51→64→32→16→32→64→51) et **K-means**. Quatre stratégies de seuil sont comparées : percentiles 95/99/99,9, F1-max, FPR cible, médiane + k·MAD. Le **seuil p99 sur la validation normale** (≈ 1 % de fausses alertes) sert de référence principale.

### 1.5 Les résultats réels (S1, seuil p99)
| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

### 1.6 Ce qu'il faut retenir (et ne pas conclure)
- **Aucun score « parfait »** : le meilleur F1 est **0,371** (autoencodeur), la meilleure PR-AUC **0,947** (LOF). Aucun F1 ≥ 0,98 ni PR-AUC ≥ 0,99 n'a été observé ; `sanity_flags.csv` est vide.
- La précision élevée vient surtout du **déséquilibre** du jeu, pas d'une détection efficace : à 1 % de FPR, le rappel plafonne à 0,229.
- En **zero-day (S2)**, les familles sont très inégales : rappel de l'autoencodeur **0,730** sur `Generic`, mais **0,014** sur `Shellcode`.
- Sous **pollution (S3)**, le rappel moyen de l'autoencodeur chute de **0,142** (0 %) à **0,034** (10 %) : la baseline non supervisée est fragile.
- **Contre-exemple de fuite volontairement rejeté :** une sélection supervisée par Random Forest atteint une PR-AUC de 0,992 parce qu'elle utilise l'étiquette ; elle n'est pas retenue.
- **Limites :** UNSW-NB15 date de 2015 et reste synthétique ; le seuil p99 est un choix opérationnel, pas une vérité ; rien ne garantit un comportement identique sur du trafic réel chiffré actuel.

---

## 2. Livrables à consulter

| Fichier | Contenu |
|---|---|
| `report/rapport.pdf` | **Rapport professionnel, 14 pages** : page de garde avec logo de l'Université de Béjaïa, 11 sections, glossaire de 47 abréviations, 10 tableaux, 8 figures, bibliographie |
| `report/rapport.md` | Source Markdown modifiable du rapport (régénère le PDF) |
| `slides/soutenance.pptx` | **15 diapositives** avec notes de présentation (~14 min 30) |
| `report/etapes_projet_detaillees.pdf` | **16 pages** : les 14 étapes du projet, le *pourquoi* de chaque choix |
| `report/guide_code.pdf` | **79 pages** : explication **ligne par ligne** du code source |
| `results/tables/summary.md` | Synthèse chiffrée générée par le pipeline (S1, CV, S2, S3, audits) |
| `results/figures/` | Les 18 figures produites par le pipeline (dont 8 dans le rapport, 4 dans les slides) |

Sources Markdown et PDF sont fournis ensemble : les `.md` permettent de modifier, les `.pdf` d'imprimer et de remettre directement.

---

## 3. Reproduire le projet

Prérequis : Python 3.10+ (testé sur Python 3.14, Windows 11, CPU i5-1135G7, 16 Go RAM).

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py   # télécharge les 2 CSV UNSW-NB15 dans data/raw/
python scripts/run_all.py         # pipeline complet (~16 min, graine 42)
```

- Test rapide du pipeline : `python scripts/run_all.py --quick`.
- Les données brutes ne sont **pas versionnées** (voir `.gitignore`) : elles sont téléchargées localement par `download_data.py`.
- Régénérer les PDF depuis leur source Markdown :

```bash
py scripts/build_pdf.py
py scripts/build_pdf.py --src report/etapes_projet_detaillees.md --out report/etapes_projet_detaillees.pdf
py scripts/build_pdf.py --src report/guide_code.md --out report/guide_code.pdf
```

`run_all.py` réécrit `results/tables/` et `results/figures/` à partir des données brutes ; les chiffres du rapport correspondent à l'exécution de référence (métadonnées dans `results/tables/run_metadata.json`).

---

## 4. Arborescence du dépôt

```
C:\Projet_AASR
├── README.md                        # Ce document : compréhension du projet + arborescence
├── requirements.txt                 # Dépendances Python (scikit-learn, PyTorch, ReportLab, …)
├── .gitignore                       # Exclut données brutes, caches et environnements
│
├── data/                            # Données (contenu brut non versionné)
│   ├── raw/                         #   CSV UNSW-NB15 téléchargés par scripts/download_data.py
│   └── processed/                   #   fichiers intermédiaires éventuels
│
├── src/                             # Code du pipeline (8 modules)
│   ├── data_loading.py              #   fusion des 2 CSV, nettoyage, découpage anti-fuite, audits
│   ├── preprocessing.py             #   log, robust scaling, modalités rares, one-hot
│   ├── feature_selection.py         #   variance + corrélation, sans utiliser l'étiquette
│   ├── models.py                    #   les 5 détecteurs (fit / score_samples)
│   ├── thresholding.py              #   percentiles, F1-max, FPR cible, médiane + k·MAD
│   ├── evaluation.py                #   métriques, CV 5 plis, bootstrap 200, ablation
│   ├── experiments.py               #   scénarios S1 / S2 / S3 et sauvegarde des résultats
│   └── visualization.py             #   génération des 18 figures
│
├── scripts/                         # Points d'entrée exécutables
│   ├── download_data.py             #   téléchargement des CSV officiels
│   ├── run_all.py                   #   reproduction complète du pipeline
│   └── build_pdf.py                 #   conversion Markdown → PDF (rapport et guides)
│
├── results/                         # Résultats réels de l'exécution de référence
│   ├── figures/                     #   18 PNG (01 à 18)
│   └── tables/                      #   CSV/JSON des métriques et audits + summary.md
│
├── report/                          # Livrables écrits
│   ├── rapport.md / rapport.pdf     #   rapport principal (14 pages)
│   ├── etapes_projet_detaillees.md / .pdf   #   les 14 étapes expliquées (16 pages)
│   ├── guide_code.md / .pdf         #   guide du code ligne par ligne (79 pages)
│   └── assets/univ_logo.png         #   logo de l'Université de Béjaïa (page de garde)
│
└── slides/
    └── soutenance.pptx              #   présentation de soutenance (15 diapositives + notes)
```

**Lexique de lecture :** `S1` = baseline, `S2` = zero-day par famille, `S3` = pollution du train, `FPR` = taux de fausses alertes, `PR-AUC` = aire sous la courbe précision-rappel, `p99` = 99ᵉ percentile des scores de validation normale (seuil principal). Le glossaire complet (47 abréviations) se trouve dans `report/rapport.pdf`, section 2.

---

## 5. Sources

- Jeu de données UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15> · classement train/test inversé : <https://github.com/sheatsley/datasets>
- scikit-learn : <https://scikit-learn.org/stable/> · PyTorch : <https://pytorch.org/docs/stable/>
- ReportLab : <https://www.reportlab.com/docs/reportlab-userguide.pdf> · python-pptx : <https://python-pptx.readthedocs.io/>

Bibliographie scientifique complète : section 11 de `report/rapport.pdf`.
