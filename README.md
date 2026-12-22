# D?tection d'anomalies non supervis?e ? attaques zero-day (UNSW-NB15)

**Projet de fin de cycle ? Master 1 AASR (sujet 2)**  
R?alis? par **BELMOKHTAR Lounes** et **BEN CHERIF Amine** ? Encadr? par **Dr. CHERIFI** ? Ann?e universitaire **2026-2027**

Cinq d?tecteurs sont entra?n?s sur du **trafic r?seau normal uniquement**, puis ?valu?s sur leur capacit? ? rep?rer des attaques jamais vues ? l'entra?nement, sans signature ni ?tiquette d'attaque.

> **R?gle de transparence :** tous les chiffres de ce d?p?t proviennent d'une ex?cution r?elle du pipeline (graine 42, dur?e 991,5 s, m?tadonn?es dans `results/tables/run_metadata.json`). Aucun r?sultat n'est estim? ni cod? en dur.

---

## 1. Ce que le lecteur doit comprendre du projet

### 1.1 Le probl?me
Un IDS ? signatures ne reconna?t que les attaques d?j? connues. Une attaque in?dite (*zero-day*) ne correspond ? aucune r?gle. L'approche retenue consiste ? **apprendre la forme du trafic normal** et ? signaler tout ce qui s'en ?carte. La question pos?e est binaire : *ce flux est-il suspect ?* (et non ? quelle attaque est-ce ? ?).

### 1.2 Le jeu de donn?es et le nettoyage
**UNSW-NB15** est retenu (CSV l?gers, 9 familles d'attaques, ?tiquetage exploitable). Les deux CSV officiels (257 673 lignes) sont fusionn?s, puis :

- suppression de la colonne `id` (identifiant non pr?dictif) et de **94 928 doublons** ? **162 745 lignes** conserv?es (85 722 normales, 77 023 attaques) ;
- transformation `log(1 + x)` des variables num?riques tr?s asym?triques, centrage-r?duction robuste (m?diane / ?cart interquartile), bornage ? ?5, regroupement des modalit?s rares, encodage one-hot ;
- s?lection de variables **sans utiliser les ?tiquettes d'attaque** : **60 ? 58 ? 51 variables** (variance puis corr?lation > 0,95).

**Point important :** le d?coupage officiel des fichiers UNSW-NB15 est invers?/probl?matique. Le pipeline ne l'utilise pas : il fusionne les deux fichiers et refait un d?coupage contr?l?.

### 1.3 Le protocole anti-fuite (point central)
Pour qu'un r?sultat zero-day soit cr?dible, aucune information du test ne doit fuir dans l'entra?nement :

- **Normal** : 20 000 entra?nement / 5 000 validation / 10 000 test (60/20/20, plafonds appliqu?s) ;
- **Attaques** : 5 863 r?glage (10 %) / 29 177 test (60 %) / 23 107 pollution (30 %), r?partition **famille par famille** ;
- **Audit par hachage** : `hash_overlaps = {}` (aucun recouvrement entre les jeux) ;
- le scaler, l'encodeur, la s?lection de variables et les seuils sont ajust?s **uniquement sur `normal_train` / validation**.

### 1.4 Les trois sc?narios et les cinq d?tecteurs
| Sc?nario | Question pos?e | Montage |
|---|---|---|
| **S1 ? Baseline** | La d?tection fonctionne-t-elle sur des attaques connues du banc de test ? | Entra?nement sur le normal, test sur normal + toutes les attaques |
| **S2 ? Zero-day** | D?tecte-t-on une famille totalement inconnue ? | Une famille est retir?e du train **et** du r?glage ; test?e comme jamais vue |
| **S3 ? Pollution** | Que se passe-t-il si des attaques contaminent le train ? | 0 / 1 / 5 / 10 % d'attaques inject?es, seuil fig? au mod?le propre (p99) |

Cinq d?tecteurs partagent la m?me interface `fit(X)` / `score_samples(X)` avec la convention **score ?lev? = suspect** : **Isolation Forest**, **One-Class SVM**, **LOF**, **autoencodeur** (PyTorch, 51?64?32?16?32?64?51) et **K-means**. Quatre strat?gies de seuil sont compar?es (percentiles 95/99/99,9, F1-max, FPR cible, m?diane + k?MAD). Le **seuil p99 sur la validation normale** (? 1 % de fausses alertes) sert de r?f?rence principale.

### 1.5 Les r?sultats r?els (S1, seuil p99)
| Mod?le | Pr?cision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolation Forest | 0,945 | 0,075 | 0,140 | 0,886 | 0,756 | 0,0128 | 0,0130 |
| One-Class SVM | 0,977 | 0,150 | 0,260 | 0,818 | 0,557 | 0,0105 | 0,1000 |
| LOF | 0,980 | 0,200 | 0,333 | **0,947** | 0,874 | 0,0121 | 0,0516 |
| Autoencodeur | 0,984 | 0,229 | **0,371** | 0,929 | 0,808 | 0,0106 | 0,0008 |
| K-means | 0,937 | 0,057 | 0,107 | 0,868 | 0,730 | 0,0112 | 0,0007 |

### 1.6 Ce qu'il faut retenir
- **Aucun score ? parfait ?** : meilleur F1 = **0,371** (autoencodeur), meilleure PR-AUC = **0,947** (LOF). Aucun F1 ? 0,98 ni PR-AUC ? 0,99 observ? ; `sanity_flags.csv` est vide.
- La pr?cision ?lev?e est en partie trompeuse ? cause du d?s?quilibre : au seuil p99 (~1 % de FPR), le rappel plafonne ? **0,229**.
- **Zero-day (S2)** : rappel autoencodeur **0,730** sur `Generic`, mais **0,014** sur `Shellcode` (d?tectabilit? tr?s variable selon la famille).
- **Pollution (S3, seuil fig?)** : rappel moyen des 5 mod?les **0,142 ? 0,034** de 0 % ? 10 % (autoencodeur **0,229 ? 0,043**) ? forte d?gradation.
- **Contre-exemple de fuite rejet?** : une s?lection supervis?e (Random Forest) atteint PR-AUC 0,992 en utilisant les labels ? rejet?e volontairement.
- **Limites** : UNSW-NB15 (2015) est synth?tique ; familles rares (Worms 171) ; seuil p99 = choix op?rationnel ; pas de garantie sur du trafic r?el/chiffr? actuel.

---

## 2. Livrables ? consulter

| Fichier / dossier | Contenu |
|---|---|
| `report/rapport.pdf` | Rapport professionnel (14 pages) : page de garde, protocole, r?sultats, analyse critique, bibliographie |
| `results/tables/summary.md` | Synth?se chiffr?e de l'ex?cution de r?f?rence (S1, CV, S2, S3, audits) |
| `results/tables/*.csv` / `*.json` | M?triques d?taill?es, audits anti-fuite, hyperparam?tres, m?tadonn?es d'ex?cution |
| `results/figures/` | 18 figures PNG produites par le pipeline (distributions, PR/ROC, matrices, S2/S3, etc.) |
| `src/` | Code source du pipeline (chargement, pr?traitement, s?lection, mod?les, seuils, ?valuation, exp?riences, visualisation) |

Les d?tails ?tape par ?tape (et le ? pourquoi ? de chaque choix) figurent dans le rapport (`report/rapport.pdf`) et dans les commentaires des modules `src/`.

---

## 3. Arborescence du d?p?t

```text
C:\Projet_AASR
??? README.md                        # Ce document : compr?hension du projet + arborescence
??? requirements.txt                 # D?pendances Python (numpy, pandas, scikit-learn, torch, etc.)
??? .gitignore                       # Exclut donn?es brutes, caches et environnements
?
??? data/                            # Donn?es (brutes non versionn?es)
?   ??? raw/                         #   CSV UNSW-NB15 (non inclus dans le d?p?t)
?   ??? processed/                   #   fichiers interm?diaires ?ventuels
?
??? src/                             # Code du pipeline (8 modules)
?   ??? data_loading.py              #   fusion des 2 CSV, nettoyage, d?coupage anti-fuite, audits
?   ??? preprocessing.py             #   log, robust scaling, modalit?s rares, one-hot
?   ??? feature_selection.py         #   variance + corr?lation, sans utiliser les ?tiquettes
?   ??? models.py                    #   les 5 d?tecteurs (fit / score_samples)
?   ??? thresholding.py              #   percentiles, F1-max, FPR cible, m?diane + k?MAD
?   ??? evaluation.py                #   m?triques, CV 5 plis, bootstrap 200, ablation
?   ??? experiments.py               #   sc?narios S1 / S2 / S3 et sauvegarde des r?sultats
?   ??? visualization.py              #   g?n?ration des 18 figures
?
??? results/                         # R?sultats r?els de l'ex?cution de r?f?rence
?   ??? figures/                     #   18 PNG (01 ? 18)
?   ??? tables/                      #   CSV/JSON des m?triques et audits + summary.md
?
??? report/
    ??? rapport.pdf                  #   rapport professionnel (14 pages)
```

**Lexique :** `S1` = baseline, `S2` = zero-day par famille, `S3` = pollution du train, `FPR` = taux de fausses alertes, `PR-AUC` = aire sous la courbe pr?cision-rappel, `p99` = 99e percentile des scores de validation normale (seuil principal).

---

## 4. Sources

- Jeu de donn?es UNSW-NB15 : <https://research.unsw.edu.au/projects/unsw-nb15-dataset>
- Miroir CSV : <https://github.com/ColdAsYou165/dataset_UNSWNB15> ? remarque sur le d?coupage train/test invers? : <https://github.com/sheatsley/datasets>
- scikit-learn : <https://scikit-learn.org/stable/> ? PyTorch : <https://pytorch.org/docs/stable/>

Bibliographie scientifique compl?te : section 11 de `report/rapport.pdf`.
