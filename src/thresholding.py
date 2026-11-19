"""Quatre strategies de choix du seuil d'anomalie (point de vigilance n°1).

References :
  - Precision/recall et courbes ROC/PR :
    https://scikit-learn.org/stable/modules/model_evaluation.html
  - Estimateur MAD : https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_abs_deviation.html

Rappel : seuil = quantile des scores sur la validation NORMALE pour les
strategies 1/3/4. La strategie 2 (F1-max) utilise un petit jeu d'attaques de
reglage ; elle est volontairement optimiste en zero-day et presentee comme tel.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import precision_recall_curve, roc_curve


def percentile_threshold(scores_normal: np.ndarray, q: float) -> float:
    """q en pourcent (ex. 99.0 -> seuil au-dessus duquel 1 % du normal alerte)."""
    return float(np.quantile(scores_normal, q / 100.0))


def fpr_target_threshold(scores_normal: np.ndarray, target_fpr: float) -> float:
    return float(np.quantile(scores_normal, 1.0 - target_fpr))


def mad_threshold(scores_normal: np.ndarray, k: float = 3.0) -> float:
    med = float(np.median(scores_normal))
    mad = float(np.median(np.abs(scores_normal - med)))
    return med + k * 1.4826 * mad


def f1_optimal_threshold(scores: np.ndarray, y_true: np.ndarray,
                         n_candidates: int = 300) -> float:
    """Seuil maximisant F1 sur un jeu de validation contenant des attaques.

    En cas d'egalite, le seuil le plus eleve est choisi (moins de faux positifs).
    """
    precision, recall, thresholds = precision_recall_curve(y_true, scores)
    denom = precision[:-1] + recall[:-1]
    f1 = np.divide(2 * precision[:-1] * recall[:-1], denom,
                   out=np.zeros_like(denom), where=denom > 0)
    best = np.flatnonzero(np.isclose(f1, f1.max()))
    # precision_recall_curve trie les seuils par ordre croissant : le dernier
    # argmax donne le seuil le plus eleve, donc le moins de faux positifs.
    return float(thresholds[best[-1]])


def select_thresholds(scores_val_normal: np.ndarray,
                      scores_val_attacks: np.ndarray | None = None,
                      attacker_labels: np.ndarray | None = None) -> dict[str, float]:
    """Renvoie les seuils des 4 strategies (plusieurs percentiles)."""
    thresholds = {
        "p95": percentile_threshold(scores_val_normal, 95.0),
        "p99": percentile_threshold(scores_val_normal, 99.0),
        "p99.9": percentile_threshold(scores_val_normal, 99.9),
        "fpr_1pct": fpr_target_threshold(scores_val_normal, 0.01),
        "fpr_0.1pct": fpr_target_threshold(scores_val_normal, 0.001),
        "mad3": mad_threshold(scores_val_normal, 3.0),
    }
    if scores_val_attacks is not None and attacker_labels is not None:
        scores = np.concatenate([scores_val_normal, scores_val_attacks])
        y = np.concatenate([np.zeros(len(scores_val_normal), dtype=int), attacker_labels])
        thresholds["f1_max"] = f1_optimal_threshold(scores, y)
    return thresholds


def threshold_drift(thresholds: dict[str, float], scores_val_normal: np.ndarray,
                    scores_test_normal: np.ndarray) -> dict[str, dict[str, float]]:
    """FPR reelle sur la validation et sur le test pour chaque seuil."""
    out = {}
    for name, thr in thresholds.items():
        fpr_val = float(np.mean(scores_val_normal >= thr))
        fpr_test = float(np.mean(scores_test_normal >= thr))
        out[name] = {"threshold": thr, "fpr_val": fpr_val, "fpr_test": fpr_test,
                     "drift": fpr_test - fpr_val}
    return out
