# Synthese des resultats (generee par `scripts/run_all.py`)

Tous les chiffres proviennent d'une execution reelle.

## S1 - Baseline (seuil p99 sur la validation normale)

| Modele | Precision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |
|---|---:|---:|---:|---:|---:|---:|---:|
| isolation_forest | 0.945 | 0.075 | 0.140 | 0.886 | 0.756 | 0.0128 | 0.0130 |
| one_class_svm | 0.977 | 0.150 | 0.260 | 0.818 | 0.557 | 0.0105 | 0.1000 |
| lof | 0.980 | 0.200 | 0.333 | 0.947 | 0.874 | 0.0121 | 0.0516 |
| autoencoder | 0.984 | 0.229 | 0.371 | 0.929 | 0.808 | 0.0106 | 0.0008 |
| kmeans | 0.937 | 0.057 | 0.107 | 0.868 | 0.730 | 0.0112 | 0.0007 |

## Validation croisee (moyenne +/- ecart-type, F1)

- autoencoder : 0.324 +/- 0.022 (PR-AUC 0.736 +/- 0.011)
- isolation_forest : 0.044 +/- 0.022 (PR-AUC 0.561 +/- 0.013)
- kmeans : 0.089 +/- 0.021 (PR-AUC 0.528 +/- 0.018)
- lof : 0.308 +/- 0.036 (PR-AUC 0.780 +/- 0.007)
- one_class_svm : 0.251 +/- 0.012 (PR-AUC 0.477 +/- 0.005)

## S2 - Zero-day par famille (rappel, seuil p99)

| Famille | autoencoder | isolation_forest | kmeans | lof | one_class_svm |
|---|---:|---:|---:|---:|---:|
| Analysis | 0.090 | 0.002 | 0.028 | 0.064 | 0.057 |
| Backdoor | 0.172 | 0.004 | 0.059 | 0.126 | 0.084 |
| DoS | 0.202 | 0.004 | 0.045 | 0.169 | 0.130 |
| Exploits | 0.303 | 0.002 | 0.015 | 0.260 | 0.160 |
| Fuzzers | 0.039 | 0.005 | 0.026 | 0.021 | 0.034 |
| Generic | 0.730 | 0.468 | 0.238 | 0.687 | 0.537 |
| Reconnaissance | 0.050 | 0.001 | 0.012 | 0.037 | 0.024 |
| Shellcode | 0.014 | 0.000 | 0.000 | 0.018 | 0.010 |
| Worms | 0.184 | 0.010 | 0.010 | 0.136 | 0.155 |

## S3 - Pollution (rappel / FPR / PR-AUC au seuil p99 propre)

| Modele | 0 % | 1 % | 5 % | 10 % |
|---|---:|---:|---:|---:|
| autoencoder | 0.229 / 0.0106 / 0.929 | 0.175 / 0.0118 / 0.919 | 0.070 / 0.0162 / 0.909 | 0.043 / 0.0102 / 0.891 |
| isolation_forest | 0.075 / 0.0128 / 0.886 | 0.035 / 0.0090 / 0.880 | 0.031 / 0.0085 / 0.881 | 0.044 / 0.0068 / 0.868 |
| kmeans | 0.057 / 0.0112 / 0.868 | 0.049 / 0.0097 / 0.866 | 0.023 / 0.0103 / 0.848 | 0.008 / 0.0075 / 0.835 |
| lof | 0.200 / 0.0121 / 0.947 | 0.145 / 0.0119 / 0.938 | 0.055 / 0.0115 / 0.871 | 0.033 / 0.0114 / 0.837 |
| one_class_svm | 0.150 / 0.0105 / 0.818 | 0.127 / 0.0104 / 0.807 | 0.053 / 0.0100 / 0.778 | 0.041 / 0.0100 / 0.763 |

## Audits

- Variable la plus discriminante retiree en ablation : `ct_state_ttl`
- Test de permutation des labels : voir `bootstrap_ci.csv` / `sanity_flags.csv`.
- Doublons, identifiants et recouvrements de splits : voir `audit_*.json`.
