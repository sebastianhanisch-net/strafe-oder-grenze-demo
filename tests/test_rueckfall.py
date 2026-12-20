"""LP-Statusprüfung und Rückfälle (PRUEFUNG 7-3): Solverversagen ist nie „unzulässig“, `lp_enden` stürzt nie ab.

Die Tests hängen nicht davon ab, DASS HiGHS scheitert (eine neuere Version kann das beheben): Das Versagen wird, wo nötig, nachgestellt."""

import numpy as np
import pytest
from scipy.optimize import OptimizeResult

import sog_evaluation as E
import sog_lp as P


def _versagen(*args, **kw):
    """Ein Ergebnis wie von HiGHS bei „Status 4“: kein x, keine Zielfunktion."""
    return OptimizeResult(status=4, message="numerical difficulties (nachgestellt)", x=None, fun=None, success=False)


def _unzulaessig(*args, **kw):
    return OptimizeResult(status=2, message="infeasible", x=None, fun=None, success=False)


def test_seed_1785_12x12_lp_enden_laeuft_ohne_ausnahme_und_stimmt_mit_innere_punkte_ueberein():
    """Das Enden-LP „J ≥ J_max − tol“ lieferte hier mit Presolve einmal Status 4, ohne Presolve nie. Gleich ob HiGHS es heute noch tut: kein Absturz, derselbe Wert wie highs-ipm ohne Presolve."""
    from scipy.optimize import linprog
    A = P.neue_aufgabe(12, 1785, 0.2, 0.10, 1785 + 15300)
    dmin, jl, dfrei, jmax = P.lp_enden(A)
    res = linprog(-A.rv, A_eq=A.A_eq, b_eq=A.mu0, bounds=(0, None), method="highs-ipm", options=dict(presolve=False))
    assert res.status == 0
    assert jmax == pytest.approx(-res.fun, abs=1e-6)
    assert dmin <= dfrei + 1e-6 and jl <= jmax + 1e-6


def test_solverversagen_bei_lp_grenze_ist_nicht_berechenbar_und_nie_unzulaessig(monkeypatch, hand):
    monkeypatch.setattr(P, "linprog", _versagen)
    vorher = dict(P.RUECKFALL)
    with pytest.raises(P.NichtBerechenbar):
        P.lp_grenze(hand.A, 0.5, seed=0, dmin=0.0)
    assert P.RUECKFALL["gescheitert"] == vorher["gescheitert"] + 1
    assert P.RUECKFALL["ohne_presolve"] == vorher["ohne_presolve"] + 1 and P.RUECKFALL["innere_punkte"] == vorher["innere_punkte"] + 1


def test_unzulaessig_nur_wenn_b_unter_d_min_liegt(monkeypatch, hand):
    monkeypatch.setattr(P, "linprog", _unzulaessig)
    assert P.lp_grenze(hand.A, -0.5, seed=0, dmin=0.0) is None                # b < D_min: wirklich unzulässig
    with pytest.raises(P.NichtBerechenbar):
        P.lp_grenze(hand.A, 0.5, seed=0, dmin=0.0)                            # b ≥ D_min: das kann nur ein Löserfehler sein


def test_lp_enden_faellt_bei_totalausfall_auf_die_strafpolitik_zurueck(monkeypatch, hand):
    monkeypatch.setattr(P, "linprog", _versagen)
    vorher = P.RUECKFALL["strafe"]
    dmin, jl, dfrei, jmax = P.lp_enden(hand.A)                                # stürzt nicht ab
    assert (dmin, jl, dfrei, jmax) == (pytest.approx(0.0, abs=1e-9), pytest.approx(2.0, abs=1e-9), pytest.approx(1.0, abs=1e-9), pytest.approx(4.0, abs=1e-9))
    assert P.RUECKFALL["strafe"] == vorher + 2


def test_erster_versuch_scheitert_zweiter_gelingt(monkeypatch, hand):
    """Rückfall ohne Presolve: Der erste Aufruf (mit Presolve) liefert Status 4, der zweite das echte Ergebnis; das Ergebnis ist richtig und der Zähler steigt."""
    echt = P.linprog
    zaehler = {"n": 0}

    def erst_versagen(*args, **kw):
        zaehler["n"] += 1
        return _versagen() if zaehler["n"] == 1 else echt(*args, **kw)

    monkeypatch.setattr(P, "linprog", erst_versagen)
    vorher = P.RUECKFALL["ohne_presolve"]
    r = P.lp_grenze(hand.A, 0.5, seed=0, dmin=0.0)
    assert r["Jb"] == pytest.approx(3.0, abs=1e-6)
    assert P.RUECKFALL["ohne_presolve"] == vorher + 1


def test_fall_ohne_zielkonflikt_wird_gemeldet_und_nicht_berechnet_als_grenze_fehler():
    """Ohne Zielkonflikt (p = 0, kürzester Weg schon der sicherste) liefert die App eine Grenze ohne Würfelzustand."""
    fall = E.fall_zufall(10, 1700, 0.0)
    assert not fall.konflikt and fall.n_ecken == 1
    g = E.grenze_zu_f(fall, 0.5)
    assert g.zufall_zustaende == [] and np.isfinite(g.jb)
