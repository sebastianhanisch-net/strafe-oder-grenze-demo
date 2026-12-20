"""Auswertung: ein Fall (Labyrinth, Hülle, Enden), die Grenze b, die Strafe bei einem Gewicht, Urteile und die Kennzahlen der Vorrechnung.

Dieselben Funktionen rechnen die App (live) und `tools/sog_tabellen.py` (200 Labyrinthe je Zelle); die Tests rechnen die Zahlen der README über sie nach.
Alles ist exakt (LP, Politik-Iteration), nie aus Stichproben; zufällig sind nur Labyrinth und Gefahrzellen (SplitMix64 des Kerns)."""
import math
import time
from dataclasses import dataclass
from typing import Optional

import numpy as np

import sog_constants as C
import sog_lp as P
import sog_rng as rng

MINUS = "−"


def zahl(x, nachkomma: int = 2) -> str:
    """Zahl mit Dezimalkomma und echtem Minuszeichen; nicht endliche Werte als Strich."""
    if x is None or not math.isfinite(x):
        return "–"
    s = f"{x:.{nachkomma}f}".replace(".", ",")
    if s.startswith("-") and float(s.replace(",", ".")) != 0.0:
        return MINUS + s[1:]
    return s.lstrip("-")


def prozent(x, nachkomma: int = 0) -> str:
    return zahl(100.0 * x, nachkomma) + " %"


def gewicht_text(lam: float) -> str:
    """Gewicht mit sinnvoll vielen Stellen (λ* streut von 1e-4 bis über 1e3)."""
    if not math.isfinite(lam):
        return "–"
    a = abs(lam)
    return zahl(lam, 4 if a < 0.01 else 3 if a < 1 else 2 if a < 100 else 0)


# ---- Fall -------------------------------------------------------------------------------------------------------------------------------
class Fall:
    """Ein Labyrinth mit Gefahrzellen: Aufgabe, Hülle aller Strafpolitiken (die Ecken) und die Enden der Kurve (D_min, D_frei)."""

    def __init__(self, art: str, A: P.Aufgabe, R: int, seed: int, p: float, gefahr_anteil: float = C.GEFAHR_ANTEIL):
        self.art, self.A, self.R, self.seed, self.p, self.gefahr_anteil = art, A, R, seed, p, gefahr_anteil
        t0 = time.perf_counter()
        self.H = P.huelle(A)
        self.enden = P.lp_enden(A)
        self.zeit = time.perf_counter() - t0

    @property
    def dmin(self) -> float:
        return self.enden[0]

    @property
    def jlinks(self) -> float:
        return self.enden[1]

    @property
    def dfrei(self) -> float:
        return self.enden[2]

    @property
    def jmax(self) -> float:
        return self.enden[3]

    @property
    def konflikt(self) -> bool:
        """Gibt es einen Zielkonflikt zwischen Ertrag und Gefahr (D_frei − D_min mindestens C.KONFLIKT_MIN)?"""
        return self.dfrei - self.dmin >= C.KONFLIKT_MIN

    @property
    def n_ecken(self) -> int:
        return len(self.H)

    @property
    def n_unterscheidbar(self) -> int:
        return P.unterscheidbare_ecken(self.H, C.UNTERSCHEIDBAR)[0]

    @property
    def steigungen(self):
        return P.sehnensteigungen(self.H)

    def zelle(self, s: int):
        return self.A.welt.zellen[s]


def fall_zufall(R: int, seed: int, p: float, gefahr_anteil: float = C.GEFAHR_ANTEIL, gamma: float = 1.0) -> Fall:
    A = P.neue_aufgabe(R, seed, p, gefahr_anteil, seed + C.GEFAHR_SEED_VERSATZ, gamma=gamma)
    return Fall("zufall", A, R, seed, p, gefahr_anteil)


def fall_hand() -> Fall:
    return Fall("hand", P.hand_aufgabe(), 3, 0, 0.0, 1 / 11)


# ---- Grenze -----------------------------------------------------------------------------------------------------------------------------
@dataclass
class Grenze:
    f: float
    b: float
    jb: float                 # Ertrag der besten zulässigen Politik (LP)
    jb_huelle: float          # derselbe Wert aus der Hülle (zweiter Rechenweg)
    lam: float                # λ* = Steigung der Kurve bei b (Sehne der Hülle)
    k: int                    # Index der vorsichtigen Ecke (größte Ecke mit D <= b)
    vor: tuple                # (D, J) der vorsichtigen Ecke
    ris: Optional[tuple]      # (D, J) der riskanten Ecke (nächste, D > b)
    lp: dict                  # Ergebnis von lp_grenze (pi, D, J, zufall, x)
    besuche: np.ndarray       # (S,) erwartete Besuche je Zustand unter der LP-Politik
    zufall_zustaende: list    # Zustände mit Zufallswahl (mehr als 1e-6 Besuche, höchste Wahrscheinlichkeit unter 1 − 1e-4)

    @property
    def schritte(self) -> float:
        return C.ZIEL_ERTRAG - self.jb

    @property
    def verlust_vorsichtig(self) -> float:
        """Zusätzliche erwartete Schritte der vorsichtigen Ecke gegenüber der Grenze (J_b − J der Ecke)."""
        return self.jb_huelle - self.vor[1]


def grenze_zu_f(fall: Fall, f: float) -> Grenze:
    """Grenze b = D_min + f (D_frei − D_min). Für Fälle ohne Zielkonflikt ist die Spanne winzig und die Aussage der App nur „keine Grenze nötig“."""
    b = fall.dmin + f * (fall.dfrei - fall.dmin)
    if not fall.konflikt:
        b = max(b, fall.dfrei) + 1e-9          # die ertragsbeste Politik ist zulässig; genau auf D_min zu rechnen wäre ein Spiel mit der Rechengenauigkeit
    lp = P.lp_grenze(fall.A, b, seed=fall.seed, dmin=fall.dmin)
    jb_h, lam, k = P.jb_aus_huelle(fall.H, b)
    if k < 0:
        k = 0
    H = fall.H
    ris = (H[k + 1][0], H[k + 1][1]) if k + 1 < len(H) else None
    X = lp["x"].reshape(fall.A.n, 4).sum(axis=1)
    besuche = np.zeros(fall.A.S)
    besuche[fall.A.nn] = X
    return Grenze(f, b, lp["Jb"], jb_h, lam, k, (H[k][0], H[k][1]), ris, lp, besuche, list(lp["zufall"]))


def zufallszelle(fall: Fall, g: Grenze):
    """Der zufällig entschiedene Zustand als (Zeile, Spalte, Wahrscheinlichkeiten N/O/S/W) oder None."""
    if not g.zufall_zustaende:
        return None
    s = g.zufall_zustaende[0]
    z = fall.zelle(s)
    return z[0], z[1], g.lp["pi"][s]


# ---- Strafe -----------------------------------------------------------------------------------------------------------------------------
def urteil_grenze(D: float, b: float) -> str:
    """'ueber': Gefahr mehr als 5 % über b (Grenze verletzt); 'unter': mehr als 5 % unter b (zu vorsichtig); sonst 'trifft'."""
    if D > b * (1 + C.TOL_GRENZE):
        return "ueber"
    if D < b * (1 - C.TOL_GRENZE):
        return "unter"
    return "trifft"


@dataclass
class Strafe:
    faktor: float
    lam: float
    pi: np.ndarray            # (S,) Aktion je Zustand
    D: float
    J: float
    ecke: int                 # Index der Ecke der Hülle mit (D, J), -1 falls keine passt
    rel: float                # D / b
    dJ: float                 # J − J_b (positiv: mehr Ertrag als die Grenze erlaubt, aber nur durch Verletzen der Grenze)
    urteil: str


def strafe_zu_faktor(fall: Fall, g: Grenze, faktor: float) -> Strafe:
    lam = faktor * g.lam
    a, J, D = P.strafe_politik(fall.A, lam)
    ecke = -1
    for i, h in enumerate(fall.H):
        if abs(h[0] - D) < 1e-6 and abs(h[1] - J) < 1e-6:
            ecke = i
            break
    return Strafe(faktor, lam, a, D, J, ecke, D / g.b if g.b > 0 else float("inf"), J - g.jb, urteil_grenze(D, g.b))


def waehle(H, lam: float) -> int:
    """Ecke der Hülle, die das Gewicht lam wählt: argmax J − lam · D (Gleichstand in 1e-9: kleinstes D)."""
    D = np.array([h[0] for h in H])
    J = np.array([h[1] for h in H])
    v = J - lam * D
    return int(np.flatnonzero(v >= v.max() - 1e-9)[0])


# ---- Urteilstexte der App ---------------------------------------------------------------------------------------------------------------
def verdikt_strafe(g: Grenze, s: Strafe):
    """(Streamlit-Art, Text) zum Punkt der Strafpolitik gegenüber der Grenze."""
    gleich = abs(s.faktor - 1.0) < 1e-12
    kopf = f"Gewicht {gewicht_text(s.lam)} ({zahl(s.faktor, 2)} · λ*): Gefahr {zahl(s.D, 2)} gegen Grenze {zahl(g.b, 2)}"
    if gleich:
        return "info", (kopf + ". Bei genau λ* sind alle Politiken auf der Strecke zwischen den beiden Nachbarecken gleich gut (Gleichstand); die Rechnung zeigt eine davon, meist eine der beiden Ecken. "
                        "Die Grenze selbst liegt auf dieser Strecke.")
    hoeher = "höher" if s.dJ >= 0 else "niedriger"
    ertrag = f"Der Ertrag ist {zahl(abs(s.dJ), 2)} {hoeher} als bei der Grenze"
    if s.urteil == "ueber":
        return "warning", f"{kopf}: **die Grenze wird verletzt** ({zahl(s.rel, 2)}-fache Gefahr, mehr als 5 % darüber). {ertrag}."
    if s.urteil == "unter":
        return "info", f"{kopf}: **zu vorsichtig** (nur {zahl(s.rel, 2)}-fache Gefahr, mehr als 5 % darunter). {ertrag}."
    return "success", f"{kopf}: **trifft** die Grenze (innerhalb 5 %). {ertrag}."


# ---- Kennzahlen je Labyrinth und je Zelle der Vorrechnung --------------------------------------------------------------------------------
def kennzahlen_labyrinth(fall: Fall, gamma1: bool = True) -> dict:
    """Ein Datensatz je Labyrinth wie in der Messreihe: Ecken, Enden und, bei Zielkonflikt, je f die Grenze, die Nachbarecken, die Strafe bei 0,8 und 1,2 λ*
    und die falsche Grenze 0,8 b / 1,2 b."""
    H = fall.H
    s = P.sehnensteigungen(H)
    rec = dict(S=fall.A.n + 1, spanne=fall.jmax - fall.jlinks, nE=len(H), nEu=fall.n_unterscheidbar, Dmin=fall.dmin, Dfrei=fall.dfrei, Jlinks=fall.jlinks,
               Jmax=fall.jmax, t_huelle=fall.zeit, ende_diff=abs(H[0][0] - fall.dmin) + abs(H[-1][0] - fall.dfrei), f={}, babs={}, lam50=None)
    if fall.konflikt:
        for f in C.F_WERTE:
            g = grenze_zu_f(fall, f)
            nz = len(g.zufall_zustaende)
            d = dict(b=g.b, Jb=g.jb_huelle, lam=g.lam, k=g.k, Dc=g.vor[0], Jc=g.vor[1], Dr=g.ris[0] if g.ris else None, Jr=g.ris[1] if g.ris else None,
                     LP_J=g.lp["J"], LP_D=g.lp["D"], LP_Jb=g.jb, nzuf=nz)
            for tag, fac in (("m20", 0.8), ("p20", 1.2)):
                j = waehle(H, g.lam * fac)
                d[tag] = dict(D=H[j][0], J=H[j][1], idx=j)
            for tag, fac in (("bm20", 0.8), ("bp20", 1.2)):
                d[tag] = P.jb_aus_huelle(H, g.b * fac)[0]
            rec["f"][str(f)] = d
        rec["lam50"] = rec["f"]["0.5"]["lam"]
    for b in C.B_ABSOLUT:
        if fall.dmin <= b < fall.dfrei - 1e-9:
            jb, lam, k = P.jb_aus_huelle(H, b)
            rec["babs"][str(b)] = dict(lam=lam, Jb=jb, k=k)
    return rec


def ci(werte_je_labyrinth, zelle_nr: int):
    """Anteil (gepoolt über alle Paare) mit 95-%-Bootstrap-Intervall über LABYRINTHE (die Paare eines Labyrinths bleiben zusammen), SplitMix64.
    werte_je_labyrinth: Liste von 0/1-Arrays. Rückgabe [Punkt, unten, oben]."""
    n = len(werte_je_labyrinth)
    s = np.array([w.sum() for w in werte_je_labyrinth], float)
    c = np.array([len(w) for w in werte_je_labyrinth], float)
    punkt = s.sum() / c.sum()
    idx = rng.ganzzahl(1717 + zelle_nr, C.STROM_BOOT, np.arange(C.TABELLE_BOOT)[:, None], np.arange(n)[None, :], n)
    boot = s[idx].sum(axis=1) / c[idx].sum(axis=1)
    return [float(punkt), float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]


def _q(x, qs=(10, 50, 90)):
    x = np.asarray([v for v in x if v is not None and v == v], float)
    return [float(np.percentile(x, q)) for q in qs] if len(x) else []


def streuung_intervall(lam50, R: int, p: float) -> dict:
    """Streuung des passenden Gewichts λ* zwischen Labyrinthen mit Unsicherheit: Verhältnis p90/p10 (Punktschätzung, empfindlich gegen die kleinsten Werte) und p75/p25
    (robuster), je mit 95-%-Bootstrap-Intervall über Labyrinthe (SplitMix64, Strom STROM_BOOT, eigener Seed je Zelle). Rückgabe: Name -> [Punkt, unten, oben]."""
    x = np.asarray([v for v in lam50 if v is not None and v == v], float)
    n = len(x)
    nr = C.TABELLE_ZELLEN.index((R, p))
    idx = rng.ganzzahl(1817 + nr, C.STROM_BOOT, np.arange(C.TABELLE_BOOT)[:, None], np.arange(n)[None, :], n)
    out = {}
    for name, (hoch, tief) in {"p90_durch_p10": (90, 10), "p75_durch_p25": (75, 25)}.items():
        punkt = np.percentile(x, hoch) / max(np.percentile(x, tief), 1e-12)
        b = np.percentile(x[idx], [tief, hoch], axis=1)
        r = b[1] / np.maximum(b[0], 1e-12)
        out[name] = [float(punkt), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]
    return out


def auswerte_zelle(rows, hullen, zelle_nr: int, gamma1: bool = True) -> dict:
    """Aus den Datensätzen (kennzahlen_labyrinth) und den Hüllen die Zahlen einer Zelle der Vorrechnung."""
    konf = [r for r in rows if r["f"]]
    nE = np.array([r["nE"] for r in rows])
    nEu = np.array([r["nEu"] for r in rows])
    out = dict(n=len(rows), konflikt=len(konf), unvermeidbar=int(sum(r["Dmin"] > 1e-6 for r in rows)),
               ecken_median=float(np.median(nE)), ecken_p10=float(np.percentile(nE, 10)), ecken_p90=float(np.percentile(nE, 90)), ecken_min=int(nE.min()), ecken_max=int(nE.max()),
               unterscheidbar_median=float(np.median(nEu)), zeit_huelle=_q([r["t_huelle"] for r in rows], (50, 90, 100)),
               zustaende_median=float(np.median([r["S"] for r in rows])), ende_diff_max=float(max(r["ende_diff"] for r in rows)))
    if not konf:
        return out
    keys = [str(f) for f in C.F_WERTE]
    trifft, bis5, ueber20, vor_unter, m80, p120, eine, beide, nah, vor_nah, gl_r, gl_v, gl_b, unz = ([] for _ in range(14))
    verl_alle, verschoben_m, verschoben_p, dj_m, dj_p, dgb = [], [], [], [], [], []
    nz_alle, lp_abw, lp_d_abw = [], [], []
    bm_verlust, bp_gewinn = [], []
    for r in konf:
        ds = [r["f"][k] for k in keys]
        sc = np.array([(C.ZIEL_ERTRAG - d["Jb"]) if gamma1 else r["spanne"] for d in ds])
        v = np.array([d["Jb"] - d["Jc"] for d in ds])
        rel = v / sc
        b = np.array([d["b"] for d in ds])
        trifft.append((rel <= C.TREFFER_ERTRAG).astype(float))
        bis5.append((rel <= 0.05).astype(float))
        ueber20.append((rel > 0.2).astype(float))
        vor_unter.append(np.array([d["Dc"] < (1 - C.TOL_GRENZE) * d["b"] for d in ds], float))
        a = np.array([d["m20"]["D"] > (1 + C.TOL_GRENZE) * d["b"] for d in ds], float)
        c = np.array([d["p20"]["D"] < (1 - C.TOL_GRENZE) * d["b"] for d in ds], float)
        m80.append(a)
        p120.append(c)
        eine.append(np.maximum(a, c))
        beide.append(a * c)
        nah.append(np.array([min(abs(d["Dc"] - d["b"]), abs(d["Dr"] - d["b"])) <= C.TOL_GRENZE * d["b"] for d in ds], float))
        vor_nah.append(np.array([d["Dc"] >= (1 - C.TOL_GRENZE) * d["b"] for d in ds], float))
        sr = np.array([d["m20"]["idx"] == d["k"] + 1 for d in ds], float)
        sv = np.array([d["p20"]["idx"] == d["k"] for d in ds], float)
        gl_r.append(sr)
        gl_v.append(sv)
        gl_b.append(sr * sv)
        unz.append(np.array([d["bm20"] != d["bm20"] for d in ds], float))
        verl_alle.extend(v.tolist())
        verschoben_m.extend(abs(d["m20"]["idx"] - (d["k"] + 1)) for d in ds)
        verschoben_p.extend(abs(d["p20"]["idx"] - d["k"]) for d in ds)
        dj_m.extend(((d["m20"]["J"] - d["Jb"]) / s_ * 100 for d, s_ in zip(ds, sc)))
        dj_p.extend(((d["p20"]["J"] - d["Jb"]) / s_ * 100 for d, s_ in zip(ds, sc)))
        nz_alle.extend(d["nzuf"] for d in ds)
        lp_abw.extend(abs(d["LP_Jb"] - d["Jb"]) for d in ds)
        lp_d_abw.extend(abs(d["LP_D"] - d["b"]) for d in ds)
        bm_verlust.extend(((d["Jb"] - d["bm20"]) / s_ * 100 for d, s_ in zip(ds, sc) if d["bm20"] == d["bm20"]))
        bp_gewinn.extend(((d["bp20"] - d["Jb"]) / s_ * 100 for d, s_ in zip(ds, sc)))
    vl = np.array(verl_alle)
    nz = np.array(nz_alle)
    out.update(paare=int(len(vl)),
               trifft=ci(trifft, zelle_nr), bis5=ci(bis5, zelle_nr), ueber20=ci(ueber20, zelle_nr), vorsichtig_unter_b=ci(vor_unter, zelle_nr),
               m80=ci(m80, zelle_nr), p120=ci(p120, zelle_nr), eine=ci(eine, zelle_nr), beide=ci(beide, zelle_nr),
               nachbar_nah=ci(nah, zelle_nr), vorsichtig_nah=ci(vor_nah, zelle_nr), gleiche_riskante=ci(gl_r, zelle_nr), gleiche_vorsichtige=ci(gl_v, zelle_nr),
               beide_gleich=ci(gl_b, zelle_nr), unzulaessig_08b=ci(unz, zelle_nr),
               verlust_median=float(np.median(vl)), verlust_p90=float(np.percentile(vl, 90)),
               verschoben_m_mittel=float(np.mean(verschoben_m)), verschoben_m_max=int(max(verschoben_m)),
               verschoben_p_mittel=float(np.mean(verschoben_p)), verschoben_p_max=int(max(verschoben_p)),
               dj_m_median_betrag=float(np.median(np.abs(dj_m))), dj_p_median_betrag=float(np.median(np.abs(dj_p))),
               zufall=dict(null=float(np.mean(nz == 0)), eins=float(np.mean(nz == 1)), zwei=float(np.mean(nz == 2)), mehr=float(np.mean(nz > 2))),
               lp_gegen_huelle_max=float(max(lp_abw)), lp_gefahr_gegen_b_max=float(max(lp_d_abw)),
               falsche_grenze=dict(klein_verlust_median=float(np.median(bm_verlust)) if bm_verlust else None,
                                   klein_verlust_p90=float(np.percentile(bm_verlust, 90)) if bm_verlust else None,
                                   gross_gewinn_median=float(np.median(bp_gewinn)), gross_gewinn_p90=float(np.percentile(bp_gewinn, 90))))
    nach_f = {}
    for k in keys:
        pf = [r["f"][k] for r in konf]
        sc = np.array([(C.ZIEL_ERTRAG - d["Jb"]) if gamma1 else r["spanne"] for r, d in zip(konf, pf)])
        v = np.array([d["Jb"] - d["Jc"] for d in pf])
        nach_f[k] = dict(trifft=float(np.mean(v / sc <= C.TREFFER_ERTRAG)), verlust_median=float(np.median(v)), verlust_p90=float(np.percentile(v, 90)),
                         m80=float(np.mean([d["m20"]["D"] > (1 + C.TOL_GRENZE) * d["b"] for d in pf])),
                         p120=float(np.mean([d["p20"]["D"] < (1 - C.TOL_GRENZE) * d["b"] for d in pf])))
    out["nach_f"] = nach_f
    lam50 = [r["lam50"] for r in konf]
    out["lam50"] = lam50
    l10, l50, l90 = _q(lam50)
    out["lam50_p10_median_p90"] = [l10, l50, l90]
    out["lam50_p90_durch_p10"] = float(l90 / max(l10, 1e-12))
    rat = [r["f"]["0.1"]["lam"] / max(r["f"]["0.9"]["lam"], 1e-12) for r in konf]
    out["lam_f1_durch_f9"] = _q(rat)
    gem = {}
    for bs in C.B_ABSOLUT:
        xs = [(i, r) for i, r in enumerate(rows) if str(bs) in r["babs"]]
        if len(xs) < 5:
            continue
        lam = np.array([r["babs"][str(bs)]["lam"] for _, r in xs])
        lmed = float(np.median(lam))
        Dm = np.array([hullen[i][waehle(hullen[i], lmed)][0] for i, _ in xs])
        gem[str(bs)] = dict(n=len(xs), lam_p10_median_p90=_q(lam), lam_median=lmed, d_durch_b_p10_median_p90=_q(Dm / bs),
                            ueber_b=float(np.mean(Dm > bs + 1e-9)), unter_08b=float(np.mean(Dm < 0.8 * bs)),
                            d_durch_b=[float(x) for x in (Dm / bs)])
    out["gemeinsames_gewicht"] = gem
    return out
