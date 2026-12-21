"""Eigenschaften der LP, der Hülle und der Strafpolitik auf 20 Labyrinthen (8 × 8 und 10 × 10, p in {0; 0,1; 0,2}), dazu das Beispiel-Labyrinth.

Geprüft wird auf (Gefahr, Ertrag) mit Toleranz, nie auf die Politik: Die LP-Lösung ist mehrdeutig (siehe README, „Mehrdeutigkeit“)."""

import numpy as np
import pytest

import sog_constants as C
import sog_evaluation as E
import sog_lp as P
import sog_rng as rng


def test_huelle_ist_konkav_und_aufsteigend(zwanzig):
    for R, p, seed, fall in zwanzig:
        H = fall.H
        D = np.array([h[0] for h in H])
        J = np.array([h[1] for h in H])
        assert np.all(np.diff(D) > 0) and np.all(np.diff(J) > 0), (R, p, seed)
        s = np.array(P.sehnensteigungen(H))
        assert np.all(np.diff(s) < 1e-6 * np.maximum(1.0, np.abs(s[:-1]))), (R, p, seed)       # Steigungen fallend


def test_ecken_liegen_auf_der_lp_kurve_und_die_kurve_ist_konkav_und_nicht_fallend(zwanzig):
    for R, p, seed, fall in zwanzig:
        if not fall.konflikt:
            continue
        for D, J, _ in fall.H:
            if D < 1e-3:
                continue
            r = P.lp_grenze(fall.A, D + 1e-9, seed=seed, dmin=fall.dmin)
            assert abs(r["Jb"] - J) < 1e-4 + 2e-9 * max(fall.steigungen), (R, p, seed)      # b liegt 1e-9 rechts der Ecke: dazu kommt höchstens Steigung mal 1e-9
        bs = np.linspace(fall.dmin, fall.dfrei, 7)[1:-1]
        jb = np.array([P.lp_grenze(fall.A, float(b), seed=seed, dmin=fall.dmin)["Jb"] for b in bs])
        assert np.all(np.diff(jb) >= -1e-7), (R, p, seed)                       # nicht fallend in b
        assert np.all(np.diff(jb, 2) <= 1e-6), (R, p, seed)                     # konkav (gleich große Schritte in b)


def test_lp_gegen_huelle_lambda_stern_und_gefahr_der_politik(zwanzig):
    for R, p, seed, fall in zwanzig:
        if not fall.konflikt:
            continue
        for f in (0.1, 0.5, 0.9):
            g = E.grenze_zu_f(fall, f)
            assert abs(g.jb - g.jb_huelle) < 1e-4, (R, p, seed, f)             # zwei Rechenwege: LP und Hülle
            assert abs(g.lp["D"] - g.b) < 1e-4 and abs(g.lp["J"] - g.jb) < 1e-3, (R, p, seed, f)    # Politik hält b und erreicht J_b (Störung EPS · Schritte)
            if g.k + 1 < len(fall.H) and g.lam < 1e3:
                assert abs(g.lp["lam"] - g.lam) < 1e-3 * max(1.0, g.lam), (R, p, seed, f)           # λ* = Marginalwert = Sehnensteigung (nur nicht auf einer Ecke)


def test_hoechstens_ein_zustand_wuerfelt_bei_bindender_grenze(zwanzig):
    """Satz (Basislösung, README Punkt 5): höchstens ein Zustand mit zwei positiven Aktionen; Würfelzustand = mehr als 1e-6 erwartete Besuche und Wahrscheinlichkeit unter 1 − 1e-4."""
    n = 0
    for R, p, seed, fall in zwanzig:
        if not fall.konflikt:
            continue
        for f in C.F_WERTE:
            g = E.grenze_zu_f(fall, f)
            assert len(g.zufall_zustaende) <= 1, (R, p, seed, f, g.zufall_zustaende)
            n += 1
    assert n > 50                                       # wirklich geprüft


def test_ohne_bindende_grenze_wuerfelt_niemand(zwanzig):
    for R, p, seed, fall in zwanzig:
        r = P.lp_grenze(fall.A, fall.dfrei + 1.0, seed=seed, dmin=fall.dmin)
        assert r["zufall"] == [], (R, p, seed)
        assert r["lam"] == pytest.approx(0.0, abs=1e-6)


def test_drei_loesungswege_stimmen_in_gefahr_und_ertrag_ueberein(zwanzig):
    """Stufe 1 (reines LP), Stufe 2 (gestörtes Ziel ohne Zufall) und Stufe 3 (mit Zufallskosten): gleiche (Gefahr, Ertrag) mit Toleranz 1e-5."""
    for R, p, seed, fall in zwanzig[:12]:
        if not fall.konflikt:
            continue
        b = fall.dmin + 0.5 * (fall.dfrei - fall.dmin)
        erg = [P.lp_grenze(fall.A, b, seed=seed, stufen=s, dmin=fall.dmin) for s in (1, 2, 3)]
        for r in erg[1:]:
            assert abs(r["D"] - erg[0]["D"]) < 1e-5 and abs(r["J"] - erg[0]["J"]) < 1e-5, (R, p, seed)


def test_strafpolitik_ist_eine_ecke_der_huelle_und_keine_aktion_verbessert_sie(zwanzig):
    for R, p, seed, fall in zwanzig[:9]:
        A = fall.A
        for lam in (0.05, 0.5, 5.0):
            a, J, D = P.strafe_politik(A, lam)
            c = A.r - lam * A.d
            v = np.zeros(A.S)
            Ppi = A.P[np.arange(A.S), a]
            v[A.nn] = np.linalg.solve(np.eye(A.n) - Ppi[np.ix_(A.nn, A.nn)], c[np.arange(A.S), a][A.nn])
            Q = c + A.P @ v
            assert np.all(Q[A.nn].max(axis=1) <= Q[np.arange(A.S), a][A.nn] + 1e-8), (R, p, seed, lam)     # keine Aktion verbessert
            gesamt = J - lam * D
            besser = max(h[1] - lam * h[0] for h in fall.H)
            assert gesamt >= besser - 1e-7, (R, p, seed, lam)                                                # die Hülle hat keinen besseren Punkt


def test_strafe_bei_faktor_waehlt_dieselbe_ecke_wie_die_huelle(zwanzig):
    """Zwei Wege zur Strafpolitik: Politik-Iteration (App) und argmax über die Ecken (Messung) wählen dieselbe Ecke, außer nahe an einer Sehnensteigung (Gleichstand)."""
    n = 0
    for R, p, seed, fall in zwanzig:
        if not fall.konflikt:
            continue
        g = E.grenze_zu_f(fall, 0.5)
        for fak in (0.5, 0.8, 1.2, 2.0):
            lam = fak * g.lam
            if any(abs(lam - s_) < 1e-6 * max(1.0, s_) for s_ in fall.steigungen):
                continue
            s = E.strafe_zu_faktor(fall, g, fak)
            j = E.waehle(fall.H, lam)
            assert s.D == pytest.approx(fall.H[j][0], abs=1e-6) and s.J == pytest.approx(fall.H[j][1], abs=1e-6), (R, p, seed, fak)
            n += 1
    assert n > 20


def test_beispiel_labyrinth_zahlen_des_beispiels(beispiel):
    """Seed 1746, 10 × 10, p = 0,1, Gefahr-Seed 17046: 85 Zustände (mit Ziel), mindestens 22 Ecken (nie die genaue Zahl: sie hängt von der Sehnenlücke ab), 7 unterscheidbare."""
    assert beispiel.A.n + 1 == 85
    assert beispiel.n_ecken >= 22 and beispiel.n_unterscheidbar == 7
    assert beispiel.dmin == pytest.approx(0.0, abs=1e-6)
    assert beispiel.dfrei == pytest.approx(1.006577, abs=1e-5)
    assert beispiel.jmax == pytest.approx(-9.718143, abs=1e-5)
    assert beispiel.jlinks == pytest.approx(-10.210265, abs=1e-5)


def test_zahl_der_ecken_waechst_mit_feinerer_sehnenluecke_und_unterscheidbare_bleiben():
    """Die Eckenzahl ist eine Untergrenze (22 und 26 bei Sehnenlücke 1e-5 und 1e-7, bei 1e-9 mindestens so viele; Nachmessung 2026-12-20 auf Windows: 27);
    die unterscheidbaren Ecken ändern sich um höchstens eins (Nachmessung: je 7). Geprüft nur an diesem einen Labyrinth (Zufalls-Seed 1746), nicht an der Vorrechnung."""
    A = P.neue_aufgabe(10, 1746, 0.1, C.GEFAHR_ANTEIL, 1746 + C.GEFAHR_SEED_VERSATZ)
    grob, standard, fein = P.huelle(A, 1e-5), P.huelle(A, 1e-7), P.huelle(A, 1e-9)
    assert len(grob) <= len(standard) <= len(fein)
    assert len(grob) >= 20 and len(fein) >= len(standard)
    u = [P.unterscheidbare_ecken(H)[0] for H in (grob, standard, fein)]
    assert max(u) - min(u) <= 1


def test_zufallsstrom_30_ist_vom_kern_getrennt_und_reproduzierbar():
    assert P.STROM_LP == 30
    kern = (rng.STROM_WAND, rng.STROM_GEFAHR, rng.STROM_STATION, rng.STROM_ERKUNDEN, rng.STROM_ZUFALLSAKTION, rng.STROM_RUTSCHEN, rng.STROM_TIEBREAK, rng.STROM_PRIORITAET, rng.STROM_DATEN)
    assert P.STROM_LP not in kern and C.STROM_BOOT not in kern and C.STROM_BOOT != P.STROM_LP
    a = rng.uniform(1746, P.STROM_LP, 0, np.arange(5))
    assert np.array_equal(a, rng.uniform(1746, P.STROM_LP, 0, np.arange(5)[::-1])[::-1])       # reihenfolgeunabhängig
