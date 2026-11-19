"""Chargement, audit et decoupage du jeu UNSW-NB15.

Sources :
  - Jeu de donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset
  - Miroir CSV : https://github.com/ColdAsYou165/dataset_UNSWNB15
  - Detection des doublons : pandas.util.hash_pandas_object
    https://pandas.pydata.org/docs/reference/api/pandas.util.hash_pandas_object.html

Regle fondamentale : toute la detecteur est entraine sur du trafic NORMAL.
Les familles d'attaques sont partitionnees en trois pools disjoints :
  * ``test``      : evaluation (jamais vue, y compris pour le seuil),
  * ``tuning``    : reglage des hyperparametres / seuil F1-max (hors famille testee en zero-day),
  * ``pollution`` : injection volontaire dans le train (scenario S3).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

RAW_FILES = ("UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv")
DROP_COLUMNS = ("id",)  # identifiant de ligne : quasi-identifiant interdit
LABEL_COL = "label"
FAMILY_COL = "attack_cat"


def load_raw(data_dir: str | Path = "data/raw") -> pd.DataFrame:
    """Concatene les deux fichiers CSV fournis par le miroir public."""
    data_dir = Path(data_dir)
    frames = []
    for name in RAW_FILES:
        path = data_dir / name
        if not path.exists():
            raise FileNotFoundError(
                f"{path} introuvable. Lancez d'abord : python scripts/download_data.py"
            )
        frames.append(pd.read_csv(path, low_memory=False))
        print(f"[load] {name}: {len(frames[-1]):,} lignes, {frames[-1].shape[1]} colonnes")
    df = pd.concat(frames, ignore_index=True)
    return df


def hash_frame(df: pd.DataFrame) -> pd.Series:
    """Empreinte 64 bits de chaque ligne (apres nettoyage)."""
    return pd.util.hash_pandas_object(df, index=False)


def audit_and_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Nettoyage explicite : identifiants, valeurs non finies, doublons, colonnes constantes."""
    audit: dict[str, Any] = {"rows_in": int(len(df)), "cols_in": int(df.shape[1])}
    df = df.drop(columns=[c for c in DROP_COLUMNS if c in df.columns]).copy()
    audit["dropped_id_columns"] = list(DROP_COLUMNS)

    if FAMILY_COL in df.columns:
        df[FAMILY_COL] = df[FAMILY_COL].astype(str).str.strip()
    numeric = df.select_dtypes(include=[np.number]).columns.tolist()
    non_finite = ~np.isfinite(df[numeric].to_numpy(dtype=float, na_value=np.nan)).all(axis=1)
    audit["non_finite_rows"] = int(non_finite.sum())
    df = df.loc[~non_finite].copy()

    hashes = hash_frame(df)
    duplicated = hashes.duplicated(keep="first")
    audit["duplicate_rows_removed"] = int(duplicated.sum())
    df = df.loc[~duplicated].copy()

    constant = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
    audit["constant_columns_removed"] = constant
    df = df.drop(columns=constant)

    audit["rows_out"] = int(len(df))
    audit["cols_out"] = int(df.shape[1])
    audit["class_counts"] = {
        str(k): int(v) for k, v in df[LABEL_COL].value_counts().sort_index().items()
    }
    audit["family_counts"] = {
        str(k): int(v) for k, v in df[FAMILY_COL].value_counts().items()
    }
    return df.reset_index(drop=True), audit


def _stratified_split(idx: np.ndarray, fractions: dict[str, float], rng: np.random.Generator):
    """Decoupage aleatoire stratifie par famille, sans recouvrement."""
    out: dict[str, list[int]] = {k: [] for k in fractions}
    # Une seule permutation, puis des tranches successives : aucun recouvrement possible.
    perm = rng.permutation(idx)
    cursor = 0
    total = len(perm)
    names = list(fractions)
    cumulative = 0.0
    for j, name in enumerate(names):
        if j == len(names) - 1:
            end = total
        else:
            cumulative += fractions[name]
            end = int(round(cumulative * total))
        out[name].extend(perm[cursor:end].tolist())
        cursor = end
    return {k: np.array(v, dtype=int) for k, v in out.items()}


def build_splits(
    df: pd.DataFrame,
    seed: int = 42,
    caps: dict[str, int] | None = None,
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Cree les jeux normal_train/val/test et les pools d'attaques disjoints.

    Les tailles maximales (caps) servent a la fois a la reproductibilite et au
    cout CPU des modeles (One-Class SVM, LOF). Le sous-echantillonnage est
    aleatoire et stratifie par famille.
    """
    caps = caps or {}
    rng = np.random.default_rng(seed)
    report: dict[str, Any] = {"seed": seed, "caps": caps}

    normal_idx = np.flatnonzero(df[LABEL_COL].to_numpy() == 0)
    attack_idx = np.flatnonzero(df[LABEL_COL].to_numpy() == 1)
    normal_parts = _stratified_split(normal_idx, {"train": 0.60, "val": 0.20, "test": 0.20}, rng)
    for name, cap in (("train", caps.get("normal_train")), ("val", caps.get("normal_val")),
                      ("test", caps.get("normal_test"))):
        if cap is not None and len(normal_parts[name]) > cap:
            normal_parts[name] = rng.permutation(normal_parts[name])[:cap]

    splits: dict[str, pd.DataFrame] = {}
    for name, idx in normal_parts.items():
        splits[f"normal_{name}"] = df.iloc[idx].reset_index(drop=True)

    # Attaques : 10 % reglage, 60 % test, 30 % pollution (stratifie par famille).
    family_parts: dict[str, dict[str, np.ndarray]] = {}
    for family, group in df.loc[attack_idx].groupby(FAMILY_COL, sort=True):
        idx = group.index.to_numpy()
        parts = _stratified_split(idx, {"tuning": 0.10, "test": 0.60, "pollution": 0.30}, rng)
        cap_test = caps.get("attack_test_per_family")
        if cap_test is not None and len(parts["test"]) > cap_test:
            parts["test"] = rng.permutation(parts["test"])[:cap_test]
        cap_tune = caps.get("attack_tuning_per_family")
        if cap_tune is not None and len(parts["tuning"]) > cap_tune:
            parts["tuning"] = rng.permutation(parts["tuning"])[:cap_tune]
        family_parts[str(family)] = parts

    for pool in ("test", "tuning", "pollution"):
        idx = np.concatenate([p[pool] for p in family_parts.values()])
        splits[f"attack_{pool}"] = df.iloc[idx].reset_index(drop=True)

    # Verifications d'etancheite par empreinte des lignes.
    hashes = {name: set(hash_frame(part)) for name, part in splits.items()}
    overlaps = {}
    names = list(splits)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            common = hashes[a] & hashes[b]
            if common:
                overlaps[f"{a}|{b}"] = len(common)
    report["split_sizes"] = {k: int(len(v)) for k, v in splits.items()}
    report["family_split_sizes"] = {
        fam: {p: int(len(v[p])) for p in ("tuning", "test", "pollution")}
        for fam, v in family_parts.items()
    }
    report["hash_overlaps"] = overlaps
    if overlaps:
        raise RuntimeError(f"Fuite de donnees detectee entre splits : {overlaps}")
    return splits, report
