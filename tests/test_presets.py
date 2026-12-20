"""Presets, Permalink (Begrenzen, Einrasten) und das KEPT-Muster der ausblendbaren Regler."""

import pytest
from streamlit.testing.v1 import AppTest

import sog_constants as C
import sog_presets as P


def test_jedes_preset_setzt_jeden_regler_in_den_grenzen():
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert name in C.PRESET_HELP
        assert 0 <= preset["welt"] < len(C.WELTEN)
        assert preset["raster"] in C.R_WERTE and preset["p"] in C.P_WERTE and preset["f"] in C.F_WERTE and preset["faktor"] in C.FAKTOREN
        assert 0 <= preset["seed"] <= C.SEED_MAX


def test_die_presets_sind_verschieden_und_die_standardeinstellung_ist_eines_davon():
    werte = [tuple(sorted((k, str(v)) for k, v in p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)
    standard = {key: P.SETTING_SPECS[state].default for key, state in P.PRESET_KEYS.items()}
    assert standard in list(C.PRESETS.values())


@pytest.mark.parametrize("roh,soll", [("1.0", 1.0), ("1.05", 1.0), ("0.3", 0.2), ("0.7", 0.8), ("7", 5.0), ("100000", 100.0), ("0", 0.01)])
def test_faktor_rastet_auf_das_gitter_ein(roh, soll):
    assert P.SETTING_SPECS["faktor_slider"].caster(roh) == soll


def test_rutschen_raster_und_grenze_rasten_ein():
    assert P.SETTING_SPECS["p_select"].caster("0.14") == 0.1 and P.SETTING_SPECS["p_select"].caster("0.9") == 0.2
    assert P.SETTING_SPECS["raster_select"].caster("11") == 10 and P.SETTING_SPECS["raster_select"].caster("99") == 12
    assert P.SETTING_SPECS["f_slider"].caster("0.04") == 0.1 and P.SETTING_SPECS["f_slider"].caster("0.97") == 0.9


def test_unsinnige_werte_werden_abgelehnt():
    for key in ("raster_select", "p_select", "f_slider", "faktor_slider"):
        for roh in ("abc", "nan", "inf"):
            with pytest.raises(ValueError):
                P.SETTING_SPECS[key].caster(roh)
    with pytest.raises(ValueError):
        P.SETTING_SPECS["seed_input"].caster("zwei")


def _lade(erg):
    import streamlit as st

    import sog_presets as P

    P.load_permalink_settings()
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P.KEPT.values() if v in st.session_state)
    for k in P.KEPT:
        P.seed_widget(k)
    st.session_state["geseedet"] = [st.session_state[k] == st.session_state[v] for k, v in P.KEPT.items()]


def test_permalink_legt_ausblendbare_regler_nur_in_kept_ab():
    at = AppTest.from_function(_lade, args=(None,))
    at.query_params["r"] = "8"
    at.query_params["seed"] = "1703"
    at.query_params["p"] = "0.2"
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    assert at.session_state["kept"] == sorted(P.KEPT.values())
    assert all(at.session_state["geseedet"])
    assert at.session_state["raster_select"] == 8 and at.session_state["seed_input"] == 1703 and at.session_state["p_select"] == 0.2


def _preset(name):
    import streamlit as st

    import sog_presets as P

    P.apply_preset(name)
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    for k in P.KEPT:
        P.seed_widget(k)
    st.session_state["geseedet"] = [st.session_state[k] == st.session_state[v] for k, v in P.KEPT.items()]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_legt_ausblendbare_regler_nur_in_kept_ab(name):
    at = AppTest.from_function(_preset, args=(name,))
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    assert all(at.session_state["geseedet"])
    assert at.session_state["raster_select"] == C.PRESETS[name]["raster"] and at.session_state["p_select"] == C.PRESETS[name]["p"]
