# Strafe oder Grenze? Wie nah an eine Grenze kommt man mit einer Strafe – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-strafe-oder-grenze-demo.streamlit.app/)** · [GitHub](https://github.com/sebastianhanisch-net/strafe-oder-grenze-demo)

Siebtes Stück der Reihe „Reward Design: Die Belohnung ist die Stellschraube“ in der „Konzepte“-Linie der Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Das Vehikel ist ein **Lagerroboter im Labyrinth**, der Gefahrzellen möglichst selten betreten soll. Das Stück steht für sich.

## Warum dieses Problem

Soll ein Roboter eine Gefahr „höchstens b-mal im Durchschnitt“ eingehen, ist die genaue Form eine **Grenze** (Nebenbedingung). Der übliche Handgriff ist eine **Strafe**: Jedes Betreten kostet ein Gewicht λ, und man stellt λ so ein, dass die Gefahr passt.
Die Demo rechnet beides **exakt** (lineares Programm für die Grenze, Politik-Iteration für die Strafe) und misst, wie nah die Strafe an die Grenze kommt und was ein einziges Gewicht für viele Labyrinthe leistet.

Kurz: **Mit Strafe landet man nur auf den Ecken der Kurve „Ertrag gegen Gefahr“ (Ausnahme: der Gleichstand bei genau λ\*); die Grenze liegt fast immer dazwischen.** Der Ertrag der Strafe, die die Grenze gerade noch einhält (vorsichtige Nachbarecke), ist oft nahe am Optimum der Grenze (@@TRIFFT_BEREICH@@ der Paare innerhalb 0,5 %, @@BIS5_BEREICH@@ innerhalb 5 % der Schritte), die **Gefahr** meist nicht. Mit Rutschen streut das passende Gewicht stark von Labyrinth zu Labyrinth (p90 durch p10 in jeder Zelle mehr als das Zehnfache, p75 durch p25 nicht in jeder: bei 12 × 12 nur 5,1 und 6,9; die genauen Zahlen sind unsicher, siehe „Wie sehr streut das passende Gewicht?“) und ändert sich mit der Grenze.
Die Aussagen gelten für die gemessenen Voraussetzungen (siehe „Ehrliche Grenzen“), nicht allgemein.

## Modell

* **Welt:** Raster *R* × *R* mit Regalen (etwa 22 % der Zellen), Start unten links, Ziel oben rechts, **Gefahrzellen** auf 10 % der erreichbaren Zellen ohne Start und Ziel (gerundet; Kontrollen: 5 und 25 %). Betreten einer Gefahrzelle kostet nichts, wird aber gezählt. Die Gefahrzelle ist **nicht absorbierend**: Die Fahrt geht weiter.
* **Rutschen** *p* ∈ {0; 0,1; 0,2}: Mit Wahrscheinlichkeit *p* fährt der Roboter quer zur gewählten Richtung (je zur Hälfte nach links und rechts, nie zurück).
* **Ertrag** *J* = 10 − erwartete Schritte (Schritt −1, Ziel +10, ohne Abzinsung, γ = 1). **Gefahr** *D* = erwartete Zahl der Betretungen von Gefahrzellen bis zum Ziel.
* **Grenze:** maximiere *J* unter *D* ≤ *b* (im Mittel über viele Fahrten, nicht je Fahrt). Die Demo wählt *b* als Anteil *f* ∈ {0,1; …; 0,9} der **Spanne** [*D*<sub>min</sub>, *D*<sub>frei</sub>] (kleinste mögliche Gefahr, Gefahr der ertragsbesten Politik).
* **Strafe:** maximiere *J* − λ · *D* über feste (nicht würfelnde) Politiken. λ\* heißt das Gewicht, das genau zur Grenze passt (die Steigung der Kurve *J*<sub>b</sub>(*b*)); die Demo vergleicht 0,8 · λ\*, λ\* und 1,2 · λ\*.
* **Zielkonflikt:** *D*<sub>frei</sub> − *D*<sub>min</sub> ≥ 0,02. Sonst ist der kürzeste Weg schon der sicherste, und weder Grenze noch Strafe ändern etwas.
* Die Formeln stehen im Expander **📐 Mathematische Formulierung** der App.

## Methodik

* **Grenze exakt:** lineares Programm über erwartete Besuche je Zustand und Aktion (HiGHS über SciPy). λ\* ist die duale Variable der Grenze. Die Lösung ist **mehrdeutig**: Zur Auswahl löst die Demo ein zweites, leicht gestörtes Programm (Zufallskosten aus dem Zufallsstrom 30 des SplitMix64), das eine Basislösung liefert. Geprüft wird deshalb immer auf (Gefahr, Ertrag), nie auf die Politik.
* **Strafe exakt:** Politik-Iteration ab einer eigentlichen Politik; bei Gleichstand bleibt die bisherige Aktion. Bei genau λ\* sind alle Politiken auf der Strecke zwischen den beiden Nachbarecken gleich gut; die Rechnung zeigt dann eine davon (meist eine der beiden Ecken).
* **Würfelzustand:** ein Zustand der LP-Politik, der mehr als 1e-6 erwartete Besuche hat und dessen häufigste Aktion eine Wahrscheinlichkeit unter 1 − 1e-4 hat.
* **Ecken:** Die erreichbaren Punkte sind die Ecken der oberen konkaven Hülle der Punkte (*D*, *J*) fester eigentlicher Politiken (solcher, die das Ziel sicher erreichen; nur sie haben einen endlichen Ertrag *J*), bei genau einer Sehnensteigung auch Punkte der Strecke zwischen zwei Ecken (Gleichstand). Gefunden werden sie rekursiv: Liegt die Strafpolitik beim Gewicht der Sehne zweier Ecken um mehr als 1e-7 über der Sehne, ist sie eine neue Ecke. **Die Zahl der Ecken ist deshalb eine Untergrenze** und hängt von dieser Sehnenlücke ab; „unterscheidbar“ heißt hier: mehr als 0,01 Betretungen von der vorigen gezählten Ecke entfernt. Ecken mit Gefahr unter 0,001 am linken Ende sind nicht aufgelöst.
* **Verfehlt die Grenze:** Gefahr mehr als 5 % über *b* (verletzt) oder mehr als 5 % darunter (zu vorsichtig). **„Trifft“** misst den **Ertrag**: Die vorsichtige Nachbarecke verliert höchstens 0,5 % der Schritte gegenüber der Grenze.
* **Vorrechnung:** je Zelle (Raster × Rutschen) 200 Labyrinthe (Zufalls-Seeds 1700 bis 1899, Gefahr-Seed 17000 + Nummer), erzeugt mit `python tools/sog_tabellen.py`. Anteile sind **gepoolt über alle (Labyrinth, Grenze)-Paare**, die Intervalle sind 95-%-Bootstrap-Intervalle **über Labyrinthe** (1000 Ziehungen, SplitMix64-Strom 31). Die App rechnet Abschnitt 1 bis 3 live (6 × 6 bis 12 × 12) und liest Abschnitt 4 und die Messungen aus `sog_tabelle.json`.
* **Zufall:** zählerbasierter SplitMix64 aus dem Kern der Reihe (`sog_rng.py`), kein `numpy.random`. Gefahrzellen, Labyrinth und die Zufallskosten des LP hängen nur von (Zufalls-Seed, Strom, Zähler) ab.
* **Fallbacks des Lösers:** Jeder LP-Aufruf wird auf seinen Status geprüft. Bei Versagen folgt ein Rückfall ohne Presolve, dann ein Innere-Punkte-Verfahren; scheitert auch das, steht „nicht berechenbar“, nie „unzulässig“ („unzulässig“ heißt nur: Status 2 und *b* < *D*<sub>min</sub>).
* **Maschine der Vorrechnung:** Windows, Python 3.14.7, NumPy 2.5.4, **SciPy 1.18.1** (in `requirements.txt` fest, weil das LP vom Löser abhängt), ein BLAS-Thread. Auf anderen Plattformen können Gleichstände und die Zahl der Ecken in der letzten Stelle abweichen.
* **Literatur:** Gelesen sind Tessler, Mankowitz, Mannor (2019, Reward Constrained Policy Optimization; Einleitung und Abschnitt 5.2), Achiam u. a. (2017, Constrained Policy Optimization; Abschnitt 8.3) und Altman (1999, Constrained Markov Decision Processes; Sätze 3.3 und 3.8), jeweils nur diese Teile. Tessler und Achiam dienen nur als Hinweis, dass ein fester Strafkoeffizient abgestimmt werden muss (Achiam, Versuch Ant-Circle: Koeffizient 1 häuft große Grenzverletzungen an, 5 lernt keinen Ertrag); keine Zahl dieser Demo stammt daraus. Die genannten Sätze Altmans gelten für den Fall mit Abzinsung (Satz 3.8: es gibt eine optimale stationäre Politik mit höchstens so vielen Randomisierungen wie Nebenbedingungen). Für die hier gerechnete Fassung ohne Abzinsung ist „höchstens ein Zustand würfelt“ eine eigene Herleitung (Basislösung), die als Eigenschaft gemessen wird; die LP-Form ist gegen die Aufzählung auf 3 × 3 geprüft.

## Befunde (gemessen, keine Behauptungen)

Messbasis, wenn nichts anderes steht: die Vorrechnung (200 Labyrinthe je Zelle, Gefahr 10 %, γ = 1, nur Labyrinthe mit Zielkonflikt, alle neun Grenzen *f*). „Mit Rutschen“ heißt *p* = 0,1 und 0,2 bei Raster 6 bis 12; die Prozentbereiche sind die kleinste und größte der acht Zellen. Alle Zahlen stehen in `tests/test_claims.py`.

| Frage | Befund | Test |
|---|---|---|
| Welche Punkte kann ein Gewicht erreichen? | Nur Ecken der Hülle. Exakt nachgerechnet: Auf 3 × 3 mit allen festen Politiken (Aufzählung, fünf Anordnungen mit 16 384 oder 65 536 Politiken, *p* = 0; 0,1; 0,2; zusammen 15 Fälle, davon 10 mit Zielkonflikt, bei *p* = 0 keiner) liegt die LP-Kurve auf der Hülle (Schwelle 1e-6), und jede gefundene Ecke liegt darauf. Auf 9 Labyrinthen und den Gewichten 0,05; 0,5; 5 verbessert keine Aktion die Strafpolitik, und kein Hüllenpunkt ist besser; auf bis zu 20 Labyrinthen wählt die Strafe bei 0,5-, 0,8-, 1,2- und 2-mal λ\* dieselbe Ecke wie ein Argmax über die Ecken. Ausgenommen sind Gewichte nahe einer Sehnensteigung: Genau bei λ\* ist jeder Punkt der Strecke zwischen den Nachbarecken gleich gut; die Rechnung zeigt dort mal eine Ecke, selten einen dritten Punkt (so bei Zufalls-Seed 5042, 6 × 6, *p* = 0,2, Grenze 30 % der Spanne, auf Windows; getestet wird nur „auf der Strecke“). | `test_lp_kurve_gegen_aufzaehlung_aller_festen_politiken`, `test_die_varianten_pruefen_wirklich_zielkonflikte`, `test_strafpolitik_ist_eine_ecke_der_huelle_und_keine_aktion_verbessert_sie`, `test_strafe_bei_faktor_waehlt_dieselbe_ecke_wie_die_huelle`, `test_bei_genau_lambda_stern_liegt_die_strafe_auf_der_strecke_zwischen_den_nachbarecken` |
| Wie sieht der kleinste Fall aus? | Raster 3 × 5 ohne Rutschen, zwei Wege: kurz mit einer Gefahrzelle (6 Schritte, *D* = 1, *J* = 4) oder sicher (8 Schritte, *D* = 0, *J* = 2). λ\* = 2, *J*<sub>b</sub> = 2 + 2*b*. Bei *b* = 0,5 würfelt der Roboter am Start (50 % je Weg), *J*<sub>b</sub> = 3. Die beste **feste** Politik unter derselben Grenze ist der sichere Weg (*J* = 2, ein Schritt schlechter). Das Gewicht 1,9 wählt den kurzen, 2,1 den sicheren Weg; keines trifft die Grenze. | `test_jb_ist_zwei_plus_zwei_b_nach_lp_und_huelle`, `test_die_lp_politik_wuerfelt_am_start_und_nur_dort`, `test_strafe_neben_lambda_stern_waehlt_eine_ecke`, `test_beste_feste_politik_unter_b_ein_halb_ist_der_sichere_weg` |
| Gibt es überhaupt einen Zielkonflikt? | Ohne Rutschen selten: @@KONFLIKT_P0@@ von 200 Labyrinthen (Raster 6, 8, 10, 12). Mit Rutschen @@KONFLIKT_PP@@ von 200. Unvermeidbare Gefahr (*D*<sub>min</sub> > 0) hat @@UNVERMEIDBAR@@ von 200 Labyrinthen bei Gefahr 10 % (175 bzw. 193 bei Gefahr 25 %). | `test_zielkonflikt_ohne_und_mit_rutschen` |
| Wie viele Ecken hat die Kurve? | Ohne Rutschen bei Gefahr 10 % höchstens zwei (bei der Kontrolle mit Gefahr 25 % höchstens drei). Mit Rutschen Median @@ECKEN_BEREICH@@ (**Mindestzahl**, Sehnenlücke 1e-7), davon unterscheidbar (mehr als 0,01 Betretungen auseinander) im Median @@UNTERSCHEIDBAR_BEREICH@@. Die Mindestzahl wächst mit dem Raster, mit *p* nur leicht (bei 6 × 6 und 10 × 10 im Median gleich); die unterscheidbaren Ecken wachsen in allen vier Rastern auch mit *p*. Das Beispiel-Labyrinth der App (10 × 10, *p* = 0,1, Zufalls-Seed 1746) hat 85 Zustände, mehr als 20 Ecken und 7 unterscheidbare. | `test_ecken_zahlen_der_vorrechnung`, `test_ecken_wachsen_mit_dem_raster_und_die_unterscheidbaren_auch_mit_p`, `test_ohne_rutschen_hoechstens_zwei_ecken_nur_bei_gefahr_10_prozent`, `test_beispiel_labyrinth_zahlen_des_beispiels`, `test_zahl_der_ecken_waechst_mit_feinerer_sehnenluecke_und_unterscheidbare_bleiben` |
| Trifft die Strafe die Grenze? | Der **Ertrag** ja, oft: „trifft“ (Verlust höchstens 0,5 % der Schritte) in @@TRIFFT_BEREICH@@ der Paare, innerhalb 5 % der Schritte in @@BIS5_BEREICH@@ (ohne Rutschen „trifft“ in keinem). Die **Gefahr** meist nicht: Die vorsichtige Ecke liegt in @@VORSICHTIG_UNTER_BEREICH@@ der Paare um mehr als 5 % von *b* (bezogen auf *b*) darunter. Mit exaktem λ\* liegt eine der beiden Nachbarecken nur in @@NAHE_BEREICH@@ der Paare innerhalb von 5 % von *b*. | `test_trifft_und_vorsichtig_bereiche`, `test_ertrag_der_strafe_ist_oft_nahe_am_optimum` |
| Was bewirken ±20 % am Gewicht? | 0,8 · λ\* verletzt die Grenze in @@M80_BEREICH@@ der Paare, 1,2 · λ\* ist zu vorsichtig in @@P120_BEREICH@@; mindestens eines von beiden in @@EINE_BEREICH@@, beides in @@BEIDE_BEREICH@@. Ohne Rutschen in 99 bis 100 % (trivial: jedes Gewicht unter λ\* wählt dieselbe Ecke). Der **Ertrag** ändert sich dabei meist wenig (Median @@DJ_BEREICH@@ % der Schritte). Ein Teil dieser Zahlen misst nur den Abstand der Nachbarecken zu *b*, nicht eine Empfindlichkeit: Auch das exakte λ\* trifft *b* meist nicht. | `test_lambda_plus_minus_20_bereiche` |
| Passt ein Gewicht für alle Labyrinthe? | Mit Rutschen nein, nicht ohne Weiteres. Das zur Grenze (50 % der Spanne) passende λ\* streut zwischen Labyrinthen: p90 durch p10 ist @@LAM_RATIO_BEREICH@@ (je nach Zelle; das ist eine **Punktschätzung**, die an wenigen Labyrinthen mit sehr kleinem oder großem λ\* hängt: die 95-%-Intervalle reichen von @@LAM_RATIO_UNTEN_MIN@@ bis @@LAM_RATIO_OBEN_MAX@@, und andere Zufalls-Seeds geben andere Werte), das robustere, aber kleinere p75 durch p25 ist @@LAM_P75_BEREICH@@. Als Größenordnung: p90 durch p10 ist in jeder Zelle mit Rutschen mehr als das Zehnfache (auch die untere Intervallgrenze; obere Zahlen sehr unsicher), p75 durch p25 nicht in jeder (12 × 12: 5,1 und 6,9). λ\* ändert sich auch **innerhalb** eines Labyrinths mit der Grenze: λ\*(10 % der Spanne) durch λ\*(90 %) hat den Median @@LAM_F_BEREICH@@. Ein gemeinsames Gewicht (Median von λ\*) für die feste Grenze *b* = 0,25 trifft in vielen Labyrinthen weit daneben (Tabelle unten). Ohne Rutschen (*p* = 0) gilt das nicht: Die Kurve hat zwei Ecken, λ\* ist ein Verhältnis zweier ganzer Zahlen und ändert sich innerhalb eines Labyrinths nicht (Median des Verhältnisses 1); ein gemeinsames Gewicht ist dort kein Befund. | `test_gewicht_streuung_bereiche`, `test_streuung_intervalle_der_gewichte`, `test_streuungstext_ohne_rutschen_behauptet_keine_streuung_und_keine_abhaengigkeit_von_der_grenze`, `test_ohne_rutschen_ist_lambda_stern_ein_verhaeltnis_kleiner_ganzer_zahlen`, `test_readme_hat_die_tabellen_der_app` |
| Würfelt die Grenze in vielen Zuständen? | Gemessen: höchstens in **einem** (Eigenschaft einer Basislösung; der entsprechende Satz 3.8 bei Altman 1999 gilt für den Fall mit Abzinsung). In keinem der Paare der Vorrechnung gab es zwei oder mehr Würfelzustände; keinen gab es in höchstens @@NULL_MAX@@ der Paare je Zelle (Ursache nicht untersucht; Vermutung aus der Planung, nicht gemessen: ein fester Politikpunkt liegt dann exakt auf der Sehne). Auf 20 Labyrinthen und allen neun Grenzen höchstens einer. Als Satz gilt nur „höchstens einer“, nicht „genau einer“. | `test_hoechstens_ein_zustand_wuerfelt_bei_bindender_grenze`, `test_wuerfelzustaende_der_vorrechnung` |
| Was kostet es, nicht zu würfeln? | Mit Rutschen gemessen nur in drei Zellen (8 × 8 mit *p* = 0,1; 10 × 10 mit *p* = 0,1 und 0,2), je 40 Labyrinthe und drei Grenzen (25, 50, 75 % der Spanne): Die beste **feste** Politik unter derselben Grenze (MILP) ist im Median @@FESTLEGEN_MEDIAN@@ % der Schritte schlechter als die LP-Politik, p90 @@FESTLEGEN_P90@@ %, in @@FESTLEGEN_UEBER1@@ der Paare um mehr als 1 %; der größte Wert je Zelle ist @@FESTLEGEN_MAX@@ %. Sie ist in @@BESSER_BEREICH@@ der Paare um mehr als 1e-6 Schritte besser als **jede** Strafpolitik, die die Grenze einhält (in @@BESSER_1E3_BEREICH@@ um mehr als 1e-3 Schritte); der Vorteil ist im Median @@VORTEIL_MEDIAN_BEREICH@@ %, p90 @@VORTEIL_P90_BEREICH@@ % der Schritte. Ohne Rutschen (nur 12 Paare aus 4 Labyrinthen, 10 × 10) ist sie im Median @@FESTLEGEN_P0_MEDIAN@@ % der Schritte schlechter, in allen 12 Paaren um mehr als 1 %, höchstens @@FESTLEGEN_P0_MAX@@ %. | `test_milp_preis_des_festlegens`, `test_milp_ohne_presolve_nachgerechnet_und_kein_paar_unter_der_vorsichtigen_ecke`, `test_milp_ohne_presolve_liegt_nie_unter_der_vorsichtigen_ecke` |
| Ist die LP-Lösung eindeutig? | Nein. Von fünf Lösungsvarianten derselben LP (10 × 10, 60 Labyrinthe, Grenzen bei 25, 50, 75 %) werden drei Paare in (Gefahr, Ertrag) verglichen (Simplex gegen Innere Punkte, Simplex gegen gestörte Lösung, zwei gestörte Lösungen mit verschiedenen Zufalls-Seeds); sie stimmen auf höchstens @@ABWEICHUNG_MAX@@ überein. Die fünfte Variante (zweite Stufe ohne Zufallskosten) geht in diese Abweichung nicht ein. Die **Politik** unterscheidet sich zwischen Simplex und Innerer Punkt in 10 bis 11 % der Paare mit Rutschen (ohne Rutschen in 94 %). In dieser Stichprobe hat jede der fünf Lösungen genau einen Würfelzustand (Messung, kein Satz). | `test_mehrdeutigkeit` |
| Gilt das auch bei anderer Gefahr oder mit Abzinsung? | Kontrollen bei 10 × 10, *p* = 0,1: Gefahr 5 % (eine von beiden @@K5@@ %), Gefahr 25 % (@@K25@@ %), Abzinsung γ = 0,99 mit 100 Labyrinthen (@@KG@@ %); Richtung wie im Hauptergebnis (Tabelle unten). Bei γ = 0,99 misst „trifft“ den Verlust gegen die **Ertragsspanne** statt gegen die Schritte (strengerer Maßstab, nicht mit den anderen Zeilen vergleichbar); die Spalten 0,8 · λ\* und 1,2 · λ\* sind vergleichbar. | `test_kontrollen` |

### Alle Zellen der Vorrechnung

Anteile der (Labyrinth, Grenze)-Paare (Intervall: 95-%-Bootstrap über Labyrinthe). Bei *p* = 0 gibt es nur 5 bis 31 Labyrinthe mit Zielkonflikt und höchstens zwei Ecken; die Anteile dort sind nicht informativ.

@@UEBERBLICK@@

### Wie sehr streut das passende Gewicht?

Mit Rutschen, Gefahr 10 %. λ\* bei der Grenze in der Mitte der Spanne (50 %), je Labyrinth; dazu die Änderung mit der Grenze innerhalb eines Labyrinths. „p90 durch p10“ und „p75 durch p25“ sind **Punktschätzungen** mit 95-%-Bootstrap-Intervall über die Labyrinthe (1000 Ziehungen, SplitMix64-Strom 31, eigener Zufalls-Seed je Zelle); p90 durch p10 hängt an wenigen Labyrinthen mit sehr kleinem oder sehr großem λ\* und ist daher sehr unsicher. Andere Labyrinthe (andere Zufalls-Seeds) geben andere Zahlen; die Breite der Intervalle zeigt, wie viel.

@@STREUUNG@@

### Ein gemeinsames Gewicht für die feste Grenze *b* = 0,25

Als gemeinsames Gewicht dient der Median von λ\* über die Labyrinthe, in denen die Grenze zulässig ist und bindet. Der Median der Gefahr nahe 1 · *b* liegt an dieser Wahl; entscheidend ist, wie weit die übrigen abweichen.

@@GEMEINSAM@@

### Mehrdeutigkeit der LP-Lösung

@@MEHRDEUTIG@@

### Preis des Festlegens (MILP, nicht live)

Beste deterministische Politik mit *D* ≤ *b* (Big-M, eine Binärvariable je Zustand und Aktion), je Zelle 40 Labyrinthe, Grenzen bei 25, 50, 75 % der Spanne, Zeitlimit 30 s je Aufgabe (alle Aufgaben wurden optimal gelöst).

@@MILP@@

„Besser als jede Strafe“ zählt Unterschiede ab 1e-6 Schritten; die Genauigkeit des MILP ist auf diesen Wert nicht gesichert, darum steht daneben die Zahl mit der Schwelle 1e-3. Der Betrag des Vorteils ist meist klein (Spalte „Vorteil“).

In der ersten Fassung dieser Tabelle lag das MILP-Ergebnis in 2 von 120 Paaren (10 × 10, *p* = 0,2, ein Labyrinth) unter dem der vorsichtigen Ecke, obwohl diese eine zulässige feste Politik ist. Eine Nachrechnung ohne Presolve ergab ein MILP knapp **über** der Ecke: Die Ursache ist die Presolve-Stufe von HiGHS, keine Toleranz. Darum rechnet `tools/sog_tabellen.py` ein MILP, das unter einer bekannten zulässigen Politik liegt, noch einmal ohne Presolve. Das war in @@MILP_OHNE_PRESOLVE@@ von @@MILP_PAARE@@ Paaren nötig (Schwelle: mehr als 1e-7 Schritte unter der Ecke); danach liegt das MILP in @@MILP_UNTER_ECKE@@ Paaren um mehr als 1e-6 Schritte unter der vorsichtigen Ecke.

### Rechenzeit (diese Maschine, ohne Last-Kontrolle)

@@ZEITEN@@

Median / p90 / Maximum in Millisekunden, 15 Labyrinthe je Raster, *p* = 0,1, ein BLAS-Thread, Windows. Die Cloud ist langsamer (nicht gemessen). Die Rechnung des Labyrinths wird in der App zwischengespeichert.

### Der Löser

In der Vorrechnung gab es 52 260 LP-Aufrufe. Bei 40 (0,08 %) lieferte HiGHS mit Presolve keinen Status 0 und der Rückfall ohne Presolve wurde nötig; bei 11 folgte das Innere-Punkte-Verfahren, 4 scheiterten auch dort. Diese vier betrafen die zweite Stufe der Rechnung der Kurvenenden, deren Rückfall das Ergebnis der ersten Stufe benutzt. Die Rückfälle sind getestet, ohne dass der Test davon abhängt, dass HiGHS scheitert (das Versagen wird nachgestellt).
Das rechte Ende der Kurve (*D*<sub>frei</sub>) ist die kleinste Gefahr unter *J* ≥ *J*<sub>max</sub> − 1e-8 · |*J*<sub>max</sub>|. Ist die letzte Kante der Hülle sehr flach, ist sie kleiner als die Gefahr der letzten Ecke: In der Vorrechnung höchstens 0,27 (ein Labyrinth, 12 × 12, *p* = 0,1), sonst höchstens 0,03.

## Ehrliche Grenzen

* **Eine** Nebenbedingung, **im Mittel** über viele Fahrten. Eine Grenze je Fahrt oder als Wahrscheinlichkeit ist ein anderes Problem und nicht gemessen.
* **Gefahr nicht absorbierend, ohne Abzinsung:** Beendet das Betreten der Gefahrzelle die Fahrt, ändern sich die Zahlen. Die Kontrolle mit γ = 0,99 gibt es nur bei 10 × 10, *p* = 0,1; ihre Streuung ist größer, die Ursache ist nicht untersucht.
* **Raster 6 × 6 bis 12 × 12, Gefahr 10 %** (Kontrollen 5 und 25 % nur bei 10 × 10). Größere Raster und andere Regalanteile sind nicht gemessen.
* **Rutschen nur quer** und höchstens 0,2.
* **Tabellarisch und exakt, kein Lerner.** Wie sich ein lernender Roboter verhält (Primal-Dual-Verfahren, Strafen mit festem Koeffizienten), zeigt diese Demo nicht.
* **Die Zahl der Ecken ist eine Untergrenze** (Sehnenlücke 1e-7); feiner gerechnet gibt es mehr. Dass die Zahl der unterscheidbaren Ecken dabei stabil bleibt (Sehnenlücke 1e-5, 1e-7, 1e-9: Änderung um höchstens eins), ist nur an einem Labyrinth geprüft (dem Beispiel-Labyrinth, 10 × 10, *p* = 0,1, Zufalls-Seed 1746), nicht für die Vorrechnung.
* **Die Streuung von λ\* zwischen Labyrinthen** (p90 durch p10) ist eine unsichere Punktschätzung; belastbar ist nur „p90 durch p10 mehr als das Zehnfache“ (untere Intervallgrenze in jeder Zelle mit Rutschen), nicht die einzelne Zahl. Für p75 durch p25 gilt das nicht (bei 12 × 12: 5,1 und 6,9).
* **Aussagen ohne Rutschen** beruhen auf 5 bis 31 Labyrinthen mit Zielkonflikt je Zelle, das MILP dort auf 4 Labyrinthen.
* **MILP** nur bei 8 × 8 (*p* = 0,1) und 10 × 10 (*p* = 0; 0,1; 0,2), 40 Labyrinthe, ohne Intervalle.
* **Die LP-Politik würfelt;** wer nicht würfeln darf, zahlt den „Preis des Festlegens“. Dass ein Roboter in der Praxis würfeln darf, ist eine Annahme.
* **Das Gewicht in Vielfachen von λ\*:** Die App fragt nach λ\* als Vielfachem, damit das Beispiel lesbar bleibt; in der Praxis kennt man λ\* nicht, ohne die Grenze schon gerechnet zu haben.
* **Quellenstatus** wie oben: Altmans Satz 3.8 deckt nur den Fall mit Abzinsung; Tessler und Achiam sind nur ein Hinweis.

## Verifikation

Die Suite hat @@TESTZAHL@@ Tests (`pytest --collect-only -q tests`), alle bestanden auf Windows mit Python 3.14; die Linux-CI läuft mit Python 3.12 und war für den ersten veröffentlichten Stand grün.

* **Handrechnung** (`tests/test_hand.py`): die zwei Wege, λ\* = 2, *J*<sub>b</sub> = 2 + 2*b*, der Würfelzustand am Start, Gewicht 1,9 und 2,1, der Preis des Festlegens durch Aufzählung aller Wege.
* **Orakel** (`tests/test_oracle_aufzaehlung.py`): Aufzählung aller festen Politiken auf 3 × 3 (fünf Anordnungen, 16 384 oder 65 536 Politiken, *p* = 0; 0,1; 0,2) in 15 Fällen gegen LP-Kurve und Ecken; 10 der 15 Fälle haben einen Zielkonflikt, bei *p* = 0 keiner (dort deckt das Handbeispiel 3 × 5 den Fall ab).
* **Eigenschaften** (`tests/test_eigenschaften.py`): Hülle konkav, Ecken auf der LP-Kurve, *J*<sub>b</sub> konkav und nicht fallend, λ\* = Marginalwert = Sehnensteigung, drei Lösungswege stimmen in (Gefahr, Ertrag) überein, höchstens ein Würfelzustand, Strafpolitik gegen Hülle, Beispiel-Labyrinth.
* **Rückfälle** (`tests/test_rueckfall.py`): Seed 1785 (12 × 12, *p* = 0,2), nachgestelltes Versagen, nie „unzulässig“ bei Löserfehler.
* **Kern-Kopie** (`tests/test_kern_kopie.py`): die vier Kern-Module sind wortgleiche Kopien (SHA-256 nach Namensrückersetzung), feste Zufallswerte.
* **Zahlen der README und der App** (`tests/test_claims.py`): jede Zahl aus der Vorrechnung, Bereiche aus denselben Funktionen wie die App, Stichproben neu gerechnet.
* **Oberfläche:** AppTest (jeder Button, jeder Regler an Minimum und Maximum, beide Welten, Fall ohne Zielkonflikt, nachgestelltes Solverversagen, teuerster Fall), Verdikte, Schnellstart-Beispiele, Layout, Footer, Laufzeit-Importe.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `sog_constants.py` | Regler-Grenzen, Schwellen, Schnellstart-Beispiele, Farben |
| `sog_rng.py`, `sog_welt.py`, `sog_loeser.py`, `sog_lerner.py` | Kern der Reihe (wortgleiche Kopien, nur Modulnamen der Importe geändert); der Lerner wird hier nicht benutzt |
| `sog_lp.py` | LP mit Statusprüfung und Rückfällen, Strafpolitik, Hülle, Handbeispiel |
| `sog_evaluation.py` | Fall, Grenze, Strafe, Urteile, Kennzahlen der Vorrechnung |
| `sog_tabelle.py` | Zugriff auf `sog_tabelle.json` |
| `sog_texte.py` | Zahlenformat und die Tabellen von App und README |
| `sog_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `sog_layout.py` | Fester Kopf (Stylesheet) |
| `sog_presets.py` | Permalink (Begrenzen), Schnellstart-Beispiele, Zufalls-Seed-Button |
| `sog_tabelle.json` | Vorgerechnete Tabelle |
| `tools/sog_tabellen.py` | Erzeugt die Tabelle neu (Teile `zellen`, `zeiten`, `mehrdeutig`, `milp`, `milp_einsetzen`, `zusammen`) |
| `tools/sog_readme.py`, `tools/sog_readme_vorlage.md` | Bauen diese README aus Vorlage und `sog_tabelle.json` (ein Test vergleicht das Ergebnis mit `README.md`; Änderungen an der README gehören in die Vorlage) |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (SciPy fest) |
| `tests/` | Handrechnung, Orakel, Eigenschaften, Rückfälle, Kern-Kopie, Zahlen der README, Verdikte, Schnellstart-Beispiele, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Ein Lerner** (Primal-Dual, Strafe mit gelerntem Koeffizienten): ein eigenes Thema.
* **Mehrere Nebenbedingungen, Grenzen je Fahrt oder als Wahrscheinlichkeit:** nicht gemessen.
* **Absorbierende Gefahr und Abzinsung als Regler:** nur die Kontrollen der Vorrechnung.
* **MILP live:** zu langsam (Median @@MILP_ZEIT_MEDIAN_BEREICH@@ s, bis @@MILP_ZEIT_MAX@@ s je Aufgabe); darum nur vorgerechnet.
* **PDF-Export:** nicht vorhanden.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Tabelle neu erzeugen (mehrere Stunden einzeln, mit einem Prozess): `python tools/sog_tabellen.py zellen`, dann `zeiten`, `mehrdeutig`, `milp`, `zusammen`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
