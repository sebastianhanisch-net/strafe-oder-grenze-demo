"""Jede Zahl aus README und App-Text, nachgerechnet.

Die vorgerechnete Tabelle sog_tabelle.json (200 Labyrinthe je Zelle, Zufalls-Seeds 1700 bis 1899) entsteht mit tools/sog_tabellen.py aus denselben Funktionen wie die App (sog_evaluation.py).
Hier steht dreierlei: (1) die Zahlen der README als feste Erwartung, verglichen mit der Tabelle; (2) die README selbst wird aus tools/sog_readme_vorlage.md und der Tabelle neu gebaut und muss
mit README.md übereinstimmen; (3) Stichproben der Tabelle werden neu gerechnet (zwei Zellen ganz, mit Toleranz: Gleichstände können zwischen Plattformen in der letzten Stelle abweichen)."""

import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import sog_constants as C
import sog_evaluation as E
import sog_tabelle as T
import sog_texte as X

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sog_readme as R  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")
MIT_RUTSCHEN = R.MIT_RUTSCHEN        # (6, 0.1), (6, 0.2), (8, 0.1), (8, 0.2), (10, 0.1), (10, 0.2), (12, 0.1), (12, 0.2)


def pct(schluessel):
    return [100 * T.zelle(r, p)[schluessel][0] for r, p in MIT_RUTSCHEN]


# ---------------------------------------------------------------- Die Tabelle selbst

def test_tabelle_passt_zu_konstanten_und_ist_vollstaendig():
    meta = T.lade()["meta"]
    assert (meta["labyrinthe"], meta["seed0"], meta["gefahr_seed0"], meta["bootstrap"]) == (C.TABELLE_LABYRINTHE, C.TABELLE_SEED0, C.TABELLE_GEFAHR_SEED0, C.TABELLE_BOOT) == (200, 1700, 17000, 1000)
    assert meta["scipy"] == "1.18.1" and "scipy==1.18.1" in (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert len(T.lade()["zellen"]) == len(C.TABELLE_ZELLEN) + len(C.KONTROLLEN) == 17
    for r, p in C.TABELLE_ZELLEN:
        assert T.zelle(r, p)["n"] == 200


def test_zielkonflikt_ohne_und_mit_rutschen():
    assert [T.zelle(r, 0.0)["konflikt"] for r in C.R_WERTE] == [5, 15, 19, 31]
    assert [T.zelle(r, p)["konflikt"] for r, p in MIT_RUTSCHEN] == [181, 189, 194, 199, 199, 200, 199, 200]
    assert sorted(T.zelle(r, p)["unvermeidbar"] for r, p in C.TABELLE_ZELLEN)[0] == 59 and max(T.zelle(r, p)["unvermeidbar"] for r, p in C.TABELLE_ZELLEN) == 88
    assert T.kontrolle("haz0.25", 10, 0.0)["unvermeidbar"] == 175 and T.kontrolle("haz0.25", 10, 0.1)["unvermeidbar"] == 193


def test_ecken_zahlen_der_vorrechnung():
    assert [T.zelle(r, 0.0)["ecken_max"] for r in C.R_WERTE] == [2, 2, 2, 2]
    assert [T.zelle(r, p)["ecken_median"] for r, p in MIT_RUTSCHEN] == [9.0, 9.0, 15.0, 16.0, 23.0, 23.0, 32.0, 34.5]
    assert [T.zelle(r, p)["unterscheidbar_median"] for r, p in MIT_RUTSCHEN] == [4.0, 6.0, 6.0, 9.0, 8.0, 12.0, 12.0, 17.5]
    assert all(T.zelle(r, 0.0)["unterscheidbar_median"] == 1.0 for r in C.R_WERTE)


def test_ecken_wachsen_mit_dem_raster_und_die_unterscheidbaren_auch_mit_p():
    """README: Die Mindestzahl der Ecken wächst mit dem Raster, mit p nur leicht (bei 6 × 6 und 10 × 10 im Median gleich); die unterscheidbaren Ecken wachsen in allen vier Rastern auch mit p."""
    for p in (0.1, 0.2):
        med = [T.zelle(r, p)["ecken_median"] for r in C.R_WERTE]
        assert med == sorted(med) and len(set(med)) == 4
    gleich = [r for r in C.R_WERTE if T.zelle(r, 0.1)["ecken_median"] == T.zelle(r, 0.2)["ecken_median"]]
    assert gleich == [6, 10]
    assert all(T.zelle(r, 0.1)["ecken_median"] <= T.zelle(r, 0.2)["ecken_median"] for r in C.R_WERTE)
    assert all(T.zelle(r, 0.1)["unterscheidbar_median"] < T.zelle(r, 0.2)["unterscheidbar_median"] for r in C.R_WERTE)


def test_ohne_rutschen_hoechstens_zwei_ecken_nur_bei_gefahr_10_prozent():
    """README: bei Gefahr 25 % (Kontrolle, 10 × 10, p = 0) kommen drei Ecken vor; bei 5 % höchstens zwei."""
    assert T.kontrolle("haz0.25", 10, 0.0)["ecken_max"] == 3
    assert T.kontrolle("haz0.05", 10, 0.0)["ecken_max"] == 2


def test_trifft_und_vorsichtig_bereiche():
    assert pct("trifft") == pytest.approx([55.6, 40.3, 64.3, 51.4, 76.2, 62.4, 80.6, 67.7], abs=0.06)
    assert pct("vorsichtig_unter_b") == pytest.approx([76.2, 78.7, 75.1, 74.1, 77.2, 71.0, 78.1, 68.0], abs=0.06)
    assert pct("nachbar_nah") == pytest.approx([28.3, 33.7, 30.5, 39.9, 30.2, 43.2, 30.8, 47.7], abs=0.06)
    assert all(T.zelle(r, 0.0)["trifft"][0] == 0.0 for r in C.R_WERTE)


def test_lambda_plus_minus_20_bereiche():
    assert pct("m80") == pytest.approx([79.4, 81.2, 78.7, 77.4, 81.6, 78.0, 84.0, 76.9], abs=0.06)
    assert pct("p120") == pytest.approx([78.6, 82.0, 78.5, 79.3, 80.6, 77.3, 83.2, 75.4], abs=0.06)
    assert pct("eine") == pytest.approx([84.2, 93.1, 84.3, 90.5, 88.6, 90.4, 92.6, 90.6], abs=0.06)
    assert pct("beide") == pytest.approx([73.8, 70.1, 72.9, 66.2, 73.6, 64.9, 74.7, 61.7], abs=0.06)
    for r in C.R_WERTE:                                     # ohne Rutschen: 99 bis 100 %
        z = T.zelle(r, 0.0)
        assert 98.9 < 100 * z["m80"][0] <= 100.0 and 98.9 < 100 * z["p120"][0] <= 100.0
    dj = [T.zelle(r, p)[k] for r, p in MIT_RUTSCHEN for k in ("dj_m_median_betrag", "dj_p_median_betrag")]
    assert (round(min(dj), 2), round(max(dj), 2)) == (0.14, 0.91)


def test_ertrag_der_strafe_ist_oft_nahe_am_optimum():
    """README, Kurzfassung: „trifft“ (0,5 % der Schritte) 40 bis 81 %, innerhalb 5 % der Schritte 74 bis 93 % der Paare (acht Zellen mit Rutschen)."""
    t, b5 = pct("trifft"), pct("bis5")
    assert (round(min(t)), round(max(t))) == (40, 81)
    assert (round(min(b5)), round(max(b5))) == (74, 93)
    assert all(a <= b for a, b in zip(t, b5))
    assert min(pct("vorsichtig_unter_b")) > 60                      # die Gefahr trifft die Grenze dennoch meist nicht: „oft“ gilt für den Ertrag, nicht für die Gefahr


def test_streuung_intervalle_der_gewichte():
    """README und App: p90 durch p10 ist eine Punktschätzung mit weitem Bootstrap-Intervall; p75 durch p25 ist robuster (SplitMix64, eigener Strom, über die gespeicherten λ*)."""
    erwartet = {(6, 0.1): ([14866, 7027, 48453], [752, 35.1, 5714]), (8, 0.1): ([12214, 1119, 30961], [35.2, 19.4, 42.1]), (10, 0.1): ([344, 85, 2673], [12.3, 6.1, 35.4]),
                (12, 0.2): ([32, 25, 45], [6.9, 4.6, 11.4])}
    for (r, p), (a, b) in erwartet.items():
        si = E.streuung_intervall(T.zelle(r, p)["lam50"], r, p)
        assert [round(x) for x in si["p90_durch_p10"]] == a
        assert [round(x, 1) if x < 100 else round(x) for x in si["p75_durch_p25"]] == b
    alle = [E.streuung_intervall(T.zelle(r, p)["lam50"], r, p) for r, p in MIT_RUTSCHEN]
    for si in alle:
        assert si["p90_durch_p10"][1] <= si["p90_durch_p10"][0] <= si["p90_durch_p10"][2]
        assert si["p90_durch_p10"][1] > 10                           # „mehr als das Zehnfache“ trägt in jeder Zelle, aber nur für p90 durch p10
    assert min(x["p75_durch_p25"][0] for x in alle) < 10             # p75 durch p25 nicht (12 × 12: 5,1 und 6,9); die README nimmt es ausdrücklich aus
    assert (round(min(x["p90_durch_p10"][1] for x in alle)), round(max(x["p90_durch_p10"][2] for x in alle))) == (25, 48453)
    assert (round(min(x["p75_durch_p25"][0] for x in alle)), round(max(x["p75_durch_p25"][0] for x in alle))) == (5, 752)
    assert max(x["p90_durch_p10"][2] / x["p90_durch_p10"][1] for x in alle) > 10      # in manchen Zellen reicht das Intervall über mehr als eine Größenordnung


def test_gewicht_streuung_bereiche():
    verhaeltnis = [T.zelle(r, p)["lam50_p90_durch_p10"] for r, p in MIT_RUTSCHEN]
    assert (round(min(verhaeltnis)), round(max(verhaeltnis))) == (32, 14866)
    f19 = [T.zelle(r, p)["lam_f1_durch_f9"][1] for r, p in MIT_RUTSCHEN]
    assert (round(min(f19)), round(max(f19))) == (31, 364)
    z = T.zelle(10, 0.1)                                    # das Standard-Beispiel der App
    assert [round(x, 3) for x in z["lam50_p10_median_p90"][:2]] == [0.013, 0.121] and round(z["lam50_p10_median_p90"][2], 2) == 4.63 and round(z["lam50_p90_durch_p10"]) == 344
    assert (round(z["lam_f1_durch_f9"][1]), round(z["lam_f1_durch_f9"][0], 1), round(z["lam_f1_durch_f9"][2])) == (98, 3.2, 5831)


def test_gemeinsames_gewicht_streuung_der_gefahr():
    for r, p in MIT_RUTSCHEN:
        g = T.zelle(r, p)["gemeinsames_gewicht"]["0.25"]
        lo, med, hi = g["d_durch_b_p10_median_p90"]
        assert lo < 0.8 and hi > 1.2 and med == pytest.approx(1.0, abs=0.02)      # der Median liegt an der Wahl des Gewichts; die Ränder streuen weit
        assert len(g["d_durch_b"]) == g["n"] >= 90
    g = T.zelle(10, 0.1)["gemeinsames_gewicht"]["0.25"]
    assert (g["n"], round(g["lam_median"], 3), [round(x, 2) for x in g["d_durch_b_p10_median_p90"]]) == (126, 0.396, [0.43, 1.0, 4.29])
    assert round(100 * X.abweichung_anteil(g["d_durch_b"])) == 70


def test_wuerfelzustaende_der_vorrechnung():
    """Gemessen: in keinem Paar zwei oder mehr Würfelzustände; keinen in höchstens 0,8 % der Paare je Zelle."""
    alle = [z for _, z in T.alle_zellen()]
    assert all(z["zufall"]["zwei"] == 0.0 and z["zufall"]["mehr"] == 0.0 for z in alle)
    assert round(100 * max(z["zufall"]["null"] for z in alle), 1) == 0.8
    assert all(z["zufall"]["null"] < 0.001 for r, p in MIT_RUTSCHEN for z in [T.zelle(r, p)])


def test_lp_gegen_huelle_in_der_vorrechnung():
    assert max(T.zelle(r, p)["lp_gegen_huelle_max"] for r, p in C.TABELLE_ZELLEN if T.zelle(r, p)["konflikt"]) < 2e-4
    assert max(T.zelle(r, p)["lp_gefahr_gegen_b_max"] for r, p in C.TABELLE_ZELLEN if T.zelle(r, p)["konflikt"]) < 6e-5


def test_ende_der_kurve_gegen_huelle():
    """D_frei kann bei sehr flacher letzter Kante kleiner sein als die Gefahr der letzten Ecke: höchstens 0,27 (12 × 12, p = 0,1), sonst höchstens 0,03."""
    diffs = sorted(z["ende_diff_max"] for _, z in T.alle_zellen())
    assert round(diffs[-1], 2) == 0.27 and diffs[-2] < 0.03


def test_milp_preis_des_festlegens():
    ml = T.lade()["milp"]
    pp = [v for v in ml.values() if v["p"] > 0]
    assert sorted((v["R"], v["p"]) for v in ml.values()) == [(8, 0.1), (10, 0.0), (10, 0.1), (10, 0.2)]
    assert all(v["nicht_optimal"] == 0 and v["d_einhaelt"] == 1.0 and v["mit_ergebnis"] == v["paare"] for v in ml.values())
    assert sorted(round(v["festlegen"]["median"], 2) for v in pp) == [0.13, 0.15, 0.16]
    assert sorted(round(v["festlegen"]["p90"], 1) for v in pp) == [2.2, 3.9, 4.8]
    assert sorted(round(100 * v["festlegen"]["ueber1"], 1) for v in pp) == [15.8, 17.5, 18.3]
    assert sorted(round(v["festlegen"]["max"], 1) for v in pp) == [31.9, 78.0, 78.3]
    assert sorted(round(100 * v["besser_als_strafe"]) for v in pp) == [64, 81, 88]
    assert sorted(round(100 * v["besser_als_strafe_1e3"]) for v in pp) == [47, 55, 68]                  # mit der gröberen Schwelle 1e-3 Schritte
    assert sorted(round(v["gewicht"]["median"], 3) for v in pp) == [0.004, 0.01, 0.046]                    # Vorteil gegenüber der besten Strafe, % der Schritte
    assert sorted(round(v["gewicht"]["p90"], 1) for v in pp) == [0.7, 1.2, 2.6]
    assert all(v["besser_als_strafe_1e3"] <= v["besser_als_strafe"] for v in ml.values())
    p0 = ml["R10_p0.0"]
    assert (p0["paare"], round(p0["festlegen"]["median"], 1), round(p0["festlegen"]["max"], 1), p0["festlegen"]["ueber1"]) == (12, 5.3, 8.1, 1.0)
    assert [ml[k]["zeit"][0] for k in ("R8_p0.1", "R10_p0.1", "R10_p0.2")] == pytest.approx([1.2, 2.3, 4.9], abs=0.06)
    assert 16.0 < max(v["zeit"][2] for v in ml.values()) < 17.0
    app = (ROOT / "app.py").read_text(encoding="utf-8")                                                 # Tabelle „Wo die Annahmen enden“: dieselben Bereiche
    assert "im Median 0,13 bis 0,16 % der Schritte, aber in 16 bis 18 % der Paare mehr als 1 %" in app and len(pp) == 3


def test_milp_ohne_presolve_nachgerechnet_und_kein_paar_unter_der_vorsichtigen_ecke():
    """README: Ein MILP unter der (zulässigen) vorsichtigen Ecke ist ein Fehler der Presolve-Stufe; solche Aufgaben wurden ohne Presolve neu gerechnet (3 bei 8 × 8, p = 0,1; 2 bei 10 × 10, p = 0,2),
    danach liegt in keinem der 372 Paare das MILP unter der Ecke."""
    ml = T.lade()["milp"]
    assert {k: v["ohne_presolve"] for k, v in ml.items()} == {"R8_p0.1": 3, "R10_p0.0": 0, "R10_p0.1": 0, "R10_p0.2": 2}
    assert sum(v["mit_ergebnis"] for v in ml.values()) == 372
    assert [v["j_ueber_ecke"] for v in ml.values()] == [1.0, 1.0, 1.0, 1.0] and all(v["unter_ecke"] == [] for v in ml.values())


def test_milp_ohne_presolve_liegt_nie_unter_der_vorsichtigen_ecke():
    """Das Labyrinth mit den zwei beanstandeten Paaren (Zufalls-Seed 1701, 10 × 10, p = 0,2, Grenzen bei 25 und 75 %): Ohne Presolve ist das MILP mindestens so gut wie die zulässige vorsichtige Ecke.
    Geprüft wird die Richtung (mit 1e-6 Spielraum), nicht, dass die Presolve-Stufe auf dieser Plattform versagt."""
    from sog_tabellen import milp_det
    fall = E.fall_zufall(10, 1701, 0.2)
    assert fall.konflikt
    for f in (0.25, 0.75):
        g = E.grenze_zu_f(fall, f)
        mi = milp_det(fall.A, g.b, g.vor[1], presolve=False)
        assert mi is not None and mi["optimal"]
        assert mi["J"] >= g.vor[1] - 1e-6 and mi["D"] <= g.b + 1e-5


def test_mehrdeutigkeit():
    md = T.lade()["mehrdeutig"]
    assert (md["R"], md["labyrinthe"], md["f"]) == (10, 60, [0.25, 0.5, 0.75])
    erg = md["ergebnis"]
    assert [erg[k]["paare"] for k in ("0.0", "0.1", "0.2")] == [18, 180, 179]
    assert max(max(v["abweichung"].values()) for v in erg.values()) < 3e-6
    assert [round(100 * erg[k]["politik_verschieden"]["A-B"]) for k in ("0.0", "0.1", "0.2")] == [94, 11, 10]
    assert [round(100 * erg[k]["politik_verschieden"]["D-E"]) for k in ("0.0", "0.1", "0.2")] == [100, 10, 9]
    for v in erg.values():
        assert all(x == 1.0 for x in v["genau_eins"].values()) and all(x == 0.0 for x in v["mehr_als_eins"].values())


def test_kontrollen():
    eine = [T.kontrolle(n, 10, 0.1)["eine"][0] for n in ("haz0.05", "haz0.25", "g0.99")]
    assert [round(100 * x, 1) for x in eine] == [93.2, 82.2, 97.1]
    assert T.kontrolle("g0.99", 10, 0.1)["n"] == 100 and T.kontrolle("haz0.05", 10, 0.1)["n"] == 200
    for n in ("haz0.05", "haz0.25"):
        assert all(T.kontrolle(n, 10, 0.0)[k][0] >= 0.94 for k in ("m80", "p120"))      # ohne Rutschen wieder fast immer, aus demselben Grund


def test_loesungsrueckfaelle_der_vorrechnung():
    rf = T.lade()["meta"]["rueckfall"]
    assert (rf["aufrufe"], rf["ohne_presolve"], rf["innere_punkte"], rf["gescheitert"], rf["strafe"], rf["stufe2_ausgefallen"]) == (52260, 40, 11, 4, 0, 0)
    assert round(100 * rf["ohne_presolve"] / rf["aufrufe"], 2) == 0.08


def test_rechenzeit_tabelle():
    zt = T.lade()["zeiten"]
    assert [zt[f"R{r}_p0.1"]["zustaende"] for r in C.R_WERTE] == [27.0, 52.0, 77.0, 115.0]
    assert [round(zt[f"R{r}_p0.1"]["huelle"][0]) for r in C.R_WERTE] == [10, 42, 65, 202]


# ---------------------------------------------------------------- Das Beispiel-Labyrinth der App (Zufalls-Seed 1746)

def test_beispiel_labyrinth_der_app(beispiel):
    g = E.grenze_zu_f(beispiel, 0.5)
    assert (round(g.b, 2), round(g.jb, 2), round(g.lam, 3)) == (0.50, -9.77, 0.095)
    assert (round(g.vor[0], 2), round(g.vor[1], 2), round(g.ris[0], 2), round(g.ris[1], 2)) == (0.25, -9.79, 1.01, -9.72)
    s = E.strafe_zu_faktor(beispiel, g, 0.8)
    assert s.urteil == "ueber" and round(s.rel, 2) == 2.0
    zz = E.zufallszelle(beispiel, g)
    assert zz[:2] == (2, 0) and [round(x, 2) for x in zz[2][:2]] == [0.33, 0.67]


# ---------------------------------------------------------------- Stichproben neu gerechnet

def _zelle_neu(r, p, nr):
    rows, hullen = [], []
    for m in range(C.TABELLE_LABYRINTHE):
        fall = E.fall_zufall(r, C.TABELLE_SEED0 + m, p)
        rows.append(E.kennzahlen_labyrinth(fall))
        hullen.append([(h[0], h[1], None) for h in fall.H])
    return E.auswerte_zelle(rows, hullen, nr)


@pytest.mark.parametrize("r,p", [(6, 0.0), (6, 0.1)])
def test_stichprobe_zelle_neu_gerechnet(r, p):
    nr = [(a, b) for a, b in C.TABELLE_ZELLEN].index((r, p))
    neu, tab = _zelle_neu(r, p, nr), T.zelle(r, p)
    assert (neu["n"], neu["konflikt"]) == (tab["n"], tab["konflikt"])
    assert neu["ecken_median"] == pytest.approx(tab["ecken_median"], abs=1.0)
    assert neu["unterscheidbar_median"] == pytest.approx(tab["unterscheidbar_median"], abs=1.0)
    for k in ("trifft", "m80", "p120", "eine", "vorsichtig_unter_b"):
        assert neu[k][0] == pytest.approx(tab[k][0], abs=0.02), k
    if tab["konflikt"] > 100:
        assert np.allclose(neu["lam50"], tab["lam50"], rtol=1e-4, atol=1e-6)


def test_stichprobe_streuung_der_ersten_labyrinthe_ganz():
    """Die ersten Labyrinthe der Zelle 8 × 8, p = 0,1: λ* bei 50 % der Spanne stimmt mit der Tabelle überein (Reihenfolge der Labyrinthe mit Zielkonflikt)."""
    neu = []
    for m in range(12):
        fall = E.fall_zufall(8, C.TABELLE_SEED0 + m, 0.1)
        if fall.konflikt:
            neu.append(E.grenze_zu_f(fall, 0.5).lam)
    assert np.allclose(neu, T.zelle(8, 0.1)["lam50"][: len(neu)], rtol=1e-4, atol=1e-6)
    assert len(neu) >= 10


# ---------------------------------------------------------------- Die README

def test_readme_ist_aus_vorlage_und_vorrechnung_gebaut():
    zahl_in_readme = R.testzahl_aus_readme()
    assert zahl_in_readme > 0
    assert R.baue(zahl_in_readme) == README


def test_readme_hat_die_tabellen_der_app():
    for zeilen in (X.zeilen_ueberblick(), X.zeilen_streuung(), X.zeilen_gemeinsam(), X.zeilen_mehrdeutig(), X.zeilen_milp(), X.zeilen_zeiten()):
        assert X.markdown_tabelle(zeilen) in README


def test_readme_nennt_nur_vorhandene_tests():
    vorhanden = set()
    for pfad in (ROOT / "tests").glob("test_*.py"):
        vorhanden |= set(re.findall(r"^def (test_\w+)", pfad.read_text(encoding="utf-8"), flags=re.M))
    genannt = set(re.findall(r"`(test_\w+)`", README))
    assert genannt and not (genannt - vorhanden), sorted(genannt - vorhanden)


def test_readme_kopf_und_footer():
    assert README.startswith("# Strafe oder Grenze?")
    assert "https://sebastianhanisch-strafe-oder-grenze-demo.streamlit.app/" in README.split("\n")[2]
    assert "github.com/sebastianhanisch-net/strafe-oder-grenze-demo" in README.split("\n")[2]
    assert "@@" not in README


def test_readme_testzahl_stimmt_mit_der_suite_ueberein():
    erg = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests", "-p", "no:cacheprovider"],
                         cwd=ROOT, capture_output=True, text=True, timeout=300)
    m = re.search(r"(\d+) tests? collected", erg.stdout) or re.search(r"(\d+)/(\d+) tests collected", erg.stdout)
    assert m, erg.stdout[-300:] + erg.stderr[-300:]
    gesammelt = int(m.group(2) if m.lastindex == 2 else m.group(1))
    assert gesammelt == R.testzahl_aus_readme()


def test_keine_mutationszahlen_und_keine_planungsbegriffe_in_den_texten():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    for text in (README, app):
        for wort in ("Mutation", "Phase 0", "PLAN-", "Preset"):
            assert wort not in text, wort
