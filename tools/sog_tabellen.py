"""Erzeugt die Vorrechnung `sog_tabelle.json` mit den Funktionen der Demo (kein Zufallsgenerator außer dem SplitMix64 des Kerns).

Aufruf (im Demo-Ordner, ein Prozess; jeder Teil schreibt sofort in den Zwischenordner `tools/zwischen/`, ein abgebrochener Lauf setzt fort):

    tools/py tools/sog_tabellen.py zellen        # 12 Zellen (Raster 6, 8, 10, 12 mal Rutschen 0, 0,1, 0,2) und 5 Kontrollen, je 200 Labyrinthe (100 bei γ = 0,99)
    tools/py tools/sog_tabellen.py mehrdeutig    # fünf Lösungen derselben LP (10 × 10, 60 Labyrinthe)
    tools/py tools/sog_tabellen.py milp          # beste feste Politik (MILP, nicht live), 40 Labyrinthe
    tools/py tools/sog_tabellen.py milp_einsetzen  # die neu gerechnete MILP-Tabelle in sog_tabelle.json einsetzen
    tools/py tools/sog_tabellen.py zeiten        # Rechenzeiten dieser Maschine
    tools/py tools/sog_tabellen.py zusammen      # alles zu sog_tabelle.json

Labyrinth-Seed 1700 + m, Gefahr-Seed 17000 + m (m = 0 ... 199), Gefahrzellen 10 % (Kontrollen 5 und 25 %), nicht absorbierend, γ = 1, Rutschen `quer`.
Grenze b = D_min + f (D_frei − D_min), f = 0,1 ... 0,9; nur Labyrinthe mit Zielkonflikt (D_frei − D_min mindestens 0,02)."""
import os as _os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_k, "1")   # vor dem ersten numpy-Import

import json
import os
import platform
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HIER)
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import scipy  # noqa: E402
from scipy.optimize import Bounds, LinearConstraint, linprog, milp  # noqa: E402
from scipy.sparse import csr_matrix, hstack, identity, kron  # noqa: E402

import sog_constants as C  # noqa: E402
import sog_evaluation as E  # noqa: E402
import sog_lp as P  # noqa: E402

ZW = os.path.join(HIER, "zwischen")
ALLE_ZELLEN = [(f"R{R}_p{p}_haz{C.GEFAHR_ANTEIL}", R, p, C.GEFAHR_ANTEIL, 1.0, C.TABELLE_LABYRINTHE) for R, p in C.TABELLE_ZELLEN]
for _tag, _R, _p in C.KONTROLLEN:
    if _tag.startswith("haz"):
        ALLE_ZELLEN.append((f"R{_R}_p{_p}_{_tag}", _R, _p, float(_tag[3:]), 1.0, C.TABELLE_LABYRINTHE))
    else:
        ALLE_ZELLEN.append((f"R{_R}_p{_p}_haz{C.GEFAHR_ANTEIL}_{_tag}", _R, _p, C.GEFAHR_ANTEIL, float(_tag[1:]), 100))


def speichere(name, daten):
    os.makedirs(ZW, exist_ok=True)
    with open(os.path.join(ZW, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(daten, fh)


def lade(name):
    pfad = os.path.join(ZW, name + ".json")
    return json.load(open(pfad, encoding="utf-8")) if os.path.exists(pfad) else None


# ---- Zellen -----------------------------------------------------------------------------------------------------------------------------
def zelle_rechnen(nr, tag, R, p, haz, gamma, n):
    if lade("zelle_" + tag) is not None:
        print(tag, "schon vorhanden", flush=True)
        return
    t0 = time.time()
    rows, hullen = [], []
    for m in range(n):
        fall = E.fall_zufall(R, C.TABELLE_SEED0 + m, p, haz, gamma)
        rows.append(E.kennzahlen_labyrinth(fall, gamma1=gamma >= 1.0))
        hullen.append([(h[0], h[1], None) for h in fall.H])
    z = E.auswerte_zelle(rows, hullen, nr, gamma1=gamma >= 1.0)
    z.update(R=R, p=p, haz=haz, gamma=gamma, tag=tag, laufzeit=time.time() - t0)
    speichere("zelle_" + tag, z)
    print(f"{tag}: {z['konflikt']}/{z['n']} Konflikt, Ecken {z['ecken_median']}, {z['laufzeit']:.0f} s, Rückfälle {P.RUECKFALL}", flush=True)


def zellen(nur=None):
    for nr, (tag, R, p, haz, gamma, n) in enumerate(ALLE_ZELLEN):
        if nur and tag not in nur:
            continue
        zelle_rechnen(nr, tag, R, p, haz, gamma, n)
    speichere("rueckfall", P.RUECKFALL)


# ---- Mehrdeutigkeit -----------------------------------------------------------------------------------------------------------------------
def _stufe1(A, b, methode):
    res = linprog(-A.rv, A_ub=A.dv[None, :], b_ub=[b], A_eq=A.A_eq, b_eq=A.mu0, bounds=(0, None), method=methode)
    return res.x if res.status == 0 else None


def _politik_unterschied(A, x1, x2, schwelle=1e-4):
    p1, _, _ = P.pi_aus_x(A, x1)
    p2, _, _ = P.pi_aus_x(A, x2)
    v1 = x1.reshape(A.n, 4).sum(axis=1)
    v2 = x2.reshape(A.n, 4).sum(axis=1)
    m = (v1 >= schwelle) | (v2 >= schwelle)
    zs = A.nn[m]
    abw = np.abs(p1[zs] - p2[zs]).sum(axis=1) > 1e-4
    w = np.maximum(v1[m], v2[m])
    return bool(abw.any()), float((w * abw).sum() / w.sum())


def mehrdeutig(R=10, N=60, fs=(0.25, 0.5, 0.75)):
    erg = {}
    for p in C.P_WERTE:
        paare = {"A-B": [], "A-D": [], "D-E": []}
        dev = {k: 0.0 for k in paare}
        nzuf, n = [], 0
        for m in range(N):
            fall = E.fall_zufall(R, C.TABELLE_SEED0 + m, p)
            if not fall.konflikt:
                continue
            A = fall.A
            for f in fs:
                b = fall.dmin + f * (fall.dfrei - fall.dmin)
                xA, xB = _stufe1(A, b, "highs-ds"), _stufe1(A, b, "highs-ipm")
                xC = P.lp_grenze(A, b, 0, stufen=2, dmin=fall.dmin)["x"]
                rD = P.lp_grenze(A, b, C.TABELLE_SEED0 + m, stufen=3, dmin=fall.dmin)
                rE = P.lp_grenze(A, b, C.TABELLE_SEED0 + m + 5000, stufen=3, dmin=fall.dmin)
                if xA is None or xB is None:
                    continue
                n += 1
                nzuf.append([len(P.pi_aus_x(A, x)[2]) for x in (xA, xB, xC, rD["x"], rE["x"])])
                for key, (x1, x2) in {"A-B": (xA, xB), "A-D": (xA, rD["x"]), "D-E": (rD["x"], rE["x"])}.items():
                    u, w = _politik_unterschied(A, x1, x2)
                    paare[key].append((u, w))
                    dev[key] = max(dev[key], abs(float(A.rv @ x1) - float(A.rv @ x2)), abs(float(A.dv @ x1) - float(A.dv @ x2)))
        nz = np.array(nzuf)
        erg[str(p)] = dict(
            paare=n, abweichung=dev,
            politik_verschieden={k: float(np.mean([a for a, _ in v])) for k, v in paare.items() if v},
            gewichtet={k: float(np.mean([w for _, w in v])) for k, v in paare.items() if v},
            genau_eins={k: float(np.mean(nz[:, i] == 1)) for i, k in enumerate("ABCDE")},
            mehr_als_eins={k: float(np.mean(nz[:, i] > 1)) for i, k in enumerate("ABCDE")})
        print("mehrdeutig p", p, n, flush=True)
    speichere("mehrdeutig", dict(R=R, labyrinthe=N, f=list(fs), ergebnis=erg))


# ---- MILP (beste feste Politik, nicht live) ------------------------------------------------------------------------------------------------
def milp_det(A, b, jlow, zeitlimit=30.0, presolve=True):
    """Beste deterministische Politik mit D <= b (Big-M, eine Binärvariable je Zustand und Aktion). jlow: Ertrag einer zulässigen Politik (Schranke M = 10 − jlow für die erwarteten
    Schritte; γ = 1). Rückgabe dict(J, D, optimal, zeit) oder None.
    presolve=False schaltet die Presolve-Stufe von HiGHS aus: Sie liefert in seltenen Fällen eine Politik, die schlechter ist als eine bekannte zulässige (siehe milp_zelle)."""
    n = A.n
    nv = 4 * n
    M = 10.0 - jlow + 1e-6
    t0 = time.time()
    c = np.concatenate([-A.rv, np.zeros(nv)])
    Aeq = hstack([A.A_eq, csr_matrix((n, nv))]).tocsr()
    cons = [LinearConstraint(Aeq, A.mu0, A.mu0),
            LinearConstraint(csr_matrix(np.concatenate([A.dv, np.zeros(nv)])[None, :]), -np.inf, b + 1e-9),
            LinearConstraint(hstack([identity(nv), -M * identity(nv)]).tocsr(), -np.inf, 0.0),
            LinearConstraint(hstack([csr_matrix((n, nv)), kron(identity(n), np.ones((1, 4)))]).tocsr(), -np.inf, 1.0)]
    integrality = np.concatenate([np.zeros(nv), np.ones(nv)])
    ub = np.concatenate([np.full(nv, np.inf), np.ones(nv)])
    res = milp(c, constraints=cons, integrality=integrality, bounds=Bounds(np.zeros(2 * nv), ub), options=dict(time_limit=zeitlimit, mip_rel_gap=1e-9, presolve=presolve))
    zeit = time.time() - t0
    if res.x is None:
        return None
    x = res.x[:nv]
    return dict(J=float(A.rv @ x), D=float(A.dv @ x), optimal=(res.status == 0), zeit=zeit)


TOL_UNTER_ECKE = 1e-7


def milp_zelle(R, p, N=40, fs=(0.25, 0.5, 0.75)):
    tag = f"milp_R{R}_p{p}"
    zeilen = (lade(tag) or {}).get("zeilen", [])
    fertig = {z["m"] for z in zeilen}
    for m in range(N):
        if m in fertig:
            continue
        fall = E.fall_zufall(R, C.TABELLE_SEED0 + m, p)
        rec = dict(m=m, f={})
        if fall.konflikt:
            for f in fs:
                g = E.grenze_zu_f(fall, f)
                mi = milp_det(fall.A, g.b, g.vor[1])
                ohne = False
                if mi is None or mi["J"] < g.vor[1] - TOL_UNTER_ECKE:
                    # Die vorsichtige Ecke ist eine zulässige feste Politik; liegt das MILP darunter, ist das ein Fehler der Presolve-Stufe: noch einmal ohne Presolve.
                    mi2 = milp_det(fall.A, g.b, g.vor[1], presolve=False)
                    if mi2 is not None and (mi is None or mi2["J"] > mi["J"]):
                        mi, ohne = mi2, True
                rec["f"][str(f)] = dict(Jb=g.jb_huelle, Jc=g.vor[1], Jd=mi["J"] if mi else None, Dd=mi["D"] if mi else None, b=g.b,
                                        opt=mi["optimal"] if mi else None, t=mi["zeit"] if mi else None, ohne_presolve=ohne)
        zeilen.append(rec)
        speichere(tag, dict(R=R, p=p, labyrinthe=N, f=list(fs), zeilen=zeilen))
    paare = [d for z in zeilen for d in z["f"].values() if d["Jd"] is not None]
    alle = [d for z in zeilen for d in z["f"].values()]
    out = dict(R=R, p=p, labyrinthe=N, paare=len(alle), mit_ergebnis=len(paare), nicht_optimal=sum(1 for d in paare if not d["opt"]), ohne_presolve=sum(1 for d in paare if d.get("ohne_presolve")))
    if paare:
        t = np.array([d["t"] for d in paare])
        schr = np.array([10 - d["Jb"] for d in paare])
        festl = np.array([d["Jb"] - d["Jd"] for d in paare]) / schr * 100
        gew = np.array([d["Jd"] - d["Jc"] for d in paare]) / schr * 100
        out.update(zeit=[float(np.median(t)), float(np.percentile(t, 90)), float(t.max())],
                   besser_als_strafe=float(np.mean([(d["Jd"] - d["Jc"]) > 1e-6 for d in paare])),
                   besser_als_strafe_1e3=float(np.mean([(d["Jd"] - d["Jc"]) > 1e-3 for d in paare])),
                   festlegen=dict(median=float(np.median(festl)), p90=float(np.percentile(festl, 90)), ueber1=float(np.mean(festl > 1)), max=float(festl.max())),
                   gewicht=dict(median=float(np.median(gew)), p90=float(np.percentile(gew, 90)), ueber1=float(np.mean(gew > 1)), max=float(gew.max())),
                   d_einhaelt=float(np.mean([d["Dd"] <= d["b"] + 1e-5 for d in paare])),
                   j_ueber_ecke=float(np.mean([d["Jd"] >= d["Jc"] - 1e-6 for d in paare])),
                   unter_ecke=sorted(round(d["Jc"] - d["Jd"], 8) for d in paare if d["Jd"] < d["Jc"] - 1e-6))
        for f in fs:
            pf = [d for z in zeilen for k, d in z["f"].items() if k == str(f) and d["Jd"] is not None]
            if pf:
                sc = np.array([10 - d["Jb"] for d in pf])
                fe = np.array([d["Jb"] - d["Jd"] for d in pf]) / sc * 100
                out[f"f{f}"] = dict(n=len(pf), festlegen_ueber1=float(np.mean(fe > 1)))
    return out


def milp_alle():
    erg = {}
    for R, p in ((8, 0.1), (10, 0.0), (10, 0.1), (10, 0.2)):
        erg[f"R{R}_p{p}"] = milp_zelle(R, p)
        print("milp", R, p, erg[f"R{R}_p{p}"].get("zeit"), flush=True)
    speichere("milp", erg)


# ---- Rechenzeiten -------------------------------------------------------------------------------------------------------------------------
def _zeit(f):
    t0 = time.perf_counter()
    r = f()
    return (time.perf_counter() - t0) * 1000, r


def zeiten(N=15):
    erg = {}
    for p in (0.0, 0.1):
        for R in C.R_WERTE:
            T = {k: [] for k in ("bau", "enden", "lp", "strafe", "huelle")}
            nE, S = [], []
            for m in range(N):
                t, A = _zeit(lambda: P.neue_aufgabe(R, C.TABELLE_SEED0 + m, p, C.GEFAHR_ANTEIL, C.TABELLE_GEFAHR_SEED0 + m))
                T["bau"].append(t)
                S.append(A.n + 1)
                t, en = _zeit(lambda: P.lp_enden(A))
                T["enden"].append(t)
                b = en[0] + 0.5 * (en[2] - en[0])
                t, _ = _zeit(lambda: P.lp_grenze(A, b, 1))
                T["lp"].append(t)
                t, _ = _zeit(lambda: P.strafe_politik(A, 0.5))
                T["strafe"].append(t)
                t, H = _zeit(lambda: P.huelle(A))
                T["huelle"].append(t)
                nE.append(len(H))
            erg[f"R{R}_p{p}"] = dict(R=R, p=p, labyrinthe=N, zustaende=float(np.median(S)), ecken_median=float(np.median(nE)),
                                     **{k: [float(np.median(v)), float(np.percentile(v, 90)), float(np.max(v))] for k, v in T.items()})
    speichere("zeiten", erg)


def milp_einsetzen():
    """Setzt die neu gerechnete milp.json (Zwischenordner) in die vorhandene sog_tabelle.json ein; alles andere bleibt unverändert."""
    pfad = os.path.join(ROOT, C.TABELLE_DATEI)
    daten = json.load(open(pfad, encoding="utf-8"))
    neu = lade("milp")
    if neu is None:
        raise SystemExit("milp.json fehlt")
    daten["milp"] = neu
    with open(pfad, "w", encoding="utf-8") as fh:
        json.dump(daten, fh, separators=(",", ":"))
    print("MILP eingesetzt", sorted(neu))


# ---- Zusammenbau ------------------------------------------------------------------------------------------------------------------------
def zusammen():
    meta = dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__, system=platform.system(), blas_threads=os.environ.get("OMP_NUM_THREADS"),
                labyrinthe=C.TABELLE_LABYRINTHE, seed0=C.TABELLE_SEED0, gefahr_seed0=C.TABELLE_GEFAHR_SEED0, gefahr_anteil=C.GEFAHR_ANTEIL, bootstrap=C.TABELLE_BOOT,
                skript="tools/sog_tabellen.py", rueckfall=lade("rueckfall"))
    daten = dict(meta=meta, zellen={}, mehrdeutig=lade("mehrdeutig"), milp=lade("milp"), zeiten=lade("zeiten"))
    for tag, *_ in ALLE_ZELLEN:
        z = lade("zelle_" + tag)
        if z is None:
            raise SystemExit(f"Zelle {tag} fehlt")
        daten["zellen"][tag] = z
    with open(os.path.join(ROOT, C.TABELLE_DATEI), "w", encoding="utf-8") as fh:
        json.dump(daten, fh, separators=(",", ":"))
    print("geschrieben", os.path.join(ROOT, C.TABELLE_DATEI), os.path.getsize(os.path.join(ROOT, C.TABELLE_DATEI)), "Bytes")


if __name__ == "__main__":
    teil = sys.argv[1] if len(sys.argv) > 1 else ""
    if teil == "zellen":
        zellen(sys.argv[2:] or None)
    elif teil == "mehrdeutig":
        mehrdeutig()
    elif teil == "milp":
        milp_alle()
    elif teil == "milp_einsetzen":
        milp_einsetzen()
    elif teil == "zeiten":
        zeiten()
    elif teil == "zusammen":
        zusammen()
    else:
        raise SystemExit(__doc__)
