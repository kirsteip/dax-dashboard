"""Data access and number formatting for the DAX 40 dashboard.

This module is independent of Dash and Plotly. To use a different data source,
replace the body of load_data() and keep the DataFrame structure it documents.
"""
import pandas as pd

# Maps CSV headers to the column names used in the code. Only these columns are loaded.
# Some headers contain a reporting date: when updating the CSV, adjust the headers here
# and the dates in the page footer (app.py).
COLUMNS = {
    "Name": "name",
    "Ticker": "ticker",
    "Sitz": "sitz",
    "Branche": "branche",
    "Sektor (international)": "sektor",
    "Im DAX seit": "dax_seit",
    "Indexgewicht % (07.11.2026)": "gewicht",
    "Kurs EUR (17.12.2026)": "kurs",
    "Marktkapitalisierung Mrd. EUR (17.12.2026)": "marktkap",
    "Umsatz Mrd. EUR (12 Monate)": "umsatz",
    "Nettogewinn Mrd. EUR (12 Monate)": "gewinn",
    "KGV (P/E)": "kgv",
    "KGV erwartet (Forward P/E)": "kgv_erwartet",
    "Dividendenrendite %": "rendite",
    "Mitarbeiter": "mitarbeiter",
    "Bemerkung": "bemerkung",
}

# Metrics shown in the dashboard: column -> (label, unit, decimal places).
# The order determines the display order. New entries appear automatically in the ranking
# dropdown, the tiles, the profile chart and the data table. Two sizes are fixed and need
# adjusting: the y-axis range in charts.profile_chart() and the .tiles grid in style.css.
METRICS = {
    "marktkap": ("Marktkapitalisierung", "Mrd. €", 1),
    "umsatz": ("Umsatz", "Mrd. €", 1),
    "gewinn": ("Nettogewinn", "Mrd. €", 2),
    "marge": ("Gewinnmarge", "%", 1),
    "kgv": ("KGV", "", 1),
    "rendite": ("Dividendenrendite", "%", 2),
    "mitarbeiter": ("Mitarbeiter", "", 0),
}


def load_data():
    """Load the dataset from data/dax_data.csv.

    The path is relative, so the app must be started from the project root.

    Returns:
        pandas.DataFrame: One row per company, indexed by company name. Contains all
        columns from COLUMNS (monetary totals in EUR billions, dax_seit as datetime)
        plus the derived column "marge" (net profit margin in percent). Missing
        values are NaN.

    Raises:
        FileNotFoundError: If the CSV file does not exist.
        KeyError: If a column listed in COLUMNS is missing from the CSV file.
    """
    # utf-8-sig strips the byte order mark at the start of the file, which would
    # otherwise become part of the first column name.
    df = pd.read_csv("data/dax_data.csv", sep=";", encoding="utf-8-sig")
    df = df[list(COLUMNS)].rename(columns=COLUMNS)
    df["dax_seit"] = pd.to_datetime(df["dax_seit"])
    df["marge"] = df["gewinn"] / df["umsatz"] * 100

    # Keep "name" as a column as well, since the charts use it for labels and filters.
    return df.set_index("name", drop=False)


def format_number(value, unit, decimals):
    """Format a number using German separators, e.g. 1234.5 -> "1.234,5 €".

    Args:
        value: Number to format. NaN is rendered as an en dash.
        unit: Unit appended after a non-breaking space, or "" for none.
        decimals: Number of decimal places.

    Returns:
        str: The formatted number.
    """
    if pd.isna(value):
        return "–"

    # Swap the separators via a temporary space. This avoids a dependency on the
    # system locale, which may not be installed on the server.
    text = f"{value:,.{decimals}f}"
    text = text.replace(",", " ").replace(".", ",").replace(" ", ".")

    # strip() removes the trailing non-breaking space if there is no unit.
    return f"{text}\u00a0{unit}".strip()


def format_value(value, metric):
    """Format a value with the unit and precision defined for the metric in METRICS."""
    _, unit, decimals = METRICS[metric]
    return format_number(value, unit, decimals)
