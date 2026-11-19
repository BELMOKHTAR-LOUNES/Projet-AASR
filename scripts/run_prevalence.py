#!/usr/bin/env python3
"""Experience complementaire : effet du ratio d'attaques dans le jeu de test.

Le cadre non supervise ne reequilibre pas l'entrainement (pas de SMOTE : cela
injecterait des attaques synthetiques dans la baseline). On etudie donc
l'impact du desequilibre cote TEST, en construisant quatre jeux a prevalences
d'attaques 1 %, 5 %, 20 % et 50 % a partir des memes pools que l'experience
principale. Le seuil reste celui choisi sur la validation normale (p99).

Reference : https://scikit-learn.org/stable/modules/model_evaluation.html
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from data_loading import LABEL_COL, audit_and_clean, build_splits  # noqa: E402
from evaluation import binary_metrics, threshold_free_scores  # noqa: E402
from experiments import build_detectors  # noqa: E402
from feature_selection import variance_correlation_select  # noqa: E402
from models import AutoencoderDetector  # noqa: import pour torch avant le chronometrage
from preprocessing import NormalOnlyPreprocessor  # noqa: E402
from thresholding import percentile_threshold  # noqa: E402
from visualization import plot_prevalence  # noqa: E402


def main() -> None:
    meta = json.loads((ROOT / "results" / "tables" / "run_metadata.json").read_text(encoding="utf-8"))
    cfg = meta["config"]
    seed = cfg["seed"]
    caps = cfg["caps"]
    best = meta["best_hyperparameters"]

    df, _ = audit_and_clean(__import__("data_loading").load_raw(ROOT / "data" / "raw"))
    splits, _ = build_splits(df, seed=seed, caps=caps)
    pre = NormalOnlyPreprocessor().fit(splits["normal_train"])
    X = {k: pre.transform(v) for k, v in splits.items()}
    idx, names, _ = variance_correlation_select(X["normal_train"], pre.feature_names())
    X = {k: v[:, idx] for k, v in X.items()}
    y = {k: splits[k][LABEL_COL].to_numpy(dtype=int) for k in splits}

    dets = build_detectors(type("C", (), {"seed": seed, "epochs": cfg["epochs"],
                                          "quick": False})(), best, X["normal_train"].shape[1])
    for name, det in dets.items():
        det.timed_fit(X["normal_train"], X["normal_val"])
        print(f"[fit] {name}")

    rng = np.random.default_rng(seed)
    rows = []
    for prevalence in (0.01, 0.05, 0.20, 0.50):
        n_att = min(len(X["attack_test"]), int(round(2000 * prevalence)))
        n_norm = 2000 - n_att
        att_idx = rng.choice(len(X["attack_test"]), size=n_att, replace=False)
        norm_idx = rng.choice(len(X["normal_test"]), size=n_norm, replace=False)
        Xte = np.vstack([X["normal_test"][norm_idx], X["attack_test"][att_idx]])
        yte = np.r_[np.zeros(n_norm, dtype=int), np.ones(n_att, dtype=int)]
        for name, det in dets.items():
            scores = det.score_samples(Xte)
            thr = percentile_threshold(det.score_samples(X["normal_val"]), 99.0)
            m = binary_metrics(yte, scores, thr)
            m.update(threshold_free_scores(yte, scores))
            rows.append({"model": name, "target_prevalence": prevalence,
                         "real_prevalence": float(yte.mean()), "threshold": "p99", **m})
        print(f"[sweep] prevalence cible {prevalence:.0%} -> {n_att} attaques / {n_norm} normaux")

    out = ROOT / "results" / "tables" / "prevalence_sweep.csv"
    pd.DataFrame(rows).to_csv(out, index=False, float_format="%.6g")
    print("[save]", out)
    plot_prevalence(pd.DataFrame(rows), ROOT / "results" / "figures" / "18_prevalence.png")


if __name__ == "__main__":
    main()
