"""Data access and number formatting for the DAX 40 dashboard.

The data comes from two sources:

    data/dax_data.csv  company details and a snapshot of all metrics
    data/dax.db        current figures, created by fetch_data.py (optional)

Without a complete database, the app uses the CSV file only. This module is independent
of Dash and Plotly.
"""
from pathlib import Path

import pandas as pd

from database import load_current_figures

CSV_PATH = Path(__file__).parent / "data" / "dax_data.csv"

# Maps CSV headers to the column names used in the code. Only these columns are loaded.
# Some headers contain a reporting date: when updating the CSV, adjust the headers here,
# CSV_PRICE_DATE below and the dates in the page footer (app.py).
COLUMNS = {
    "Name": "name",
    "Ticker": "ticker",
    "ISIN": "isin",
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

# Date of the prices in the CSV file.
CSV_PRICE_DATE = "2026-12-17"

# Columns with the dates of the figures.
DATE_COLUMNS = [
    "kurs_vom",       # trading day of the price
    "kurs_abruf",     # day on which the price was fetched
    "bericht_bis",    # end of the latest reporting period
    "bericht_abruf",  # day on which the reports were fetched
]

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


def load_companies():
    """Load the CSV file and return one row per company with the columns from COLUMNS."""
    # utf-8-sig strips the byte order mark at the start of the file, which would
    # otherwise become part of the first column name.
    df = pd.read_csv(CSV_PATH, sep=";", encoding="utf-8-sig")
    df = df[list(COLUMNS)].rename(columns=COLUMNS)
    df["dax_seit"] = pd.to_datetime(df["dax_seit"])
    return df


def load_data():
    """Load the dataset for the dashboard.

    Returns:
        pandas.DataFrame: One row per company, indexed by company name. Contains the
        columns from COLUMNS and DATE_COLUMNS plus "marge" (net profit margin in
        percent). Revenue, profit and market value are in EUR billions. Missing values
        are NaN, missing dates are NaT.

        df.attrs["source"] tells where the figures come from: "database" or "csv".
    """
    df = load_companies().set_index("isin", drop=False)
    current = load_current_figures(df.index)

    if current is None:
        source = "csv"
        for column in DATE_COLUMNS:
            df[column] = None
        df["kurs_vom"] = CSV_PRICE_DATE
    else:
        source = "database"
        # Replace the figures from the CSV file. Missing values stay empty instead of
        # showing the older value from the CSV file.
        for column in current.columns:
            df[column] = current[column]

    for column in DATE_COLUMNS:
        df[column] = pd.to_datetime(df[column])
    df["marge"] = df["gewinn"] / df["umsatz"] * 100

    # Keep "name" as a column as well, since the charts use it for labels and filters.
    df = df.set_index("name", drop=False)
    df.attrs["source"] = source
    return df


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


def format_date(day):
    """Format a date the German way, e.g. "22.12.2026". Missing dates become "unbekannt"."""
    if pd.isna(day):
        return "unbekannt"
    return day.strftime("%d.%m.%Y")
