"""Orakel (unabhängiger Rechenweg): Aufzählung aller festen Politiken auf einem Raster 3 × 3 (ohne Regal 4^8 = 65 536, mit einem Regal 4^7 = 16 384 Politiken), eine Gefahrzelle.

Je Politik ein lineares System (stapelweise gelöst, mit winziger Regularisierung, damit uneigentliche Politiken nicht abstürzen; Politiken mit unendlichen erwarteten Besuchen fallen
durch den Filter). Daraus die obere konkave Hülle der Punkte (Gefahr, Ertrag) mit einem eigenen Monotone-Chain-Verfahren. Verglichen wird mit der LP-Kurve J_b(b) und mit den Ecken
der rekursiv gefundenen Hülle. Schwelle 1e-6; die Ecken mit Gefahr unter 1e-3 werden nicht verglichen (linkes Hüllenende, siehe README)."""

from dataclasses import replace

import numpy as np
import pytest

import sog_lp as P
import sog_welt as W

SCHWELLE = 1e-6
# (Regal, Gefahrzelle); Start (2, 0) unten links, Ziel (0, 2) oben rechts. Die vierte Variante hat unvermeidbare Gefahr (D_min = 1).
VARIANTEN = [(None, (1, 1)), (None, (1, 2)), ((0, 1), (1, 1)), ((1, 0), (2, 1)), ((1, 1), (1, 2))]


def _aufgabe(gefahr, p, regal=None):
    wand = np.zeros((3, 3), dtype=bool)
    if regal is not None:
        wand[regal] = True
    w0 = W.baue_welt(wand, p=p, gefahr_anteil=0.0, gefahr_absorbierend=False)
    maske = np.array([z == gefahr for z in w0.zellen])
    return P.Aufgabe(replace(w0, gefahr=maske))


def _alle_politiken(A):
    """(D, J) aller eigentlichen festen Politiken, stapelweise."""
    nn, n = A.nn, A.n
    k = n
    nummer = np.arange(4 ** k, dtype=np.int64)
    aktion = np.stack([(nummer // 4 ** i) % 4 for i in range(k)], axis=1)         # (Politiken, Zustände)
    Pnn = A.P[nn][:, :, nn]                                                       # [s, a, t]
    zeile = np.arange(k)
    Ppi = Pnn[zeile[None, :], aktion]                                             # (Politiken, s, t)
    M = np.eye(k)[None] - np.transpose(Ppi, (0, 2, 1)) + 1e-12 * np.eye(k)[None]
    x = np.linalg.solve(M, np.broadcast_to(A.mu0[:, None], (len(nummer), k, 1)).copy())[..., 0]
    r = A.r[nn][zeile[None, :], aktion]
    d = A.d[nn][zeile[None, :], aktion]
    ok = np.isfinite(x).all(axis=1) & (x.min(axis=1) > -1e-7) & (x.sum(axis=1) < 1e5)
    return (x * d).sum(axis=1)[ok], (x * r).sum(axis=1)[ok]


def _huelle(D, J):
    """Obere konkave Hülle (Monotone Chain): Ecken (D, J) mit D aufsteigend und J streng wachsend."""
    pts = sorted(set(zip(np.round(D, 9), np.round(J, 9))))
    beste = []
    for d, j in pts:                                  # je D nur der größte Ertrag, nur wachsender Ertrag
        if beste and abs(beste[-1][0] - d) < 1e-9:
            beste[-1] = (d, max(j, beste[-1][1]))
        elif not beste or j > beste[-1][1] + 1e-9:
            beste.append((d, j))
    h = []
    for q in beste:
        while len(h) >= 2 and (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= (q[1] - h[-2][1]) * (h[-1][0] - h[-2][0]) + 1e-9:
            h.pop()
        h.append(q)
    return h


def _kurve(h, b):
    xs, ys = [q[0] for q in h], [q[1] for q in h]
    return float(np.interp(b, xs, ys))


@pytest.mark.parametrize("regal,gefahr", VARIANTEN)
@pytest.mark.parametrize("p", [0.0, 0.1, 0.2])
def test_lp_kurve_gegen_aufzaehlung_aller_festen_politiken(regal, gefahr, p):
    """Die LP-Kurve J_b(b) (Würfeln erlaubt) liegt auf der oberen Hülle aller festen Politiken (Schwelle 1e-6) und die rekursiven Ecken sind Ecken dieser Hülle."""
    A = _aufgabe(gefahr, p, regal)
    assert A.n <= 8                                    # die Aufzählung ist 4^n
    D, J = _alle_politiken(A)
    h = _huelle(D, J)
    dmin, _, dfrei, jmax = P.lp_enden(A)
    assert abs(h[0][0] - dmin) < SCHWELLE              # kleinste Gefahr, auch durch Würfeln nicht zu unterbieten
    assert abs(h[-1][1] - jmax) < SCHWELLE
    # D_frei ist die kleinste Gefahr unter J >= J_max - TOL_J: auf der letzten Kante der Hülle (Steigung s) darf sie um TOL_J / s kleiner sein als die Ecke
    s_letzte = (h[-1][1] - h[-2][1]) / (h[-1][0] - h[-2][0]) if len(h) >= 2 else float("inf")
    assert -SCHWELLE <= h[-1][0] - dfrei <= 1.1 * P.TOL_J * max(1.0, abs(jmax)) / s_letzte + SCHWELLE
    innen = np.linspace(h[0][0] + 1e-4, h[-1][0] - 1e-4, 7) if h[-1][0] - h[0][0] > 1e-2 else []     # Innenpunkte: genau auf der Ecke wäre „zulässig“ nur bis auf Rechengenauigkeit
    for b in innen:
        r = P.lp_grenze(A, float(b), seed=3, dmin=dmin)
        assert r is not None
        assert abs(r["Jb"] - _kurve(h, b)) < SCHWELLE
        assert r["D"] <= b + 1e-5
    ecken = P.huelle(A)
    for d, j, _a in ecken:
        if d < 1e-3:
            continue
        assert abs(_kurve(h, d) - j) < SCHWELLE           # jede gefundene Ecke liegt auf der Aufzählungs-Hülle


def test_aufzaehlung_findet_im_drei_mal_drei_ohne_regal_mehr_als_eine_ecke_bei_rutschen():
    """Gegen einen Scheintest: Die Aufzählung liefert bei Rutschen wirklich einen Zielkonflikt (mehr als zwei Ecken sind nicht nötig, aber mehr als einen Punkt)."""
    A = _aufgabe((1, 1), 0.1, None)
    D, J = _alle_politiken(A)
    h = _huelle(D, J)
    assert len(D) > 1000 and len(h) >= 2
    assert h[-1][0] - h[0][0] > 0.01


def test_die_varianten_pruefen_wirklich_zielkonflikte():
    """Gegen einen Scheintest und für die Zahlen der README: 15 Fälle (fünf Anordnungen mal p = 0; 0,1; 0,2); 6 haben 65 536 und 9 haben 16 384 Politiken; genau die 10 Fälle mit p > 0 haben
    eine Kurve mit Spanne (und damit Innenpunkte, an denen die LP geprüft wurde); bei p = 0 hat keine Anordnung einen Zielkonflikt."""
    mit = []
    politiken = []
    for regal, gefahr in VARIANTEN:
        for p in (0.0, 0.1, 0.2):
            A = _aufgabe(gefahr, p, regal)
            politiken.append(4 ** A.n)
            D, J = _alle_politiken(A)
            h = _huelle(D, J)
            if h[-1][0] - h[0][0] > 1e-2:
                mit.append(p)
    assert len(politiken) == 15
    assert sorted(mit) == [0.1] * 5 + [0.2] * 5, mit
    assert sorted(politiken) == [16384] * 9 + [65536] * 6, sorted(politiken)
