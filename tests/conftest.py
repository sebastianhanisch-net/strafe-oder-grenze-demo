"""Gemeinsame Pfade und Fixtures. Die BLAS-Threads werden VOR dem ersten numpy-Import auf 1 gestellt (Setzen danach wirkt nicht)."""

import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sog_evaluation as E  # noqa: E402
import sog_lp as P  # noqa: E402


@pytest.fixture(scope="session")
def hand():
    """Das Handbeispiel (3 × 5, p = 0) als Fall mit Hülle und Enden."""
    return E.fall_hand()


@pytest.fixture(scope="session")
def beispiel():
    """Das Beispiel-Labyrinth: 10 × 10, Zufalls-Seed 1746, Rutschen 0,1, Gefahr 10 %."""
    return E.fall_zufall(10, 1746, 0.1)


@pytest.fixture(scope="session")
def zwanzig():
    """Zwanzig kleine Labyrinthe (8 × 8 bis 10 × 10, p in {0; 0,1; 0,2}), Seeds 1700 bis 1719: (Raster, p, Seed, Fall)."""
    faelle = []
    for i in range(20):
        R = 8 if i % 2 == 0 else 10
        p = (0.0, 0.1, 0.2)[i % 3]
        faelle.append((R, p, 1700 + i, E.fall_zufall(R, 1700 + i, p)))
    return faelle
