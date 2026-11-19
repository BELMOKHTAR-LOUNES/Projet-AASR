"""Pretraitement anti-fuite : tout est ajuste sur le trafic NORMAL d'entrainement.

References :
  - Feuilles de caracteristiques UNSW-NB15 :
    https://research.unsw.edu.au/projects/unsw-nb15-dataset
  - RobustScaler : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.RobustScaler.html
  - OneHotEncoder : https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import skew
from sklearn.preprocessing import OneHotEncoder


class NormalOnlyPreprocessor:
    """log1p + normalisation robuste + one-hot, ajustes sur le normal uniquement.

    Les categories rares (< ``min_frequency`` occurrences dans le normal
    d'entrainement) sont regroupees en ``_RARE_`` ; les categories inconnues au
    test sont traitees de la meme maniere (``handle_unknown='ignore'``).
    """

    def __init__(self, skew_threshold: float = 2.0, min_frequency: int = 10,
                 clip: float = 5.0) -> None:
        self.skew_threshold = skew_threshold
        self.min_frequency = min_frequency
        self.clip = clip
        self.numeric_cols: list[str] = []
        self.categorical_cols: list[str] = []
        self.log_cols: list[str] = []
        self.medians: dict[str, float] = {}
        self.scales: dict[str, float] = {}
        self.kept_categories: dict[str, list[str]] = {}
        self.encoder: OneHotEncoder | None = None
        self.n_features_in_: int = 0

    def fit(self, X: pd.DataFrame) -> "NormalOnlyPreprocessor":
        self.categorical_cols = [c for c in X.columns
                                 if not pd.api.types.is_numeric_dtype(X[c])]
        self.numeric_cols = [c for c in X.columns if c not in self.categorical_cols]
        num = X[self.numeric_cols].astype(float)
        self.log_cols = [c for c in self.numeric_cols
                         if np.nanmin(num[c].to_numpy()) >= 0
                         and abs(float(skew(num[c].to_numpy(), nan_policy="omit")))
                         > self.skew_threshold]
        transformed = self._transform_numeric(X)
        self.medians = {c: float(np.median(transformed[:, j]))
                        for j, c in enumerate(self.numeric_cols)}
        self.scales = {}
        for j, c in enumerate(self.numeric_cols):
            q25, q75 = np.percentile(transformed[:, j], [25, 75])
            iqr = q75 - q25
            self.scales[c] = float(iqr) if iqr > 1e-12 else 1.0

        mapped = pd.DataFrame(index=X.index)
        for c in self.categorical_cols:
            values = X[c].astype(str)
            counts = values.value_counts()
            kept = sorted(counts[counts >= self.min_frequency].index)
            self.kept_categories[c] = kept
            mapped[c] = values.where(values.isin(kept), "_RARE_")
        self.encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False,
                                     dtype=np.float32)
        self.encoder.fit(mapped[self.categorical_cols])
        self.n_features_in_ = X.shape[1]
        return self

    def _transform_numeric(self, X: pd.DataFrame) -> np.ndarray:
        num = X[self.numeric_cols].astype(float).to_numpy()
        for j, c in enumerate(self.numeric_cols):
            if c in self.log_cols:
                num[:, j] = np.log1p(np.maximum(num[:, j], 0.0))
        return np.nan_to_num(num, nan=0.0, posinf=self.clip, neginf=-self.clip)

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        if self.encoder is None:
            raise RuntimeError("Le preprocesseur doit d'abord etre ajuste (fit).")
        num = self._transform_numeric(X)
        for j, c in enumerate(self.numeric_cols):
            num[:, j] = (num[:, j] - self.medians[c]) / self.scales[c]
        num = np.clip(np.nan_to_num(num, nan=0.0, posinf=self.clip,
                                    neginf=-self.clip), -self.clip, self.clip)
        mapped = pd.DataFrame(index=X.index)
        for c in self.categorical_cols:
            values = X[c].astype(str)
            mapped[c] = values.where(values.isin(self.kept_categories[c]), "_RARE_")
        cat = self.encoder.transform(mapped[self.categorical_cols])
        return np.hstack([num, cat]).astype(np.float32)

    def feature_names(self) -> list[str]:
        cat_names = []
        if self.encoder is not None:
            cat_names = [f"{c}={v}" for c, cats in
                         zip(self.categorical_cols, self.encoder.categories_)
                         for v in cats]
        return self.numeric_cols + cat_names

    def to_dict(self) -> dict[str, Any]:
        return {
            "skew_threshold": self.skew_threshold,
            "min_frequency": self.min_frequency,
            "clip": self.clip,
            "numeric_cols": self.numeric_cols,
            "categorical_cols": self.categorical_cols,
            "log_cols": self.log_cols,
            "medians": self.medians,
            "scales": self.scales,
            "kept_categories": self.kept_categories,
        }

    def save_metadata(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False),
                              encoding="utf-8")
