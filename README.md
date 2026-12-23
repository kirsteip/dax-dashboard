# DAX 40 Dashboard

An interactive dashboard for exploring and comparing key figures of the 40 companies in the DAX,
built with [Dash](https://dash.plotly.com), [Plotly](https://plotly.com/python/) and
[pandas](https://pandas.pydata.org). The user interface is in German.

Live demo: [app.kirstein.cloud](https://app.kirstein.cloud)

![Dashboard comparing SAP and Allianz](docs/screenshot.jpg)

> **Note:** The app works out of the box with a static dataset (`data/dax_data.csv`). Current figures can be
> loaded from the [Eulerpool API](https://eulerpool.com/financial-data-api), see [Updating the data](#updating-the-data).

## Features

- Select a company and optionally compare it with a second one
- Key figures shown next to the DAX median
- Ranking of all companies by a selectable metric
- Rank profile, market value vs. revenue, price-earnings ratios within the sector, and sector weights
- Current figures from an API, stored in a local SQLite database
- Date of the figures and date of retrieval shown for each selected company
- Full data table and a responsive layout for smaller screens

## Getting started

Tested with Python 3.13.

```bash
git clone https://github.com/kirsteip/dax-dashboard.git
cd dax-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open <http://localhost:8050>. If the port is already in use, run `PORT=8051 python app.py`.

## Updating the data

`fetch_data.py` retrieves current figures and stores them in `data/dax.db`. It requires a free
[API key](https://eulerpool.com/developers/register).

```bash
cp .env.example .env      # then enter the key in .env
python fetch_data.py
```

Restart the app afterwards. The script respects the limits of the free plan (100 requests per day, 1,000 per month):

- A full update takes 81 requests. Quotes are refreshed after 7 days, financial reports after 30 days.
- Every request is logged in the database. The script stops at the limit, and the next run continues from there.
- It is safe to run the script daily, e.g. with cron. If all data is recent, no requests are sent.

The app uses the database once it contains every company, and the CSV file until then.

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Page layout and interaction |
| `charts.py` | One function per chart |
| `data.py` | Loads the data and formats numbers |
| `database.py` | Reads the current figures from the SQLite database |
| `fetch_data.py` | Updates the database from the API |
| `assets/style.css` | Styling |
| `data/dax_data.csv` | Company details and static dataset |
| `data/dax.db` | Current figures, created by `fetch_data.py` (not in the repository) |
| `docs/screenshot.jpg` | Image used in this README |

## Chart selection

The charts show the latest figures only. They are suited to comparisons, not to price histories.

| Chart | Question | Rationale |
|---|---|---|
| Ranking and sectors (bars) | Which company or sector is larger? | Positions along a common scale are judged more accurately than angles and areas, so no pie charts are used. |
| Profile (dots) | Where does a company rank in the DAX? | Ranks are robust to outliers, which are common in financial ratios. |
| Market value and revenue (scatter) | How does the market value a company relative to its revenue? | Firm sizes are highly skewed, hence the logarithmic axes. |
| Price-earnings ratio (dumbbell) | How does the expected ratio differ from today's? | Compared within the sector, on a logarithmic axis because of outliers. |

## Notes on the data

- Price, market value, revenue, profit, price-earnings ratio and dividend yield come from the database, if available.
  Employees, index weights and the expected price-earnings ratio always come from the CSV file.
- In the CSV file, prices and market values are as of 17 December 2026, index weights as of 7 November 2026.
- Revenue and profit cover the last 12 months. For the database, they are calculated from quarterly or half-year
  reports, and the price-earnings ratio is the market value divided by this profit.
- Amounts in US dollars (Qiagen) are converted at the current reference rate of the European Central Bank.
- The profit margin is calculated as net profit divided by revenue.
- The revenue of banks and insurers depends on the definition used by the source and is only partly comparable with
  that of industrial companies. The same applies to their margins.
- Missing values are shown as "–", e.g. the price-earnings ratio of companies that make a loss.
- Remarks on individual companies are stored in the `Bemerkung` column and displayed in the dashboard.

## Roadmap

- **Price history:** every update adds a snapshot to the database, which allows charts over time in the future.

## License

The source code is available under the [MIT License](LICENSE). The license does not cover the dataset in `data/`,
which contains figures from third-party sources. Data retrieved from the API is subject to the
[terms of Eulerpool](https://eulerpool.com/financial-data-api/licensing).

---

This project is for informational purposes only and does not constitute investment advice.
