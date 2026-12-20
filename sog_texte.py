"""Kleine Formatierhelfer für Texte und Tabellen (App und README-Tests benutzen dieselben)."""
import sog_constants as C
import sog_tabelle as T
from sog_evaluation import gewicht_text, streuung_intervall, zahl


def anteil(t, nachkomma: int = 0, mit_intervall: bool = True) -> str:
    """[Punkt, unten, oben] (Anteile 0..1) als „64 % [60; 69]“."""
    s = f"{zahl(100 * t[0], nachkomma)} %"
    if mit_intervall:
        s += f" [{zahl(100 * t[1], nachkomma)}; {zahl(100 * t[2], nachkomma)}]"
    return s


def p_text(p: float) -> str:
    return zahl(p, 1)


def raster_text(R: int) -> str:
    return f"{R} × {R}"


def zelle_text(R: int, p: float) -> str:
    return f"{raster_text(R)}, p = {p_text(p)}"


def spanne(werte, nachkomma: int = 1) -> str:
    """[p10, Median, p90] als „0,43 / 1,00 / 4,3“."""
    return " / ".join(zahl(w, nachkomma) for w in werte)


def abweichung_anteil(d_durch_b, toleranz: float = 0.2) -> float:
    """Anteil der Labyrinthe, in denen die Gefahr (als Vielfaches der Grenze) mehr als `toleranz` von 1 abweicht."""
    return float(sum(1 for x in d_durch_b if abs(x - 1.0) > toleranz) / len(d_durch_b))


UEBERBLICK_SPALTEN = ("Zelle", "mit Zielkonflikt", "Ecken (mindestens): Median (p10–p90)", "unterscheidbare Ecken: Median", "trifft", "0,8 · λ* verletzt", "1,2 · λ* zu vorsichtig", "eines von beiden")


def zeilen_ueberblick() -> list:
    """Eine Zeile je Zelle der Vorrechnung (mit Zielkonflikt in mindestens einem Labyrinth): dieselben Zeilen stehen in der App (Expander) und in der README."""
    zeilen = []
    for name, zz in T.alle_zellen():
        if zz["konflikt"] == 0:
            continue
        zeilen.append(dict(zip(UEBERBLICK_SPALTEN, (
            name, f"{zz['konflikt']} von {zz['n']}", f"{zahl(zz['ecken_median'], 1)} ({zahl(zz['ecken_p10'], 0)}–{zahl(zz['ecken_p90'], 0)})", zahl(zz["unterscheidbar_median"], 1),
            anteil(zz["trifft"]), anteil(zz["m80"]), anteil(zz["p120"]), anteil(zz["eine"])))))
    return zeilen


def markdown_tabelle(zeilen: list) -> str:
    """Markdown-Tabelle aus Zeilen (Liste von dict mit gleichen Schlüsseln)."""
    kopf = list(zeilen[0])
    out = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    out += ["| " + " | ".join(str(z[k]) for k in kopf) + " |" for z in zeilen]
    return "\n".join(out)


def zeilen_mehrdeutig() -> list:
    zm = []
    for pk, v in T.lade()["mehrdeutig"]["ergebnis"].items():
        zm.append({"p": zahl(float(pk), 1), "Paare": v["paare"], "größte Abweichung (Gefahr, Ertrag)": f"{max(v['abweichung'].values()):.1e}".replace(".", ","),
                   "Politik verschieden (Simplex gegen Innere Punkte)": anteil([v["politik_verschieden"]["A-B"]], 0, False),
                   "Politik verschieden (zwei Zufalls-Seeds)": anteil([v["politik_verschieden"]["D-E"]], 0, False),
                   "genau ein Würfelzustand (Seed-Lösung)": anteil([v["genau_eins"]["D"]], 1, False)})
    return zm


def zeilen_milp() -> list:
    zl = []
    for v in T.lade()["milp"].values():
        if "festlegen" not in v:
            continue
        zl.append({"Zelle": zelle_text(v["R"], v["p"]), "Paare": v["mit_ergebnis"], "MILP-Zeit Median / p90 / max (s)": spanne(v["zeit"], 1),
                   "feste Politik schlechter als LP: Median (% der Schritte)": zahl(v["festlegen"]["median"], 2), "p90": zahl(v["festlegen"]["p90"], 1),
                   "mehr als 1 %": anteil([v["festlegen"]["ueber1"]], 1, False), "besser als jede Strafe (mehr als 1e-6 Schritte)": anteil([v["besser_als_strafe"]], 0, False),
                   "(mehr als 1e-3 Schritte)": anteil([v["besser_als_strafe_1e3"]], 0, False), "Vorteil: Median / p90 (% der Schritte)": spanne([v["gewicht"]["median"], v["gewicht"]["p90"]], 2)})
    return zl


def zeilen_zeiten() -> list:
    rz = []
    for R in C.R_WERTE:
        v = T.lade()["zeiten"][f"R{R}_p0.1"]
        rz.append({"Raster": raster_text(R), "Zustände": zahl(v["zustaende"], 0), "Aufgabe bauen": spanne(v["bau"], 1), "4 LP (Enden)": spanne(v["enden"], 1), "LP bei b": spanne(v["lp"], 1),
                   "eine Strafpolitik": spanne(v["strafe"], 1), "Hülle (alle Ecken)": spanne(v["huelle"], 0)})
    return rz


def faktor_text(t) -> str:
    """[Punkt, unten, oben] eines Verhältnisses als „14866 [7027; 48453]“ (ab 20 ohne, darunter mit einer Nachkommastelle)."""
    nk = 0 if t[0] >= 20 else 1
    return f"{zahl(t[0], nk)} [{zahl(t[1], nk)}; {zahl(t[2], nk)}]"


def zeilen_streuung() -> list:
    """Das zur Grenze passende Gewicht λ* je Zelle mit Rutschen: Streuung zwischen Labyrinthen (Grenze in der Mitte) und innerhalb eines Labyrinths (10 % gegen 90 % der Spanne).
    Die Verhältnisse sind Punktschätzungen mit 95-%-Bootstrap-Intervall über Labyrinthe."""
    z = []
    for R, p in C.TABELLE_ZELLEN:
        if p == 0.0:
            continue
        t = T.zelle(R, p)
        si = streuung_intervall(t["lam50"], R, p)
        z.append({"Zelle": zelle_text(R, p), "λ* bei 50 % der Spanne: p10 / Median / p90": spanne(t["lam50_p10_median_p90"], 3),
                  "p90 durch p10 (Punkt [Intervall])": faktor_text(si["p90_durch_p10"]), "p75 durch p25 (Punkt [Intervall])": faktor_text(si["p75_durch_p25"]),
                  "λ*(10 %) durch λ*(90 %): Median (p10–p90)": f"{zahl(t['lam_f1_durch_f9'][1], 0)} ({zahl(t['lam_f1_durch_f9'][0], 1)}–{zahl(t['lam_f1_durch_f9'][2], 0)})"})
    return z


def streuung_text(R: int, p: float) -> str:
    """Der Satz unter der Streuungsabbildung der App (Abschnitt 4) für die Zelle (R, p). Ohne Rutschen gibt es nur zwei Ecken und ein festes Gewicht je Labyrinth;
    mit Rutschen werden die Verhältnisse als Punktschätzung mit Intervall genannt."""
    t = T.zelle(R, p)
    l10, l50, l90 = t["lam50_p10_median_p90"]
    if p == 0.0:
        return (f"Ohne Rutschen hat die Kurve in diesen Labyrinthen höchstens {t['ecken_max']} Ecken (zwei Wege). Dann gibt es je Labyrinth **ein** passendes Gewicht, und es ändert sich nicht mit der Grenze "
                f"(λ*(10 % der Spanne) geteilt durch λ*(90 %) hat bei p10, Median und p90 den Wert {zahl(t['lam_f1_durch_f9'][1], 0)}). "
                f"Es ist ein Verhältnis zweier ganzer Zahlen: so viele Schritte mehr je vermiedener Gefahrzelle. Zwischen den Labyrinthen: Median {gewicht_text(l50)}, p10 {gewicht_text(l10)}, p90 {gewicht_text(l90)}. "
                "Die große Streuung zwischen den Labyrinthen und die Abhängigkeit von der Grenze zeigt erst die Rechnung mit Rutschen (p = 0,1 oder 0,2).")
    si = streuung_intervall(t["lam50"], R, p)
    return (f"Das Gewicht, das zur Grenze passt, ist von Labyrinth zu Labyrinth verschieden: Median {gewicht_text(l50)}, das Zehntel der kleinsten Werte liegt unter {gewicht_text(l10)}, das Zehntel der größten über {gewicht_text(l90)}. "
            f"Das Verhältnis p90 durch p10 ist {faktor_text(si['p90_durch_p10'])} (Punktschätzung mit 95-%-Intervall über Labyrinthe; sie hängt an den kleinsten Werten und ist unsicher), "
            f"das robustere Verhältnis p75 durch p25 ist {faktor_text(si['p75_durch_p25'])}. "
            f"Auch **innerhalb** eines Labyrinths ändert es sich mit der Grenze: λ* bei 10 % der Spanne geteilt durch λ* bei 90 % hat den Median {zahl(t['lam_f1_durch_f9'][1], 0)} "
            f"(p10 {zahl(t['lam_f1_durch_f9'][0], 1)}, p90 {zahl(t['lam_f1_durch_f9'][2], 0)}).")


def zeilen_gemeinsam() -> list:
    """Ein gemeinsames Gewicht (Median von λ*) für die feste Grenze b = 0,25: Gefahr als Vielfaches der Grenze."""
    z = []
    for R, p in C.TABELLE_ZELLEN:
        if p == 0.0:
            continue
        g = T.zelle(R, p)["gemeinsames_gewicht"]["0.25"]
        z.append({"Zelle": zelle_text(R, p), "Labyrinthe": g["n"], "gemeinsames Gewicht": zahl(g["lam_median"], 3), "Gefahr durch b: p10 / Median / p90": spanne(g["d_durch_b_p10_median_p90"], 2),
                  "mehr als 20 % von b entfernt": anteil([abweichung_anteil(g["d_durch_b"])], 0, False), "unter 0,8 · b": anteil([g["unter_08b"]], 0, False)})
    return z
