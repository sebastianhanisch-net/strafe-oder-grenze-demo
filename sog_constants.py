"""Konstanten: Regler-Grenzen, feste Annahmen, Presets und die Vorrechnung."""

# Vehikel (Kern: Lagerroboter im Labyrinth; Gefahrzellen nicht absorbierend, Ertrag ohne Abzinsung: J = 10 minus erwartete Schritte)
REGAL_ANTEIL = 0.22                 # Kern-Standard (Regale auf etwa 22 % der Zellen)
GEFAHR_ANTEIL = 0.10                # Gefahrzellen: 10 % der erreichbaren Zellen ohne Start und Ziel (Kontrollen in der Vorrechnung: 5 und 25 %)
GEFAHR_SEED_VERSATZ = 15300         # Gefahr-Seed = Zufalls-Seed + 15300: so reproduziert die App die Messung (Labyrinth 1700 + m, Gefahr 17000 + m)
ZIEL_ERTRAG = 10.0                  # J = ZIEL_ERTRAG - erwartete Schritte (Schritt -1, Ziel +10, netto +9)

# Regler
WELTEN = ("hand", "zufall")
WELT_NAMEN = {"hand": "Handbeispiel (3 × 5, zwei Wege)", "zufall": "Zufälliges Labyrinth"}
DEFAULT_WELT = 1
R_WERTE = (6, 8, 10, 12)            # Raster R × R; ab 12 mit Wartehinweis (Hülle bis etwa 2,4 s lokal)
DEFAULT_R = 10
R_WARTEHINWEIS = 12
P_WERTE = (0.0, 0.1, 0.2)           # Rutschen (quer)
DEFAULT_P = 0.1
F_WERTE = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)   # Grenze b als Anteil der Spanne [D_min, D_frei]
DEFAULT_F = 0.5
FAKTOREN = (0.01, 0.05, 0.2, 0.5, 0.8, 1.0, 1.2, 2.0, 5.0, 20.0, 100.0)   # Gewicht der Strafe als Vielfaches von λ*
DEFAULT_FAKTOR = 0.8
SEED_MAX, DEFAULT_SEED = 999999, 1746

# Schwellen der Urteile (Definitionen stehen im README)
KONFLIKT_MIN = 0.02                 # Zielkonflikt: D_frei - D_min mindestens so groß (erwartete Betretungen)
TREFFER_ERTRAG = 0.005              # „trifft“: Ertrag der vorsichtigen Ecke höchstens 0,5 % der Schritte unter J_b
TOL_GRENZE = 0.05                   # „verfehlt die Grenze“: Gefahr mehr als 5 % über oder unter b
UNTERSCHEIDBAR = 0.01               # Ecken, die weniger als so viele Betretungen auseinanderliegen, zählen als eine

# Die Vorrechnung (tools/sog_tabellen.py)
TABELLE_DATEI = "sog_tabelle.json"
TABELLE_LABYRINTHE = 200
TABELLE_SEED0 = 1700                # Labyrinth-Seeds 1700 bis 1899, Gefahr-Seeds 17000 + m
TABELLE_GEFAHR_SEED0 = 17000
TABELLE_BOOT = 1000                 # Bootstrap-Ziehungen über Labyrinthe
STROM_BOOT = 31                     # Zufallsstrom des Bootstraps (Kern: 1, 2, 3, 10 bis 14, 20; hier außerdem 30 für das LP, siehe sog_lp.py)
B_ABSOLUT = (0.1, 0.25, 0.5)        # feste Grenzen für „Ein Gewicht für alle?“
TABELLE_ZELLEN = tuple((R, p) for R in R_WERTE for p in P_WERTE)    # Gefahr 10 %, γ = 1
KONTROLLEN = (("haz0.05", 10, 0.0), ("haz0.05", 10, 0.1), ("haz0.25", 10, 0.0), ("haz0.25", 10, 0.1), ("g0.99", 10, 0.1))
KONTROLLE_NAMEN = {"haz0.05": "Gefahr 5 %", "haz0.25": "Gefahr 25 %", "g0.99": "Abzinsung γ = 0,99 (100 Labyrinthe)"}

_STD = {"welt": DEFAULT_WELT, "raster": DEFAULT_R, "seed": DEFAULT_SEED, "p": DEFAULT_P, "f": DEFAULT_F, "faktor": DEFAULT_FAKTOR}

PRESETS = {
    "Zwei Wege": dict(_STD, welt=0, raster=10, seed=1746, p=0.0, f=0.5, faktor=0.8),
    "Viele Ecken": dict(_STD),
    "Ein Gewicht für alle": dict(_STD, seed=1703, p=0.2, faktor=1.0),
    "Grenze überflüssig": dict(_STD, seed=1700, p=0.0, f=0.5, faktor=0.8),
}
PRESET_HELP = {
    "Zwei Wege": "Das kleinste Beispiel: ein kurzer Weg mit einer Gefahrzelle oder ein sicherer Umweg. Mit Grenze 0,5 würfelt der Roboter am Start; eine Strafe wählt immer einen der beiden Wege.",
    "Viele Ecken": "Ein Labyrinth mit Rutschen: Es gibt Dutzende Politiken, die ein Gewicht wählen kann. Trotzdem verfehlt ein um 20 % kleineres Gewicht die Grenze deutlich.",
    "Ein Gewicht für alle": "Anderes Labyrinth, mehr Rutschen: Hier passt das Gewicht 0,25 zur Grenze. In den 200 Labyrinthen derselben Größe und Rutschen liegt das passende Gewicht bei p10 / Median / p90 zwischen 0,08, 0,38 und 10,9 (Abschnitt 4).",
    "Grenze überflüssig": "Ein Labyrinth ohne Rutschen, in dem der kürzeste Weg schon der sicherste ist: Weder Grenze noch Strafe ändern etwas.",
}

# Farben
FARBE_REGAL = "#4b4b4b"
FARBE_GEFAHR = "#e67e22"
FARBE_KURVE = "#2F6B65"
FARBE_GRENZE = "#c0392b"
FARBE_STRAFE = "#1f77b4"
FARBE_ZUFALL = "#8e44ad"
