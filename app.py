"""
app.py - the DAX dashboard. This is the file you start:

    python app.py

A Dash app has two parts:
    1. the layout:   what is on the page?
    2. the callback: what happens when the user selects something?

The look of the page (colors, spacing, ...) is defined in assets/style.css.
"""
# html contains the normal building blocks of a web page (headings, paragraphs, ...).
# dcc (Dash Core Components) contains the interactive ones (dropdowns, charts).
from dash import Dash, Input, Output, callback, dcc, html

# Our own files: charts.py and data.py
import charts
from data import METRICS, format_number, format_value, load_data

# Load the data once when the app starts.
df = load_data()

# All company names from A to Z for the dropdowns.
# key=str.lower ignores upper and lower case when sorting.
names = sorted(df["name"], key=str.lower)

# Create the app. The title appears in the browser tab.
app = Dash(__name__, title="DAX 40 Dashboard")

# Dash is built on top of Flask, a library for web servers. On a real server,
# the program gunicorn starts our app and looks for this variable: gunicorn app:server
server = app.server


# --- Building blocks ---------------------------------------------------------
# These functions create parts of the page, so we do not have to repeat ourselves.
# className connects an element to its style in assets/style.css.

def card(title, subtitle, graph_id, class_name="", control=None):
    """
    Create a white box with a title, a short explanation and a chart.

    The chart is still empty here. The callback at the end of this file fills it
    and finds it by its graph_id.
    control is an optional extra element in the top right corner, e.g. a dropdown.
    """
    return html.Section(className=f"card {class_name}", children=[
        html.Div(className="card-head", children=[
            html.Div([html.H2(title), html.P(subtitle)]),
            control,
        ]),
        # displayModeBar=False hides the Plotly toolbar above the chart.
        dcc.Graph(id=graph_id, config={"displayModeBar": False}),
    ])


def hero(row):
    """Create the content of the big dark box at the top. row = data of one company."""
    note = row["bemerkung"]
    return [
        # Left side: name and basic facts
        html.Div([
            html.P(f"{row['ticker']}  ·  {row['branche']}", className="hero-meta"),
            html.H1(row["name"]),
            html.P(f"{row['sitz']}  ·  im DAX seit {row['dax_seit'].year}", className="hero-meta"),
            # Only some companies have a note. If there is none, the value is NaN and
            # not a text (str). In this case we return None and Dash shows nothing.
            html.P(f"Hinweis: {note}", className="hero-note") if isinstance(note, str) else None,
        ]),
        # Right side: the most important number
        html.Div(className="hero-value", children=[
            html.P("Marktkapitalisierung", className="hero-meta"),
            html.Strong(format_value(row["marktkap"], "marktkap")),
            html.P(f"Kurs {format_number(row['kurs'], '€', 2)}  ·  "
                   f"{format_number(row['gewicht'], '%', 2)} Indexgewicht", className="hero-meta"),
        ]),
    ]


def kpi_tile(metric, company, other):
    """Create a small tile for one metric. KPI = key performance indicator."""
    return html.Div(className="tile", children=[
        # METRICS[metric][0] is the first part of the entry: the label
        html.P(METRICS[metric][0], className="tile-label"),
        # df.loc[row, column] picks a single value from the table
        html.Strong(format_value(df.loc[company, metric], metric)),
        # The median is the value in the middle: half of the companies are above it.
        # Unlike the average, it is not distorted by a few extreme values.
        html.P(f"DAX-Median {format_value(df[metric].median(), metric)}"),
        # Orange dot and value of the other company, but only if one is selected
        html.P([html.I(className="dot orange"), format_value(df.loc[other, metric], metric)])
        if other else None,
    ])


def data_table():
    """Create a table with all companies and metrics."""
    # HTML tables: Tr = table row, Th = header cell, Td = normal cell
    header = html.Tr([html.Th("Unternehmen")] + [html.Th(label) for label, _, _ in METRICS.values()])
    # One table row per company. Each row has the name and then one cell per metric.
    rows = [
        html.Tr([html.Td(name)] + [html.Td(format_value(row[metric], metric)) for metric in METRICS])
        for name, row in df.iterrows()
    ]
    return html.Table([html.Thead(header), html.Tbody(rows)])


# --- Layout: what is on the page? --------------------------------------------

# Dropdown to choose the metric of the ranking chart.
# "label" is what the user sees, "value" is what our code receives.
metric_dropdown = dcc.Dropdown(
    id="metric", value="marktkap", clearable=False, searchable=False,
    options=[{"label": label, "value": key} for key, (label, _, _) in METRICS.items()],
)

# The page from top to bottom. Elements with an id can be used in the callback.
app.layout = html.Main([
    # Top line: logo and the two company dropdowns
    html.Header([
        html.Span("DAX 40", className="logo"),
        html.Div(className="filters", children=[
            # "SAP" is selected when the page opens
            html.Label([html.Span([html.I(className="dot blue"), "Unternehmen"]),
                        dcc.Dropdown(names, "SAP", id="company", clearable=False)]),
            html.Label([html.Span([html.I(className="dot orange"), "Vergleichen mit"]),
                        dcc.Dropdown(names, id="other", placeholder="Optional")]),
        ]),
    ]),

    # Empty for now: the callback fills these two sections
    html.Section(id="hero", className="hero"),
    html.Section(id="tiles", className="tiles"),

    # The five charts. The third value is the id that the callback uses.
    html.Div(className="grid", children=[
        card("Rangliste", "Alle Unternehmen im direkten Vergleich",
             "ranking", "tall", metric_dropdown),
        card("Profil", "Rang im DAX je Kennzahl. Rang 1 ist der höchste Wert, nicht unbedingt der beste.",
             "profile"),
        card("Börsenwert und Umsatz", "Über der Linie ist ein Unternehmen mehr wert, als es im Jahr umsetzt. "
             "Logarithmische Achsen.", "valuation"),
        card("KGV im Sektor", "Ring: heute. Punkt: erwartet. Logarithmische Achse.", "pe"),
        card("Sektoren im DAX", "Summe der Indexgewichte", "sectors"),
    ]),

    # Details is an element that can be opened and closed with a click
    html.Details(className="card", children=[html.Summary("Alle Daten als Tabelle"), data_table()]),
    html.Footer("Kurse und Marktkapitalisierung: 17.12.2026. Indexgewichte: 07.11.2026. "
                "Umsatz und Gewinn: letzte 12 Monate. Keine Anlageberatung."),
])


# --- Callback: what happens when the user selects something? -----------------
# Dash calls update() when the page opens and whenever one of the Inputs changes.
#
#   Input("company", "value")    -> read the "value" of the element with id "company"
#   Output("ranking", "figure")  -> write to the "figure" of the element with id "ranking"
#
# The order is important:
#   - the Inputs become the parameters of update(), from first to last
#   - the returned values go to the Outputs, from first to last

@callback(
    Output("hero", "children"),
    Output("tiles", "children"),
    Output("ranking", "figure"),
    Output("profile", "figure"),
    Output("valuation", "figure"),
    Output("pe", "figure"),
    Output("sectors", "figure"),
    Input("company", "value"),
    Input("other", "value"),
    Input("metric", "value"),
)
def update(company, other, metric):
    """Create all parts of the page again for the current selection."""
    # Comparing a company with itself makes no sense, so we ignore it.
    if other == company:
        other = None

    # One tile per metric. The market value is missing here,
    # because it is already shown in the big box at the top.
    tiles = [kpi_tile(key, company, other) for key in METRICS if key != "marktkap"]

    # Seven values for the seven Outputs above, in the same order
    return (
        hero(df.loc[company]),
        tiles,
        charts.ranking_chart(df, metric, company, other),
        charts.profile_chart(df, company, other),
        charts.valuation_chart(df, company, other),
        charts.pe_chart(df, company, other),
        charts.sector_chart(df, company, other),
    )


# This part only runs if we start the file directly with "python app.py".
# debug=True reloads the app when we save a file, and shows errors in the browser.
if __name__ == "__main__":
    app.run(debug=True)
