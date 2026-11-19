"""Cinq detecteurs non supervises avec une interface commune.

Convention : ``score_samples(X)`` renvoie un score CONTINU ou une valeur plus
grande signifie « plus anomalie ». Cela permet de calculer PR-AUC / ROC-AUC et
de choisir un seuil, independamment de la methode.

References :
  - Isolation Forest : https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html
  - One-Class SVM : https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html
  - LOF novelty : https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.LocalOutlierFactor.html
  - KMeans : https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html
  - Autoencodeur PyTorch : https://pytorch.org/docs/stable/generated/torch.nn.Module.html
"""

from __future__ import annotations

import copy
import time
from abc import ABC, abstractmethod
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM


class BaseDetector(ABC):
    """Interface commune fit / score_samples."""

    name = "base"

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.fit_seconds = 0.0
        self.params: dict[str, Any] = {}

    @abstractmethod
    def fit(self, X: np.ndarray, X_val: np.ndarray | None = None) -> "BaseDetector":
        ...

    @abstractmethod
    def score_samples(self, X: np.ndarray) -> np.ndarray:
        ...

    def timed_fit(self, X: np.ndarray, X_val: np.ndarray | None = None) -> "BaseDetector":
        t0 = time.perf_counter()
        self.fit(X, X_val)
        self.fit_seconds = time.perf_counter() - t0
        return self


class IsolationForestDetector(BaseDetector):
    """Score = -score_samples (score_samples est plus grand pour le normal)."""

    name = "isolation_forest"

    def __init__(self, n_estimators: int = 200, max_samples: int = 256,
                 seed: int = 42) -> None:
        super().__init__(seed)
        self.params = {"n_estimators": n_estimators, "max_samples": max_samples}
        self.model: IsolationForest | None = None

    def fit(self, X, X_val=None):
        self.model = IsolationForest(n_estimators=self.params["n_estimators"],
                                     max_samples=self.params["max_samples"],
                                     n_jobs=-1, random_state=self.seed)
        self.model.fit(X)
        return self

    def score_samples(self, X):
        return -self.model.score_samples(X)


class OneClassSVMDetector(BaseDetector):
    """Noyau RBF ; le score est l'oppose de decision_function."""

    name = "one_class_svm"

    def __init__(self, nu: float = 0.01, gamma: Any = "scale", seed: int = 42) -> None:
        super().__init__(seed)
        self.params = {"nu": nu, "gamma": gamma, "kernel": "rbf"}
        self.model: OneClassSVM | None = None

    def fit(self, X, X_val=None):
        self.model = OneClassSVM(nu=self.params["nu"], gamma=self.params["gamma"],
                                 kernel="rbf")
        self.model.fit(X)
        return self

    def score_samples(self, X):
        return -self.model.decision_function(X)


class LOFDetector(BaseDetector):
    """LOF avec novelty=True (obligatoire pour scorer des flux nouveaux)."""

    name = "lof"

    def __init__(self, n_neighbors: int = 20, seed: int = 42) -> None:
        super().__init__(seed)
        self.params = {"n_neighbors": n_neighbors, "novelty": True}
        self.model: LocalOutlierFactor | None = None

    def fit(self, X, X_val=None):
        self.model = LocalOutlierFactor(n_neighbors=self.params["n_neighbors"],
                                        novelty=True, n_jobs=-1)
        self.model.fit(X)
        return self

    def score_samples(self, X):
        # score_samples = -negative_outlier_factor : grand = normal.
        return -self.model.score_samples(X)


class KMeansDetector(BaseDetector):
    """Score = distance au centroide le plus proche, normalisee par le rayon du cluster."""

    name = "kmeans"

    def __init__(self, n_clusters: int = 8, normalize: bool = True, seed: int = 42) -> None:
        super().__init__(seed)
        self.params = {"n_clusters": n_clusters, "n_init": 10,
                       "radius_normalized": normalize}
        self.normalize = normalize
        self.model: KMeans | None = None
        self.radii: np.ndarray | None = None

    def fit(self, X, X_val=None):
        self.model = KMeans(n_clusters=self.params["n_clusters"], n_init=10,
                            random_state=self.seed)
        labels = self.model.fit_predict(X)
        dists = np.linalg.norm(X - self.model.cluster_centers_[labels], axis=1)
        self.radii = np.array([
            np.median(dists[labels == k]) if np.any(labels == k) else 1.0
            for k in range(self.params["n_clusters"])
        ])
        self.radii = np.maximum(self.radii, 1e-6)
        return self

    def score_samples(self, X):
        dists = self.model.transform(X)
        nearest = np.argmin(dists, axis=1)
        d = dists[np.arange(len(X)), nearest]
        return d / self.radii[nearest] if self.normalize else d


class AutoencoderDetector(BaseDetector):
    """Autoencodeur dense symmetrique ; score = erreur de reconstruction MSE.

    Architecture par defaut : d -> 64 -> 32 -> 16 -> 32 -> 64 -> d, ReLU,
    perte MSE, early stopping sur la validation NORMALE. La variante avec
    dropout est etudiee comme ablation dans les experiences.
    """

    name = "autoencoder"

    def __init__(self, input_dim: int, hidden: tuple[int, ...] = (64, 32, 16),
                 epochs: int = 40, batch_size: int = 512, lr: float = 1e-3,
                 dropout: float = 0.0, weight_decay: float = 1e-6,
                 clip: float = 5.0, patience: int = 5, seed: int = 42) -> None:
        super().__init__(seed)
        self.params = {"input_dim": input_dim, "hidden": hidden, "epochs": epochs,
                       "batch_size": batch_size, "lr": lr, "dropout": dropout,
                       "weight_decay": weight_decay, "clip": clip,
                       "patience": patience}
        self.net = None
        self.history: list[float] = []
        self.epochs_run = 0

    def _build(self):
        dims = [self.params["input_dim"]] + list(self.params["hidden"])
        modules: list[Any] = []
        for i in range(len(dims) - 1):
            modules += [nn.Linear(dims[i], dims[i + 1]), nn.ReLU()]
        if self.params["dropout"] > 0:
            modules.append(nn.Dropout(self.params["dropout"]))
        for i in reversed(range(len(dims) - 1)):
            modules += [nn.Linear(dims[i + 1], dims[i]),
                        nn.ReLU() if i > 0 else nn.Identity()]
        return nn.Sequential(*modules)

    def fit(self, X, X_val=None):
        # Petit MLP dense : 1 thread est nettement plus rapide que 4 sur ce cas
        # (overhead de parallelisation superieur au gain, mesure sur la machine cible).
        torch.set_num_threads(1)
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        self.net = self._build()
        Xt = torch.from_numpy(np.clip(np.asarray(X, dtype=np.float32),
                                      -self.params["clip"], self.params["clip"]))
        loader = DataLoader(TensorDataset(Xt, Xt),
                            batch_size=self.params["batch_size"], shuffle=True,
                            generator=torch.Generator().manual_seed(self.seed))
        Xv = None
        if X_val is not None:
            Xv = torch.from_numpy(np.clip(np.asarray(X_val, dtype=np.float32),
                                          -self.params["clip"], self.params["clip"]))
        optimizer = torch.optim.Adam(self.net.parameters(), lr=self.params["lr"],
                                     weight_decay=self.params["weight_decay"])
        best, best_state, bad = float("inf"), None, 0
        self.history = []
        for epoch in range(self.params["epochs"]):
            self.net.train()
            total = 0.0
            for xb, _ in loader:
                recon = self.net(xb)
                loss = ((recon - xb) ** 2).mean()
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                total += float(loss.detach()) * len(xb)
            train_loss = total / len(Xt)
            val_loss = self._mse_torch(Xv) if Xv is not None else train_loss
            self.history.append(float(val_loss))
            if val_loss < best - 1e-7:
                best, best_state, bad = val_loss, copy.deepcopy(self.net.state_dict()), 0
            else:
                bad += 1
                if bad >= self.params["patience"]:
                    break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        self.epochs_run = len(self.history)
        return self

    def _mse_torch(self, Xt):
        self.net.eval()
        with torch.no_grad():
            return float(((self.net(Xt) - Xt) ** 2).mean())

    def score_samples(self, X):
        self.net.eval()
        Xt = torch.from_numpy(np.clip(np.asarray(X, dtype=np.float32),
                                      -self.params["clip"], self.params["clip"]))
        out = []
        with torch.no_grad():
            for start in range(0, len(Xt), 4096):
                xb = Xt[start:start + 4096]
                out.append(((self.net(xb) - xb) ** 2).mean(dim=1).numpy())
        return np.concatenate(out).astype(np.float64)
