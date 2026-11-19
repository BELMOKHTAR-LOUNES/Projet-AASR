#!/usr/bin/env python3
"""Reproduit l'integralite des experiences du projet.

Usage :
    python scripts/run_all.py                 # experience complete
    python scripts/run_all.py --quick         # verification rapide (petits echantillons)
    python scripts/run_all.py --seed 123      # autre graine

Les donnees brutes doivent etre presentes dans data/raw/ (voir download_data.py).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from experiments import Config, finalize, run_all  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true",
                        help="Petits echantillons pour valider le pipeline")
    parser.add_argument("--finalize", action="store_true",
                        help="Regenere uniquement figure de synthese, summary et metadata")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "raw"))
    parser.add_argument("--out-dir", default=str(ROOT / "results"))
    args = parser.parse_args()
    cfg = Config(seed=args.seed, data_dir=args.data_dir,
                 out_dir=args.out_dir, quick=args.quick)
    if args.finalize:
        finalize(cfg)
    else:
        run_all(cfg)


if __name__ == "__main__":
    main()
