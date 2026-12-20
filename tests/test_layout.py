"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, ausblendbare Regler behalten ihren Wert."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import sog_constants as C
import sog_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "multiselect", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _anderer_wert(key, regler):
    spec = P.SETTING_SPECS[key]
    aktuell = regler.value
    if key == "seed_input":
        return 4242 if aktuell != 4242 else 4243
    ziel = spec.hi if aktuell != spec.hi else spec.lo
    return int(ziel) if key == "welt_select" else ziel


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_zweite_preset_hervorgehoben():
    """Die Standardeinstellung ist das Preset „Viele Ecken“ (Seed 1746, 10 × 10, p = 0,1, Grenze in der Mitte, Gewicht 0,8 · λ*)."""
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == ["Viele Ecken"]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    assert not at.exception


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    fehlt = schluessel - set(P.SETTING_SPECS)
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS"
    assert set(P.SETTING_SPECS) <= schluessel, "beim Start (Zufallslabyrinth) stehen alle Regler da"


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    regler = _regler(at, state_key)
    regler.set_value(_anderer_wert(state_key, regler)).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values()
    at.sidebar.button(key="preset_Viele Ecken").click().run()
    assert _typen(at)["Viele Ecken"] == "primary"


def test_handbeispiel_blendet_raster_seed_und_rutschen_aus_und_merkt_sich_ihren_wert():
    at = _app()
    at.sidebar.select_slider(key="raster_select").set_value(8).run()
    at.sidebar.select_slider(key="p_select").set_value(0.2).run()
    at.sidebar.number_input(key="seed_input").set_value(1703).run()
    at.sidebar.selectbox(key="welt_select").set_value(0).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not [w for w in at.sidebar.select_slider if w.key in ("raster_select", "p_select")]
    assert not [w for w in at.sidebar.number_input if w.key == "seed_input"]
    at.sidebar.selectbox(key="welt_select").set_value(1).run()
    assert at.sidebar.select_slider(key="raster_select").value == 8
    assert at.sidebar.select_slider(key="p_select").value == 0.2
    assert at.sidebar.number_input(key="seed_input").value == 1703


def test_permalink_setzt_die_regler():
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in {"w": "1", "r": "8", "seed": "1703", "p": "0.2", "f": "0.3", "g": "2.0"}.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.selectbox(key="welt_select").value == 1
    assert at.sidebar.select_slider(key="raster_select").value == 8
    assert at.sidebar.number_input(key="seed_input").value == 1703
    assert at.sidebar.select_slider(key="p_select").value == 0.2
    assert at.sidebar.select_slider(key="f_slider").value == 0.3 and at.sidebar.select_slider(key="faktor_slider").value == 2.0
