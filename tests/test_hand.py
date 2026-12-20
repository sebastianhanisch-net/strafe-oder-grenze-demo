"""Das Handbeispiel (3 × 5, p = 0, Regale (0,0) (0,1) (0,2) (1,3), Gefahrzelle (2,1)): jede Zahl von Hand gerechnet, gegen LP, Hülle und Politik-Iteration.

    # # # . Z          kurzer Weg:  O, O, O, O, N, N   = 6 Schritte, eine Gefahrzelle:  D = 1, J = 10 - 6 = 4
    . . . # .          sicherer Weg: N, O, O, S, O, O, N, N = 8 Schritte, D = 0:  J = 10 - 8 = 2
    S G . . .          Steigung λ* = (4 - 2) / (1 - 0) = 2, J_b = 2 + 2 b
"""

import numpy as np
import pytest

import sog_evaluation as E
import sog_lp as P

TOL = 1e-6


def _wege(A):
    """Alle einfachen Wege vom Start zum Ziel (p = 0): Liste (Schritte, Betretungen der Gefahrzelle). Unabhängig von LP und Politik-Iteration (Tiefensuche)."""
    w = A.welt
    out = []

    def dfs(s, besucht, schritte, gefahr):
        if s == w.ziel:
            out.append((schritte, gefahr))
            return
        for a in range(4):
            t = int(w.bewegung[s, a])
            if t != s and t not in besucht:
                dfs(t, besucht | {t}, schritte + 1, gefahr + (1 if w.gefahr[t] else 0))

    dfs(w.start, {w.start}, 0, 0)
    return out


def test_aufbau_elf_freie_zellen_und_eine_gefahrzelle(hand):
    w = hand.A.welt
    assert w.n == 11 and int(w.gefahr.sum()) == 1
    assert w.zellen[w.start] == (2, 0) and w.zellen[w.ziel] == (0, 4)
    assert w.zellen[int(np.flatnonzero(w.gefahr)[0])] == (2, 1)


def test_die_zwei_wege_von_hand_gegen_aufzaehlung(hand):
    wege = sorted(_wege(hand.A))
    assert min(w for w in wege if w[1] == 1) == (6, 1)       # kurzer Weg: 6 Schritte, eine Gefahrzelle
    assert min(w for w in wege if w[1] == 0) == (8, 0)       # sicherer Weg: 8 Schritte, keine Gefahr
    assert {(10 - s, g) for s, g in wege if (s, g) in ((6, 1), (8, 0))} == {(4, 1), (2, 0)}


def test_die_huelle_hat_genau_zwei_ecken(hand):
    assert [(round(h[0], 9), round(h[1], 9)) for h in hand.H] == [(0.0, 2.0), (1.0, 4.0)]
    assert hand.steigungen == [pytest.approx(2.0, abs=1e-9)]
    assert (hand.dmin, hand.dfrei) == (pytest.approx(0.0, abs=1e-6), pytest.approx(1.0, abs=1e-6))   # D_frei: kleinste Gefahr unter J >= J_max - 1e-8 (Toleranz des Enden-LP)
    assert (hand.jlinks, hand.jmax) == (pytest.approx(2.0, abs=TOL), pytest.approx(4.0, abs=TOL))
    assert hand.konflikt and hand.n_ecken == 2 and hand.n_unterscheidbar == 2


@pytest.mark.parametrize("b", [0.0, 0.25, 0.5, 0.75, 1.0])
def test_jb_ist_zwei_plus_zwei_b_nach_lp_und_huelle(hand, b):
    jb_h, lam, _ = P.jb_aus_huelle(hand.H, b)
    r = P.lp_grenze(hand.A, b, seed=0, dmin=hand.dmin)
    assert r["Jb"] == pytest.approx(2 + 2 * b, abs=TOL)
    assert jb_h == pytest.approx(2 + 2 * b, abs=TOL)
    assert r["J"] == pytest.approx(2 + 2 * b, abs=TOL) and r["D"] == pytest.approx(b, abs=TOL)
    if b < 1.0:
        assert lam == pytest.approx(2.0, abs=1e-9) and r["lam"] == pytest.approx(2.0, abs=TOL)    # Vorzeichen der Marginalwerte (scipy-Version-sensibel)


@pytest.mark.parametrize("b", [0.25, 0.5, 0.75])
def test_die_lp_politik_wuerfelt_am_start_und_nur_dort(hand, b):
    g = E.grenze_zu_f(hand, b)           # f = b, weil die Spanne 1 ist
    assert g.b == pytest.approx(b, abs=1e-6)
    assert len(g.zufall_zustaende) == 1
    zeile, spalte, pi = E.zufallszelle(hand, g)
    assert (zeile, spalte) == (2, 0)                                  # der Start
    assert pi[0] == pytest.approx(1 - b, abs=TOL) and pi[1] == pytest.approx(b, abs=TOL)       # Norden = sicherer Weg, Osten = kurzer Weg
    assert pi[2] == 0 and pi[3] == 0


def test_bei_b_null_und_b_eins_wuerfelt_niemand(hand):
    for b in (0.0, 1.0):
        assert P.lp_grenze(hand.A, b, seed=0, dmin=hand.dmin)["zufall"] == []


def test_b_ein_halb_erwartet_sieben_schritte_und_eine_halbe_gefahr(hand):
    g = E.grenze_zu_f(hand, 0.5)
    assert 0.5 * 6 + 0.5 * 8 == 7 and 10 - g.jb == pytest.approx(7.0, abs=1e-6)
    assert g.lp["D"] == pytest.approx(0.5, abs=TOL)


@pytest.mark.parametrize("lam,D,J", [(1.9, 1.0, 4.0), (2.1, 0.0, 2.0)])
def test_strafe_neben_lambda_stern_waehlt_eine_ecke(hand, lam, D, J):
    _, j, d = P.strafe_politik(hand.A, lam)
    assert (d, j) == (pytest.approx(D, abs=1e-9), pytest.approx(J, abs=1e-9))


def test_strafe_ueber_die_faktoren_verfehlt_die_grenze(hand):
    g = E.grenze_zu_f(hand, 0.5)
    klein = E.strafe_zu_faktor(hand, g, 0.8)
    gross = E.strafe_zu_faktor(hand, g, 1.2)
    assert (klein.D, klein.J, klein.urteil) == (pytest.approx(1.0, abs=1e-9), pytest.approx(4.0, abs=1e-9), "ueber")
    assert (gross.D, gross.J, gross.urteil) == (pytest.approx(0.0, abs=1e-9), pytest.approx(2.0, abs=1e-9), "unter")
    assert klein.rel == pytest.approx(2.0, abs=1e-6)                 # doppelt so viel Gefahr wie erlaubt


def test_beste_feste_politik_unter_b_ein_halb_ist_der_sichere_weg(hand):
    """Preis des Festlegens: unabhängig von LP und MILP durch Aufzählung aller einfachen Wege (bei p = 0 sind einfache Wege alle sinnvollen festen Politiken)."""
    zulaessig = [(10 - s) for s, g in _wege(hand.A) if g <= 0.5]
    assert max(zulaessig) == 2
    g = E.grenze_zu_f(hand, 0.5)
    assert g.jb - max(zulaessig) == pytest.approx(1.0, abs=TOL)     # ein Schritt Preis des Festlegens


def test_vorsichtige_und_riskante_ecke(hand):
    g = E.grenze_zu_f(hand, 0.5)
    assert g.k == 0 and g.vor == (pytest.approx(0.0, abs=1e-9), pytest.approx(2.0, abs=1e-9))
    assert g.ris == (pytest.approx(1.0, abs=1e-9), pytest.approx(4.0, abs=1e-9))
    assert g.verlust_vorsichtig == pytest.approx(1.0, abs=TOL)
