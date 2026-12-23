"""DAX 40 dashboard: page layout and interaction.

Run locally from the project root:

    python app.py

Run in production with a WSGI server:

    gunicorn app:server

The page consists of a static layout and a single callback, update(), which rebuilds all
dynamic sections whenever the selection changes. The app keeps no state on the server,
so it can run with multiple worker processes. User interface texts are in German.

Related files: data.py (dataset, metrics, formatting), database.py (current figures),
charts.py (figures) and assets/style.css (styling, loaded automatically by Dash).
"""
from dash import Dash, Input, Output, callback, dcc, html

import charts
from data import METRICS, format_date, format_number, format_value, load_data

# Loaded once per process and treated as read-only. Restart the app after updating the data.
df = load_data()

names = sorted(df["name"], key=str.lower)

app = Dash(__name__, title="DAX 40 Dashboard")

# WSGI entry point: the underlying Flask application.
server = app.server


# --- Components ---------------------------------------------------------------

def card(title, subtitle, graph_id, class_name="", control=None):
    """Return a card with a heading and an empty graph, which update() fills.

    Args:
        title: Card heading.
        subtitle: Short explanation below the heading.
        graph_id: Component id of the graph. Must match an Output of update().
        class_name: Additional CSS class, e.g. "tall" to span two grid rows.
        control: Optional component placed in the top right corner.
    """
    return html.Section(className=f"card {class_name}", children=[
        html.Div(className="card-head", children=[
            html.Div([html.H2(title), html.P(subtitle)]),
            control,
        ]),
        dcc.Graph(id=graph_id, config={"displayModeBar": False}),
    ])


def hero(row):
    """Return the children of the hero section for one company (a row of df)."""
    note = row["bemerkung"]
    return [
        html.Div([
            html.P(f"{row['ticker']}  ·  {row['branche']}", className="hero-meta"),
            html.H1(row["name"]),
            html.P(f"{row['sitz']}  ·  im DAX seit {row['dax_seit'].year}", className="hero-meta"),
            # Missing notes are NaN (a float), so only strings are rendered.
            html.P(f"Hinweis: {note}", className="hero-note") if isinstance(note, str) else None,
        ]),
        html.Div(className="hero-value", children=[
            html.P("Marktkapitalisierung", className="hero-meta"),
            html.Strong(format_value(row["marktkap"], "marktkap")),
            html.P(f"Kurs {format_number(row['kurs'], '€', 2)}  ·  "
                   f"{format_number(row['gewicht'], '%', 2)} Indexgewicht", className="hero-meta"),
        ]),
    ]


def kpi_tile(metric, company, other):
    """Return a tile with a company's value for one metric and the DAX median.

    Args:
        metric: Key from data.METRICS.
        company: Name of the selected company.
        other: Name of the comparison company, or None to omit its value.
    """
    return html.Div(className="tile", children=[
        html.P(METRICS[metric][0], className="tile-label"),
        html.Strong(format_value(df.loc[company, metric], metric)),
        # Median instead of mean, because the metrics are skewed by a few large outliers.
        html.P(f"DAX-Median {format_value(df[metric].median(), metric)}"),
        html.P([html.I(className="dot orange"), format_value(df.loc[other, metric], metric)])
        if other else None,
    ])


def data_dates(name, color):
    """Return a line stating how recent a company's figures are and when they were fetched.

    Args:
        name: Company name.
        color: CSS class of the dot, "blue" or "orange".
    """
    row = df.loc[name]
    if df.attrs["source"] == "csv":
        text = f"Kurs vom {format_date(row['kurs_vom'])}  ·  Umsatz und Gewinn: letzte 12 Monate"
    else:
        text = (f"Kurs vom {format_date(row['kurs_vom'])} "
                f"(abgerufen am {format_date(row['kurs_abruf'])})  ·  "
                f"Umsatz und Gewinn: 12 Monate bis {format_date(row['bericht_bis'])} "
                f"(abgerufen am {format_date(row['bericht_abruf'])})")
    return html.P([html.I(className=f"dot {color}"), html.Strong(name), f"  ·  {text}"])


def data_table():
    """Return an HTML table with all companies and all metrics."""
    header = html.Tr([html.Th("Unternehmen")] + [html.Th(label) for label, _, _ in METRICS.values()])
    rows = [
        html.Tr([html.Td(name)] + [html.Td(format_value(row[metric], metric)) for metric in METRICS])
        for name, row in df.iterrows()
    ]
    return html.Table([html.Thead(header), html.Tbody(rows)])


def data_sources():
    """Return the footer content: dates of the figures from the CSV file and attribution."""
    # Keep these dates in sync with the CSV file (see COLUMNS in data.py).
    text = ("Erwartetes KGV und Mitarbeiter: 17.12.2026. Indexgewichte: 07.11.2026. "
            "Keine Anlageberatung. ")
    if df.attrs["source"] == "csv":
        return text
    # The license of the free API plan requires this attribution.
    return [text, html.A("Data by Eulerpool", href="https://eulerpool.com")]


# --- Layout -------------------------------------------------------------------

# Selects the metric of the ranking chart. The option values are the keys of METRICS.
metric_dropdown = dcc.Dropdown(
    id="metric", value="marktkap", clearable=False, searchable=False,
    options=[{"label": label, "value": key} for key, (label, _, _) in METRICS.items()],
)

app.layout = html.Main([
    html.Header([
        html.Span("DAX 40", className="logo"),
        html.Div(className="filters", children=[
            html.Label([html.Span([html.I(className="dot blue"), "Unternehmen"]),
                        dcc.Dropdown(names, "SAP", id="company", clearable=False)]),
            html.Label([html.Span([html.I(className="dot orange"), "Vergleichen mit"]),
                        dcc.Dropdown(names, id="other", placeholder="Optional")]),
        ]),
    ]),

    # Filled by update()
    html.Section(id="hero", className="hero"),
    html.Section(id="tiles", className="tiles"),
    html.Section(id="dates", className="dates"),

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

    html.Details(className="card", children=[html.Summary("Alle Daten als Tabelle"), data_table()]),
    html.Footer(data_sources()),
])


# --- Callback -----------------------------------------------------------------

@callback(
    Output("hero", "children"),
    Output("tiles", "children"),
    Output("dates", "children"),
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
    """Rebuild all dynamic sections for the current selection.

    Dash calls this function on page load and whenever an input changes. Inputs and
    outputs are matched by position, so the parameters and the returned tuple must
    follow the order of the decorator. To add a chart, add a card() to the layout, an
    Output to the decorator and the figure to the returned tuple.

    Args:
        company: Name of the selected company.
        other: Name of the comparison company, or None.
        metric: Key from data.METRICS, used by the ranking chart.
    """
    # Selecting the same company twice is treated as no comparison.
    if other == company:
        other = None

    # The market value is excluded because the hero section already shows it.
    tiles = [kpi_tile(key, company, other) for key in METRICS if key != "marktkap"]

    return (
        hero(df.loc[company]),
        tiles,
        [data_dates(company, "blue"), data_dates(other, "orange") if other else None],
        charts.ranking_chart(df, metric, company, other),
        charts.profile_chart(df, company, other),
        charts.valuation_chart(df, company, other),
        charts.pe_chart(df, company, other),
        charts.sector_chart(df, company, other),
    )


# Development server only. Debug mode enables hot reloading and an interactive debugger,
# so it must not be exposed publicly. Set the PORT environment variable to change the port.
if __name__ == "__main__":
    app.run(debug=True)
