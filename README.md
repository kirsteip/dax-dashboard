# DAX 40 Dashboard

**Alle 40 DAX-Konzerne auf einen Blick: auswählen, vergleichen, verstehen.**

### 👉 [Jetzt live ausprobieren: app.kirstein.cloud](https://app.kirstein.cloud)

Ohne Installation und ohne Anmeldung, auch auf dem Handy.

[![Das Dashboard vergleicht SAP mit der Allianz](docs/screenshot.jpg)](https://app.kirstein.cloud)

Wie viel ist SAP im Vergleich zur Allianz wert? Wer macht aus seinem Umsatz den meisten Gewinn?
Welche Branche prägt den DAX? Das Dashboard beantwortet solche Fragen mit wenigen Klicks.

## Highlights

- **Direkter Vergleich:** Zwei Unternehmen nebeneinander, in Blau und Orange durch alle Diagramme.
- **Einordnung statt nackter Zahlen:** Jede Kennzahl steht neben dem DAX-Median, dazu kommt der Rang im Index.
- **Fünf interaktive Diagramme:** Rangliste, Profil, Börsenwert und Umsatz, KGV im Sektor, Sektorgewichte.
- **Durchdachte Darstellung:** Die Wahl der Diagramme stützt sich auf [wissenschaftliche Studien](#warum-diese-diagramme).
- **Code zum Lernen:** Wenige kurze Dateien, ausführlich auf Englisch kommentiert und für Einsteiger lesbar.

Gebaut mit [Dash](https://dash.plotly.com), [Plotly](https://plotly.com/python/) und [pandas](https://pandas.pydata.org).

## Lokal starten

Benötigt Python 3.13 (damit getestet).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Danach im Browser <http://localhost:8050> öffnen. Ist der Port belegt: `PORT=8051 python app.py`.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `data.py` | CSV laden, Spalten umbenennen, Zahlen formatieren |
| `charts.py` | Eine Funktion pro Diagramm |
| `app.py` | Seitenaufbau und Interaktion |
| `assets/style.css` | Aussehen der Seite |
| `data/dax_data.csv` | Datensatz |
| `docs/screenshot.jpg` | Bild für diese README |

## Warum diese Diagramme?

Der Datensatz ist eine Momentaufnahme ohne Zeitverlauf. Er eignet sich für Vergleiche, nicht für Kursverläufe.

| Diagramm | Frage | Grundlage |
|---|---|---|
| Rangliste, Sektoren (Balken) | Wer ist größer? | Positionen auf einer gemeinsamen Skala werden genauer abgelesen als Winkel und Flächen [1]. Deshalb keine Torten. |
| Profil (Punkte) | Wo steht die Firma im DAX? | Ränge sind robust gegen Ausreißer, die bei Finanzkennzahlen häufig sind [2]. |
| Börsenwert und Umsatz (Streudiagramm) | Wie hoch bewertet die Börse den Umsatz? | Firmengrößen sind sehr ungleich verteilt [3], daher logarithmische Achsen. |
| KGV im Sektor (Hantel) | Welche Gewinnentwicklung wird erwartet? | Vergleich innerhalb des Sektors, logarithmisch wegen der Ausreißer [2]. |

Aus demselben Grund zeigen die Kacheln den Median und nicht den Durchschnitt.

Das Layout ordnet von oben nach unten, vom Wichtigsten zum Detail. Dieses Muster war in einer Untersuchung
von 144 Dashboards das häufigste [4]. Farbe markiert nur die Auswahl, alles andere bleibt grau.

1. Cleveland & McGill (1986): [An experiment in graphical perception](https://vis.arc.vt.edu/%7Enpolys/projects/safas/science.pdf)
2. Coenders & Arimany Serrat (2023): [Accounting statement analysis at industry level](https://arxiv.org/abs/2305.16842)
3. Axtell (2001): [Zipf Distribution of U.S. Firm Sizes](https://facweb.ischool.illinois.edu/sigmetrics/2001-November/000485.html) (Abstract)
4. Bach et al. (2022): [Dashboard Design Patterns](https://arxiv.org/abs/2205.00757)

## Hinweise zu den Daten

- Stand: Kurse 17.12.2026, Indexgewichte 07.11.2026, Umsatz und Gewinn der letzten 12 Monate.
- Die Gewinnmarge ist selbst berechnet: Nettogewinn / Umsatz.
- Bei Banken stehen Erträge statt Umsatz. Ihre Marge ist mit Industriefirmen nur bedingt vergleichbar.
- Fehlende Werte erscheinen als „–“ (KGV von Bayer wegen Verlust, Dividende von Zalando).
- Besonderheiten einzelner Firmen stehen in der Spalte `Bemerkung` und werden im Dashboard angezeigt.

Keine Anlageberatung.
