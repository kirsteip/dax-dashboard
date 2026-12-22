"""
data.py - loads the DAX data and formats numbers.

This file knows nothing about charts or the web page.
Keeping these things separate makes each file easier to understand.
"""
# pandas is the standard library for tables in Python. "pd" is its usual short name.
import pandas as pd

# The CSV file has long column names. This dictionary maps each long name
# to a short one, so we can write df["umsatz"] later on.
# Pattern:  "name in the CSV": "name in our code"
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

# All key figures (metrics) that the dashboard shows.
# Pattern:  "column": ("label on the page", "unit", number of decimal places)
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
    """Read the CSV file and return a table (DataFrame) with one row per company."""
    # The columns are separated by ";". The encoding "utf-8-sig" makes sure that
    # umlauts are read correctly and removes an invisible marker at the file start.
    df = pd.read_csv("data/dax_data.csv", sep=";", encoding="utf-8-sig")

    # Keep only the columns listed in COLUMNS, then give them their short names.
    df = df[list(COLUMNS)].rename(columns=COLUMNS)

    # Turn text like "1995-09-18" into a real date, so we can ask for its year.
    df["dax_seit"] = pd.to_datetime(df["dax_seit"])

    # Calculate a new column: how many percent of the revenue remain as profit?
    # pandas does this for all rows at once, we do not need a loop.
    df["marge"] = df["gewinn"] / df["umsatz"] * 100

    # Use the company name as row label. Now df.loc["SAP"] returns the SAP row.
    # drop=False keeps "name" as a normal column as well.
    return df.set_index("name", drop=False)


def format_number(value, unit, decimals):
    """Format a number the German way, e.g. 1234.5 -> '1.234,5 €'."""
    # Some values are missing in the CSV. pandas calls them NaN ("not a number").
    if pd.isna(value):
        return "–"

    # Python formats numbers the English way: 1,234.5
    # The "," adds thousands separators, ".1f" means one decimal place.
    text = f"{value:,.{decimals}f}"

    # Swap "," and "." to get the German way: 1.234,5
    # The space is only a temporary placeholder, so that we do not mix them up.
    text = text.replace(",", " ").replace(".", ",").replace(" ", ".")

    # \u00a0 is a space that never breaks into a new line ("5" and "€" stay together).
    # strip() removes this space again if there is no unit.
    return f"{text}\u00a0{unit}".strip()


def format_value(value, metric):
    """Format the value of a metric. Unit and decimals are looked up in METRICS."""
    # Each entry has three parts. "_" means: we do not need this part (the label).
    _, unit, decimals = METRICS[metric]
    return format_number(value, unit, decimals)
