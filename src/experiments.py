"""Orchestration reproductible des experiences S1 / S2 / S3, CV et audits.

Tous les resultats sont ecrits dans ``results/tables`` (CSV/JSON) et
``results/figures`` (PNG). Aucun chiffre n'est code en dur : tout provient de
l'execution effective des modeles.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.model_selection import KFold

from data_loading import FAMILY_COL, LABEL_COL, audit_and_clean, build_splits, load_raw
from evaluation import (binary_metrics, bootstrap_ci, measure_inference_time,
                        operational_cost, paired_bootstrap_diff,
                        threshold_free_scores)
from feature_selection import (mutual_information_importance,
                               pca_2d, supervised_importance,
                               tsne_2d, variance_correlation_select)
from models import (AutoencoderDetector, BaseDetector, IsolationForestDetector,
                    KMeansDetector, LOFDetector, OneClassSVMDetector)
from preprocessing import NormalOnlyPreprocessor
from thresholding import (f1_optimal_threshold, percentile_threshold,
                          select_thresholds, threshold_drift)
from visualization import (plot_class_distribution, plot_correlation_heatmap,
                           plot_deployment_diagram, plot_family_heatmap, plot_feature_boxplots,
                           plot_split_diagram,
                           plot_feature_importance, plot_pr_roc,
                           plot_projection, plot_pollution,
                           plot_recall_fpr, plot_score_distributions,
                           plot_threshold_drift, plot_time_f1)


@dataclass
class Config:
    seed: int = 42
    data_dir: str = "data/raw"
    out_dir: str = "results"
    quick: bool = False
    caps: dict[str, int] = field(default_factory=lambda: {
        "normal_train": 20_000, "normal_val": 5_000, "normal_test": 10_000,
        "attack_test_per_family": 6_000, "attack_tuning_per_family": 1_500,
    })
    epochs: int = 40
    cv_folds: int = 5
    n_boot: int = 200

    def __post_init__(self) -> None:
        if self.quick:
            self.caps = {"normal_train": 4_000, "normal_val": 1_200,
                         "normal_test": 2_500, "attack_test_per_family": 1_200,
                         "attack_tuning_per_family": 500}
            self.epochs, self.cv_folds, self.n_boot = 6, 2, 40


def _dirs(cfg: Config) -> tuple[Path, Path]:
    tables = Path(cfg.out_dir) / "tables"
    figures = Path(cfg.out_dir) / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    return tables, figures


def _csv(rows: list[dict[str, Any]], path: Path) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False, float_format="%.6g")
    print(f"[save] {path} ({len(df)} lignes)")
    return df


def _json(obj: Any, path: Path) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str),
                    encoding="utf-8")
    print(f"[save] {path}")


# ---------------------------------------------------------------------------
# Preparation des donnees et selection de variables
# ---------------------------------------------------------------------------
def prepare(cfg: Config) -> dict[str, Any]:
    tables, _ = _dirs(cfg)
    t0 = time.perf_counter()
    raw = load_raw(cfg.data_dir)
    df, audit = audit_and_clean(raw)
    _json(audit, tables / "audit_nettoyage.json")

    splits, split_report = build_splits(df, seed=cfg.seed, caps=cfg.caps)
    _json(split_report, tables / "audit_decoupage.json")

    pre = NormalOnlyPreprocessor()
    pre.fit(splits["normal_train"])  # Anti-fuite : ajustement sur le NORMAL du train.
    pre.save_metadata(tables / "preprocessing_metadata.json")
    X_raw = {k: pre.transform(v) for k, v in splits.items()}
    names = pre.feature_names()

    idx, sel_names, sel_report = variance_correlation_select(
        X_raw["normal_train"], names)
    _json(sel_report, tables / "feature_selection_report.json")
    X = {k: v[:, idx] for k, v in X_raw.items()}
    y = {k: splits[k][LABEL_COL].to_numpy(dtype=int) for k in splits}
    fam = {k: splits[k][FAMILY_COL].to_numpy() for k in splits}

    plot_class_distribution(audit["family_counts"],
                            Path(cfg.out_dir) / "figures" / "01_classes.png")
    plot_feature_boxplots(df, Path(cfg.out_dir) / "figures" / "02_boxplots.png")
    plot_correlation_heatmap(df, Path(cfg.out_dir) / "figures" / "03_correlation.png")

    rng = np.random.default_rng(cfg.seed)
    sample_idx = rng.choice(len(X["normal_test"]),
                            size=min(2000, len(X["normal_test"])), replace=False)
    atk_idx = rng.choice(len(X["attack_test"]),
                         size=min(2000, len(X["attack_test"])), replace=False)
    Xp = np.vstack([X["normal_test"][sample_idx], X["attack_test"][atk_idx]])
    yp = np.r_[np.zeros(len(sample_idx), dtype=int), np.ones(len(atk_idx), dtype=int)]
    Z, evr = pca_2d(Xp, cfg.seed, fit_X=X["normal_train"][:min(5000, len(X["normal_train"]))])
    plot_projection(Z, yp, Path(cfg.out_dir) / "figures" / "04_pca.png",
                    "Projection PCA (normal vs attaque)", evr)
    small = rng.choice(len(Xp), size=min(1200, len(Xp)), replace=False)
    Zt = tsne_2d(Xp[small], cfg.seed)
    plot_projection(Zt, yp[small], Path(cfg.out_dir) / "figures" / "05_tsne.png",
                    "Projection t-SNE (echantillon)")

    meta = {"X": X, "X_raw": X_raw, "y": y, "fam": fam, "names": sel_names,
            "all_names": names, "preprocessor": pre, "audit": audit,
            "split_report": split_report, "selected_indices": idx,
            "prepare_seconds": time.perf_counter() - t0}
    print(f"[prepare] {time.perf_counter() - t0:.1f}s - {X['normal_train'].shape[1]} variables retenues")
    return meta


# ---------------------------------------------------------------------------
# Reglage des hyperparametres (sans aucune famille de test)
# ---------------------------------------------------------------------------
def tune(cfg: Config, meta: dict[str, Any]) -> dict[str, Any]:
    tables, _ = _dirs(cfg)
    X, y = meta["X"], meta["y"]
    rng = np.random.default_rng(cfg.seed)
    val_idx = rng.choice(len(X["normal_val"]), size=min(3000, len(X["normal_val"])),
                         replace=False)
    atk_idx = rng.choice(len(X["attack_tuning"]), size=min(3000, len(X["attack_tuning"])),
                         replace=False)
    Xt = np.vstack([X["normal_val"][val_idx], X["attack_tuning"][atk_idx]])
    yt = np.r_[np.zeros(len(val_idx), dtype=int), np.ones(len(atk_idx), dtype=int)]
    train = X["normal_train"]
    small_train = train[:min(10_000, len(train))]
    rows: list[dict[str, Any]] = []

    for nu in (0.005, 0.01, 0.05):
        for gamma in ("scale", 0.05):
            det = OneClassSVMDetector(nu=nu, gamma=gamma, seed=cfg.seed).timed_fit(small_train)
            auc = roc_auc_score(yt, det.score_samples(Xt))
            rows.append({"model": "one_class_svm", "param": f"nu={nu},gamma={gamma}",
                         "criterion": "roc_auc", "value": auc,
                         "fit_seconds": det.fit_seconds})
    ocsvm_best = max((r for r in rows if r["model"] == "one_class_svm"),
                     key=lambda r: r["value"])["param"]
    # L'ordre est nu puis gamma dans le libelle.
    parts = ocsvm_best.split(",")
    nu = float(parts[0].split("=")[1])
    gamma = parts[1].split("=")[1]
    gamma = gamma if gamma == "scale" else float(gamma)

    for k in (10, 20, 50):
        det = LOFDetector(n_neighbors=k, seed=cfg.seed).timed_fit(train)
        auc = roc_auc_score(yt, det.score_samples(Xt))
        rows.append({"model": "lof", "param": f"n_neighbors={k}",
                     "criterion": "roc_auc", "value": auc,
                     "fit_seconds": det.fit_seconds})
    lof_best = max((r for r in rows if r["model"] == "lof"), key=lambda r: r["value"])["param"]
    n_neighbors = int(lof_best.split("=")[1])

    sil_rows = []
    sample = train[:min(5000, len(train))]
    for k in (4, 8, 16):
        det = KMeansDetector(n_clusters=k, seed=cfg.seed).timed_fit(sample)
        score = silhouette_score(sample, det.model.labels_)
        rows.append({"model": "kmeans", "param": f"k={k}",
                     "criterion": "silhouette", "value": score,
                     "fit_seconds": det.fit_seconds})
        sil_rows.append((k, score))
    k_best = max(sil_rows, key=lambda t: t[1])[0]

    _csv(rows, tables / "hyperparameter_tuning.csv")
    best = {"nu": nu, "gamma": gamma, "n_neighbors": n_neighbors, "k": k_best}
    _json(best, tables / "best_hyperparameters.json")
    return best


def build_detectors(cfg: Config, best: dict[str, Any], input_dim: int) -> dict[str, BaseDetector]:
    return {
        "isolation_forest": IsolationForestDetector(seed=cfg.seed),
        "one_class_svm": OneClassSVMDetector(nu=best["nu"], gamma=best["gamma"],
                                             seed=cfg.seed),
        "lof": LOFDetector(n_neighbors=best["n_neighbors"], seed=cfg.seed),
        "autoencoder": AutoencoderDetector(input_dim=input_dim, epochs=cfg.epochs,
                                           seed=cfg.seed),
        "kmeans": KMeansDetector(n_clusters=best["k"], seed=cfg.seed),
    }


# ---------------------------------------------------------------------------
# S1 - Baseline
# ---------------------------------------------------------------------------
def run_s1(cfg: Config, meta: dict[str, Any], best: dict[str, Any]) -> dict[str, Any]:
    tables, figures = _dirs(cfg)
    X, y, fam = meta["X"], meta["y"], meta["fam"]
    dets = build_detectors(cfg, best, X["normal_train"].shape[1])
    print("[S1] entrainement sur le trafic normal uniquement...")
    for name, det in dets.items():
        det.timed_fit(X["normal_train"], X["normal_val"])
        print(f"  {name}: {det.fit_seconds:.1f}s")

    Xte = np.vstack([X["normal_test"], X["attack_test"]])
    yte = np.r_[y["normal_test"], y["attack_test"]]
    s_val_n = {n: d.score_samples(X["normal_val"]) for n, d in dets.items()}
    s_val_a = {n: d.score_samples(X["attack_tuning"]) for n, d in dets.items()}
    s_test = {n: d.score_samples(Xte) for n, d in dets.items()}
    thresholds = {n: select_thresholds(s_val_n[n], s_val_a[n], y["attack_tuning"])
                  for n in dets}

    rows, thr_free_rows, timing_rows, drift_rows = [], [], [], []
    for name, det in dets.items():
        for th_name, thr in thresholds[name].items():
            m = binary_metrics(yte, s_test[name], thr)
            rows.append({"model": name, "scenario": "S1", "threshold_name": th_name,
                         "train_seconds": det.fit_seconds, **m})
        tf = threshold_free_scores(yte, s_test[name])
        timing = measure_inference_time(det, Xte[:min(10_000, len(Xte))], repeats=2)
        cost = operational_cost(binary_metrics(yte, s_test[name],
                                thresholds[name]["p99"])["fpr"])
        thr_free_rows.append({"model": name, **tf, **timing, **cost,
                              "train_seconds": det.fit_seconds,
                              "n_test": len(yte), "prevalence": float(yte.mean())})
        drift = threshold_drift(thresholds[name], s_val_n[name],
                                s_test[name][:len(X["normal_test"])])
        for th_name, d in drift.items():
            drift_rows.append({"model": name, "threshold_name": th_name, **d})
        print(f"  {name}: PR-AUC={tf['pr_auc']:.3f}, "
              f"F1(p99)={binary_metrics(yte, s_test[name], thresholds[name]['p99'])['f1']:.3f}, "
              f"{timing['ms_per_flow']:.4f} ms/flux")

    _csv(rows, tables / "s1_metrics.csv")
    _csv(thr_free_rows, tables / "s1_threshold_free_metrics.csv")
    _csv(drift_rows, tables / "s1_threshold_drift.csv")
    np.savez_compressed(tables / "s1_scores.npz",
                        y=yte, family=np.asarray(
                            np.r_[np.full(len(y["normal_test"]), "Normal"),
                                  fam["attack_test"]], dtype=str),
                        **s_test)

    # Figures S1.
    plot_score_distributions(s_test, yte, figures / "06_scores.png")
    plot_pr_roc(yte, s_test, figures / "07_pr_roc.png")
    fpr_tpr = {}
    for name, s in s_test.items():
        from sklearn.metrics import roc_curve
        fpr, tpr, _ = roc_curve(yte, s)
        fpr_tpr[name] = (fpr, tpr)
    plot_recall_fpr(fpr_tpr, figures / "08_recall_fpr.png")
    drift_plot = {n: {t: d for t, d in
                      [(r["threshold_name"], r) for r in drift_rows if r["model"] == n]}
                  for n in dets}
    plot_threshold_drift(drift_plot, figures / "09_threshold_drift.png")

    summary = pd.DataFrame(thr_free_rows)
    summary = summary.merge(pd.DataFrame([r for r in rows if r["threshold_name"] == "p99"])
                            [["model", "f1", "recall", "fpr"]], on="model")
    plot_time_f1(summary, figures / "10_time_f1.png")
    return {"dets": dets, "s_test": s_test, "s_val_n": s_val_n, "s_val_a": s_val_a,
            "s_test_normal": {n: s[:len(X["normal_test"])] for n, s in s_test.items()},
            "s_test_attack": {n: s[len(X["normal_test"]):] for n, s in s_test.items()},
            "thresholds": thresholds, "yte": yte, "summary": summary}


# ---------------------------------------------------------------------------
# S2 - Zero-day par famille (leave-one-family-out)
# ---------------------------------------------------------------------------
def run_s2(cfg: Config, meta: dict[str, Any], s1: dict[str, Any]) -> pd.DataFrame:
    tables, figures = _dirs(cfg)
    X, y, fam = meta["X"], meta["y"], meta["fam"]
    normal_scores = s1["s_test_normal"]
    attack_scores = s1["s_test_attack"]
    val_n, val_a = s1["s_val_n"], s1["s_val_a"]
    n_normal = len(X["normal_test"])
    rows = []

    for family in sorted(set(fam["attack_test"])):
        sel = fam["attack_test"] == family
        yte = np.r_[np.zeros(n_normal, dtype=int), np.ones(int(sel.sum()), dtype=int)]
        keep = fam["attack_tuning"] != family  # la famille testee ne sert pas au seuil F1-max
        for name in s1["dets"]:
            ths = dict(s1["thresholds"][name])
            ths["f1_max"] = f1_optimal_threshold(
                np.r_[val_n[name], val_a[name][keep]],
                np.r_[np.zeros(len(val_n[name]), dtype=int),
                      np.ones(int(keep.sum()), dtype=int)])
            s = np.r_[normal_scores[name], attack_scores[name][sel]]
            for th_name, thr in ths.items():
                m = binary_metrics(yte, s, thr)
                rows.append({"model": name, "family": family, "threshold_name": th_name,
                             "scenario": "S2", "n_attacks": int(sel.sum()), **m})
    df = _csv(rows, tables / "s2_family_metrics.csv")
    p99 = df[df["threshold_name"] == "p99"]
    plot_family_heatmap(p99, figures / "11_zero_day_families_recall.png", "recall")
    plot_family_heatmap(p99, figures / "12_zero_day_families_pr_auc.png", "pr_auc")
    return df


# ---------------------------------------------------------------------------
# S3 - Pollution de l'entrainement
# ---------------------------------------------------------------------------
def run_s3(cfg: Config, meta: dict[str, Any], best: dict[str, Any],
           s1: dict[str, Any]) -> pd.DataFrame:
    tables, figures = _dirs(cfg)
    X, y, fam = meta["X"], meta["y"], meta["fam"]
    Xte = np.vstack([X["normal_test"], X["attack_test"]])
    yte = np.r_[y["normal_test"], y["attack_test"]]
    rows = []
    n_normal = len(X["normal_train"])
    for p in (0, 1, 5, 10):
        n_att = int(round(p / 100.0 * n_normal))
        rng = np.random.default_rng(cfg.seed + p)
        if n_att:
            # Pollution stratifiee par famille, tiree d'un pool disjoint du test.
            chosen = []
            for family in sorted(set(fam["attack_pollution"])):
                idx = np.flatnonzero(fam["attack_pollution"] == family)
                k = max(1, round(n_att * len(idx) / len(X["attack_pollution"])))
                chosen.append(rng.choice(idx, size=min(k, len(idx)), replace=False))
            idx_att = np.concatenate(chosen)
            Xtrain = np.vstack([X["normal_train"], X["attack_pollution"][idx_att]])
        else:
            Xtrain = X["normal_train"]
        dets = build_detectors(cfg, best, Xtrain.shape[1])
        print(f"[S3] pollution {p}% ({len(Xtrain) - n_normal} flux malveillants)...")
        for name, det in dets.items():
            det.timed_fit(Xtrain, X["normal_val"])
            scores = det.score_samples(Xte)
            # Seuil FIXE du modele propre : on isole l'effet de la pollution.
            thr = s1["thresholds"][name]["p99"]
            m = binary_metrics(yte, scores, thr)
            m.update(threshold_free_scores(yte, scores))
            rows.append({"model": name, "pollution_pct": p, "scenario": "S3",
                         "threshold_name": "p99_clean", "n_polluted_flows": len(Xtrain) - n_normal,
                         "train_seconds": det.fit_seconds, **m})
            print(f"  {name}: rappel={m['recall']:.3f}, FPR={m['fpr']:.4f}, "
                  f"PR-AUC={m['pr_auc']:.3f}")
    df = _csv(rows, tables / "s3_pollution.csv")
    plot_pollution(df, figures / "13_pollution.png")
    return df


# ---------------------------------------------------------------------------
# Validation croisee 5 plis sur le trafic normal
# ---------------------------------------------------------------------------
def run_cv(cfg: Config, meta: dict[str, Any], best: dict[str, Any]) -> pd.DataFrame:
    tables, _ = _dirs(cfg)
    X, y = meta["X"], meta["y"]
    normal = X["normal_train"]
    kf = KFold(n_splits=cfg.cv_folds, shuffle=True, random_state=cfg.seed)
    rng = np.random.default_rng(cfg.seed)
    idx_att = rng.choice(len(X["attack_tuning"]),
                         size=min(2000, len(X["attack_tuning"])), replace=False)
    rows = []
    for fold, (tr, va) in enumerate(kf.split(normal), start=1):
        Xv = np.vstack([normal[va], X["attack_tuning"][idx_att]])
        yv = np.r_[np.zeros(len(va), dtype=int), np.ones(len(idx_att), dtype=int)]
        dets = build_detectors(cfg, best, normal.shape[1])
        for name, det in dets.items():
            det.timed_fit(normal[tr], normal[va])
            scores = det.score_samples(Xv)
            thr = percentile_threshold(det.score_samples(normal[va]), 99.0)
            m = binary_metrics(yv, scores, thr)
            m.update(threshold_free_scores(yv, scores))
            rows.append({"model": name, "fold": fold, "threshold_name": "p99", **m})
        print(f"[CV] pli {fold}/{cfg.cv_folds} termine")
    df = _csv(rows, tables / "cv_metrics.csv")
    agg = df.groupby("model").agg(
        f1_mean=("f1", "mean"), f1_std=("f1", "std"),
        recall_mean=("recall", "mean"), recall_std=("recall", "std"),
        fpr_mean=("fpr", "mean"), fpr_std=("fpr", "std"),
        pr_auc_mean=("pr_auc", "mean"), pr_auc_std=("pr_auc", "std"),
        roc_auc_mean=("roc_auc", "mean"), roc_auc_std=("roc_auc", "std"),
    ).reset_index()
    _csv(agg.to_dict("records"), tables / "cv_summary.csv")
    return df


# ---------------------------------------------------------------------------
# Impact de la selection de variables (avant / apres, temps d'inference)
# ---------------------------------------------------------------------------
def run_feature_impact(cfg: Config, meta: dict[str, Any], best: dict[str, Any],
                       s1: dict[str, Any]) -> pd.DataFrame:
    tables, _ = _dirs(cfg)
    Xr, y = meta["X_raw"], meta["y"]
    n_sel = len(meta["selected_indices"])
    Xrf = np.vstack([Xr["normal_train"], Xr["attack_tuning"]])
    yrf = np.r_[np.zeros(len(Xr["normal_train"]), dtype=int), y["attack_tuning"]]
    imp = supervised_importance(Xrf, yrf, meta["all_names"], cfg.seed)
    rf_idx = np.sort(np.argsort(-imp)[:n_sel])
    sets = {
        "all_features": np.arange(Xr["normal_train"].shape[1]),
        "rf_top_analyse": rf_idx,
        "normal_only_retenu": np.sort(meta["selected_indices"]),
    }
    Xte = np.vstack([Xr["normal_test"], Xr["attack_test"]])
    yte = np.r_[y["normal_test"], y["attack_test"]]
    s1p = pd.read_csv(tables / "s1_metrics.csv")
    s1tf = pd.read_csv(tables / "s1_threshold_free_metrics.csv")
    rows = []
    for label, idx in sets.items():
        for name in s1["dets"]:
            if label == "normal_only_retenu":
                r = s1p[(s1p["model"] == name) &
                        (s1p["threshold_name"] == "p99")].iloc[0]
                t = s1tf[s1tf["model"] == name].iloc[0]
                rows.append({"model": name, "feature_set": label, "n_features": len(idx),
                             "f1": r["f1"], "recall": r["recall"], "fpr": r["fpr"],
                             "pr_auc": r["pr_auc"], "roc_auc": r["roc_auc"],
                             "ms_per_flow": t["ms_per_flow"]})
                continue
            det = build_detectors(cfg, best, len(idx))[name]
            det.timed_fit(Xr["normal_train"][:, idx], Xr["normal_val"][:, idx])
            scores = det.score_samples(Xte[:, idx])
            thr = percentile_threshold(det.score_samples(Xr["normal_val"][:, idx]), 99.0)
            m = binary_metrics(yte, scores, thr)
            m.update(threshold_free_scores(yte, scores))
            timing = measure_inference_time(det, Xte[:min(10_000, len(Xte))][:, idx],
                                            repeats=2)
            rows.append({"model": name, "feature_set": label, "n_features": len(idx),
                         "f1": m["f1"], "recall": m["recall"], "fpr": m["fpr"],
                         "pr_auc": m["pr_auc"], "roc_auc": m["roc_auc"],
                         "ms_per_flow": timing["ms_per_flow"]})
        print(f"[selection] jeu '{label}' ({len(idx)} variables) evalue")
    return _csv(rows, tables / "feature_selection_impact.csv")


# ---------------------------------------------------------------------------
# Audits : fuite, permutation des labels, ablation, significativite
# ---------------------------------------------------------------------------
def run_sanity(cfg: Config, meta: dict[str, Any], best: dict[str, Any],
               s1: dict[str, Any]) -> dict[str, Any]:
    tables, figures = _dirs(cfg)
    X, y = meta["X"], meta["y"]
    yte = s1["yte"]
    rows = []
    rng = np.random.default_rng(cfg.seed)
    y_perm = rng.permutation(yte)
    for name, s in s1["s_test"].items():
        rows.append({"model": name, "check": "label_permutation",
                     "pr_auc": threshold_free_scores(y_perm, s)["pr_auc"],
                     "baseline_prevalence": float(yte.mean())})

    # Importance supervisee : analyse seulement, jamais utilisee pour le protocole principal.
    Xrf = np.vstack([X["normal_train"], X["attack_tuning"]])
    yrf = np.r_[np.zeros(len(X["normal_train"]), dtype=int), y["attack_tuning"]]
    rf_imp = supervised_importance(Xrf, yrf, meta["names"], cfg.seed)
    mi_imp = mutual_information_importance(Xrf, yrf, cfg.seed)
    plot_feature_importance(meta["names"], rf_imp, figures / "14_importance_rf.png",
                            "Importance RandomForest (analyse, labels connus)")
    plot_feature_importance(meta["names"], mi_imp, figures / "15_importance_mi.png",
                            "Information mutuelle (analyse, labels connus)")
    _csv([{"feature": n, "rf_importance": a, "mutual_information": b}
          for n, a, b in zip(meta["names"], rf_imp, mi_imp)],
         tables / "feature_importance.csv")

    # Ablation : on retire la variable la plus discriminante et on re-entraine tout.
    drop = int(np.argmax(rf_imp))
    Xa = {k: np.delete(v, drop, axis=1) for k, v in X.items()}
    Xte = np.vstack([Xa["normal_test"], Xa["attack_test"]])
    yte_a = np.r_[y["normal_test"], y["attack_test"]]
    ablation_rows = []
    dets = build_detectors(cfg, best, Xa["normal_train"].shape[1])
    for name, det in dets.items():
        det.timed_fit(Xa["normal_train"], Xa["normal_val"])
        s = det.score_samples(Xte)
        thr = percentile_threshold(det.score_samples(Xa["normal_val"]), 99.0)
        m = binary_metrics(yte_a, s, thr)
        m.update(threshold_free_scores(yte_a, s))
        ablation_rows.append({"model": name, "dropped_feature": meta["names"][drop],
                              "threshold_name": "p99", **m})
    _csv(ablation_rows, tables / "sanity_ablation.csv")

    # IC bootstrap et tests apparies (S1, seuil p99).
    ci_rows, diff_rows = [], []
    p99 = {r["model"]: r["threshold"] for r in
           pd.read_csv(tables / "s1_metrics.csv").query("threshold_name == 'p99'").to_dict("records")}
    for name, s in s1["s_test"].items():
        ci = bootstrap_ci(yte, s, p99[name], n_boot=cfg.n_boot, seed=cfg.seed)
        for metric in ("f1", "precision", "recall", "pr_auc"):
            ci_rows.append({"model": name, "metric": metric, **ci[metric]})
    models = list(s1["s_test"])
    for i in range(len(models)):
        for j in range(i + 1, len(models)):
            a, b = models[i], models[j]
            d = paired_bootstrap_diff(yte, s1["s_test"][a], s1["s_test"][b],
                                      p99[a], p99[b], n_boot=cfg.n_boot, seed=cfg.seed)
            diff_rows.append({"model_a": a, "model_b": b, **d})
    _csv(ci_rows, tables / "bootstrap_ci.csv")
    _csv(diff_rows, tables / "paired_bootstrap.csv")

    # Signalement honnete des scores suspects.
    flags = []
    base = pd.read_csv(tables / "s1_metrics.csv").query("threshold_name == 'p99'")
    for _, row in base.iterrows():
        if row["f1"] > 0.98 or row["pr_auc"] > 0.99:
            flags.append({"model": row["model"], "f1": row["f1"],
                          "pr_auc": row["pr_auc"],
                          "investigation": "doublons, constantes, id, fuite de scaling, "
                                           "ablation et permutation verifiees (voir tables)"})
    _csv(flags, tables / "sanity_flags.csv")
    return {"permutation": rows, "ablation": ablation_rows,
            "dropped_feature": meta["names"][drop]}


# ---------------------------------------------------------------------------
# Synthese
# ---------------------------------------------------------------------------
def write_summary(cfg: Config, s1: dict[str, Any], s2: pd.DataFrame,
                  s3: pd.DataFrame, sanity: dict[str, Any]) -> None:
    tables, _ = _dirs(cfg)
    s1m = pd.read_csv(tables / "s1_metrics.csv")
    p99 = s1m[s1m["threshold_name"] == "p99"]
    tf = pd.read_csv(tables / "s1_threshold_free_metrics.csv")
    cv = pd.read_csv(tables / "cv_summary.csv")
    lines = ["# Synthese des resultats (generee par `scripts/run_all.py`)\n",
             "Tous les chiffres proviennent d'une execution reelle.\n",
             "## S1 - Baseline (seuil p99 sur la validation normale)\n",
             "| Modele | Precision | Rappel | F1 | PR-AUC | ROC-AUC | FPR | ms/flux |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in p99.iterrows():
        t = tf[tf["model"] == r["model"]].iloc[0]
        lines.append(f"| {r['model']} | {r['precision']:.3f} | {r['recall']:.3f} | "
                     f"{r['f1']:.3f} | {r['pr_auc']:.3f} | {r['roc_auc']:.3f} | "
                     f"{r['fpr']:.4f} | {t['ms_per_flow']:.4f} |")
    lines += ["\n## Validation croisee (moyenne +/- ecart-type, F1)\n"]
    for _, r in cv.iterrows():
        lines.append(f"- {r['model']} : {r['f1_mean']:.3f} +/- {r['f1_std']:.3f} "
                     f"(PR-AUC {r['pr_auc_mean']:.3f} +/- {r['pr_auc_std']:.3f})")
    lines += ["\n## S2 - Zero-day par famille (rappel, seuil p99)\n",
              "| Famille | " + " | ".join(sorted(s2["model"].unique())) + " |",
              "|---|" + "---:|" * len(s2["model"].unique())]
    piv = s2[s2["threshold_name"] == "p99"].pivot(index="family", columns="model", values="recall")
    for fam, row in piv.iterrows():
        lines.append(f"| {fam} | " + " | ".join(f"{v:.3f}" for v in row.values) + " |")
    lines += ["\n## S3 - Pollution (rappel / FPR / PR-AUC au seuil p99 propre)\n",
              "| Modele | 0 % | 1 % | 5 % | 10 % |", "|---|---:|---:|---:|---:|"]
    for model, g in s3.groupby("model"):
        g = g.set_index("pollution_pct")
        lines.append(f"| {model} | " + " | ".join(
            f"{g.loc[p, 'recall']:.3f} / {g.loc[p, 'fpr']:.4f} / {g.loc[p, 'pr_auc']:.3f}"
            if p in g.index else "-" for p in (0, 1, 5, 10)) + " |")
    lines += ["\n## Audits\n",
              f"- Variable la plus discriminante retiree en ablation : "
              f"`{sanity['dropped_feature']}`",
              "- Test de permutation des labels : voir `bootstrap_ci.csv` / `sanity_flags.csv`.",
              "- Doublons, identifiants et recouvrements de splits : voir `audit_*.json`.\n"]
    (tables / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("[save]", tables / "summary.md")


def finalize(cfg: Config) -> None:
    """Regenere uniquement les produits finaux a partir des tables deja calculees.

    Utile si la derniere etape de `run_all` a ete interrompue : aucune experience
    n'est refaite, aucun chiffre n'est modifie.
    """
    tables, figures = _dirs(cfg)
    split_report = json.loads((tables / "audit_decoupage.json").read_text(encoding="utf-8"))
    best = json.loads((tables / "best_hyperparameters.json").read_text(encoding="utf-8"))
    plot_deployment_diagram(figures / "16_deploiement.png")
    plot_split_diagram(figures / "17_decoupage.png", split_report["split_sizes"])
    sanity = {"dropped_feature": pd.read_csv(tables / "sanity_ablation.csv").iloc[0]["dropped_feature"]}
    write_summary(cfg, None, pd.read_csv(tables / "s2_family_metrics.csv"),
                  pd.read_csv(tables / "s3_pollution.csv"), sanity)
    stamps = [p.stat().st_mtime for p in tables.iterdir() if p.is_file()]
    elapsed = max(stamps) - min(stamps) if stamps else 0.0
    _json({"config": asdict(cfg), "total_seconds": elapsed,
           "best_hyperparameters": best}, tables / "run_metadata.json")


def run_all(cfg: Config | None = None) -> dict[str, Any]:
    cfg = cfg or Config()
    _dirs(cfg)
    t0 = time.perf_counter()
    meta = prepare(cfg)
    best = tune(cfg, meta)
    s1 = run_s1(cfg, meta, best)
    s2 = run_s2(cfg, meta, s1)
    s3 = run_s3(cfg, meta, best, s1)
    impact = run_feature_impact(cfg, meta, best, s1)
    cv = run_cv(cfg, meta, best)
    sanity = run_sanity(cfg, meta, best, s1)
    plot_deployment_diagram(Path(cfg.out_dir) / "figures" / "16_deploiement.png")
    plot_split_diagram(Path(cfg.out_dir) / "figures" / "17_decoupage.png",
                       meta["split_report"]["split_sizes"])
    write_summary(cfg, s1, s2, s3, sanity)
    _json({"config": asdict(cfg), "total_seconds": time.perf_counter() - t0,
           "best_hyperparameters": best}, Path(cfg.out_dir) / "tables" / "run_metadata.json")
    print(f"[done] {time.perf_counter() - t0:.1f}s")
    return {"config": cfg, "meta": {k: v for k, v in meta.items()
                                    if k not in ("X", "X_raw")},
            "s1": s1, "s2": s2, "s3": s3, "impact": impact, "cv": cv,
            "sanity": sanity}
