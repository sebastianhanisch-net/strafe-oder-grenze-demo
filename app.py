"""Strafe oder Grenze? Wie nah an eine Grenze kommt man mit einer Strafe - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Lagerroboter soll Gefahrzellen im Durchschnitt höchstens b-mal betreten. Die Grenze (LP, exakt) gegen eine Strafe je Betreten (ein Gewicht): Die Strafe landet nur auf Ecken der Kurve.

Lauffähig mit: streamlit run app.py
"""

import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")      # vor dem ersten numpy-Import: ein BLAS-Thread (sonst bei Überbuchung der Kerne bis zu 40-mal langsamer)

import scipy  # noqa: E402
import streamlit as st  # noqa: E402

import sog_constants as C  # noqa: E402
import sog_evaluation as E  # noqa: E402
import sog_lp as P  # noqa: E402
import sog_tabelle as T  # noqa: E402
import sog_visualization as V  # noqa: E402
from sog_evaluation import gewicht_text, zahl  # noqa: E402
from sog_layout import dunkles_design, kopf_css  # noqa: E402
from sog_presets import (  # noqa: E402
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    randomize_seed,
    seed_widget,
    setze_faktor,
    sidebar_presets,
    sync_query_params,
    wert,
)
from sog_texte import abweichung_anteil as E_anteil_abweichung, anteil, zeilen_mehrdeutig, zeilen_milp, zeilen_ueberblick, zeilen_zeiten, p_text, raster_text, spanne, streuung_text, zelle_text  # noqa: E402

st.set_page_config(page_title="Strafe oder Grenze – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False, max_entries=8)
def _fall(art, R, seed, p):
    return E.fall_hand() if art == "hand" else E.fall_zufall(R, seed, p)


@st.cache_resource(show_spinner=False, max_entries=48)
def _grenze(art, R, seed, p, f):
    return E.grenze_zu_f(_fall(art, R, seed, p), f)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in sog_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚧 Strafe oder Grenze?")
st.markdown(
    """
Ein Lagerroboter fährt durch ein Labyrinth zum Ziel. Manche Zellen sind **Gefahrzellen** (orange): Man darf sie betreten, soll es aber selten tun. Es gibt zwei Wege, das zu verlangen.
Eine **Grenze** sagt: „Im **Durchschnitt** höchstens *b*-mal eine Gefahrzelle betreten je Fahrt“ (mal 0, mal 2: im Durchschnitt zählt). Eine **Strafe** sagt: „Jedes Betreten einer Gefahrzelle kostet das **Gewicht** λ,
gemessen in Schritten Fahrzeit“. Die Kernfrage: **Wie nah an die Grenze kommt man mit einer Strafe?**
Die Grenze wird exakt gerechnet (lineares Programm); der Roboter würfelt dabei in höchstens einer Zelle. Eine **Politik** ist eine Fahrregel: welche Richtung in welcher Zelle. Ein Gewicht wählt eine Politik; die Punkte (Gefahr, Ertrag), die es erreichen kann, heißen **Ecken** der Kurve, und dazwischen verfehlt es die Grenze.

Weiter unten: **Was die Grenze kostet**, **Eine Strafe statt der Grenze**, **Ein Gewicht für alle?**, ein **🧮 Beispiel von Hand**, **📊 Die Messungen im Überblick**, **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/strafe-oder-grenze-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Lagerroboter fährt durch ein Labyrinth zum Ziel. Auf manchen Feldern, den **Gefahrzellen**, soll er selten fahren. Das lässt sich auf zwei Wegen verlangen: als **Grenze** („im Durchschnitt höchstens so oft“) oder als **Strafe** (jedes Betreten kostet eine Strafe, deren Höhe das Gewicht ist). Die Grenze darf den Roboter würfeln lassen, die Strafe wählt eine feste Fahrregel. Darum landet die Strafe fast immer auf einer **Ecke** der Kurve „Ertrag gegen Gefahr“, während die Grenze meist dazwischen liegt.

Die Demo rechnet beides exakt und misst, wie nah die Strafe an die Grenze kommt: beim Ertrag oft recht nah, bei der Gefahr meist nicht. Die passende Höhe der Strafe hängt vom Labyrinth ab. Die Aussagen gelten für die gemessenen Labyrinthe, nicht allgemein.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/strafe-oder-grenze-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So ist die Demo aufgebaut", expanded=True):
    st.markdown(
        """
1. **Die Welt:** ein Raster mit Regalen (dunkel), Gefahrzellen (orange, 10 % der erreichbaren Zellen ohne Start und Ziel), Start unten links und Ziel oben rechts. Je Fahrt kostet jeder Schritt eine Zeiteinheit; der **Ertrag** ist *J* = 10 − erwartete Schritte. Mit **Rutschen** *p* fährt der Roboter mit Wahrscheinlichkeit *p* seitlich statt geradeaus.
2. **Die Grenze** *b* wählen Sie als Anteil der **Spanne** zwischen „so sicher wie möglich“ (0 %) und „ohne Grenze“ (100 %). Die Demo rechnet die beste Politik, die die Grenze im Durchschnitt einhält.
3. **Die Strafe:** Sie wählen ein Gewicht als Vielfaches von **λ\\***, dem Gewicht, das genau zur Grenze passt (die Steigung der Kurve in „2 Was die Grenze kostet“).

Die Abschnitte 1 bis 3 rechnen **live** mit Ihren Einstellungen. Abschnitt 4 und die Messungen benutzen eine **vorgerechnete Tabelle** (je 200 Labyrinthe, erzeugt mit `tools/sog_tabellen.py`).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Beispiel zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Beispiel ist hervorgehoben
    st.header("🗺️ Das Labyrinth")
    welt_idx = st.selectbox("Welt", options=list(range(len(C.WELTEN))), format_func=lambda i: C.WELT_NAMEN[C.WELTEN[i]], key="welt_select",
                            help="Das Handbeispiel hat zwei Wege (3 × 5 Zellen, ohne Rutschen). Das Zufallslabyrinth hat Regale, Gefahrzellen und wahlweise Rutschen.")
    if C.WELTEN[welt_idx] == "zufall":
        seed_widget("raster_select")
        R = st.select_slider("Raster", options=list(C.R_WERTE), format_func=raster_text, key="raster_select",
                             help="Seitenlänge des Labyrinths. Bei 12 × 12 dauert die erste Rechnung einige Sekunden.")
        merke("raster_select", R)
        seed_widget("p_select")
        p = st.select_slider("Rutschen p", options=list(C.P_WERTE), format_func=p_text, key="p_select",
                             help="Wahrscheinlichkeit, dass der Roboter seitlich statt geradeaus fährt (je zur Hälfte nach links und rechts, nie zurück).")
        merke("p_select", p)
        seed_widget("seed_input")
        seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                               help="Bestimmt Regale und Gefahrzellen. Bei Gleichstand zwischen gleich guten Politiken entscheidet derselbe Zufalls-Seed.")
        merke("seed_input", seed)
        st.button("🎲 Neues Labyrinth", width="stretch", on_click=randomize_seed)
    else:
        R, p, seed = wert("raster_select"), wert("p_select"), wert("seed_input")
    st.header("🚧 Die Grenze")
    f = st.select_slider("Grenze b als Anteil der Spanne", options=list(C.F_WERTE), format_func=lambda x: f"{round(100 * x)} %", key="f_slider",
                         help="0 % wäre so sicher wie möglich, 100 % ohne Grenze. Gerechnet wird mit 10 bis 90 %.")
    st.header("⚖️ Die Strafe")
    faktor = st.select_slider("Gewicht der Strafe", options=list(C.FAKTOREN), format_func=lambda x: f"{zahl(x, 2)} · λ*", key="faktor_slider",
                              help="Vielfaches von λ*, dem Gewicht, das genau zur Grenze passt. Auch die Knöpfe im Abschnitt „3 Eine Strafe statt der Grenze“ setzen diesen Regler.")

sync_query_params({"welt_select": int(welt_idx), "raster_select": int(R), "seed_input": int(seed), "p_select": float(p), "f_slider": float(f), "faktor_slider": float(faktor)})

art = C.WELTEN[welt_idx]
R, seed, p = int(R), int(seed), float(p)
if art == "hand":
    R, seed, p = 3, 0, 0.0

st.markdown(f"## 1️⃣ Die Grenze: {C.WELT_NAMEN[art] if art == 'hand' else f'{raster_text(R)}, Rutschen p = {p_text(p)}, Zufalls-Seed {seed}'}")
if art == "zufall" and R >= C.R_WARTEHINWEIS:
    st.caption("Bei 12 × 12 dauert die erste Rechnung eines Labyrinths einige Sekunden; sie wird zwischengespeichert.")
try:
    with st.spinner("Rechne das Labyrinth …"):
        fall = _fall(art, R, seed, p)
        g = _grenze(art, R, seed, p, f)
except P.NichtBerechenbar as e:
    st.error(f"**Nicht berechenbar:** Der LP-Löser liefert für dieses Labyrinth kein Ergebnis ({e}). Das ist ein Versagen des Lösers, keine Aussage über das Labyrinth. Bitte ein anderes Labyrinth oder eine andere Grenze wählen.")
    st.stop()

welt = fall.A.welt
if not fall.konflikt:
    st.info(
        f"**Hier gibt es keinen Zielkonflikt.** Die kleinste mögliche Gefahr ist {zahl(fall.dmin, 2)} Betretungen von Gefahrzellen je Fahrt, und die ertragsbeste Politik hat {zahl(fall.dfrei, 2)}: "
        "Der kürzeste Weg ist schon der sicherste. Eine Grenze bindet nicht, und eine Strafe ändert nichts. Die Abschnitte 2 und 3 entfallen; Abschnitt 4 zeigt, wie oft es das gibt."
    )
    st.plotly_chart(V.build_labyrinth(fall, g), width="stretch", key="labyrinth")
    st.caption("Farbe: erwartete Besuche je Zelle; Pfeil: häufigste Aktion; dunkel: Regal; orange: Gefahrzelle; S Start, Z Ziel.")
else:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Grenze b (erwartete Betretungen von Gefahrzellen)", zahl(g.b, 2), delta=f"{round(100 * f)} % der Spanne", delta_color="off")
    m2.metric("Ertrag bei der Grenze J_b", zahl(g.jb, 2), delta=f"10 − {zahl(g.schritte, 2)} erwartete Schritte", delta_color="off")
    m3.metric("Ohne Grenze: Gefahr", zahl(fall.dfrei, 2), delta=f"Ertrag {zahl(fall.jmax, 2)}", delta_color="off")
    m4.metric("So sicher wie möglich: Gefahr", zahl(fall.dmin, 2), delta=f"Ertrag {zahl(fall.jlinks, 2)}", delta_color="off")
    links, rechts = st.columns([3, 2])
    with links:
        st.plotly_chart(V.build_labyrinth(fall, g), width="stretch", key="labyrinth")
        st.caption("Farbe: erwartete Besuche je Zelle der besten Politik mit Grenze; Pfeil: häufigste Aktion; dunkel: Regal; orange: Gefahrzelle; S Start, Z Ziel; violett umrandet: hier würfelt der Roboter.")
    with rechts:
        st.markdown(
            f"**Grenze b = {zahl(g.b, 2)}** (ohne Grenze {zahl(fall.dfrei, 2)}, mindestens {zahl(fall.dmin, 2)}): erwartete Gefahr {zahl(g.lp['D'], 2)}, "
            f"Ertrag 10 − {zahl(g.schritte, 2)} = {zahl(g.jb, 2)}."
        )
        zz = E.zufallszelle(fall, g)
        if zz is not None:
            z, sp, pi = zz
            teile = [f"{P_} {zahl(100 * w, 0)} %" for P_, w in zip(("↑", "→", "↓", "←"), pi) if w > 1e-4]
            st.markdown(
                f"**Der Roboter würfelt in einer Zelle** (Zeile {z}, Spalte {sp}): {', '.join(teile)}. "
                f"Bei jedem Besuch dieser Zelle würfelt er neu (erwartet {zahl(g.besuche[welt.zellen.index((z, sp))], 2)} Besuche je Fahrt). "
                "Gibt es mehrere gleich gute Politiken, entscheidet der Zufalls-Seed; Ertrag und Gefahr sind davon unabhängig."
            )
        st.success(f"Die Grenze wird eingehalten: erwartete Gefahr {zahl(g.lp['D'], 3)} bei b = {zahl(g.b, 3)}. Der Ertrag {zahl(g.jb, 2)} ist der beste, der damit möglich ist.")

    # --- 2. Was die Grenze kostet ----------------------------------------------------------------------------------------------------------
    st.markdown("---")
    st.subheader("2️⃣ Was die Grenze kostet")
    st.plotly_chart(V.build_kurve(fall, g), width="stretch", key="kurve")
    ecken = fall.n_ecken
    if ecken == 2:
        st.caption("Die Kurve ist hier eine Gerade zwischen zwei Ecken: dem kürzesten Weg (riskant, kurz) und dem sichersten Weg. Jeder Punkt dazwischen ist eine Mischung der beiden.")
    else:
        st.caption(
            f"Die Kurve hat **mindestens {ecken} Ecken** ({fall.n_unterscheidbar} davon mehr als {zahl(C.UNTERSCHEIDBAR, 2)} Betretungen auseinander); die Zahl hängt von der Rechengenauigkeit ab. "
            "Eine Ecke ist eine feste Politik ohne Würfeln. Punkte zwischen den Ecken erreicht nur eine Mischung."
        )
    st.markdown(
        f"Die **Steigung der Kurve bei b** ist das Gewicht **λ\\* = {gewicht_text(g.lam)}**: Jede weitere erlaubte Betretung einer Gefahrzelle bringt {gewicht_text(g.lam)} Schritte weniger Fahrzeit. "
        "Die Grenze hat also einen Preis, und er ist an jeder Stelle der Kurve ein anderer."
    )

    # --- 3. Eine Strafe statt der Grenze ------------------------------------------------------------------------------------------------
    st.markdown("---")
    st.subheader("3️⃣ Eine Strafe statt der Grenze")
    st.markdown("Dieselbe Kurve, aber jetzt ohne Grenze: Jedes Betreten einer Gefahrzelle kostet das Gewicht. Der Roboter wählt dann die Politik mit dem besten „Ertrag − Gewicht · Gefahr“.")
    k1, k2, k3 = st.columns(3)
    k1.button("Gewicht 0,8 · λ* (20 % kleiner)", on_click=setze_faktor, args=(0.8,), width="stretch")
    k2.button("Gewicht λ* (Gleichstand)", on_click=setze_faktor, args=(1.0,), width="stretch")
    k3.button("Gewicht 1,2 · λ* (20 % größer)", on_click=setze_faktor, args=(1.2,), width="stretch")
    s = E.strafe_zu_faktor(fall, g, faktor)
    st.plotly_chart(V.build_kurve(fall, g, s), width="stretch", key="kurve_strafe")
    st.caption("Der Stern ist die Politik, die die Strafe wählt; die gepunktete Gerade verbindet alle Punkte mit demselben Wert „Ertrag − Gewicht · Gefahr“. Sie berührt die Kurve von oben an einer Ecke; nur bei genau λ\\* (Gleichstand) liegt sie auf der ganzen Strecke zwischen den beiden Nachbarecken, und der Stern kann dann auch zwischen ihnen liegen.")
    art_v, text_v = E.verdikt_strafe(g, s)
    getattr(st, art_v)(text_v)
    nachbar = f"vorsichtig (Gefahr {zahl(g.vor[0], 2)}, Ertrag {zahl(g.vor[1], 2)})"
    if g.ris is not None:
        nachbar += f" und riskant (Gefahr {zahl(g.ris[0], 2)}, Ertrag {zahl(g.ris[1], 2)})"
    st.markdown(f"Zu dieser Grenze gehören die beiden Nachbarecken {nachbar}. Eine Strafe wählt eine der beiden, nicht den Punkt dazwischen, den die Grenze erlaubt; nur bei genau λ\\* sind alle Punkte der Strecke gleich gut, und welcher gezeigt wird, entscheidet die Rechnung, nicht die Grenze.")
    if ecken == 2:
        st.info(
            f"Es gibt nur zwei Ecken: **Für jedes Gewicht unter λ\\* = {gewicht_text(g.lam)} fährt der Roboter den kurzen, riskanten Weg, für jedes darüber den sicheren.** "
            "Dazwischen ändert sich nichts; die Grenze liegt zwischen den Ecken. Nur bei genau λ\\* sind alle Politiken auf der Strecke dazwischen gleich gut (Gleichstand)."
        )

# --- 4. Ein Gewicht für alle? -----------------------------------------------------------------------------------------------------------
st.markdown("---")
st.subheader("4️⃣ Ein Gewicht für alle?")
Rt, pt = (R, p) if art == "zufall" else (C.DEFAULT_R, C.DEFAULT_P)
z = T.zelle(Rt, pt)
st.caption(
    f"Vorgerechnete Tabelle: {z['n']} Zufallslabyrinthe, {raster_text(Rt)}, p = {p_text(pt)} (Zufalls-Seeds 1700 bis {1699 + z['n']}), Gefahr 10 %; nur Labyrinthe mit Zielkonflikt ({z['konflikt']} von {z['n']}). "
    + ("Beim Handbeispiel gilt die Standardzelle 10 × 10, p = 0,1." if art == "hand" else "Raster und Rutschen stammen aus der Seitenleiste.")
)
if z["konflikt"] >= 5:
    st.plotly_chart(V.build_streuung(z["lam50"], f"Passendes Gewicht λ* bei einer Grenze in der Mitte der Spanne, je Labyrinth ({z['konflikt']} Punkte)"), width="stretch", key="streuung")
    st.markdown(streuung_text(Rt, pt))
    gem = z["gemeinsames_gewicht"].get("0.25") if pt > 0.0 else None   # ohne Rutschen: zwei Ecken, der Median des gemeinsamen Gewichts wäre kein Befund
    if gem:
        st.plotly_chart(V.build_gemeinsam(gem["d_durch_b"], f"Gefahr je Labyrinth bei dem einen Gewicht {gewicht_text(gem['lam_median'])} und der Grenze b = 0,25"), width="stretch", key="gemeinsam")
        st.info(
            f"Ein **gemeinsames Gewicht** (der Median {gewicht_text(gem['lam_median'])}) für eine feste Grenze b = 0,25 Betretungen, in den {gem['n']} Labyrinthen, in denen die Grenze zulässig ist und bindet: "
            f"Die Gefahr liegt bei p10 / Median / p90 beim {spanne(gem['d_durch_b_p10_median_p90'], 2)}-Fachen der Grenze (der Median nahe 1 liegt an der Wahl des Gewichts); "
            f"in {anteil([E_anteil_abweichung(gem['d_durch_b'])], 0, False)} der Labyrinthe weicht die Gefahr um mehr als 20 % von der Grenze ab."
        )
else:
    st.info("In dieser Zelle gibt es zu wenige Labyrinthe mit Zielkonflikt für eine Aussage (Rutschen p = 0: der kürzeste Weg ist meist schon der sicherste). Mit Rutschen gibt es fast immer einen Zielkonflikt.")
st.markdown("**Wie oft verfehlt die Strafe die Grenze?** (Anteile der Paare aus Labyrinth und Grenze, 95-%-Intervall über Labyrinthe)")
if z["konflikt"] >= 1:
    st.dataframe(
        [{"Frage": "Die vorsichtige Ecke verliert höchstens 0,5 % der Schritte gegenüber der Grenze („trifft“)", "Anteil": anteil(z["trifft"])},
         {"Frage": "Gewicht 0,8 · λ* verletzt die Grenze (Gefahr mehr als 5 % darüber)", "Anteil": anteil(z["m80"])},
         {"Frage": "Gewicht 1,2 · λ* ist zu vorsichtig (Gefahr mehr als 5 % darunter)", "Anteil": anteil(z["p120"])},
         {"Frage": "Eines von beiden (20 % daneben verfehlt die Grenze)", "Anteil": anteil(z["eine"])},
         {"Frage": "Die Gefahr der vorsichtigen Ecke liegt um mehr als 5 % von b (bezogen auf b) darunter", "Anteil": anteil(z["vorsichtig_unter_b"])}],
        hide_index=True, width="stretch")
    st.caption(
        "„Trifft“ meint hier den **Ertrag** der Strafe, die die Grenze gerade noch einhält (vorsichtige Ecke): Sie nutzt die Grenze dann fast so gut wie die Grenze selbst. Die **Gefahr** liegt dabei trotzdem oft deutlich unter der Grenze (letzte Zeile). "
        + ("Bei p = 0 gibt es nur zwei Ecken; die Zahlen dort sind nicht informativ." if pt == 0.0 else "")
    )

st.markdown("---")

with st.expander("🧮 Beispiel von Hand: zwei Wege (3 × 5)"):
    st.markdown(
        r"""
Ein Raster mit 3 Zeilen und 5 Spalten, ohne Rutschen. `#` Regal, `.` frei, `G` Gefahrzelle, `S` Start, `Z` Ziel:

```
# # # . Z
. . . # .
S G . . .
```

* **Kurzer Weg:** Osten (durch `G`), Osten, Osten, Osten, Norden, Norden = **6 Schritte**, einmal die Gefahrzelle betreten: Gefahr $D = 1$, Ertrag $J = 10 - 6 = 4$.
* **Sicherer Weg:** Norden, Osten, Osten, Süden, Osten, Osten, Norden, Norden = **8 Schritte**, $D = 0$, $J = 10 - 8 = 2$.
* Die Kurve hat genau diese zwei Ecken. Ihre Steigung ist $\lambda^* = (4 - 2)/(1 - 0) = 2$, und mit Grenze $b \in [0, 1]$ gilt $J_b = 2 + 2b$.
* **Grenze $b = 0{,}5$:** $J_b = 3$. Die beste Politik würfelt **am Start**: 50 % Norden (sicherer Weg, 8 Schritte) und 50 % Osten (kurzer Weg, 6 Schritte). Erwartet $0{,}5 \cdot 6 + 0{,}5 \cdot 8 = 7 = 10 - 3$ Schritte und $0{,}5$ Betretungen der Gefahrzelle.
* **Feste Politik** (nicht würfeln) unter derselben Grenze: Sie muss den sicheren Weg nehmen, $J = 2$, also **einen Schritt** schlechter.
* **Strafe:** Mit Gewicht $1{,}9$ (kleiner als $\lambda^*$) fährt der Roboter den kurzen Weg ($D = 1$, doppelt so viel Gefahr wie erlaubt), mit $2{,}1$ den sicheren ($D = 0$). Bei genau $2$ sind beide gleich gut.

Die Tests `tests/test_hand.py` rechnen das nach.
        """
    )

with st.expander("📊 Die Messungen im Überblick (vorgerechnet)"):
    zeilen = zeilen_ueberblick()
    st.dataframe(zeilen, hide_index=True, width="stretch", height=560)
    st.caption(
        "Anteile der (Labyrinth, Grenze)-Paare mit 95-%-Intervall über Labyrinthe (Bootstrap, 1000 Ziehungen, SplitMix64); Grenzen bei 10, 20, … 90 % der Spanne; nur Labyrinthe mit Zielkonflikt. "
        "„Trifft“: Ertrag der vorsichtigen Ecke höchstens 0,5 % der Schritte unter J_b. Zahl der Ecken: Mindestzahl bei Sehnenlücke 1e-7 (feiner gerechnet gibt es mehr); „unterscheidbar“: mehr als 0,01 Betretungen auseinander. "
        "Bei Abzinsung (Kontrolle γ = 0,99) ist der Maßstab die Spanne des Ertrags statt der Schritte."
    )
    md = T.lade().get("mehrdeutig")
    if md:
        st.markdown("**Mehrdeutigkeit der LP-Lösung** (10 × 10, 60 Labyrinthe, Grenzen bei 25, 50, 75 %): Verglichen werden drei Paare von Lösungen derselben LP (Simplex gegen Innere Punkte, Simplex gegen gestörte Lösung, zwei gestörte Lösungen); sie stimmen in (Gefahr, Ertrag) überein, aber nicht in der Politik.")
        zm = zeilen_mehrdeutig()
        st.dataframe(zm, hide_index=True, width="stretch")
        st.caption("Geprüft wird deshalb immer auf (Gefahr, Ertrag), nie auf die Politik. Ein Würfelzustand zählt bei mehr als 1e-6 erwarteten Besuchen und Wahrscheinlichkeit unter 1 − 1e-4.")
    ml = T.lade().get("milp")
    if ml:
        st.markdown("**Preis des Festlegens** (beste feste Politik unter derselben Grenze, MILP, 40 Labyrinthe, Grenzen bei 25, 50, 75 %; nicht live):")
        zl = zeilen_milp()
        st.dataframe(zl, hide_index=True, width="stretch")
        st.caption(
            "„Besser als jede Strafe“ zählt Unterschiede ab 1e-6 Schritten; die Genauigkeit des MILP ist auf diesen Wert nicht gesichert, darum steht daneben die Zahl mit der Schwelle 1e-3. "
            "Liegt ein MILP unter einer bekannten zulässigen Politik (Fehler der Presolve-Stufe des Lösers), wird es ohne Presolve neu gerechnet."
        )
    zt = T.lade().get("zeiten")
    if zt:
        st.markdown("**Rechenzeit** dieser Maschine (Median / p90 / Maximum in Millisekunden; Windows, ein BLAS-Thread, 15 Labyrinthe, p = 0,1; die Cloud ist langsamer):")
        rz = zeilen_zeiten()
        st.dataframe(rz, hide_index=True, width="stretch")

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist |
|---|---|
| **Eine** Grenze, im **Durchschnitt** | Eine Grenze je Fahrt oder als Wahrscheinlichkeit („höchstens 5 % der Fahrten mit Gefahr“) ist ein anderes Problem; hier ist nichts dazu gemessen. |
| **Gefahr nicht absorbierend, ohne Abzinsung** | Beendet das Betreten einer Gefahrzelle die Fahrt, oder zählt späterer Ertrag weniger, ändern sich die Zahlen. Eine Kontrolle mit Abzinsung 0,99 (nur 10 × 10, p = 0,1) zeigt dieselbe Richtung, aber eine stärkere Streuung; die Ursache ist nicht untersucht. |
| **Raster 6 × 6 bis 12 × 12, Gefahr 10 %** | Kontrollen mit 5 und 25 % Gefahr nur bei 10 × 10. Größere Raster und andere Regalanteile sind nicht gemessen. |
| **Rutschen quer, p ≤ 0,2** | Die Regel „zufällig eine andere Richtung“ ist nicht gemessen. |
| **Tabellarisch und exakt, kein Lerner** | Wie sich ein lernender Roboter verhält, der die Grenze nicht kennt, zeigt diese Demo nicht. |
| **Die Zahl der Ecken** | Sie ist eine Mindestzahl und hängt von der Rechengenauigkeit ab; die Zahl der unterscheidbaren Ecken blieb stabil, geprüft aber nur am Beispiel-Labyrinth (10 × 10, p = 0,1, Zufalls-Seed 1746). Ecken mit Gefahr unter 0,001 am linken Ende werden nicht aufgelöst. |
| **Die LP-Politik würfelt** | Wer nicht würfeln darf, zahlt den „Preis des Festlegens“ (Tabelle oben); im Median 0,13 bis 0,16 % der Schritte, aber in 16 bis 18 % der Paare mehr als 1 % (mit Rutschen nur in drei Zellen gemessen, je 40 Labyrinthe). |

**Verwandte Demos:** [Hart gegen weich](https://sebastianhanisch-hart-gegen-weich-demo.streamlit.app/) (Strafterm gegen harte Schwelle bei einer endlichen Zahl von Plänen),
[Bandit mit Budget](https://sebastianhanisch-bandit-budget-demo.streamlit.app/) (Nebenbedingung auf die Zahl der Ziehungen, ohne Zustände),
[LP-Dualität](https://sebastianhanisch-lp-dualitaet-demo.streamlit.app/) (die duale Variable als Schattenpreis) und [Zwei Kriterien](https://sebastianhanisch-zwei-kriterien-demo.streamlit.app/).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/strafe-oder-grenze-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Labyrinth, in dem der Roboter je Schritt Fahrzeit verliert und manchmal quer rutscht, und einige Gefahrzellen, deren Betreten gezählt wird. Gesucht ist die Fahrweise mit dem besten erwarteten Ertrag, die im Durchschnitt höchstens $b$ Betretungen zulässt, und wie nah eine Strafe je Betreten daran kommt.

| Symbol | Bedeutung |
|---|---|
| $x_{s,a}$ | erwartete Zahl der Besuche von Zustand $s$ mit gewählter Aktion $a$ |
| $J$, $D$ | erwarteter Ertrag (10 minus erwartete Schritte) und erwartete Zahl der Betretungen von Gefahrzellen |
| $b$ | Grenze für die erwartete Gefahr $D$ |
| $\lambda$, $\lambda^*$ | Gewicht der Strafe je Betreten; $\lambda^*$ ist das Gewicht, das genau zur Grenze passt (Steigung der Kurve $J_b(b)$) |
| $p$ | Wahrscheinlichkeit, quer statt geradeaus zu rutschen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/strafe-oder-grenze-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben und gesucht.** Gegeben ist ein Markov-Entscheidungsproblem mit Zuständen $s$, Aktionen $a$ (Norden, Osten, Süden, Westen), Übergängen $P(s' \mid s, a)$ (mit Rutschen) und Startzustand $s_0$.
Je Schritt gibt es den Ertrag $-1$, im Ziel $+9$ netto; die Fahrt endet im Ziel. Eine **Gefahrzelle** zu betreten kostet nichts, wird aber gezählt. Gesucht ist die Politik mit größtem erwarteten Ertrag $J$, deren erwartete Zahl $D$ von Gefahrzell-Betretungen höchstens $b$ ist.

| Symbol | Bedeutung |
|---|---|
| $x_{s,a}$ | erwartete Zahl der Besuche von Zustand $s$ mit gewählter Aktion $a$ („Besetzungsmaß“) |
| $r_{s,a}$, $d_{s,a}$ | erwarteter Ertrag und erwartete Zahl der Betretungen von Gefahrzellen je Wahl von $a$ in $s$ |
| $\mu_0$ | Startverteilung (1 im Startzustand) |
| $b$ | Grenze für die erwartete Gefahr $D$ |
| $\lambda^*$ | duale Variable der Grenze = Steigung $\mathrm{d}J_b/\mathrm{d}b$ |

**Lineares Programm (exakt, auch mit Würfeln):**

$$J_b = \max_{x \ge 0} \sum_{s,a} r_{s,a}\, x_{s,a} \quad \text{unter}\quad \sum_a x_{s',a} - \sum_{s,a} P(s' \mid s, a)\, x_{s,a} = \mu_0(s') \;\; \forall s', \qquad \sum_{s,a} d_{s,a}\, x_{s,a} \le b.$$

Die Politik ergibt sich aus $\pi(a \mid s) = x_{s,a} / \sum_{a'} x_{s,a'}$. $J_b(b)$ ist konkav und stückweise linear; $\lambda^*(b)$ ist die duale Variable der Zeile $D \le b$, also die Steigung $\mathrm{d}J_b/\mathrm{d}b$ (an den Knickstellen von $J_b$ nicht eindeutig).

**Strafe:** Mit dem Gewicht $\lambda$ wählt der Roboter die feste Politik mit größtem $J(\pi) - \lambda\, D(\pi)$ (Politik-Iteration ab einer eigentlichen Politik; bei Gleichstand bleibt die bisherige Aktion).
Erreichbar sind nur die **Ecken der oberen konkaven Hülle** der Punkte $(D(\pi), J(\pi))$ fester eigentlicher Politiken (die das Ziel sicher erreichen; nur sie haben einen endlichen Ertrag), bei genau einer Sehnensteigung auch Punkte der Strecke dazwischen (Gleichstand). Die Demo findet sie rekursiv: Liegt die Strafpolitik beim Gewicht der Sehne zweier Ecken über der Sehne, ist sie eine neue Ecke.

**Höchstens ein Würfelzustand** (eigene Herleitung für diese Fassung ohne Abzinsung; mit Abzinsung ist es Satz 3.8 bei Altman 1999: höchstens so viele Randomisierungen wie Nebenbedingungen): Das LP hat $n$ Flussgleichungen (je Zustand eine) und die eine Ungleichung $D \le b$. Eine Basislösung hat höchstens so viele positive Variablen wie linear unabhängige Zeilen,
im besuchten Teil also höchstens (Zahl der besuchten Zustände) $+ 1$. Jeder besuchte Zustand braucht mindestens eine positive Aktion; es bleibt höchstens **eine** Zusatzaktion, also höchstens ein Zustand mit zwei positiven Aktionen.
Bedingungen: (i) Es gibt eine optimale Basislösung mit dieser Eigenschaft; die optimale Menge enthält auch Lösungen mit mehr Würfelzuständen. (ii) Die Grenze bindet; sonst gibt es keinen. (iii) Der Löser liefert eine Basislösung (die Demo löst deshalb ein zweites, gestörtes LP über demselben Polytop).
(iv) Unbesuchte Zustände sind beliebig. Mit Rutschen kann der Würfelzustand mehrfach besucht werden.

**Quellen** (nur die genannten Teile gelesen). Tessler, Mankowitz, Mannor 2019 (Reward Constrained Policy Optimization, Einleitung und Abschnitt 5.2: Vergleich mit festen Strafkoeffizienten) und Achiam u. a. 2017 (Constrained Policy Optimization, Abschnitt 8.3: feste Strafkoeffizienten 1, 5 und 50; im Versuch Ant-Circle häuft 1 große Grenzverletzungen an, 5 lernt keinen Ertrag).
Beides sind Aussagen zu lernenden Verfahren und nur als Hinweis „Gewicht gegen Grenze ist ein Abstimmproblem“ zitiert, nicht für Zahlen dieser Demo. **Altman 1999** (Constrained Markov Decision Processes, Sätze 3.3 und 3.8) behandelt das LP über die Besuchshäufigkeiten mit Abzinsung; die hier gerechnete Fassung ohne Abzinsung ist gegen die Hülle der festen Politiken und gegen Aufzählung auf 3 × 3 geprüft.
        """
    )

with st.expander("🔧 Diagnose des LP-Lösers"):
    st.markdown(
        f"SciPy {scipy.__version__} mit HiGHS. Der Löser wird bei jedem Aufruf auf seinen Status geprüft; bei Versagen folgt ein Rückfall ohne Presolve, dann ein Innere-Punkte-Verfahren. "
        "Scheitert auch das, steht „nicht berechenbar“, nie „unzulässig“. Zähler seit dem Start dieser Sitzung:"
    )
    st.json(dict(P.RUECKFALL))

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
