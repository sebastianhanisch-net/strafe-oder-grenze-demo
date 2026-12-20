"""Zahlenformat und Textbausteine (Dezimalkomma, echtes Minuszeichen) sowie die Hilfsfunktionen der README-Tabellen."""

import math

import pytest

import sog_evaluation as E
import sog_texte as X


@pytest.mark.parametrize("x,n,soll", [(0.5, 2, "0,50"), (-9.777, 2, "−9,78"), (-0.001, 2, "0,00"), (1234.4, 0, "1234"), (3.0, 1, "3,0"), (float("nan"), 2, "–"), (float("inf"), 2, "–"), (None, 2, "–")])
def test_zahl_mit_komma_und_minuszeichen(x, n, soll):
    assert E.zahl(x, n) == soll


@pytest.mark.parametrize("lam,soll", [(0.00123, "0,0012"), (0.095, "0,095"), (2.0, "2,00"), (358.9, "359")])
def test_gewicht_text_waehlt_sinnvolle_stellen(lam, soll):
    assert E.gewicht_text(lam) == soll
    assert E.gewicht_text(math.inf) == "–"


def test_anteil_mit_und_ohne_intervall():
    assert X.anteil([0.642, 0.594, 0.687]) == "64 % [59; 69]"
    assert X.anteil([0.642], 1, False) == "64,2 %"


def test_abweichung_anteil_zaehlt_ausserhalb_von_20_prozent():
    assert X.abweichung_anteil([1.0, 1.1, 0.5, 2.0]) == 0.5
    assert X.abweichung_anteil([0.9, 1.15]) == 0.0


def test_markdown_tabelle_hat_kopf_trenner_und_zeilen():
    t = X.markdown_tabelle([{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]).split("\n")
    assert t == ["| a | b |", "|---|---|", "| 1 | x |", "| 2 | y |"]


# ---------------------------------------------------------------- Formulierungen: Text und Messung dürfen sich nicht widersprechen
import sog_constants as C  # noqa: E402
import sog_tabelle as T  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
HAUPT_OHNE = [(R, 0.0) for R in C.R_WERTE]
HAUPT_MIT = [(R, p) for R in C.R_WERTE for p in (0.1, 0.2)]


@pytest.mark.parametrize("R,p", HAUPT_OHNE)
def test_streuungstext_ohne_rutschen_behauptet_keine_streuung_und_keine_abhaengigkeit_von_der_grenze(R, p):
    """Befund der Prüfung: Bei p = 0 stand „sehr verschieden“ (Verhältnis 2) und „ändert sich mit der Grenze“ (Median 1). Gemessen: ein Gewicht je Labyrinth, Verhältnis λ*(10 %) durch λ*(90 %) überall 1."""
    z = T.zelle(R, p)
    assert z["lam_f1_durch_f9"] == [1.0, 1.0, 1.0] and z["ecken_max"] == 2
    text = X.streuung_text(R, p)
    for verboten in ("sehr verschieden", "verschieden", "ändert sich mit der Grenze", "Verhältnis p90", "Punktschätzung"):
        assert verboten not in text, (R, verboten)
    assert "ändert sich nicht mit der Grenze" in text and "**ein** passendes Gewicht" in text and "höchstens 2 Ecken" in text
    assert "ganzer Zahlen" in text


@pytest.mark.parametrize("R,p", HAUPT_OHNE)
def test_ohne_rutschen_ist_lambda_stern_ein_verhaeltnis_kleiner_ganzer_zahlen(R, p):
    """Die Behauptung „Verhältnis zweier ganzer Zahlen“: jedes λ* ist ein Bruch mit Nenner höchstens 12 (Schritte mehr durch vermiedene Gefahrzellen)."""
    for lam in T.zelle(R, p)["lam50"]:
        assert any(abs(lam * q - round(lam * q)) < 1e-6 for q in range(1, 13)), lam


@pytest.mark.parametrize("R,p", HAUPT_MIT)
def test_streuungstext_mit_rutschen_nennt_die_unsicherheit_der_verhaeltnisse(R, p):
    text = X.streuung_text(R, p)
    si = E.streuung_intervall(T.zelle(R, p)["lam50"], R, p)
    assert "Punktschätzung" in text and "95-%-Intervall" in text and "p75 durch p25" in text
    assert X.faktor_text(si["p90_durch_p10"]) in text and X.faktor_text(si["p75_durch_p25"]) in text
    assert "sehr verschieden" not in text
    assert si["p75_durch_p25"][1] > 2 and si["p90_durch_p10"][1] > 10          # „verschieden“ stimmt in jeder Zelle mit Rutschen, auch an der unteren Intervallgrenze
    assert T.zelle(R, p)["lam_f1_durch_f9"][1] > 10                            # „ändert sich mit der Grenze“ stimmt: Median des Verhältnisses 31 bis 364


def test_faktor_text_nennt_punkt_und_intervall():
    assert X.faktor_text([14866.1, 7027.0, 48453.0]) == "14866 [7027; 48453]"
    assert X.faktor_text([5.12, 4.0, 9.2]) == "5,1 [4,0; 9,2]"


def test_texte_enthalten_keine_der_beanstandeten_formulierungen():
    """Textfehlerklassen aus der unabhängigen Prüfung (README, App, Auswertung)."""
    texte = {name: (ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "app.py", "sog_evaluation.py", "sog_constants.py", "tools/sog_readme_vorlage.md")}
    verboten = ["Löser-Toleranz", "genau passend", "von keinem Gewicht getroffen", "um Größenordnungen", "meist nahe am Optimum", "Jede hat genau einen Würfelzustand",
                "passt in anderen Labyrinthen nicht", "Auf 20 Labyrinthen ist jede Strafpolitik eine Ecke", "Aufzählung aller 65 536 festen Politiken", "10 % der Zellen"]
    for name, text in texte.items():
        for wort in verboten:
            assert wort not in text, (name, wort)
    assert "Presolve" in texte["README.md"] and "Punktschätzung" in texte["README.md"] and "Würfelzustand" in texte["README.md"]
    assert "tools/sog_readme.py" in texte["README.md"] and "sog_readme_vorlage.md" in texte["README.md"]
