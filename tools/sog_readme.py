"""Baut README.md aus tools/sog_readme_vorlage.md und der Vorrechnung (sog_tabelle.json).

Jede Zahl, die aus der Vorrechnung stammt, steht in der Vorlage als Platzhalter @@NAME@@ und wird hier mit denselben Funktionen gebildet wie die Tabellen der App (sog_texte.py).
tests/test_claims.py baut die README mit dieser Funktion neu und vergleicht sie mit README.md: Eine Zahl in der README, die nicht mehr zur Vorrechnung passt, fällt dort auf.

    tools/py tools/sog_readme.py            schreibt README.md (die Testzahl wird aus der bestehenden README übernommen, sonst als 0)
    tools/py tools/sog_readme.py 305        mit Testzahl 305
"""
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HIER)
sys.path.insert(0, ROOT)

import sog_constants as C  # noqa: E402
import sog_tabelle as T  # noqa: E402
import sog_texte as X  # noqa: E402
from sog_evaluation import streuung_intervall, zahl  # noqa: E402

MIT_RUTSCHEN = [(R, p) for R, p in C.TABELLE_ZELLEN if p > 0]


def kurz(x) -> str:
    """Ganze Zahlen ohne, sonst mit einer Nachkommastelle."""
    return zahl(x, 0) if abs(x - round(x)) < 1e-9 else zahl(x, 1)


def bereich(werte, nachkomma=0, prozent=False) -> str:
    f = (lambda x: kurz(x)) if nachkomma is None else (lambda x: zahl(x, nachkomma))
    s = f"{f(min(werte))} bis {f(max(werte))}"
    return s + (" %" if prozent else "")


def pct(schluessel, **kw):
    """Bereich der Punktwerte eines Anteils (in Prozent) über die acht Zellen mit Rutschen, Gefahr 10 %."""
    return bereich([100 * T.zelle(R, p)[schluessel][0] for R, p in MIT_RUTSCHEN], prozent=True, **kw)


def werte(testzahl: int) -> dict:
    z0 = [T.zelle(R, 0.0) for R in C.R_WERTE]
    zz = [T.zelle(R, p) for R, p in MIT_RUTSCHEN]
    alle = [z for _, z in T.alle_zellen()]
    ml = {k: v for k, v in T.lade()["milp"].items() if "festlegen" in v and v["p"] > 0}
    md = T.lade()["mehrdeutig"]["ergebnis"]
    dj = [z[k] for z in zz for k in ("dj_m_median_betrag", "dj_p_median_betrag")]
    f19 = [z["lam_f1_durch_f9"][1] for z in zz]
    si = [streuung_intervall(T.zelle(R, p)["lam50"], R, p) for R, p in MIT_RUTSCHEN]
    alle_milp = list(T.lade()["milp"].values())
    return {
        "KONFLIKT_P0": ", ".join(str(z["konflikt"]) for z in z0[:-1]) + " und " + str(z0[-1]["konflikt"]),
        "KONFLIKT_PP": bereich([z["konflikt"] for z in zz]),
        "UNVERMEIDBAR": bereich([T.zelle(R, p)["unvermeidbar"] for R, p in C.TABELLE_ZELLEN]),
        "ECKEN_BEREICH": bereich([z["ecken_median"] for z in zz], None),
        "UNTERSCHEIDBAR_BEREICH": bereich([z["unterscheidbar_median"] for z in zz], None),
        "TRIFFT_BEREICH": pct("trifft"),
        "VORSICHTIG_UNTER_BEREICH": pct("vorsichtig_unter_b"),
        "NAHE_BEREICH": pct("nachbar_nah"),
        "M80_BEREICH": pct("m80"),
        "P120_BEREICH": pct("p120"),
        "EINE_BEREICH": pct("eine"),
        "BEIDE_BEREICH": pct("beide"),
        "DJ_BEREICH": bereich(dj, 2),
        "LAM_RATIO_BEREICH": bereich([z["lam50_p90_durch_p10"] for z in zz]),
        "LAM_RATIO_UNTEN_MIN": zahl(min(x["p90_durch_p10"][1] for x in si), 0),
        "LAM_RATIO_OBEN_MAX": zahl(max(x["p90_durch_p10"][2] for x in si), 0),
        "LAM_P75_BEREICH": bereich([x["p75_durch_p25"][0] for x in si]),
        "BIS5_BEREICH": pct("bis5"),
        "LAM_F_BEREICH": bereich(f19),
        "NULL_MAX": zahl(100 * max(z["zufall"]["null"] for z in alle), 1) + " %",
        "FESTLEGEN_MEDIAN": bereich([v["festlegen"]["median"] for v in ml.values()], 2),
        "FESTLEGEN_P90": bereich([v["festlegen"]["p90"] for v in ml.values()], 1),
        "FESTLEGEN_UEBER1": bereich([100 * v["festlegen"]["ueber1"] for v in ml.values()], prozent=True),
        "FESTLEGEN_MAX": bereich([v["festlegen"]["max"] for v in ml.values()], 1),
        "FESTLEGEN_P0_MEDIAN": zahl(T.lade()["milp"]["R10_p0.0"]["festlegen"]["median"], 1),
        "FESTLEGEN_P0_MAX": zahl(T.lade()["milp"]["R10_p0.0"]["festlegen"]["max"], 1),
        "BESSER_BEREICH": bereich([100 * v["besser_als_strafe"] for v in ml.values()], prozent=True),
        "BESSER_1E3_BEREICH": bereich([100 * v["besser_als_strafe_1e3"] for v in ml.values()], prozent=True),
        "VORTEIL_MEDIAN_BEREICH": bereich([v["gewicht"]["median"] for v in ml.values()], 3),
        "VORTEIL_P90_BEREICH": bereich([v["gewicht"]["p90"] for v in ml.values()], 1),
        "MILP_OHNE_PRESOLVE": str(sum(v["ohne_presolve"] for v in alle_milp)),
        "MILP_PAARE": str(sum(v["mit_ergebnis"] for v in alle_milp)),
        "MILP_ZEIT_MEDIAN_BEREICH": bereich([v["zeit"][0] for v in ml.values()], 1),
        "MILP_ZEIT_MAX": zahl(max(v["zeit"][2] for v in alle_milp if "zeit" in v), 0),
        "MILP_UNTER_ECKE": str(sum(len(v["unter_ecke"]) for v in alle_milp)),
        "ABWEICHUNG_MAX": f"{max(max(v['abweichung'].values()) for v in md.values()):.1e}".replace(".", ","),
        "K5": zahl(100 * T.kontrolle("haz0.05", 10, 0.1)["eine"][0], 1),
        "K25": zahl(100 * T.kontrolle("haz0.25", 10, 0.1)["eine"][0], 1),
        "KG": zahl(100 * T.kontrolle("g0.99", 10, 0.1)["eine"][0], 1),
        "TESTZAHL": str(testzahl),
        "UEBERBLICK": X.markdown_tabelle(X.zeilen_ueberblick()),
        "STREUUNG": X.markdown_tabelle(X.zeilen_streuung()),
        "GEMEINSAM": X.markdown_tabelle(X.zeilen_gemeinsam()),
        "MEHRDEUTIG": X.markdown_tabelle(X.zeilen_mehrdeutig()),
        "MILP": X.markdown_tabelle(X.zeilen_milp()),
        "ZEITEN": X.markdown_tabelle(X.zeilen_zeiten()),
    }


def baue(testzahl: int, vorlage_pfad: str = os.path.join(HIER, "sog_readme_vorlage.md")) -> str:
    text = open(vorlage_pfad, encoding="utf-8").read()
    w = werte(testzahl)
    gefunden = set(re.findall(r"@@([A-Z0-9_]+)@@", text))
    fehlt = gefunden - set(w)
    if fehlt:
        raise SystemExit(f"Platzhalter ohne Wert: {sorted(fehlt)}")
    return re.sub(r"@@([A-Z0-9_]+)@@", lambda m: w[m.group(1)], text)


def testzahl_aus_readme(pfad: str = os.path.join(ROOT, "README.md")) -> int:
    if not os.path.exists(pfad):
        return 0
    m = re.search(r"Die Suite hat (\d+) Tests", open(pfad, encoding="utf-8").read())
    return int(m.group(1)) if m else 0


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else testzahl_aus_readme()
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(baue(n))
    print("README.md geschrieben, Testzahl", n)
