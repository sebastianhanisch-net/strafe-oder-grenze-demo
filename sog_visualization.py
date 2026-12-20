"""Plotly-Abbildungen (alle Achsen fest, damit Touch-Scrollen nicht am Diagramm hängt)."""

import numpy as np
import plotly.graph_objects as go

import sog_constants as C

PFEILE = ("↑", "→", "↓", "←")


def _fest(fig, **layout):
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", yanchor="top", y=-0.2, x=0), **layout)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_labyrinth(fall, g) -> go.Figure:
    """Das Labyrinth mit den erwarteten Besuchen der Grenz-Politik (Wärmekarte), Gefahrzellen orange, Regalen dunkel, der Zufallszelle violett umrandet,
    dazu je besuchter Zelle die häufigste Aktion als Pfeil (Start „S“, Ziel „Z“)."""
    welt = fall.A.welt
    Z, Sp = welt.zeilen, welt.spalten
    z = np.full((Z, Sp), np.nan)
    for s, (r, c) in enumerate(welt.zellen):
        z[r, c] = g.besuche[s]
    fig = go.Figure()
    fig.add_trace(go.Heatmap(z=z, x=np.arange(Sp), y=np.arange(Z), colorscale=[[0, "#ffffff"], [1, "#2F6B65"]], zmin=0, zmax=max(1.0, float(np.nanmax(z))), showscale=False,
                             xgap=2, ygap=2, hovertemplate="Zeile %{y}, Spalte %{x}<br>erwartete Besuche: %{z:.2f}<extra></extra>"))
    for r in range(Z):
        for c in range(Sp):
            if welt.wand[r, c]:
                fig.add_shape(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5, fillcolor=C.FARBE_REGAL, line=dict(width=0), layer="below")
    texte_x, texte_y, texte = [], [], []
    for s, (r, c) in enumerate(welt.zellen):
        if welt.gefahr[s]:
            fig.add_shape(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5, fillcolor=C.FARBE_GEFAHR, opacity=0.5, line=dict(width=0), layer="above")
        beschriftung = ""
        if s == welt.start:
            beschriftung += "S"
        if s == welt.ziel:
            beschriftung += "Z"
        if g.besuche[s] > 0.02 and s != welt.ziel:
            pi = g.lp["pi"][s]
            beschriftung += PFEILE[int(np.argmax(pi))]
        if welt.gefahr[s] and not beschriftung:
            beschriftung = "⚠"
        if beschriftung:
            texte_x.append(c)
            texte_y.append(r)
            texte.append(beschriftung)
    fig.add_trace(go.Scatter(x=texte_x, y=texte_y, mode="text", text=texte, textfont=dict(size=15 if Sp <= 10 else 12, color="#111111"), hoverinfo="skip", showlegend=False))
    for s in g.zufall_zustaende:
        r, c = welt.zellen[s]
        fig.add_shape(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5, line=dict(color=C.FARBE_ZUFALL, width=4), layer="above")
    fig.update_xaxes(visible=False, range=[-0.5, Sp - 0.5], constrain="domain")
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", scaleratio=1)
    return _fest(fig, height=min(520, 70 + 42 * Z), showlegend=False)


def build_kurve(fall, g, strafe=None) -> go.Figure:
    """Die Kurve J_b(b): bester Ertrag bei höchstens b erwarteten Betretungen der Gefahrzellen. Die Ecken sind alles, was ein Strafgewicht erreichen kann.
    Mit `strafe` zusätzlich der Punkt der Strafpolitik und die Gerade gleichen Werts (Ertrag − λ · Gefahr)."""
    H = fall.H
    D = [h[0] for h in H]
    J = [h[1] for h in H]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=D, y=J, mode="lines+markers", name=f"alle Ecken ({len(H)}, Mindestzahl)", line=dict(color=C.FARBE_KURVE, width=2),
                             marker=dict(size=6, color=C.FARBE_KURVE), hovertemplate="Gefahr %{x:.3f}<br>Ertrag %{y:.3f}<extra></extra>"))
    ymin, ymax = min(J), max(J)
    rand = 0.08 * max(ymax - ymin, 1e-6)
    xmax = max(D[-1], g.b) * 1.08 + 1e-6
    fig.add_shape(type="line", x0=g.b, x1=g.b, y0=ymin - rand, y1=ymax + rand, line=dict(color=C.FARBE_GRENZE, width=2, dash="dash"))
    fig.add_trace(go.Scatter(x=[g.b], y=[g.jb_huelle], mode="markers", name=f"Grenze b = {g.b:.2f}: beste Politik mit Würfeln", marker=dict(symbol="diamond", size=13, color=C.FARBE_GRENZE)))
    ecken_x, ecken_y, ecken_name = [g.vor[0]], [g.vor[1]], ["vorsichtige Ecke"]
    if g.ris is not None:
        ecken_x.append(g.ris[0])
        ecken_y.append(g.ris[1])
        ecken_name.append("riskante Ecke")
    fig.add_trace(go.Scatter(x=ecken_x, y=ecken_y, mode="markers+text", text=ecken_name, textposition="bottom right" if len(ecken_x) == 1 else ["bottom center", "top center"],
                             name="Nachbarecken der Grenze", marker=dict(symbol="circle-open", size=14, line=dict(width=3, color="#222222"))))
    if strafe is not None:
        lam = strafe.lam
        x0, x1 = 0.0, xmax
        fig.add_trace(go.Scatter(x=[x0, x1], y=[strafe.J + lam * (x0 - strafe.D), strafe.J + lam * (x1 - strafe.D)], mode="lines", name="Gerade gleichen Werts (Ertrag − λ · Gefahr)",
                                 line=dict(color=C.FARBE_STRAFE, width=1.5, dash="dot")))
        fig.add_trace(go.Scatter(x=[strafe.D], y=[strafe.J], mode="markers", name=f"Strafe, Gewicht {strafe.lam:.3g}", marker=dict(symbol="star", size=16, color=C.FARBE_STRAFE)))
    fig.update_xaxes(title_text="Gefahr: erwartete Zahl der Fahrten durch Gefahrzellen", range=[-0.02 * xmax, xmax])
    fig.update_yaxes(title_text="Ertrag J = 10 − erwartete Schritte", range=[ymin - rand, ymax + rand])
    return _fest(fig, height=400)


def build_streuung(lam50: list, ueberschrift: str) -> go.Figure:
    """Das passende Gewicht λ* (bei f = 0,5) je Labyrinth auf logarithmischer Achse; senkrechte Linien bei p10, Median und p90."""
    lam = np.array(lam50, float)
    lam = np.maximum(lam, 1e-6)
    ordn = np.arange(len(lam))
    y = (ordn * 0.6180339887) % 1.0           # feste Streuung der Höhe (kein Zufall)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=lam, y=y, mode="markers", name="ein Labyrinth", marker=dict(size=7, color=C.FARBE_KURVE, opacity=0.7), hovertemplate="λ* = %{x:.3g}<extra></extra>"))
    for q, name, dash in ((10, "p10", "dot"), (50, "Median", "solid"), (90, "p90", "dot")):
        v = float(np.percentile(lam, q))
        fig.add_shape(type="line", x0=v, x1=v, y0=-0.05, y1=1.05, line=dict(color=C.FARBE_GRENZE, width=2, dash=dash))
        fig.add_annotation(x=np.log10(v), y=1.05, text=f"{name} {v:.3g}", showarrow=False, yanchor="bottom", font=dict(size=11))
    fig.update_xaxes(type="log", title_text="passendes Gewicht λ* (logarithmisch)")
    fig.update_yaxes(visible=False, range=[-0.1, 1.25])
    fig.update_layout(title=dict(text=ueberschrift, font=dict(size=13)))
    return _fest(fig, height=280, showlegend=False)


def build_gemeinsam(d_durch_b: list, ueberschrift: str) -> go.Figure:
    """Gefahr geteilt durch Grenze je Labyrinth, wenn für alle Labyrinthe dasselbe Gewicht gilt (logarithmische Achse); 1 = Grenze getroffen."""
    x = np.maximum(np.array(d_durch_b, float), 1e-3)
    ordn = np.arange(len(x))
    y = (ordn * 0.6180339887) % 1.0
    trifft = (x >= 1 - C.TOL_GRENZE) & (x <= 1 + C.TOL_GRENZE)
    farben = np.where(x > 1 + C.TOL_GRENZE, C.FARBE_GRENZE, np.where(trifft, C.FARBE_KURVE, C.FARBE_STRAFE))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=y, mode="markers", marker=dict(size=7, color=list(farben), opacity=0.75), hovertemplate="Gefahr = %{x:.2f} · b<extra></extra>", name="ein Labyrinth"))
    fig.add_shape(type="line", x0=1, x1=1, y0=-0.05, y1=1.05, line=dict(color="#222222", width=2))
    fig.add_annotation(x=0, y=1.05, text="Gefahr = Grenze", showarrow=False, yanchor="bottom", font=dict(size=11))
    fig.update_xaxes(type="log", title_text="Gefahr geteilt durch Grenze (logarithmisch; rechts von der Linie ist die Grenze verletzt)")
    fig.update_yaxes(visible=False, range=[-0.1, 1.25])
    fig.update_layout(title=dict(text=ueberschrift, font=dict(size=13)))
    return _fest(fig, height=280, showlegend=False)
