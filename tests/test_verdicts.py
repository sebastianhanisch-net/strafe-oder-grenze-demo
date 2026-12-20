"""Urteile der App (verdikt_strafe, urteil_grenze) und die Aussagen der Presets: Jede Behauptung eines Presets wird mit denselben Funktionen nachgerechnet, die die App benutzt."""

from pathlib import Path

import pytest

import sog_constants as C
import sog_evaluation as E
import sog_tabelle as T
import sog_texte as X

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("D,b,soll", [(1.06, 1.0, "ueber"), (1.049, 1.0, "trifft"), (0.951, 1.0, "trifft"), (0.94, 1.0, "unter"), (1.0, 1.0, "trifft"), (0.0, 0.5, "unter"), (2.0, 0.5, "ueber")])
def test_urteil_grenze_nach_den_fuenf_prozent(D, b, soll):
    """Keine Prüfung auf der Schwelle: die Beispiele liegen mindestens ein Prozent von ihr entfernt."""
    assert E.urteil_grenze(D, b) == soll


def test_verdikt_beim_handbeispiel(hand):
    g = E.grenze_zu_f(hand, 0.5)
    art, text = E.verdikt_strafe(g, E.strafe_zu_faktor(hand, g, 0.8))
    assert art == "warning" and "die Grenze wird verletzt" in text and "2,00-fache Gefahr" in text
    art, text = E.verdikt_strafe(g, E.strafe_zu_faktor(hand, g, 1.2))
    assert art == "info" and "zu vorsichtig" in text and "0,00-fache Gefahr" in text
    art, text = E.verdikt_strafe(g, E.strafe_zu_faktor(hand, g, 1.0))
    assert art == "info" and "Gleichstand" in text


def test_verdikte_sind_nur_eine_art_je_urteil(beispiel):
    g = E.grenze_zu_f(beispiel, 0.5)
    arten = {}
    for fak in C.FAKTOREN:
        s = E.strafe_zu_faktor(beispiel, g, fak)
        art, text = E.verdikt_strafe(g, s)
        if fak != 1.0:
            arten.setdefault(s.urteil, set()).add(art)
        assert text
    assert arten.get("ueber", {"warning"}) == {"warning"} and arten.get("unter", {"info"}) == {"info"} and arten.get("trifft", {"success"}) == {"success"}


def test_preset_viele_ecken_gewicht_80_prozent_verletzt_die_grenze_deutlich(beispiel):
    """Hilfetext des Presets: „ein um 20 % kleineres Gewicht verfehlt die Grenze deutlich“ (Seed 1746, f = 0,5, Gewicht 0,8 · λ*)."""
    g = E.grenze_zu_f(beispiel, 0.5)
    s = E.strafe_zu_faktor(beispiel, g, 0.8)
    assert s.urteil == "ueber" and s.rel > 1.5
    assert beispiel.n_ecken >= 22 and beispiel.n_unterscheidbar == 7


def test_preset_grenze_ueberfluessig_hat_keinen_zielkonflikt():
    p = C.PRESETS["Grenze überflüssig"]
    fall = E.fall_zufall(p["raster"], p["seed"], p["p"])
    assert not fall.konflikt and fall.dfrei - fall.dmin < C.KONFLIKT_MIN
    assert fall.dmin == pytest.approx(0.0, abs=1e-6)


def test_preset_zwei_wege_ist_das_handbeispiel_mit_grenze_ein_halb():
    p = C.PRESETS["Zwei Wege"]
    assert C.WELTEN[p["welt"]] == "hand" and p["f"] == 0.5


def test_preset_ein_gewicht_fuer_alle_hat_einen_zielkonflikt_und_viele_ecken():
    p = C.PRESETS["Ein Gewicht für alle"]
    fall = E.fall_zufall(p["raster"], p["seed"], p["p"])
    assert fall.konflikt and fall.n_ecken >= 3


def test_vorsichtige_und_riskante_ecke_liegen_um_die_grenze(zwanzig):
    for R, p, seed, fall in zwanzig:
        if not fall.konflikt:
            continue
        for f in (0.1, 0.5, 0.9):
            g = E.grenze_zu_f(fall, f)
            assert g.vor[0] <= g.b + 1e-9
            if g.ris is not None:
                assert g.ris[0] > g.b - 1e-9 and g.ris[1] >= g.vor[1]
            assert g.verlust_vorsichtig >= -1e-7              # die vorsichtige Ecke ist nie besser als die Grenze mit Würfeln


def test_bei_genau_lambda_stern_liegt_die_strafe_auf_der_strecke_zwischen_den_nachbarecken(zwanzig):
    """Bei genau λ* sind alle Politiken auf der Sehne zwischen den Nachbarecken gleich gut: Die Rechnung zeigt irgendeinen Punkt der Strecke (meist eine Ecke, selten einen dritten Punkt).
    Geprüft wird nur „auf der Strecke“, nie welcher Punkt (Gleichstand, plattformabhängig). Zufalls-Seed 5042 (6 × 6, p = 0,2, Grenze 30 % der Spanne) ist der Fall, in dem der Prüfer einen dritten Punkt sah."""
    faelle = [(6, 0.2, 5042, E.fall_zufall(6, 5042, 0.2), 0.3)] + [(R, p, seed, fall, f) for R, p, seed, fall in zwanzig if fall.konflikt for f in (0.3, 0.5, 0.7)]
    n = 0
    for R, p, seed, fall, f in faelle:
        if not fall.konflikt:
            continue
        g = E.grenze_zu_f(fall, f)
        if g.ris is None:
            continue
        s = E.strafe_zu_faktor(fall, g, 1.0)
        assert g.vor[0] - 1e-6 <= s.D <= g.ris[0] + 1e-6, (R, p, seed, f)
        art, text = E.verdikt_strafe(g, s)
        assert art == "info" and "Gleichstand" in text and "Strecke" in text and "von keinem Gewicht getroffen" not in text
        n += 1
    assert n >= 20


def test_der_knopf_nennt_lambda_stern_nicht_genau_passend():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "genau passend" not in app and "Gewicht λ* (Gleichstand)" in app


def test_preset_ein_gewicht_fuer_alle_zeigt_lambda_stern_und_der_hilfetext_nennt_gemessene_zahlen():
    """Hilfetext: „hier passt das Gewicht 0,25“; „bei p10 / Median / p90 zwischen 0,08, 0,38 und 10,9 (Abschnitt 4)“: dieselben Zahlen wie der Satz unter der Streuungsabbildung in Abschnitt 4."""
    p = C.PRESETS["Ein Gewicht für alle"]
    assert p["faktor"] == 1.0
    fall = E.fall_zufall(p["raster"], p["seed"], p["p"])
    g = E.grenze_zu_f(fall, p["f"])
    assert E.zahl(g.lam, 2) == "0,25"
    l10, l50, l90 = T.zelle(p["raster"], p["p"])["lam50_p10_median_p90"]
    hilfe = C.PRESET_HELP["Ein Gewicht für alle"]
    assert f"Gewicht {E.zahl(g.lam, 2)} zur Grenze" in hilfe
    assert f"zwischen {E.zahl(l10, 2)}, {E.zahl(l50, 2)} und {E.zahl(l90, 1)}" in hilfe
    satz = X.streuung_text(p["raster"], p["p"])
    assert E.gewicht_text(l50) in satz and E.gewicht_text(l10) in satz and E.gewicht_text(l90) in satz
    assert "von keinem Gewicht" not in hilfe and "passt in anderen Labyrinthen nicht" not in hilfe
