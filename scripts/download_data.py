#!/usr/bin/env python3
"""Telechargement des fichiers CSV deja decoupes du jeu UNSW-NB15.

Source des donnees : https://research.unsw.edu.au/projects/unsw-nb15-dataset
Miroir public utilise (fichiers CSV separes) :
    https://github.com/ColdAsYou165/dataset_UNSWNB15/tree/main/%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86
Le lien direct a ete recense dans le logiciel mlds (module unswnb15) :
    https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py

Attention : dans ce miroir, le fichier appele ``testing-set.csv`` contient en
realite la grande partition (175 341 lignes) et ``training-set.csv`` la petite
(82 332 lignes). Les noms sont historiquement inverses ; le code verifie la
taille reelle et n'utilise aucune hypothese sur ces noms.

Usage :
    python scripts/download_data.py [--data-dir data/raw] [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import urllib.request
from pathlib import Path

BASE_URL = (
    "https://raw.githubusercontent.com/ColdAsYou165/dataset_UNSWNB15/main/"
    "%E5%8E%9F%E5%A7%8B%E6%95%B0%E6%8D%AE%E9%9B%86/"
)
FILES = {
    "UNSW_NB15_training-set.csv": BASE_URL + "UNSW_NB15_training-set.csv",
    "UNSW_NB15_testing-set.csv": BASE_URL + "UNSW_NB15_testing-set.csv",
}
# Tailles attendues (octets) : controle d'integrite minimal apres telechargement.
MIN_BYTES = {"UNSW_NB15_training-set.csv": 3_000_000,
             "UNSW_NB15_testing-set.csv": 7_000_000}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    args.data_dir.mkdir(parents=True, exist_ok=True)

    for name, url in FILES.items():
        dest = args.data_dir / name
        if dest.exists() and dest.stat().st_size >= MIN_BYTES[name] and not args.force:
            print(f"[present] {dest} ({dest.stat().st_size:,} octets)")
            continue
        print(f"[download] {name} <- {url}")
        tmp = dest.with_suffix(".csv.part")
        urllib.request.urlretrieve(url, tmp)
        size = tmp.stat().st_size
        if size < MIN_BYTES[name]:
            tmp.unlink(missing_ok=True)
            raise RuntimeError(f"Fichier trop court pour {name} : {size} octets")
        tmp.replace(dest)
        print(f"[ok] {dest} ({size:,} octets, sha256={sha256(dest)[:16]}...)")


if __name__ == "__main__":
    main()
