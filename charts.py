"""
charts.py - all charts of the dashboard.

There is one function per chart. They all work the same way:
    1. prepare the data
    2. create a figure (fig) and draw the data
    3. adjust the axes
    4. return the finished figure

Two parameters appear in every function:
    company = the selected company (blue)
    other   = the company to compare with (orange), or None if nothing is selected
"""
# Plotly draws the charts. "go" (graph objects) contains bars, points, lines, ...
import plotly.graph_objects as go

from data import METRICS, format_value

# Colors as hex codes. They are defined once here and used everywhere below.
BLUE = "#257de0"    # selected company
ORANGE = "#f47230"  # company to compare with
GRAY = "#c9ced6"    # all other companies
INK = "#191919"     # important text
MUTED = "#666666"   # less important text
GRID = "#e7e7e7"    # grid lines


# --- Helper functions --------------------------------------------------------

def pick_colors(names, company, other):
    """Return one color per name: blue, orange or gray."""
    special = {company: BLUE, other: ORANGE}
    # get(name, GRAY) means: use the special color if there is one, otherwise gray.
    return [special.get(name, GRAY) for name in names]


def style(fig, height):
    """Give every chart the same look. Each chart calls this function at the end."""
    fig.update_layout(
        height=height,                       # height in pixels
        margin=dict(l=8, r=16, t=8, b=8),    # space at the left, right, top, bottom
        paper_bgcolor="white",               # background around the chart
        plot_bgcolor="white",                # background behind the data
        showlegend=False,
        separators=",.",                     # German numbers: decimal comma, thousands dot
        bargap=0.35,                         # space between bars (0 = none, 1 = only space)
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", size=12, color=MUTED),
        # hoverlabel is the small box that appears when the mouse is over a data point
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(color=INK, size=13)),
    )
    # automargin makes room for long labels, so that they are not cut off.
    fig.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True)
    # The two spaces in ticksuffix create a small gap between label and chart.
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, ticksuffix="  ")
    return fig


# --- Charts ------------------------------------------------------------------

def ranking_chart(df, metric, company, other):
    """Bar chart: all companies, sorted by one metric."""
    # Remove companies without a value, then sort from low to high.
    # Plotly draws from bottom to top, so the highest value ends up at the top.
    data = df.dropna(subset=[metric]).sort_values(metric)

    # The values as nicely formatted text, e.g. "211,6 Mrd. €"
    values = [format_value(value, metric) for value in data[metric]]

    # A list of True/False: is this one of the two selected companies?
    selected = data["name"].isin([company, other])

    fig = go.Figure(go.Bar(
        x=data[metric],     # length of the bars
        y=data["name"],     # one bar per company
        orientation="h",    # h = horizontal
        marker=dict(color=pick_colors(data["name"], company, other), cornerradius=4),
        # Only the selected companies get a number next to their bar.
        # zip() walks through both lists at the same time.
        text=[value if show else "" for value, show in zip(values, selected)],
        textposition="outside",
        textfont=dict(color=INK, size=13),
        cliponaxis=False,   # do not cut off text at the edge of the chart
        # customdata is extra information that we can use in the hover box.
        customdata=values,
        # %{y} and %{customdata} are placeholders that Plotly fills in.
        # <b> is bold, <br> a new line, <extra></extra> hides an unneeded extra box.
        hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
    ))

    # dtick=1 means: show every company name and do not skip any.
    fig.update_yaxes(showgrid=False, dtick=1)

    # Leave some space for the numbers next to the bars.
    # If there are negative values (a loss), we need space on the left side too.
    low, high = data[metric].min(), data[metric].max()
    fig.update_xaxes(range=[low - high * 0.25 if low < 0 else 0, high * 1.4])
    return style(fig, 900)


def profile_chart(df, company, other):
    """Dot chart: which rank does the company have in each metric? (1 = highest value)"""
    # Take only the label from each entry in METRICS and ignore unit and decimals.
    labels = [label for label, _, _ in METRICS.values()]
    fig = go.Figure()  # start with an empty figure

    # Draw the comparison first and the selected company second,
    # so that blue is on top if both dots are in the same place.
    for name, color in [(other, ORANGE), (company, BLUE)]:
        if name is None:
            continue  # nothing selected for comparison: skip this round

        # rank() sorts all companies by a metric and returns their position.
        # ascending=False: the highest value gets rank 1.
        # method="min": companies with equal values share the better rank.
        # [name] at the end picks the rank of our company.
        ranks = [df[metric].rank(ascending=False, method="min")[name] for metric in METRICS]
        values = [format_value(df.loc[name, metric], metric) for metric in METRICS]

        fig.add_scatter(
            x=ranks, y=labels, mode="markers", name=name, customdata=values,
            marker=dict(size=15, color=color, line=dict(color="white", width=2)),
            # In an f-string, {{ and }} create normal { and } characters.
            # So %{{y}} becomes %{y}, which is the placeholder for Plotly.
            hovertemplate=f"<b>{name}</b><br>%{{y}}: %{{customdata}}<br>Rang %{{x}}<extra></extra>",
        )

    # The range goes from 41 down to 0, so rank 1 is on the right side.
    # tickvals = where to put labels, ticktext = what to write there.
    fig.update_xaxes(range=[41, 0], tickvals=[40, 30, 20, 10, 1], showgrid=False,
                     ticktext=["Rang 40", "30", "20", "10", "Rang 1"])
    # labels[::-1] is the list in reverse order, because Plotly starts at the bottom.
    # The range adds a little space above and below the 7 rows (numbered 0 to 6).
    fig.update_yaxes(categoryorder="array", categoryarray=labels[::-1], range=[-0.6, 6.6])
    return style(fig, 340)


def valuation_chart(df, company, other):
    """Scatter chart: revenue (x) compared to market value (y)."""
    selected = df["name"].isin([company, other])
    fig = go.Figure()

    # Dashed line on which market value and revenue are equal.
    # Two points are enough to draw a straight line.
    fig.add_scatter(x=[0.6, 400], y=[0.6, 400], mode="lines", hoverinfo="skip",
                    line=dict(color=MUTED, width=1.5, dash="6px,4px"))

    # Draw in two rounds: first the small gray dots, then the big selected ones on top.
    # "~" means "not": df[~selected] contains all rows that are not selected.
    for data, size in [(df[~selected], 11), (df[selected], 16)]:
        fig.add_scatter(
            x=data["umsatz"], y=data["marktkap"], text=data["name"],
            # Only the big dots show the company name.
            mode="markers+text" if size == 16 else "markers",
            textposition="top center", textfont=dict(color=INK, size=13),
            marker=dict(size=size, color=pick_colors(data["name"], company, other),
                        line=dict(color="white", width=2)),
            # :.1f means one decimal place
            hovertemplate="<b>%{text}</b><br>Umsatz: %{x:.1f} Mrd. €"
                          "<br>Börsenwert: %{y:.1f} Mrd. €<extra></extra>",
        )

    # Logarithmic axes: every step multiplies the value by 10 (1, 10, 100).
    # Without them, a few giants would squeeze all small companies into one corner.
    # Careful: "range" expects powers of 10 here. [-0.3, 3] means 10^-0.3 to 10^3,
    # which is 0.5 to 1000. The same is true for x and y of the annotation below.
    fig.update_xaxes(type="log", title="Umsatz in Mrd. €", range=[-0.3, 3],
                     tickvals=[1, 10, 100])
    fig.update_yaxes(type="log", title="Börsenwert in Mrd. €", range=[0.6, 2.6],
                     tickvals=[5, 10, 50, 100, 200])

    # Write a label next to the dashed line.
    fig.add_annotation(x=0.65, y=0.68, text="Börsenwert = Umsatz", showarrow=False,
                       xanchor="right", xshift=-6, bgcolor="white", font=dict(color=MUTED))
    return style(fig, 450)


def pe_chart(df, company, other):
    """
    Dumbbell chart: price-earnings ratio (German: KGV) within the sector.

    Ring = today, filled dot = expected. The line connects both values.
    """
    # Keep all companies of the same sector, plus the one we compare with.
    # "|" means "or". Each condition is a list of True/False, one entry per company.
    same_sector = df["sektor"] == df.loc[company, "sektor"]
    data = df[same_sector | (df["name"] == other)].sort_values("kgv_erwartet", ascending=False)
    colors = pick_colors(data["name"], company, other)
    fig = go.Figure()

    # Draw one line with two markers per company.
    # iterrows() goes through the table row by row and returns (row label, row).
    for (name, row), color in zip(data.iterrows(), colors):
        fig.add_scatter(
            x=[row["kgv"], row["kgv_erwartet"]], y=[name, name],
            mode="lines+markers", line=dict(color=color, width=2),
            # First marker white (looks like a ring), second marker filled.
            marker=dict(size=13, color=["white", color], line=dict(color=color, width=2)),
            customdata=["KGV heute", "KGV erwartet"],
            hovertemplate="<b>%{y}</b><br>%{customdata}: %{x:.1f}<extra></extra>",
        )

    # Logarithmic axis again, see valuation_chart: 10^0.4 = 2.5 and 10^2.1 = 126
    fig.update_xaxes(type="log", tickvals=[3, 5, 10, 20, 50, 100], range=[0.4, 2.1])
    # One empty row above and below looks better if there are only a few companies.
    fig.update_yaxes(showgrid=False, range=[-1, len(data)])
    return style(fig, 340)


def sector_chart(df, company, other):
    """Bar chart: how much weight does each sector have in the DAX?"""
    # groupby() puts all companies of a sector together, sum() adds up their weights.
    weights = df.groupby("sektor")["gewicht"].sum().sort_values()

    # Find the sectors to highlight. If both companies are in the same sector,
    # the second entry of the dictionary wins and the bar is blue.
    other_sector = df.loc[other, "sektor"] if other else None
    colors = {other_sector: ORANGE, df.loc[company, "sektor"]: BLUE}

    fig = go.Figure(go.Bar(
        x=weights, y=weights.index, orientation="h",
        marker=dict(color=[colors.get(sector, GRAY) for sector in weights.index], cornerradius=4),
        texttemplate="%{x:.1f} %", textposition="outside", textfont=dict(color=INK),
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:.1f} % des DAX<extra></extra>",
    ))
    # Every bar already shows its number, so we can hide the x axis.
    fig.update_xaxes(visible=False, range=[0, weights.max() * 1.15])
    fig.update_yaxes(showgrid=False)
    return style(fig, 340)
