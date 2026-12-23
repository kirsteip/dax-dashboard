"""SQLite database with the current figures of all companies.

fetch_data.py writes to the database, data.py reads from it. All amounts are in euros,
dates are stored as text in the format YYYY-MM-DD.
"""
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "data" / "dax.db"

CREATE_TABLES = """
-- One row per company and day. Older rows are kept as a price history.
CREATE TABLE IF NOT EXISTS quotes (
    isin           TEXT,
    fetched_on     TEXT,    -- day of the API request
    price_date     TEXT,    -- trading day of the price, empty if unknown
    price          REAL,    -- EUR
    market_cap     REAL,    -- EUR billions
    dividend_yield REAL,    -- percent
    PRIMARY KEY (isin, fetched_on)
);

-- One row per company and reporting period (a quarter or half a year).
CREATE TABLE IF NOT EXISTS reports (
    isin       TEXT,
    period     TEXT,        -- last day of the reporting period
    fetched_on TEXT,        -- day of the API request
    revenue    REAL,        -- EUR billions
    net_income REAL,        -- EUR billions
    PRIMARY KEY (isin, period)
);

-- Log of all API requests, used to respect the request limits.
CREATE TABLE IF NOT EXISTS requests (
    requested_at TEXT,      -- date and time in UTC
    endpoint     TEXT,
    isin         TEXT,
    status       INTEGER    -- HTTP status code, 0 if there was no response
);
"""


def connect():
    """Open the database and return the connection. Missing tables are created."""
    db = sqlite3.connect(DB_PATH)
    db.executescript(CREATE_TABLES)
    return db


def load_current_figures(isins):
    """Load the latest figures of all companies.

    Args:
        isins: ISINs of the companies to load.

    Returns:
        pandas.DataFrame: One row per company, indexed by ISIN. The column names match
        those in data.py. Returns None if the figures of a company are missing, for
        example because fetch_data.py has not been run yet.
    """
    if not DB_PATH.exists():
        return None

    db = connect()
    quotes = pd.read_sql("SELECT * FROM quotes ORDER BY fetched_on", db)
    reports = pd.read_sql("SELECT * FROM reports ORDER BY period", db)
    db.close()

    rows = []
    for isin in isins:
        company_quotes = quotes[quotes["isin"] == isin]
        company_reports = reports[reports["isin"] == isin]
        if company_quotes.empty or company_reports.empty:
            return None

        # Both tables are sorted by date, so the last row is the latest one.
        quote = company_quotes.iloc[-1]
        report = company_reports.iloc[-1]
        revenue, net_income = last_12_months(company_reports)

        rows.append({
            "isin": isin,
            "kurs": quote["price"],
            "marktkap": quote["market_cap"],
            "rendite": quote["dividend_yield"],
            "umsatz": revenue,
            "gewinn": net_income,
            "kgv": price_earnings_ratio(quote["market_cap"], net_income),
            "kurs_vom": quote["price_date"],
            "kurs_abruf": quote["fetched_on"],
            "bericht_bis": report["period"],
            "bericht_abruf": report["fetched_on"],
        })
    return pd.DataFrame(rows).set_index("isin")


def price_earnings_ratio(market_cap, net_income):
    """Return the price-earnings ratio, or None if the company makes no profit."""
    if net_income > 0:
        return market_cap / net_income
    return None


def last_12_months(reports):
    """Add up the revenue and net income of the last 12 months.

    Most companies report every three months, some every six months. The function goes
    back from the latest report until the reports cover 12 months.

    Args:
        reports: DataFrame with the reports of one company, oldest first.

    Returns:
        tuple: (revenue, net_income). A value is NaN if it is missing in one of the
        reports or if the reports do not cover exactly 12 months.
    """
    reports = remove_included_quarters(reports.to_dict("records"))

    months = 0
    revenue = 0
    net_income = 0
    position = len(reports) - 1  # start with the latest report

    # The oldest report is skipped, because its length is unknown without a predecessor.
    while months < 12 and position > 0:
        report = reports[position]
        previous = reports[position - 1]
        months += months_between(previous["period"], report["period"])
        # Missing values are NaN. Adding NaN to a number results in NaN.
        revenue += report["revenue"]
        net_income += report["net_income"]
        position -= 1

    if months != 12:
        return float("nan"), float("nan")
    return revenue, net_income


def remove_included_quarters(reports):
    """Remove quarters that are already part of the following half-year report.

    For some companies, the API lists a first quarter that is exactly half of the
    half-year figures. Counting both would inflate the total.
    """
    result = []
    for position, report in enumerate(reports):
        is_last = position == len(reports) - 1
        if is_last or not is_half_of(report, reports[position + 1]):
            result.append(report)
    return result


def is_half_of(report, following):
    """Return True if both figures are half of those in the following report."""
    for column in ["revenue", "net_income"]:
        expected = following[column] / 2
        # Allow a deviation of 1 %, because the figures are rounded.
        if not abs(report[column] - expected) <= 0.01 * abs(expected):
            return False
    return True


def months_between(start, end):
    """Return the number of months between two dates in the format YYYY-MM-DD."""
    start = date.fromisoformat(start)
    end = date.fromisoformat(end)
    return (end.year - start.year) * 12 + end.month - start.month
