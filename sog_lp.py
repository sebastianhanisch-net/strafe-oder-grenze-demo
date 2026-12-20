"""Gefahr als Nebenbedingung gegen Strafterm (Stück 7: Strafe oder Grenze): LP über Zustands-Aktions-Häufigkeiten (HiGHS), Hülle der Strafpolitiken.

Ausgangspunkt ist die Kern-Erweiterung `kern_erweiterung_stueck7.py` der Planung (Kern `sog_rng/welt/loeser` als wortgleiche Kopie, hier unverändert benutzt). Gegenüber der
gemessenen Erweiterung gelten drei Änderungen, jeweils aus der unabhängigen Planprüfung (PRUEFUNG-plan-06-07, Befunde 7-3 und 7-5):
  * Jeder LP-Aufruf wird auf den Status geprüft. Status 4 („unbekannt“, gemessen bei 0,09 % der Aufrufe, Ursache Presolve) fällt zurück: ohne Presolve, dann Innere Punkte.
    Scheitert auch das, meldet `lp_grenze` `NichtBerechenbar`, nie „unzulässig“ (unzulässig heißt nur: Status 2 und b < D_min). `lp_enden` fällt auf die Strafpolitik
    (λ = 1e6 bzw. 1e-7) zurück statt abzustürzen.
  * Ein Zustand zählt nur dann als „zufällig entschieden“, wenn er mehr als 1e-6 erwartete Besuche hat (Schwellenrauschen der Basislösung ausgenommen).
  * Das MILP (beste feste Politik) steht nicht in der App, sondern in `tools/sog_tabellen.py`.

Vehikel: Welt des Kerns, Gefahrzellen NICHT absorbierend, Ertrag ohne Abzinsung (γ = 1; −1 je Schritt, Ziel +10, netto +9, also J = 10 − erwartete Schritte), Gefahr D = erwartete
Zahl der Betretungen von Gefahrzellen bis zum Ziel (auch durch Rutschen).

  lp_grenze        max J unter D <= b, zweistufig aufgelöst: Stufe 1 liefert J_b und λ* (= Steigung dJ/db, aus der dualen Variablen der Gefahrzeile); Stufe 2 löst ein
                   gestörtes Ziel über demselben Polytop (winzige Zufallskosten aus dem Zufallsstrom STROM_LP) und liefert damit eine Ecke (höchstens ein zufällig
                   entschiedener Zustand). Geprüft wird auf (Gefahr, Ertrag) mit Toleranz, nie auf die Politik.
  strafe_politik   beste deterministische Politik für Belohnung − λ · Gefahr (Politik-Iteration ab eigentlicher Politik)
  huelle           alle Ecken der oberen konkaven Hülle der Punkte (D, J) deterministischer Politiken = alles, was ein Strafgewicht erreichen kann
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

from dataclasses import replace  # noqa: E402

import numpy as np  # noqa: E402
from scipy.optimize import linprog  # noqa: E402
from scipy.sparse import csr_matrix  # noqa: E402

import sog_loeser as L  # noqa: E402
import sog_rng as rng  # noqa: E402
import sog_welt as W  # noqa: E402

STROM_LP = 30            # eigener Zufallsstrom für die winzigen Zufallskosten (Stufe 2); im Kern nicht vergeben (Kern: 1, 2, 3, 10 bis 14, 20)
TOL_J = 1e-8             # relative Toleranz für J (rechtes Ende der Kurve)
EPS = 1e-6               # Gewicht der Störung (Gefahr und Zufallskosten) in Stufe 2: ändert J um höchstens EPS · (Zahl der Schritte)
ZUFALL_BESUCHE = 1e-6    # ein Zustand gilt als zufällig entschieden nur bei mehr erwarteten Besuchen als dies ...
ZUFALL_GRENZE = 1 - 1e-4  # ... und höchster Aktionswahrscheinlichkeit unter dieser Grenze
BEL = W.Belohnung(schritt=-1.0, ziel=10.0, gamma=1.0)


class NichtBerechenbar(Exception):
    """Der LP-Löser liefert (auch nach dem Rückfall ohne Presolve und mit Inneren Punkten) kein Ergebnis. Das ist ein Versagen des Lösers, keine Eigenschaft der Aufgabe."""


class Aufgabe:
    """Die Aufgabe aus einer Welt des Kerns (Gefahr nicht absorbierend)."""

    def __init__(self, welt: W.Welt, gamma: float = 1.0):
        self.welt = welt
        self.gamma = float(gamma)
        self.bel = W.Belohnung(schritt=-1.0, ziel=10.0, gamma=self.gamma)
        S = welt.n
        self.S = S
        self.r = self.bel.erwartet(welt)                             # (S, 4) erwarteter Ertrag je gewählter Aktion
        self.d = welt.erwartet(welt.betreten(welt.gefahr))           # (S, 4) erwartete Gefahr-Betretungen je gewählter Aktion
        self.P = welt.P
        self.nn = np.flatnonzero(~welt.endzustand)
        n = len(self.nn)
        self.n = n
        pos = {int(s): i for i, s in enumerate(self.nn)}
        self.mu0 = np.zeros(n)
        self.mu0[pos[welt.start]] = 1.0
        Pnn = welt.P[self.nn][:, :, self.nn]                          # [j, a, i]
        A = -self.gamma * Pnn.transpose(2, 0, 1).reshape(n, 4 * n)    # Spalte 4 j + a
        for j in range(n):
            A[j, 4 * j:4 * j + 4] += 1.0
        self.A_eq = csr_matrix(A)
        self.rv = self.r[self.nn].reshape(-1)
        self.dv = self.d[self.nn].reshape(-1)
        self._a0 = None

    # ---- exakte Auswertung ------------------------------------------------------------------------------------------------------------
    def bewerte(self, pi):
        """(J, D, Besuche x (S,)) einer stationären Politik pi ((S,) int oder (S, 4) Wahrscheinlichkeiten); None, wenn uneigentlich."""
        pm = L._politik_matrix(pi, self.S)
        Ppi = np.einsum("sa,sat->st", pm, self.P)
        nn = self.nn
        M = np.eye(self.n) - self.gamma * Ppi[np.ix_(nn, nn)].T
        try:
            xn = np.linalg.solve(M, self.mu0)
        except np.linalg.LinAlgError:
            return None
        if not np.all(np.isfinite(xn)) or xn.min() < -1e-7 or xn.sum() > 1e7:
            return None
        rpi = (pm * self.r).sum(axis=1)[nn]
        dpi = (pm * self.d).sum(axis=1)[nn]
        x = np.zeros(self.S)
        x[nn] = xn
        return float(xn @ rpi), float(xn @ dpi), x

    def frei(self):
        """Eine eigentliche, ertragsoptimale Politik (Start der Politik-Iteration)."""
        if self._a0 is None:
            self._a0 = L.politik_iteration(self.welt, self.bel).pi.copy()
        return self._a0


# ---- Strafterm: deterministische Optimalpolitik für Belohnung − λ · Gefahr ------------------------------------------------------------------
def strafe_politik(A: Aufgabe, lam: float, a0=None, tol: float = 1e-9):
    """Beste deterministische Politik für r − lam d (kürzester Pfad): Politik-Iteration ab eigentlicher Politik; Gleichstand: bisherige Aktion bleibt
    (Verbesserung nur über tol · max(1, lam)). Rückgabe (Aktionsvektor (S,), J, D)."""
    c = A.r - lam * A.d
    tol = tol * max(1.0, lam)
    S, g, nn = A.S, A.welt.ziel, A.nn
    ar = np.arange(S)
    a = (A.frei() if a0 is None else np.array(a0)).copy()
    for _ in range(2000):
        Ppi = A.P[ar, a]
        cpi = c[ar, a]
        v = np.zeros(S)
        v[nn] = np.linalg.solve(np.eye(A.n) - A.gamma * Ppi[np.ix_(nn, nn)], cpi[nn])
        Q = c + A.gamma * (A.P @ v)
        besser = Q > Q[ar, a][:, None] + tol
        neu = np.where(besser.any(axis=1), np.argmax(np.where(besser, Q, -np.inf), axis=1), a)
        neu[g] = a[g]
        if np.array_equal(neu, a):
            break
        a = neu
    ev = A.bewerte(a)
    return a, ev[0], ev[1]


# ---- LP ---------------------------------------------------------------------------------------------------------------------------------
HIGHS = dict(primal_feasibility_tolerance=1e-9, dual_feasibility_tolerance=1e-9)

# Zähler: wie oft HiGHS mit den Voreinstellungen scheiterte (Plattformrisiko); in der App-Diagnose sichtbar
RUECKFALL = dict(aufrufe=0, ohne_presolve=0, innere_punkte=0, gescheitert=0, strafe=0, stufe2_ausgefallen=0)


def _lp(A: Aufgabe, c, ub_rows=None, ub_rhs=None):
    """HiGHS-LP über Zustands-Aktions-Häufigkeiten mit Statusprüfung. Rückfall 1: ohne Presolve; Rückfall 2: Innere-Punkte-Verfahren ohne Presolve.
    Status 0 = gelöst, 2 = unzulässig (gewollt, wenn b < D_min), alles andere = kein Ergebnis."""
    RUECKFALL["aufrufe"] += 1
    res = linprog(c, A_ub=ub_rows, b_ub=ub_rhs, A_eq=A.A_eq, b_eq=A.mu0, bounds=(0, None), method="highs", options=HIGHS)
    if res.status != 0:
        RUECKFALL["ohne_presolve"] += 1
        res = linprog(c, A_ub=ub_rows, b_ub=ub_rhs, A_eq=A.A_eq, b_eq=A.mu0, bounds=(0, None), method="highs", options=dict(HIGHS, presolve=False))
    if res.status not in (0, 2):
        RUECKFALL["innere_punkte"] += 1
        res = linprog(c, A_ub=ub_rows, b_ub=ub_rhs, A_eq=A.A_eq, b_eq=A.mu0, bounds=(0, None), method="highs-ipm", options=dict(presolve=False))
    if res.status not in (0, 2):
        RUECKFALL["gescheitert"] += 1
    return res


def lp_enden(A: Aufgabe):
    """(D_min, J bei D_min, D_frei, J_max): linkes Ende (kleinste Gefahr, dann größter Ertrag), rechtes Ende (größter Ertrag, dann kleinste Gefahr).
    Scheitert der LP-Löser, gilt die Strafpolitik bei λ = 1e6 (links) bzw. 1e-7 (rechts); `lp_enden` stürzt nie ab."""
    r1 = _lp(A, A.dv)
    if r1.status == 0:
        dmin = max(r1.fun, 0.0)
        r1b = _lp(A, -A.rv, A.dv[None, :], [dmin + 1e-9])
        j_links = -r1b.fun if r1b.status == 0 else float(A.rv @ r1.x)
    else:
        RUECKFALL["strafe"] += 1
        _, j_links, dmin = strafe_politik(A, 1e6)
    r2 = _lp(A, -A.rv)
    if r2.status == 0:
        jmax = -r2.fun
        r2b = _lp(A, A.dv, -A.rv[None, :], [-(jmax - TOL_J * max(1.0, abs(jmax)))])
        dfrei = r2b.fun if r2b.status == 0 else float(A.dv @ r2.x)
    else:
        RUECKFALL["strafe"] += 1
        _, jmax, dfrei = strafe_politik(A, 1e-7)
    return float(dmin), float(j_links), float(dfrei), float(jmax)


def pi_aus_x(A: Aufgabe, x):
    """Politik (S, 4) aus Häufigkeiten; unbesuchte Zustände: eine eigentliche Politik. Rückgabe (pi, besucht (S,) bool, Liste der zufällig entschiedenen Zustände).
    Zufällig entschieden: mehr als ZUFALL_BESUCHE erwartete Besuche und höchste Aktionswahrscheinlichkeit unter ZUFALL_GRENZE."""
    X = x.reshape(A.n, 4)
    tot = X.sum(axis=1)
    pi = np.zeros((A.S, 4))
    pi[np.arange(A.S), A.frei()] = 1.0          # unbesuchte Zustände: eine eigentliche Politik (nie eine Falle durch winzige Restwahrscheinlichkeiten)
    besucht = np.zeros(A.S, dtype=bool)
    zufall = []
    for i, s in enumerate(A.nn):
        if tot[i] > 1e-9:
            pi[s] = X[i] / tot[i]
            besucht[s] = True
            if tot[i] > ZUFALL_BESUCHE and pi[s].max() < ZUFALL_GRENZE:
                zufall.append(int(s))
    return pi, besucht, zufall


def lp_grenze(A: Aufgabe, b: float, seed: int = 0, stufen: int = 3, dmin=None):
    """max J unter D <= b. Rückgabe dict(Jb, lam, J, D, pi, besucht, zufall, x), oder None, wenn b < D_min (unzulässig); `NichtBerechenbar`, wenn der Löser versagt.
    stufen = 1: reine LP-Lösung (HiGHS-Wahl); 2: gestörtes Ziel mit EPS · Gefahr (Ecke); 3 (Standard): zusätzlich Zufallskosten aus STROM_LP (Zufalls-Seed `seed`)."""
    res = _lp(A, -A.rv, A.dv[None, :], [b])
    if res.status == 2:
        if dmin is None:
            dmin = lp_enden(A)[0]
        if b < dmin - 1e-9:
            return None
        raise NichtBerechenbar("LP meldet „unzulässig“, obwohl b nicht unter D_min liegt")
    if res.status != 0:
        raise NichtBerechenbar(f"LP-Löser ohne Ergebnis (Status {res.status}: {res.message})")
    jb = -res.fun
    lam = max(0.0, -float(res.ineqlin.marginals[0]))
    x = res.x
    if stufen >= 2:
        # Stufe 2: gestörtes Ziel  max r x − EPS (d x + u x)  über demselben Polytop {Fluss, d x <= b}: das Optimum ist eine Ecke dieses Polytops (also höchstens ein
        # zufällig entschiedener Zustand), eindeutig bis auf Gleichstände unterhalb von EPS; kleinste Gefahr bei Gleichstand im Ertrag, dann der Zufallsstrom.
        u = rng.uniform(seed, STROM_LP, 0, np.arange(4 * A.n)) if stufen >= 3 else 0.0
        res2 = _lp(A, -A.rv + EPS * (A.dv + u), A.dv[None, :], [b])
        if res2.status == 0:
            x = res2.x
        else:
            RUECKFALL["stufe2_ausgefallen"] += 1
    pi, besucht, zufall = pi_aus_x(A, x)
    ev = A.bewerte(pi)
    J, D = (ev[0], ev[1]) if ev is not None else (float(A.rv @ x), float(A.dv @ x))
    return dict(Jb=float(jb), lam=lam, J=J, D=D, pi=pi, besucht=besucht, zufall=zufall, x=x)


# ---- Hülle ------------------------------------------------------------------------------------------------------------------------------
def _obere_huelle(punkte):
    """Obere konkave Hülle (D aufsteigend, J streng wachsend) aus Punkten (D, J, a); Punkte mit D, J innerhalb 1e-6 gelten als gleich."""
    pts = sorted(punkte, key=lambda t: (t[0], -t[1]))
    bereinigt = []
    for p in pts:
        if bereinigt and (abs(p[0] - bereinigt[-1][0]) < 1e-9 or (abs(p[0] - bereinigt[-1][0]) < 1e-6 and abs(p[1] - bereinigt[-1][1]) < 1e-6)):
            if p[1] > bereinigt[-1][1] + 1e-9:
                bereinigt[-1] = p
            continue
        if bereinigt and p[1] <= bereinigt[-1][1] + 1e-9:
            continue
        bereinigt.append(p)
    hull = []
    for p in bereinigt:
        while len(hull) >= 2:
            (d1, j1, _), (d2, j2, _) = hull[-2], hull[-1]
            if (j2 - j1) * (p[0] - d1) <= (p[1] - j1) * (d2 - d1) + 1e-9 * abs(p[0] - d1):   # Mittelpunkt liegt nicht über der Sehne
                hull.pop()
            else:
                break
        hull.append(p)
    return hull


def huelle(A: Aufgabe, luecke: float = 1e-7):
    """Alle Ecken der oberen konkaven Hülle der Punkte (D, J) deterministischer Politiken: Liste (D, J, Aktionsvektor), D aufsteigend.
    Rekursive Suche: Strafpolitik beim Gewicht der Sehne zweier Ecken; liegt sie um mehr als `luecke` über der Sehne, ist sie eine neue Ecke.
    Die Zahl der Ecken ist eine Untergrenze und hängt von dieser Sehnenlücke ab (Standard 1e-7 wie in der Messung). Ecken mit D < 1e-3 am linken Ende sind nicht aufgelöst."""
    al, jl, dl = strafe_politik(A, 1e6)       # linkes Ende: kleinste Gefahr (Gewicht sehr groß), bei Gleichstand größter Ertrag
    ar_, jr, dr = strafe_politik(A, 1e-7)     # rechtes Ende: größter Ertrag, bei Gleichstand kleinste Gefahr
    links, rechts = (dl, jl, al), (dr, jr, ar_)
    gefunden = [links, rechts]

    def rec(P1, P2, tiefe=0):
        if tiefe > 60 or P2[0] - P1[0] < 1e-9:
            return
        lam = (P2[1] - P1[1]) / (P2[0] - P1[0])
        if lam <= 0:
            return
        a, j, d = strafe_politik(A, lam)
        ueber = j - lam * d - (P1[1] - lam * P1[0])
        if ueber > luecke:
            P = (d, j, a)
            gefunden.append(P)
            rec(P1, P, tiefe + 1)
            rec(P, P2, tiefe + 1)

    if rechts[0] - links[0] > 1e-9 and rechts[1] > links[1] - 1e-9:
        rec(links, rechts)
    return _obere_huelle(gefunden)


def unterscheidbare_ecken(H, dmin_abstand: float = 0.01):
    """Zahl der Ecken, wenn aufeinanderfolgende Ecken mit Abstand in D unter `dmin_abstand` (Standard: ein Hundertstel einer Betretung) als eine zählen
    (für eine Achse, auf der man sie noch trennen kann). Rückgabe (Zahl, Liste der Indizes der gezählten Ecken)."""
    idx = [0]
    for k in range(1, len(H)):
        if H[k][0] - H[idx[-1]][0] >= dmin_abstand:
            idx.append(k)
    return len(idx), idx


def jb_aus_huelle(H, b: float):
    """(J_b, λ*, Index der vorsichtigen Ecke) aus der Hülle: linear zwischen den Ecken; λ* = Steigung der Sehne (rechts der letzten Ecke: 0, links der ersten: inf)."""
    D = np.array([h[0] for h in H])
    J = np.array([h[1] for h in H])
    if b >= D[-1]:
        return float(J[-1]), 0.0, len(H) - 1
    if b < D[0]:
        return float("nan"), float("inf"), -1
    k = int(np.searchsorted(D, b + 1e-12, side="right") - 1)
    lam = (J[k + 1] - J[k]) / (D[k + 1] - D[k])
    return float(J[k] + lam * (b - D[k])), float(lam), k


def sehnensteigungen(H):
    """Steigungen s_k der Sehnen zwischen Ecke k und k+1 (fallend, wegen Konkavität)."""
    return [(H[k + 1][1] - H[k][1]) / (H[k + 1][0] - H[k][0]) for k in range(len(H) - 1)]


# ---- Welten ------------------------------------------------------------------------------------------------------------------------------
def neue_aufgabe(R: int, seed: int, p: float, gefahr_anteil: float = 0.10, gefahr_seed=None, offen: bool = False, gamma: float = 1.0):
    """Welt des Kerns mit nicht absorbierender Gefahr. offen=False: die Gefahr darf unvermeidbar sein (D_min > 0 möglich)."""
    w = W.neue_welt(R, seed=seed, p=p, gefahr_anteil=gefahr_anteil, gefahr_seed=(seed + 10000 if gefahr_seed is None else gefahr_seed),
                    gefahr_absorbierend=False, gefahr_offen=offen)
    return Aufgabe(w, gamma)


# Das Handbeispiel (3 × 5, p = 0): zwei Wege, ein kurzer mit einer Gefahrzelle und ein sicherer Umweg
HAND_REGALE = ((0, 0), (0, 1), (0, 2), (1, 3))
HAND_GEFAHR = (2, 1)


def hand_aufgabe() -> Aufgabe:
    """Raster 3 × 5, Regale (0,0) (0,1) (0,2) (1,3), Gefahrzelle (2,1), p = 0; Zeile 0 oben, Start (2,0) unten links, Ziel (0,4) oben rechts (11 freie Zellen)."""
    wand = np.zeros((3, 5), dtype=bool)
    for z in HAND_REGALE:
        wand[z] = True
    w0 = W.baue_welt(wand, p=0.0, gefahr_anteil=0.0, gefahr_absorbierend=False)
    maske = np.array([z == HAND_GEFAHR for z in w0.zellen])
    return Aufgabe(replace(w0, gefahr=maske))
