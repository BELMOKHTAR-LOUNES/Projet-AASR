"""Selection de variables compatible avec le cadre « normal seulement ».

References :
  - RandomForestClassifier (importance utilisee UNIQUEMENT pour analyse) :
    https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html
  - mutual_info_classif :
    https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.mutual_info_classif.html
  - PCA / t-SNE :
    https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html
    https://scikit-learn.org/stable/modules/generated/sklearn.manifold.TSNE.html

Avertissement methodologique : l'importance RandomForest et l'information
mutuelle utilisent les labels. Elles servent a l'analyse et a un benchmark
« optimiste », jamais au protocole zero-day principal : la selection retenue
est calculee uniquement sur le trafic normal d'entrainement.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.manifold import TSNE


def variance_correlation_select(X: np.ndarray, names: list[str],
                                var_threshold: float = 1e-6,
                                corr_threshold: float = 0.95) -> tuple[np.ndarray, list[str], dict[str, Any]]:
    """Filtre de variance puis elimination des paires trop correlees.

    Toutes les statistiques sont calculees sur X = trafic normal d'entrainement.
    """
    variances = np.nanvar(X, axis=0)
    keep = np.flatnonzero(variances > var_threshold)
    dropped_var = [names[i] for i in range(len(names)) if i not in set(keep)]
    sub = X[:, keep]
    corr = np.corrcoef(sub, rowvar=False)
    corr = np.nan_to_num(corr, nan=0.0)
    order = list(np.argsort(-variances[keep]))
    removed: set[int] = set()
    for pos, i in enumerate(order):
        if i in removed:
            continue
        for j in order[pos + 1:]:
            if j in removed:
                continue
            if abs(corr[i, j]) > corr_threshold:
                removed.add(int(j))
    final_positions = [i for i in order if i not in removed]
    indices = keep[final_positions]
    selected_names = [names[i] for i in indices]
    report = {
        "n_input": X.shape[1],
        "n_after_variance": len(keep),
        "n_final": len(indices),
        "dropped_constant": dropped_var,
        "dropped_correlated": [names[keep[i]] for i in sorted(removed)],
        "corr_threshold": corr_threshold,
    }
    return indices, selected_names, report


def pca_2d(X: np.ndarray, seed: int = 42,
           fit_X: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Projection 2D ; ``fit_X`` permet d'ajuster la PCA sur le normal uniquement."""
    pca = PCA(n_components=2, random_state=seed)
    pca.fit(fit_X if fit_X is not None else X)
    return pca.transform(X), pca.explained_variance_ratio_


def tsne_2d(X: np.ndarray, seed: int = 42, perplexity: float = 30.0) -> np.ndarray:
    return TSNE(n_components=2, perplexity=perplexity, init="pca",
                learning_rate="auto", random_state=seed).fit_transform(X)


def supervised_importance(X: np.ndarray, y: np.ndarray, names: list[str],
                          seed: int = 42, n_estimators: int = 150) -> np.ndarray:
    """Importance RF : biaisee vers les attaques PRESENTES, donc non zero-day."""
    clf = RandomForestClassifier(n_estimators=n_estimators, max_depth=12,
                                 class_weight="balanced_subsample", n_jobs=-1,
                                 random_state=seed)
    clf.fit(X, y)
    return clf.feature_importances_


def mutual_information_importance(X: np.ndarray, y: np.ndarray, seed: int = 42,
                                  sample_size: int = 6000) -> np.ndarray:
    """Information mutuelle (analyse seulement), calculee sur un sous-echantillon."""
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(X), size=min(sample_size, len(X)), replace=False)
    return mutual_info_classif(X[idx], y[idx], discrete_features=False,
                               random_state=seed, n_neighbors=5)
