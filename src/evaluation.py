"""Metriques orientees securite et cout operationnel des faux positifs.

References :
  - https://scikit-learn.org/stable/modules/model_evaluation.html
  - average_precision_score (PR-AUC) :
    https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)


def binary_metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, Any]:
    pred = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "accuracy": float(accuracy_score(y_true, pred)),
        "pr_auc": float(average_precision_score(y_true, scores)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "fpr": float(fp / (fp + tn)) if (fp + tn) else 0.0,
        "fnr": float(fn / (fn + tp)) if (fn + tp) else 0.0,
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),
    }


def threshold_free_scores(y_true: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    return {
        "pr_auc": float(average_precision_score(y_true, scores)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
    }


def measure_inference_time(detector, X: np.ndarray, repeats: int = 3) -> dict[str, float]:
    """Temps d'inférence sur le meme materiel ; on garde le meilleur tirage."""
    detector.score_samples(X[:64])  # mise en chauffe
    elapsed = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        detector.score_samples(X)
        elapsed.append(time.perf_counter() - t0)
    best = min(elapsed)
    return {"ms_per_flow": 1000.0 * best / len(X),
            "flows_per_second": len(X) / best,
            "n_flows_timed": int(len(X))}


def bootstrap_ci(y_true: np.ndarray, scores: np.ndarray, threshold: float,
                 n_boot: int = 200, seed: int = 42,
                 metrics: tuple[str, ...] = ("f1", "precision", "recall", "pr_auc")) -> dict[str, Any]:
    """Intervalles de confiance bootstrap percentile (niveau 95 %)."""
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    scores = np.asarray(scores)
    samples: dict[str, list[float]] = {m: [] for m in metrics}
    n = len(y_true)
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yb, sb = y_true[idx], scores[idx]
        if len(np.unique(yb)) < 2:
            continue
        m = binary_metrics(yb, sb, threshold)
        for key in metrics:
            samples[key].append(m[key])
    out: dict[str, Any] = {"n_boot": n_boot, "n_valid": len(samples[metrics[0]])}
    for key in metrics:
        vals = samples[key]
        out[key] = {"mean": float(np.mean(vals)) if vals else None,
                    "lo": float(np.quantile(vals, 0.025)) if vals else None,
                    "hi": float(np.quantile(vals, 0.975)) if vals else None}
    return out


def paired_bootstrap_diff(y_true: np.ndarray, scores_a: np.ndarray,
                          scores_b: np.ndarray, thr_a: float, thr_b: float,
                          metric: str = "f1", n_boot: int = 200,
                          seed: int = 42) -> dict[str, Any]:
    """IC 95 % de la difference (A - B) pour un meme echantillon bootstrap."""
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    diffs = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y_true), size=len(y_true))
        if len(np.unique(y_true[idx])) < 2:
            continue
        a = binary_metrics(y_true[idx], scores_a[idx], thr_a)[metric]
        b = binary_metrics(y_true[idx], scores_b[idx], thr_b)[metric]
        diffs.append(a - b)
    return {"metric": metric, "mean_diff": float(np.mean(diffs)),
            "lo": float(np.quantile(diffs, 0.025)),
            "hi": float(np.quantile(diffs, 0.975)),
            "n_valid": len(diffs)}


def operational_cost(fpr: float, flows_per_day: int = 1_000_000,
                     alerts_per_analyst_day: int = 200) -> dict[str, float]:
    """Exemple chiffre : volume d'alertes fausses et charge SOC theorique."""
    false_alerts = fpr * flows_per_day
    return {
        "flows_per_day": float(flows_per_day),
        "fpr": float(fpr),
        "false_alerts_per_day": float(false_alerts),
        "analyst_days_per_day": float(false_alerts / alerts_per_analyst_day),
    }
