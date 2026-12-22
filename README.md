# DAX 40 Dashboard

An interactive dashboard for exploring and comparing key figures of the 40 companies in the DAX,
built with [Dash](https://dash.plotly.com), [Plotly](https://plotly.com/python/) and
[pandas](https://pandas.pydata.org). The user interface is in German.

Live demo: [app.kirstein.cloud](https://app.kirstein.cloud)

![Dashboard comparing SAP and Allianz](docs/screenshot.jpg)

> **Note:** All data currently comes from a single static file (`data/dax_data.csv`) and is not updated
> automatically. See [Roadmap](#roadmap) for the planned next step.

## Features

- Select a company and optionally compare it with a second one
- Key figures shown next to the DAX median
- Ranking of all companies by a selectable metric
- Rank profile, market value vs. revenue, price-earnings ratios within the sector, and sector weights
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

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Page layout and interaction |
| `charts.py` | One function per chart |
| `data.py` | Loads the CSV file and formats numbers |
| `assets/style.css` | Styling |
| `data/dax_data.csv` | Dataset |
| `docs/screenshot.jpg` | Image used in this README |

## Chart selection

The dataset is a snapshot without a time dimension. It is suited to comparisons, not to price histories.

| Chart | Question | Rationale |
|---|---|---|
| Ranking and sectors (bars) | Which company or sector is larger? | Positions along a common scale are judged more accurately than angles and areas, so no pie charts are used. |
| Profile (dots) | Where does a company rank in the DAX? | Ranks are robust to outliers, which are common in financial ratios. |
| Market value and revenue (scatter) | How does the market value a company relative to its revenue? | Firm sizes are highly skewed, hence the logarithmic axes. |
| Price-earnings ratio (dumbbell) | How does the expected ratio differ from today's? | Compared within the sector, on a logarithmic axis because of outliers. |

## Notes on the data

- Share prices and market values are as of 17 December 2026, index weights as of 7 November 2026.
  Revenue and profit cover the last 12 months.
- The profit margin is calculated as net profit divided by revenue.
- For banks, the revenue column contains total income. Their margins are only partly comparable with those of
  industrial companies.
- Missing values are shown as "–" (Bayer's price-earnings ratio due to a loss, Zalando's dividend yield).
- Remarks on individual companies are stored in the `Bemerkung` column and displayed in the dashboard.

## Roadmap

- **Dynamic data:** retrieve the data dynamically from an external source instead of the static CSV file.

## License

The source code is available under the [MIT License](LICENSE). The license does not cover the dataset in `data/`,
which contains figures from third-party sources.

---

This project is for informational purposes only and does not constitute investment advice.
