"""Zugriff auf die Vorrechnung `sog_tabelle.json` (erzeugt von tools/sog_tabellen.py mit den Funktionen der Demo)."""
import json
from functools import lru_cache
from pathlib import Path

import sog_constants as C

PFAD = Path(__file__).resolve().parent / C.TABELLE_DATEI


@lru_cache(maxsize=1)
def lade() -> dict:
    return json.loads(PFAD.read_text(encoding="utf-8"))


def tag_haupt(R: int, p: float) -> str:
    return f"R{R}_p{p}_haz{C.GEFAHR_ANTEIL}"


def tag_kontrolle(name: str, R: int, p: float) -> str:
    """name: 'haz0.05', 'haz0.25' oder 'g0.99'."""
    return f"R{R}_p{p}_{name}" if name.startswith("haz") else f"R{R}_p{p}_haz{C.GEFAHR_ANTEIL}_{name}"


def zelle(R: int, p: float) -> dict:
    return lade()["zellen"][tag_haupt(R, p)]


def kontrolle(name: str, R: int, p: float) -> dict:
    return lade()["zellen"][tag_kontrolle(name, R, p)]


def alle_zellen():
    """[(Anzeigename, Zelle)] in der Reihenfolge der Tabelle: erst die zwölf Hauptzellen, dann die Kontrollen."""
    zeilen = []
    for R, p in C.TABELLE_ZELLEN:
        zeilen.append((f"{R} × {R}, p = {str(p).replace('.', ',')}", zelle(R, p)))
    for name, R, p in C.KONTROLLEN:
        zeilen.append((f"Kontrolle {R} × {R}, p = {str(p).replace('.', ',')}, {C.KONTROLLE_NAMEN[name]}", kontrolle(name, R, p)))
    return zeilen
