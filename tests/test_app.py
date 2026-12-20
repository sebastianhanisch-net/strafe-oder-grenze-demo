"""End-to-end über Streamlits AppTest: Standardseite, jeder Button, jeder Regler an Minimum und Maximum, beide Welten, Fälle ohne Zielkonflikt, Fehlermeldung bei Solverversagen, teuerster Fall."""

import os
import time

import pytest
from streamlit.testing.v1 import AppTest

import sog_constants as C
import sog_lp as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "600"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _setze(at, key, wert):
    for art in ("select_slider", "number_input", "selectbox"):
        try:
            getattr(at.sidebar, art)(key=key).set_value(wert)
            return
        except KeyError:
            continue
    raise AssertionError(key)


def test_die_standardseite_zeigt_alle_abschnitte_und_zahlen():
    at = _fresh_app()
    assert any(m.value.startswith("## 1️⃣ Die Grenze") for m in at.markdown)
    koepfe = [s.value for s in at.subheader]
    for titel in ("2️⃣ Was die Grenze kostet", "3️⃣ Eine Strafe statt der Grenze", "4️⃣ Ein Gewicht für alle?", "🚧 Wo die Annahmen enden"):
        assert titel in koepfe
    assert len(at.metric) == 4
    assert len(at.success) + len(at.info) + len(at.warning) >= 3
    assert len(at.get("plotly_chart")) == 5          # Labyrinth, Kurve, Kurve mit Strafe, Streuung, gemeinsames Gewicht


def test_standardfall_ist_das_beispiel_mit_vielen_ecken_und_der_verletzten_grenze():
    at = _fresh_app()
    texte = " ".join(w.value for w in list(at.warning) + list(at.info) + list(at.success))
    assert "die Grenze wird verletzt" in texte        # Gewicht 0,8 · λ* bei Seed 1746


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_durch(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, (name, [str(e) for e in at.exception])


def test_preset_grenze_ueberfluessig_zeigt_den_hinweis_ohne_zielkonflikt_und_ohne_abschnitt_2_und_3():
    at = _fresh_app()
    at.sidebar.button(key="preset_Grenze überflüssig").click().run(timeout=TIMEOUT)
    assert any("keinen Zielkonflikt" in i.value for i in at.info)
    koepfe = [s.value for s in at.subheader]
    assert "2️⃣ Was die Grenze kostet" not in koepfe and "3️⃣ Eine Strafe statt der Grenze" not in koepfe
    assert "4️⃣ Ein Gewicht für alle?" in koepfe


def _abschnitt_4_texte(at):
    return " ".join([m.value for m in at.markdown] + [i.value for i in at.info])


@pytest.mark.parametrize("preset", [None, "Grenze überflüssig"])
def test_ohne_rutschen_behauptet_abschnitt_4_keine_streuung_und_kein_gemeinsames_gewicht(preset):
    """Befund der Prüfung: Bei p = 0 stand „sehr verschieden“, „ändert sich mit der Grenze“ und ein gemeinsames Gewicht mit Median 0,00."""
    at = _fresh_app()
    if preset is None:
        _setze(at, "p_select", 0.0)
        at.run(timeout=TIMEOUT)
    else:
        at.sidebar.button(key=f"preset_{preset}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    text = _abschnitt_4_texte(at)
    for verboten in ("sehr verschieden", "ändert sich mit der Grenze", "gemeinsames Gewicht", "Verhältnis p90"):
        assert verboten not in text, (preset, verboten)
    assert "ändert sich nicht mit der Grenze" in text and "ganzer Zahlen" in text
    assert [c for c in at.get("plotly_chart")]                      # die Seite zeigt Abbildungen, nur nicht die zum gemeinsamen Gewicht
    assert "Ein gemeinsames Gewicht" not in text


def test_mit_rutschen_nennt_abschnitt_4_die_unsicherheit_und_das_gemeinsame_gewicht():
    at = _fresh_app()
    text = _abschnitt_4_texte(at)
    assert "Punktschätzung" in text and "p75 durch p25" in text and "Ein **gemeinsames Gewicht**" in text
    assert "10 % der erreichbaren Zellen" in text and "**Politik** ist eine Fahrregel" in text


def test_jeder_button_laeuft_durch():
    labels = [b.label for b in _fresh_app().button]
    assert labels
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("key,werte", [("raster_select", C.R_WERTE), ("p_select", C.P_WERTE), ("f_slider", C.F_WERTE), ("faktor_slider", C.FAKTOREN)])
@pytest.mark.parametrize("kante", [0, -1])
def test_stufenregler_an_den_grenzen(key, werte, kante):
    at = _fresh_app()
    at.sidebar.select_slider(key=key).set_value(werte[kante]).run(timeout=TIMEOUT)
    assert not at.exception, (key, werte[kante], [str(e) for e in at.exception])


@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_zufalls_seed_an_den_grenzen(seed):
    at = _fresh_app()
    at.sidebar.number_input(key="seed_input").set_value(seed).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_handbeispiel_zeigt_zwei_ecken_und_die_wuerfelzelle():
    at = _fresh_app()
    at.sidebar.selectbox(key="welt_select").set_value(0).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    texte = " ".join(m.value for m in at.markdown)
    assert "Der Roboter würfelt in einer Zelle" in texte and "Zeile 2, Spalte 0" in texte
    assert "Es gibt nur zwei Ecken" in " ".join(i.value for i in at.info)


@pytest.mark.parametrize("f", C.F_WERTE)
def test_jede_grenze_beim_handbeispiel(f):
    at = _fresh_app()
    at.sidebar.selectbox(key="welt_select").set_value(0)
    at.sidebar.select_slider(key="f_slider").set_value(f).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_gewichtsknoepfe_setzen_den_regler():
    at = _fresh_app()
    knoepfe = {b.label: b for b in at.button}
    knoepfe["Gewicht 1,2 · λ* (20 % größer)"].click().run(timeout=TIMEOUT)
    assert at.sidebar.select_slider(key="faktor_slider").value == 1.2
    assert not at.exception


def test_solverversagen_ergibt_die_meldung_nicht_berechenbar_und_keinen_absturz(monkeypatch):
    import streamlit as st

    from scipy.optimize import OptimizeResult

    st.cache_resource.clear()
    monkeypatch.setattr(P, "linprog", lambda *a, **k: OptimizeResult(status=4, message="nachgestellt", x=None, fun=None, success=False))
    try:
        at = AppTest.from_file(APP_PATH)
        at.query_params["w"] = "0"
        at.run(timeout=TIMEOUT)
        assert not at.exception, [str(e) for e in at.exception]
        assert any("Nicht berechenbar" in e.value for e in at.error)
        assert not any("unzulässig" in e.value.lower() for e in at.error)
    finally:
        st.cache_resource.clear()


def test_teuerster_fall_unter_zwei_minuten():
    """Alle Regler am Maximum: Raster 12 × 12, Rutschen 0,2, Grenze 90 %, Gewicht 100 · λ* (ein frisches Labyrinth, nichts aus dem Zwischenspeicher)."""
    import streamlit as st

    st.cache_resource.clear()
    at = AppTest.from_file(APP_PATH)
    at.query_params["r"] = "12"
    at.query_params["p"] = "0.2"
    at.query_params["seed"] = "3141"
    at.query_params["f"] = "0.9"
    at.query_params["g"] = "100"
    start = time.process_time()      # CPU-Zeit: die Wartezeit hängt an der Fremdlast des Rechners
    at.run(timeout=TIMEOUT)
    dauer = time.process_time() - start
    assert not at.exception, [str(e) for e in at.exception]
    assert dauer < 120, f"{dauer:.0f} s"
