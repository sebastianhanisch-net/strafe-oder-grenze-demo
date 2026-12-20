"""Permalink (Begrenzen, Einrasten), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Raster, Zufalls-Seed und Rutschen stehen nur da, wenn ein Zufallslabyrinth gewählt ist (das Handbeispiel hat sein festes Raster 3 × 5 und p = 0). Für diese drei Regler gilt das
KEPT-Muster (DEMO-PLAYBOOK §3): Permalink und Preset schreiben den Wert nur in einen Ablageschlüssel, der Regler liest ihn unmittelbar vor dem Zeichnen (`seed_widget`)."""

import math
import random
from dataclasses import dataclass
from typing import Callable

import streamlit as st

import sog_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: float | None = None
    hi: float | None = None


def _naechster(werte):
    """Auf den nächsten erlaubten Wert einrasten (kleinerer Wert bei Gleichstand)."""
    def cast(value):
        x = float(value)
        if not math.isfinite(x):
            raise ValueError(value)
        return min(werte, key=lambda w: (abs(w - x), w))
    return cast


SETTING_SPECS = {
    "welt_select": SettingSpec("w", int, C.DEFAULT_WELT, 0, len(C.WELTEN) - 1),
    "raster_select": SettingSpec("r", _naechster(C.R_WERTE), C.DEFAULT_R, C.R_WERTE[0], C.R_WERTE[-1]),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "p_select": SettingSpec("p", _naechster(C.P_WERTE), C.DEFAULT_P, C.P_WERTE[0], C.P_WERTE[-1]),
    "f_slider": SettingSpec("f", _naechster(C.F_WERTE), C.DEFAULT_F, C.F_WERTE[0], C.F_WERTE[-1]),
    "faktor_slider": SettingSpec("g", _naechster(C.FAKTOREN), C.DEFAULT_FAKTOR, C.FAKTOREN[0], C.FAKTOREN[-1]),
}
PRESET_KEYS = {"welt": "welt_select", "raster": "raster_select", "seed": "seed_input", "p": "p_select", "f": "f_slider", "faktor": "faktor_slider"}
# Regler, die beim Handbeispiel ausgeblendet sind: der zuletzt gewählte Wert bleibt in KEPT erhalten
KEPT = {key: f"_kept_{key}" for key in ("raster_select", "seed_input", "p_select")}


def _standard(state_key):
    return SETTING_SPECS[state_key].default


def wert(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    if state_key in st.session_state:
        return st.session_state[state_key]
    if state_key in KEPT and KEPT[state_key] in st.session_state:
        return st.session_state[KEPT[state_key]]
    return _standard(state_key)


def init_session_state_defaults():
    for state_key in SETTING_SPECS:
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = _standard(state_key)


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-)Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], _standard(state_key))


def merke(state_key, value):
    st.session_state[KEPT[state_key]] = value


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[KEPT.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler (auch ausgeblendete, dort über KEPT)."""
    for key, state_key in PRESET_KEYS.items():
        value = C.PRESETS[name][key]
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = value
            st.session_state.pop(state_key, None)
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos, über alle Regler aus SETTING_SPECS)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(wert(state_key) == preset[preset_key_of[state_key]] for state_key in SETTING_SPECS):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def setze_faktor(faktor):
    """Knopf „0,8 · λ*“ usw.: setzt den Gewichtsregler."""
    st.session_state["faktor_slider"] = faktor


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
    st.session_state[KEPT["seed_input"]] = st.session_state["seed_input"]
