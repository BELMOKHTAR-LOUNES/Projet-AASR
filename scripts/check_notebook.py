#!/usr/bin/env python3
"""Verifie que le notebook Jupyter a produit des resultats coherents avec run_all.py."""
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parent.parent
nb_tables = root / "results" / "jupyter" / "tables"
ref_tables = root / "results" / "tables"

for path in sorted(nb_tables.glob("*.csv")):
    print(f"{path.name:32s} {path.stat().st_size:8d} octets")

a = pd.read_csv(nb_tables / "s1_metrics.csv")
b = pd.read_csv(ref_tables / "s1_metrics.csv")
pa = a[a["threshold"] == "p99"].set_index("model")
pb = b[b["threshold_name"] == "p99"].set_index("model")
print("\nS1 p99 — notebook / reference :")
for model in pa.index:
    print(f"  {model:18s} F1 {pa.loc[model, 'f1']:.3f} / {pb.loc[model, 'f1']:.3f}"
          f"   PR-AUC {pa.loc[model, 'pr_auc']:.3f} / {pb.loc[model, 'pr_auc']:.3f}")

s3a = pd.read_csv(nb_tables / "s3_pollution.csv")
s3b = pd.read_csv(ref_tables / "s3_pollution.csv")
ra = s3a.pivot(index="model", columns="pollution", values="recall")
rb = s3b.pivot(index="model", columns="pollution_pct", values="recall")
print("\nS3 rappel 0% / 10% — notebook / reference :")
for model in ra.index:
    print(f"  {model:18s} {ra.loc[model, 0]:.3f} / {ra.loc[model, 10]:.3f}"
          f"   ref {rb.loc[model, 0]:.3f} / {rb.loc[model, 10]:.3f}")
