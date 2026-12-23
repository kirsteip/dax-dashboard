"""Fetch current figures from the Eulerpool API and store them in the database.

Usage:

    python fetch_data.py

The script needs an API key in the file .env (see .env.example). It works in two steps:

    1. update_quotes():  price, market value and dividend yield
    2. update_reports(): revenue and net income

Only outdated figures are requested. If the request limit is reached, the script stops.
The next run continues where the last one ended, so it can safely be run every day.

A full update takes 81 requests: two per company and one for the date of the prices.
"""
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree

import requests

from data import load_companies
from database import connect

API_URL = "https://api.eulerpool.com/api/1/equity"
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
ENV_PATH = Path(__file__).parent / ".env"

# Request limits of the free plan.
DAILY_LIMIT = 100
MONTHLY_LIMIT = 1000

# Number of days until figures are considered outdated and requested again.
QUOTES_MAX_AGE = 7
REPORTS_MAX_AGE = 30

# The API provides no price date with the quotes. It is therefore read from the price
# history of one company and used for all others.
SAP = "DE0007164600"

# Fresenius is listed under a different ISIN than in the CSV file.
API_ISINS = {"DE000FRE5EN2": "DE0005785604"}

# Qiagen is the only company whose figures are provided in US dollars.
USD_COMPANIES = ["NL0015002SN0"]


# --- API requests ------------------------------------------------------------

def read_api_key():
    """Read the API key from the .env file. End the script if there is none."""
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            if line.startswith("EULERPOOL_API_KEY="):
                key = line.removeprefix("EULERPOOL_API_KEY=").strip()
                if key:
                    return key
    sys.exit("No API key found. See .env.example.")


def count_requests(db, start):
    """Count the logged requests whose time starts with the given text, e.g. "2026-12"."""
    query = "SELECT COUNT(*) FROM requests WHERE requested_at LIKE ?"
    return db.execute(query, [start + "%"]).fetchone()[0]


def limit_reached(db):
    """Return True if the daily or monthly request limit is reached.

    Only requests from this database are counted. If the key is also used elsewhere,
    the API itself refuses further requests, see fetch().
    """
    # The API counts days and months in UTC.
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    this_month = today[:7]
    return (count_requests(db, today) >= DAILY_LIMIT
            or count_requests(db, this_month) >= MONTHLY_LIMIT)


def fetch(db, endpoint, isin):
    """Send one request to the API and log it.

    Args:
        db: Database connection.
        endpoint: Name of the API endpoint, e.g. "overview".
        isin: ISIN of the company as given in the CSV file.

    Returns:
        The decoded JSON response, or None if the request failed. The script ends if
        no further requests are possible.
    """
    if limit_reached(db):
        sys.exit("Request limit reached. Run the script again tomorrow to continue.")

    api_isin = API_ISINS.get(isin, isin)
    headers = {"Authorization": f"Bearer {read_api_key()}"}
    try:
        response = requests.get(f"{API_URL}/{endpoint}/{api_isin}", headers=headers, timeout=30)
        status = response.status_code
    except requests.RequestException:
        status = 0

    now = datetime.now(timezone.utc).isoformat()
    db.execute("INSERT INTO requests (requested_at, endpoint, isin, status) VALUES (?, ?, ?, ?)",
               [now, endpoint, isin, status])
    db.commit()

    if status == 200:
        return response.json()
    if status == 401:
        sys.exit("The API key is invalid.")
    if status == 429:
        sys.exit("The API reports that the request limit is reached.")
    print(f"Request failed: {endpoint} for {isin}, status {status}")
    return None


def find_outdated(db, endpoint, max_age):
    """Return the ISINs without a successful request in the last max_age days."""
    oldest = datetime.now(timezone.utc) - timedelta(days=max_age)
    query = "SELECT isin FROM requests WHERE endpoint = ? AND status = 200 AND requested_at > ?"
    recent = [row[0] for row in db.execute(query, [endpoint, oldest.isoformat()])]
    return [isin for isin in load_companies()["isin"] if isin not in recent]


# --- Conversion --------------------------------------------------------------

def fetch_usd_rate():
    """Return how many US dollars one euro is worth (European Central Bank)."""
    response = requests.get(ECB_URL, timeout=30)
    response.raise_for_status()
    for element in ElementTree.fromstring(response.content).iter():
        if element.get("currency") == "USD":
            return float(element.get("rate"))
    sys.exit("The European Central Bank provides no US dollar rate.")


def to_eur(amount, isin, usd_rate):
    """Convert an amount of a company to euros. Return None if there is no amount."""
    # The API uses 0 for missing figures.
    if not amount:
        return None
    if isin in USD_COMPANIES:
        return amount / usd_rate
    return amount


def to_billions(amount):
    """Convert millions to billions. Return None if there is no amount."""
    if amount is None:
        return None
    return amount / 1000


# --- Updates -----------------------------------------------------------------

def fetch_price_date(db):
    """Return the trading day of the latest prices, or None if it is unknown."""
    prices = fetch(db, "quotes", SAP)
    if not prices:
        return None
    seconds = prices[-1]["timestamp"] / 1000  # the API provides milliseconds
    return datetime.fromtimestamp(seconds, timezone.utc).date().isoformat()


def update_quotes(db):
    """Update price, market value and dividend yield of all outdated companies."""
    outdated = find_outdated(db, "overview", QUOTES_MAX_AGE)
    print(f"Quotes to update: {len(outdated)}")
    if not outdated:
        return

    usd_rate = fetch_usd_rate()
    price_date = fetch_price_date(db)

    for isin in outdated:
        overview = fetch(db, "overview", isin)
        if overview is None:
            continue

        price = to_eur(overview["price"], isin, usd_rate)
        market_cap = to_billions(to_eur(overview["marketCap"], isin, usd_rate))
        dividend_yield = overview["dividendYield"] or None

        # REPLACE overwrites an existing row of the same company and day.
        db.execute(
            "INSERT OR REPLACE INTO quotes "
            "(isin, fetched_on, price_date, price, market_cap, dividend_yield) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [isin, date.today().isoformat(), price_date, price, market_cap, dividend_yield])
        db.commit()


def update_reports(db):
    """Update revenue and net income of all outdated companies."""
    outdated = find_outdated(db, "income-statement-quarterly", REPORTS_MAX_AGE)
    print(f"Reports to update: {len(outdated)}")
    if not outdated:
        return

    usd_rate = fetch_usd_rate()

    for isin in outdated:
        reports = fetch(db, "income-statement-quarterly", isin)
        if reports is None:
            continue

        for report in reports:
            # Skip estimates. They are marked with an "e", e.g. "2027-12-31e".
            if report["period"].endswith("e"):
                continue

            revenue = to_billions(to_eur(report["revenue"], isin, usd_rate))
            net_income = to_billions(to_eur(report["netIncome"], isin, usd_rate))
            db.execute(
                "INSERT OR REPLACE INTO reports "
                "(isin, period, fetched_on, revenue, net_income) VALUES (?, ?, ?, ?, ?)",
                [isin, report["period"], date.today().isoformat(), revenue, net_income])
        db.commit()


def main():
    """Update all outdated figures."""
    db = connect()
    update_quotes(db)
    update_reports(db)
    db.close()
    print("Done. Restart the app to show the new figures.")


if __name__ == "__main__":
    main()
