"""Plotly charts for the DAX 40 dashboard.

Each chart function returns a new plotly.graph_objects.Figure and does not modify its
input. Common parameters:

    df:      DataFrame as returned by data.load_data()
    company: name of the selected company, highlighted in blue
    other:   name of the comparison company, highlighted in orange, or None

Hover labels and axis titles are in German, matching the user interface.
"""
import plotly.graph_objects as go

from data import METRICS, format_value

# Color palette. BLUE and ORANGE must match --blue and --orange in assets/style.css.
BLUE = "#257de0"    # selected company
ORANGE = "#f47230"  # comparison company
GRAY = "#c9ced6"    # all other companies
INK = "#191919"     # primary text
MUTED = "#666666"   # secondary text
GRID = "#e7e7e7"    # grid lines and borders


# --- Helpers -----------------------------------------------------------------

def pick_colors(names, company, other):
    """Return a list with the highlight color for each company in names."""
    special = {company: BLUE, other: ORANGE}
    return [special.get(name, GRAY) for name in names]


def style(fig, height):
    """Apply the shared layout to a figure and return it.

    Args:
        fig: Figure to style. It is modified in place.
        height: Chart height in pixels. The width adapts to the container.
    """
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=16, t=8, b=8),
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False,     # the colors are explained by the dropdown labels
        separators=",.",      # German number format: decimal comma, thousands dot
        bargap=0.35,
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", size=12, color=MUTED),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(color=INK, size=13)),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True)
    # The blank tick suffix adds a gap between the labels and the plot area.
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, ticksuffix="  ")
    return fig


# --- Charts ------------------------------------------------------------------

def ranking_chart(df, metric, company, other):
    """Horizontal bar chart of all companies, sorted by a metric (highest on top).

    Companies without a value are omitted. Only highlighted bars carry a value label;
    all other values are available on hover.

    Args:
        metric: Key from data.METRICS.
    """
    # Ascending order, because Plotly draws horizontal bars from bottom to top.
    data = df.dropna(subset=[metric]).sort_values(metric)
    values = [format_value(value, metric) for value in data[metric]]
    selected = data["name"].isin([company, other])

    fig = go.Figure(go.Bar(
        x=data[metric],
        y=data["name"],
        orientation="h",
        marker=dict(color=pick_colors(data["name"], company, other), cornerradius=4),
        text=[value if show else "" for value, show in zip(values, selected)],
        textposition="outside",
        textfont=dict(color=INK, size=13),
        cliponaxis=False,
        customdata=values,
        # <extra></extra> removes the secondary box with the trace name.
        hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
    ))

    # Label every bar; by default Plotly skips labels when space is limited.
    fig.update_yaxes(showgrid=False, dtick=1)

    # Reserve space for the value labels, on the left only if there are negative values.
    low, high = data[metric].min(), data[metric].max()
    fig.update_xaxes(range=[low - high * 0.25 if low < 0 else 0, high * 1.4])
    return style(fig, 900)


def profile_chart(df, company, other):
    """Dot plot of the company's rank within the DAX for each metric.

    Rank 1 is the highest value, which is not necessarily the best one (e.g. for the
    price-earnings ratio). Metrics without a value have no dot.
    """
    labels = [label for label, _, _ in METRICS.values()]
    fig = go.Figure()

    # Draw the selected company last, so that it stays visible if both ranks are equal.
    for name, color in [(other, ORANGE), (company, BLUE)]:
        if name is None:
            continue

        # method="min": companies with equal values share the better rank.
        ranks = [df[metric].rank(ascending=False, method="min")[name] for metric in METRICS]
        values = [format_value(df.loc[name, metric], metric) for metric in METRICS]

        fig.add_scatter(
            x=ranks, y=labels, mode="markers", name=name, customdata=values,
            marker=dict(size=15, color=color, line=dict(color="white", width=2)),
            # Doubled braces escape the Plotly placeholders inside the f-string.
            hovertemplate=f"<b>{name}</b><br>%{{y}}: %{{customdata}}<br>Rang %{{x}}<extra></extra>",
        )

    # Reversed axis with rank 1 on the right. The range assumes 40 companies.
    fig.update_xaxes(range=[41, 0], tickvals=[40, 30, 20, 10, 1], showgrid=False,
                     ticktext=["Rang 40", "30", "20", "10", "Rang 1"])
    # Reversed labels, so that the first metric is on top. The range assumes 7 metrics
    # (positions 0 to 6) and must be adjusted if METRICS changes.
    fig.update_yaxes(categoryorder="array", categoryarray=labels[::-1], range=[-0.6, 6.6])
    return style(fig, 340)


def valuation_chart(df, company, other):
    """Scatter plot of market value against revenue on logarithmic axes.

    The dashed reference line marks where market value equals revenue. Companies above
    it are valued at more than one year of revenue.
    """
    selected = df["name"].isin([company, other])
    fig = go.Figure()

    fig.add_scatter(x=[0.6, 400], y=[0.6, 400], mode="lines", hoverinfo="skip",
                    line=dict(color=MUTED, width=1.5, dash="6px,4px"))

    # Separate traces keep the highlighted companies on top of the gray ones.
    for data, size in [(df[~selected], 11), (df[selected], 16)]:
        fig.add_scatter(
            x=data["umsatz"], y=data["marktkap"], text=data["name"],
            mode="markers+text" if size == 16 else "markers",
            textposition="top center", textfont=dict(color=INK, size=13),
            marker=dict(size=size, color=pick_colors(data["name"], company, other),
                        line=dict(color="white", width=2)),
            hovertemplate="<b>%{text}</b><br>Umsatz: %{x:.1f} Mrd. €"
                          "<br>Börsenwert: %{y:.1f} Mrd. €<extra></extra>",
        )

    # On log axes, Plotly expects ranges and annotation positions as powers of 10,
    # but tickvals as actual values. The ranges are fixed: x covers 0.5 to 1000 and
    # y covers 4 to 400 EUR billions. Values outside are not visible.
    fig.update_xaxes(type="log", title="Umsatz in Mrd. €", range=[-0.3, 3],
                     tickvals=[1, 10, 100])
    fig.update_yaxes(type="log", title="Börsenwert in Mrd. €", range=[0.6, 2.6],
                     tickvals=[5, 10, 50, 100, 200])

    fig.add_annotation(x=0.65, y=0.68, text="Börsenwert = Umsatz", showarrow=False,
                       xanchor="right", xshift=-6, bgcolor="white", font=dict(color=MUTED))
    return style(fig, 450)


def pe_chart(df, company, other):
    """Dumbbell chart of current and expected price-earnings ratios (German: KGV).

    Shows all companies in the sector of the selected company, plus the comparison
    company even if it belongs to a different sector. The ring marks the current ratio,
    the filled dot the expected one. Missing values are not drawn.
    """
    same_sector = df["sektor"] == df.loc[company, "sektor"]
    data = df[same_sector | (df["name"] == other)].sort_values("kgv_erwartet", ascending=False)
    colors = pick_colors(data["name"], company, other)
    fig = go.Figure()

    # One trace per company: a line connecting the two markers.
    for (name, row), color in zip(data.iterrows(), colors):
        fig.add_scatter(
            x=[row["kgv"], row["kgv_erwartet"]], y=[name, name],
            mode="lines+markers", line=dict(color=color, width=2),
            marker=dict(size=13, color=["white", color], line=dict(color=color, width=2)),
            customdata=["KGV heute", "KGV erwartet"],
            hovertemplate="<b>%{y}</b><br>%{customdata}: %{x:.1f}<extra></extra>",
        )

    # The range is given in powers of 10 and covers ratios from about 2.5 to 126.
    fig.update_xaxes(type="log", tickvals=[3, 5, 10, 20, 50, 100], range=[0.4, 2.1])
    # Pad by one row on each side, so that sectors with few companies are not stretched.
    fig.update_yaxes(showgrid=False, range=[-1, len(data)])
    return style(fig, 340)


def sector_chart(df, company, other):
    """Horizontal bar chart of the total index weight per sector.

    The sectors of the selected companies are highlighted. If both companies belong to
    the same sector, blue takes precedence.
    """
    weights = df.groupby("sektor")["gewicht"].sum().sort_values()

    # The order matters: for identical sectors, the later key (blue) wins.
    other_sector = df.loc[other, "sektor"] if other else None
    colors = {other_sector: ORANGE, df.loc[company, "sektor"]: BLUE}

    fig = go.Figure(go.Bar(
        x=weights, y=weights.index, orientation="h",
        marker=dict(color=[colors.get(sector, GRAY) for sector in weights.index], cornerradius=4),
        texttemplate="%{x:.1f} %", textposition="outside", textfont=dict(color=INK),
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:.1f} % des DAX<extra></extra>",
    ))
    # The axis is hidden because every bar is labeled. The margin fits the labels.
    fig.update_xaxes(visible=False, range=[0, weights.max() * 1.15])
    fig.update_yaxes(showgrid=False)
    return style(fig, 340)
