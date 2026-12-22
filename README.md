# Détection d'anomalies non supervisée — attaques zero-day (UNSW-NB15)

**Projet de fin de cycle — Master 1 AASR (sujet 2)**  
Réalisé par **BELMOKHTAR Lounes** et **BEN CHERIF Amine** — Encadré par **Dr. CHERIFI** — Année universitaire **2026-2027**

Cinq détecteurs sont entraînés sur du **trafic réseau normal uniquement**, puis évalués sur leur capacité à repérer des attaques jamais vues à l'entraînement, sans signature ni étiquette d'attaque.

> **Règle de transparence :** tous les chiffres de ce dépôt proviennent d'une exécution réelle du pipeline (graine 42, durée 991,5 s, métadonnées dans `results/tables/run_metadata.json`). Aucun résultat n'est estimé ni codé en dur.

---

## 1. Ce que le lecteur doit comprendre du projet

### 1.1 Le problème
Un IDS par signatures ne reconnaît que les attaques déjà connues. Une attaque inédite (*zero-day*) ne correspond à aucune règle. L'approche retenue consiste à **apprendre la forme du trafic normal** et à signaler tout ce qui s'en écarte. La question posée est binaire : *ce flux est-il suspect ?* (et non « quelle attaque est-ce ? »).

### 1.2 Le jeu de données et le nettoyage
**UNSW-NB15** est retenu (fichiers CSV légers, 9 familles d'attaques, étiquetage exploitable). Les deux CSV officiels (257 673 lignes) sont fusionnés, puis :

- suppression de la colonne `id` (identifiant non prédictif) et de **94 928 doublons** → **162 745 lignes** conservées (85 722 normales, 77 023 attaques) ;
- transformation `log(1 + x)` des variables numériques très asymétriques, centrage-réduction robuste (médiane / écart interquartile), bornage à ±5, regroupement des modalités rares, encodage one-hot ;
- sélection de variables **sans utiliser les étiquettes d'attaque** : **60 → 58 → 51 variables** (variance puis corrélation > 0,95).

**Point important :** le découpage officiel des fichiers UNSW-NB15 est inversé/problématique. Le pipeline ne l'utilise pas : il fusionne les deux fichiers et refait un découpage contrôlé.

### 1.3 Le protocole anti-fuite (point central)
Pour qu'un résultat zero-day soit crédible, aucune information du test ne doit fuir dans l'entraînement :

- **Normal** : 20 000 entraînement / 5 000 validation / 10 000 test (60/20/20, plafonds appliqués) ;
- **Attaques** : 5 863 réglage (10 %) / 29 177 test (60 %) / 23 107 pollution (30 %), répartition **famille par famille** ;
- **Audit par hachage** : `hash_overlaps = {}` (aucun recouvrement entre les jeux) ;
- le scaler, l'encodeur, la sélection de variables et les seuils sont ajustés **uniquement sur `normal_train` / validation**.

### 1.4 Les trois scénarios et les cinq détecteurs
| Scénario | Question posée | Montage |
|---|---|---|
| **S1 — Baseline** | La détection fonctionne-t-elle sur des attaques connues du banc de test ? | Entraînement sur le normal, test sur normal + toutes les attaques |
| **S2 — Zero-day** | Détecte-t-on une famille totalement inconnue ? | Une famille est retirée du train **et** du réglage ; testée comme jamais vue |
| **S3 — Pollution** | Que se passe-t-il si des attaques contaminent l'entraînement ? | 0 / 1 / 5 / 10 % d'attaques injectées, seuil figé au modèle propre (p99) |

Cinq détecteurs partagent la même interface `fit(X)` / `score_samples(X)` avec la convention **score élevé = suspect** : **Isolation Forest**, **One-Class SVM**, **LOF**, **autoencodeur** (PyTorch, 51→64→32→16→32→64→51) et **K-means**. Quatre stratégies de seuil sont comparées (percentiles 95/99/99,9, F1-max, FPR cible, médiane + k·MAD). Le **seuil p99 sur la validation normale** (≈ 1 % de fausses alertes) sert de référence principale.

### 1.5 Les résultats réels (S1, seuil p99)
| Modèle | Précision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

### 1.6 Ce qu'il faut retenir
- **Aucun score « parfait »** : meilleur F1 = **0,371** (autoencodeur), meilleure PR-AUC = **0,947** (LOF). Aucun F1 ≥ 0,98 ni PR-AUC ≥ 0,99 observé ; `sanity_flags.csv` est vide.
- La précision élevée est en partie trompeuse à cause du déséquilibre : au seuil p99 (~1 % de FPR), le rappel plafonne à **0,229**.
- **Zero-day (S2)** : rappel autoencodeur **0,730** sur `Generic`, mais **0,014** sur `Shellcode` (détectabilité très variable selon la famille).
- **Pollution (S3, seuil figé)** : rappel moyen des 5 modèles **0,142 → 0,034** de 0 % à 10 % (autoencodeur **0,229 → 0,043**) — forte dégradation.
- **Contre-exemple de fuite rejeté** : une sélection supervisée (Random Forest) atteint PR-AUC 0,992 en utilisant les labels → rejetée volontairement.
- **Limites** : UNSW-NB15 (2015) est synthétique ; familles rares (Worms 171) ; seuil p99 = choix opérationnel ; pas de garantie sur du trafic réel/chiffré actuel.

---

## 2. Livrables à consulter

| Fichier / dossier | Contenu |
|---|---|
| `report/rapport.pdf` | Rapport professionnel (14 pages) : page de garde, protocole, résultats, analyse critique, bibliographie |
| `results/tables/summary.md` | Synthèse chiffrée de l'exécution de référence (S1, CV, S2, S3, audits) |
| `results/tables/*.csv` / `*.json` | Métriques détaillées, audits anti-fuite, hyperparamètres, métadonnées d'exécution |
| `results/figures/` | 18 figures PNG produites par le pipeline (distributions, PR/ROC, matrices, S2/S3, etc.) |
| `src/` | Code source du pipeline (chargement, prétraitement, sélection, modèles, seuils, évaluation, expériences, visualisation) |

Les détails étape par étape (et le « pourquoi » de chaque choix) figurent dans le rapport (`report/rapport.pdf`) et dans les commentaires des modules `src/`.

---

## 3. Arborescence du dépôt

```text
C:\Projet_AASR
├── README.md                        # Ce document : compréhension du projet + arborescence
├── requirements.txt                 # Dépendances Python (numpy, pandas, scikit-learn, torch, etc.)
├── .gitignore                       # Exclut les données brutes, les caches et les environnements
│
├── data/                            # Données (brutes non versionnées)
│   ├── raw/                         #   CSV UNSW-NB15 (non inclus dans le dépôt)
│   └── processed/                   #   fichiers intermédiaires éventuels
│
├── src/                             # Code du pipeline (8 modules)
│   ├── data_loading.py              #   fusion des 2 CSV, nettoyage, découpage anti-fuite, audits
│   ├── preprocessing.py             #   log, robust scaling, modalités rares, one-hot
│   ├── feature_selection.py         #   variance + corrélation, sans utiliser les étiquettes
│   ├── models.py                    #   les 5 détecteurs (fit / score_samples)
│   ├── thresholding.py              #   percentiles, F1-max, FPR cible, médiane + k·MAD
│   ├── evaluation.py                #   métriques, CV 5 plis, bootstrap 200, ablation
│   ├── experiments.py               #   scénarios S1 / S2 / S3 et sauvegarde des résultats
│   └── visualization.py              #   génération des 18 figures
│
├── results/                         # Résultats réels de l'exécution de référence
│   ├── figures/                     #   18 PNG (01 à 18)
│   └── tables/                      #   CSV/JSON des métriques et audits + summary.md
│
└── report/
    └── rapport.pdf                  #   rapport professionnel (14 pages)
```

**Lexique :** `S1` = baseline, `S2` = zero-day par famille, `S3` = pollution du train, `FPR` = taux de fausses alertes, `PR-AUC` = aire sous la courbe précision-rappel, `p99` = 99e percentile des scores de validation normale (seuil principal).

---

## 4. Sources

- Jeu de données UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15> — remarque sur le découpage train/test inversé : <https://github.com/sheatsley/datasets>
- scikit-learn : <https://scikit-learn.org/stable/> — PyTorch : <https://pytorch.org/docs/stable/>

Bibliographie scientifique complète : section 11 de `report/rapport.pdf`.
