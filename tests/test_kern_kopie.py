"""Die vier Kern-Module (sog_rng, sog_welt, sog_loeser, sog_lerner) sind wortgleiche Kopien des Reward-Design-Kerns (rw_*) bis auf die Modulnamen in den Importzeilen.

Prüfung über den SHA-256-Wert des Textes nach Rückersetzung der Namen (sog_ -> rw_) und ohne Wagenrücklauf (so bleibt der Test grün, wenn Git Zeilenenden umwandelt).
Die Werte stammen aus den Originalen in reward-planung/kern/ (Stand beim Bau). Dazu feste Zufallswerte des zählerbasierten SplitMix64 aus den Strömen dieser Demo."""

import hashlib
import re
from pathlib import Path

import numpy as np
import pytest

import sog_rng as rng

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL_SHA256 = {
    "rng": "76eb2bca74ed0acf557f780937f4f2bf8b07178ec9a36f6b27da0f28e8cdd186",
    "welt": "420e5d031891e0c5cdf60fe2a36ae0497cc3e79c62c54ea7a700675324b72915",
    "loeser": "c457b197468502a6f7df51e4fb7dd60a56e03e680c11ccb1cdc7f5927e20c696",
    "lerner": "34bf57d265e5d22ee68465d2dd422140434e79899a56bf01892d5637a3cf4bbb",
}


@pytest.mark.parametrize("name", list(ORIGINAL_SHA256))
def test_kopie_ist_wortgleich_bis_auf_die_modulnamen(name):
    text = (ROOT / f"sog_{name}.py").read_bytes().decode("utf-8").replace("\r", "")
    zurueck = re.sub(r"sog_(rng|welt|loeser|lerner)", r"rw_\1", text)
    assert hashlib.sha256(zurueck.encode("utf-8")).hexdigest() == ORIGINAL_SHA256[name]


def test_nur_importzeilen_enthalten_den_neuen_modulnamen():
    for name in ORIGINAL_SHA256:
        zeilen = [z for z in (ROOT / f"sog_{name}.py").read_text(encoding="utf-8").splitlines() if re.search(r"sog_(rng|welt|loeser|lerner)", z)]
        assert all(z.lstrip().startswith(("import ", "from ")) for z in zeilen), (name, zeilen)


def test_zufallswerte_aus_den_stroemen_dieser_demo_sind_fest():
    """Zufalls-Seed 1746, Strom 30 (Zufallskosten des LP) und Strom 31 (Bootstrap); ein Zähler gibt immer denselben Wert, unabhängig von der Reihenfolge."""
    np.testing.assert_allclose(rng.uniform(1746, 30, 0, np.arange(4)), [0.34059566, 0.39253855, 0.84261656, 0.70921754], atol=1e-8)
    np.testing.assert_allclose(rng.uniform(1746, 31, 0, np.arange(3)), [0.10349503, 0.91545546, 0.79468219], atol=1e-8)
    assert rng.ganzzahl(1717, 31, np.arange(3)[:, None], np.arange(4)[None, :], 5).tolist() == [[4, 1, 4, 0], [4, 4, 1, 0], [1, 0, 0, 2]]
    umgekehrt = rng.uniform(1746, 30, 0, np.arange(4)[::-1])[::-1]
    np.testing.assert_array_equal(umgekehrt, rng.uniform(1746, 30, 0, np.arange(4)))


def test_kein_numpy_random_in_der_demo():
    for pfad in ROOT.glob("*.py"):
        assert "numpy.random" not in pfad.read_text(encoding="utf-8") and "np.random" not in pfad.read_text(encoding="utf-8"), pfad.name
