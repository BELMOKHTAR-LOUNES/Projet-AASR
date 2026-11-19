"""Figures reproductibles : toutes les figures sont sauvegardees dans results/figures."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

COLORS = {"normal": "#2b7bba", "attack": "#d1495b"}


def _save(fig, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_class_distribution(family_counts: dict[str, int], path: str | Path) -> None:
    families = {k: v for k, v in family_counts.items() if k != "Normal"}
    labels = ["Normal"] + sorted(families, key=families.get, reverse=True)
    values = [family_counts.get("Normal", 0)] + [families[k] for k in labels[1:]]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars = ax.bar(labels, values, color=[COLORS["normal"]] + [COLORS["attack"]] * len(families))
    ax.set_yscale("log")
    ax.set_ylabel("Nombre de flux (echelle log)")
    ax.set_title("Composition du jeu UNSW-NB15 apres nettoyage")
    ax.tick_params(axis="x", rotation=35)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    _save(fig, path)


def plot_feature_boxplots(df: pd.DataFrame, path: str | Path) -> None:
    features = ["sbytes", "dbytes", "dur", "rate", "sttl", "dttl", "sload", "ct_dst_ltm"]
    is_attack = df["label"].to_numpy() == 1
    fig, axes = plt.subplots(2, 4, figsize=(14, 7))
    rng = np.random.default_rng(42)
    sample = rng.choice(len(df), size=min(4000, len(df)), replace=False)
    for ax, col in zip(axes.ravel(), features):
        vals = pd.to_numeric(df[col], errors="coerce").to_numpy()[sample]
        log_vals = np.log1p(np.maximum(np.nan_to_num(vals), 0))
        ax.boxplot([log_vals[~is_attack[sample]], log_vals[is_attack[sample]]],
                   tick_labels=["Normal", "Attaque"], showfliers=False)
        ax.set_title(f"{col} (log1p)")
    fig.suptitle("Distributions normal / attaque pour quelques variables cles")
    fig.tight_layout()
    _save(fig, path)


def plot_correlation_heatmap(df: pd.DataFrame, path: str | Path) -> None:
    num = df.select_dtypes(include=[np.number]).drop(columns=["label"], errors="ignore")
    rng = np.random.default_rng(42)
    idx = rng.choice(len(num), size=min(6000, len(num)), replace=False)
    corr = num.iloc[idx].corr()
    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=90, fontsize=6)
    ax.set_yticklabels(corr.columns, fontsize=6)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Matrice de correlation (echantillon normal+attaque, 6 000 flux)")
    fig.tight_layout()
    _save(fig, path)


def plot_projection(Z: np.ndarray, y: np.ndarray, path: str | Path,
                    title: str, evr: np.ndarray | None = None) -> None:
    fig, ax = plt.subplots(figsize=(7, 6))
    for cls, color, label in ((0, COLORS["normal"], "Normal"), (1, COLORS["attack"], "Attaque")):
        sel = y == cls
        ax.scatter(Z[sel, 0], Z[sel, 1], s=4, alpha=0.35, c=color, label=label)
    suffix = ""
    if evr is not None:
        suffix = f" ({100 * evr[0]:.1f} % + {100 * evr[1]:.1f} % de variance)"
    ax.set_title(title + suffix)
    ax.set_xlabel("Composante 1")
    ax.set_ylabel("Composante 2")
    ax.legend(markerscale=3)
    fig.tight_layout()
    _save(fig, path)


def plot_score_distributions(scores: dict[str, np.ndarray], y: np.ndarray,
                             path: str | Path) -> None:
    fig, axes = plt.subplots(1, len(scores), figsize=(4 * len(scores), 3.6), sharey=True)
    if len(scores) == 1:
        axes = [axes]
    for ax, (name, s) in zip(axes, scores.items()):
        for cls, color, label in ((0, COLORS["normal"], "Normal"),
                                  (1, COLORS["attack"], "Attaque")):
            vals = np.clip(s[y == cls], np.quantile(s, 0.001), np.quantile(s, 0.999))
            ax.hist(vals, bins=60, density=True, alpha=0.55, color=color, label=label)
        ax.set_title(name)
        ax.set_xlabel("Score d'anomalie")
    axes[0].set_ylabel("Densite")
    axes[0].legend(fontsize=8)
    fig.suptitle("Distribution des scores (bornes 0,1 % - 99,9 %)")
    fig.tight_layout()
    _save(fig, path)


def plot_pr_roc(y: np.ndarray, scores: dict[str, np.ndarray], path: str | Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for name, s in scores.items():
        p, r, _ = precision_recall_curve(y, s)
        fpr, tpr, _ = roc_curve(y, s)
        axes[0].plot(r, p, lw=1.6, label=name)
        axes[1].plot(fpr, tpr, lw=1.6, label=name)
    axes[0].set(xlabel="Rappel", ylabel="Precision", title="Courbes Precision-Rappel",
                xlim=(0, 1), ylim=(0, 1.02))
    axes[1].set(xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs",
                title="Courbes ROC", xlim=(0, 1), ylim=(0, 1.02))
    for ax in axes:
        ax.plot([0, 1], [0, 1], "--", color="grey", lw=0.8)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25)
    fig.tight_layout()
    _save(fig, path)


def plot_recall_fpr(fpr_tpr: dict[str, tuple[np.ndarray, np.ndarray]], path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for name, (fpr, tpr) in fpr_tpr.items():
        ax.plot(fpr, tpr, lw=1.6, label=name)
    ax.set(xlabel="Taux de faux positifs (FPR)", ylabel="Rappel (TPR)",
           title="Rappel en fonction du FPR - compromis operationnel",
           xscale="log", ylim=(0, 1.02))
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    _save(fig, path)


def plot_threshold_drift(drift: dict[str, dict[str, dict[str, float]]], path: str | Path) -> None:
    names = ["p95", "p99", "p99.9", "fpr_1pct", "fpr_0.1pct", "mad3"]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(names))
    width = 0.8 / max(len(drift), 1)
    for i, (model, d) in enumerate(drift.items()):
        vals = [100 * d[n]["fpr_test"] for n in names if n in d]
        ax.bar(x + i * width - 0.4 + width / 2, vals, width, label=model)
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylabel("FPR reel sur le test (%)")
    ax.set_title("Transfert du seuil validation -> test (derive du FPR)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    _save(fig, path)


def plot_family_heatmap(df: pd.DataFrame, path: str | Path,
                        metric: str = "recall") -> None:
    pivot = df.pivot(index="family", columns="model", values=metric)
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(pivot.to_numpy(), cmap="RdYlGn", vmin=0, vmax=1)
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_yticks(range(len(pivot.index)))
    ax.set_xticklabels(pivot.columns, rotation=35, ha="right", fontsize=8)
    ax.set_yticklabels(pivot.index, fontsize=9)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, f"{pivot.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title(f"Zero-day par famille - {metric} (seuil p99 sur le normal)")
    fig.tight_layout()
    _save(fig, path)


def plot_pollution(df: pd.DataFrame, path: str | Path) -> None:
    metrics = ["recall", "fpr", "pr_auc"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, metric in zip(axes, metrics):
        for model, g in df.groupby("model"):
            g = g.sort_values("pollution_pct")
            ax.plot(g["pollution_pct"], g[metric], marker="o", lw=1.6, label=model)
        ax.set(xlabel="Pollution du train (% d'attaques)", ylabel=metric,
               title=f"Effet de la pollution - {metric}")
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7)
    fig.tight_layout()
    _save(fig, path)


def plot_feature_importance(names: list[str], importances: np.ndarray,
                            path: str | Path, title: str, top: int = 15) -> None:
    order = np.argsort(-importances)[:top]
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh([names[i] for i in order][::-1], importances[order][::-1], color="#457b9d")
    ax.set_xlabel("Importance relative")
    ax.set_title(title)
    fig.tight_layout()
    _save(fig, path)


def plot_split_diagram(path: str | Path, sizes: dict[str, int] | None = None) -> None:
    """Schema du decoupage normal / attaques et des trois scenarios."""
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5)
    ax.axis("off")
    blocks = [
        (0.3, 3.3, 3.0, 1.0, "Trafic NORMAL", "#dce6f1"),
        (4.0, 3.9, 2.0, 0.8, "Train 60 %\n(ajustements)", "#c9e4d0"),
        (6.2, 3.9, 2.0, 0.8, "Validation 20 %\n(seuils)", "#fff0c2"),
        (8.4, 3.9, 2.0, 0.8, "Test 20 %\n(evaluation)", "#f8d7da"),
        (0.3, 1.4, 3.0, 1.0, "ATTAQUES", "#f8d7da"),
        (4.0, 1.0, 2.0, 0.8, "Test 60 %\n(S1, S2)", "#f8d7da"),
        (6.2, 1.0, 2.0, 0.8, "Reglage 10 %\n(seuil F1-max)", "#fff0c2"),
        (8.4, 1.0, 2.0, 0.8, "Pollution 30 %\n(S3)", "#f4c7c3"),
    ]
    for x, y, w, h, label, color in blocks:
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=color,
                                   edgecolor="#1d3557", lw=1.2))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9)
    for x1, x2, y in ((3.3, 4.0, 4.3), (6.0, 6.2, 4.3), (8.2, 8.4, 4.3),
                      (3.3, 4.0, 1.4), (6.0, 6.2, 1.4), (8.2, 8.4, 1.4)):
        ax.annotate("", xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="->", color="#1d3557", lw=1.2))
    if sizes:
        txt = " | ".join(f"{k}: {v:,}" for k, v in sizes.items()
                         if k in ("normal_train", "normal_val", "normal_test",
                                  "attack_test", "attack_tuning", "attack_pollution"))
        ax.text(5.5, 0.25, txt, ha="center", fontsize=8, color="#555555")
    ax.set_title("Decoupage etanche : aucun echantillon partage entre les jeux")
    _save(fig, path)


def plot_deployment_diagram(path: str | Path) -> None:
    """Schema d'architecture de deploiement (boites et fleches)."""
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.5)
    ax.axis("off")
    boxes = [
        (0.2, 1.4, 1.9, 1.6, "Reseau\n(SPAN/TAP)"),
        (2.6, 1.4, 2.0, 1.6, "Sonde\nZeek / Suricata"),
        (5.2, 1.4, 2.0, 1.6, "Pipeline\nfeatures + score"),
        (7.8, 1.4, 1.9, 1.6, "Seuil + alertes\nSIEM / SOC"),
        (10.3, 1.4, 1.5, 1.6, "Feedback\nrecalibrage"),
    ]
    for x, y, w, h, label in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=True,
                                   facecolor="#dce6f1", edgecolor="#2b7bba", lw=1.5))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9)
    for i in range(len(boxes) - 1):
        x1 = boxes[i][0] + boxes[i][2]
        x2 = boxes[i + 1][0]
        ax.annotate("", xy=(x2 - 0.05, 2.2), xytext=(x1 + 0.05, 2.2),
                    arrowprops=dict(arrowstyle="->", color="#1d3557", lw=1.5))
    ax.text(6, 3.7, "Architecture proposee : connection unique du connu (signatures) et de l'inconnu (anomalies)",
            ha="center", fontsize=11, color="#1d3557")
    ax.text(6, 0.6, "Baseline normale validee -> calibration par segment -> surveillance de la derive",
            ha="center", fontsize=9, color="#555555")
    _save(fig, path)


def plot_prevalence(df: pd.DataFrame, path: str | Path) -> None:
    """Effet du ratio d'attaques dans le test sur precision, rappel et PR-AUC."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    for ax, metric in zip(axes, ("precision", "recall", "pr_auc")):
        for model, g in df.groupby("model"):
            g = g.sort_values("real_prevalence")
            ax.plot(100 * g["real_prevalence"], g[metric], marker="o", lw=1.5,
                    label=model)
        ax.set(xlabel="Prevalence reelle d'attaques (%)", ylabel=metric,
               title=f"Impact du desequilibre : {metric}")
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    _save(fig, path)


def plot_time_f1(df: pd.DataFrame, path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    for _, row in df.iterrows():
        ax.scatter(row["ms_per_flow"], row["f1"], s=110)
        ax.annotate(row["model"], (row["ms_per_flow"], row["f1"]), fontsize=8,
                    xytext=(4, 4), textcoords="offset points")
    ax.set(xscale="log", xlabel="Temps d'inférence (ms/flux, echelle log)",
           ylabel="F1 (seuil p99)", title="Compromis detection / latence (scenario S1)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    _save(fig, path)
