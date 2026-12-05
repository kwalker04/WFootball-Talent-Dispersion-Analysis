"""
Talent Dispersion: Instagram followers of WSL players, 2026-27 (Arsenal case study).

Makes two interactive chart pages from data/wsl-followers.csv:

  graphs/followers_dotplot.html        Every counted player's followers, one row per club,
                                       on a log scale, with each club's median marked.
  graphs/followers_concentration.html  For each club, the share of its total followers held by
                                       its top 1, 2, 3 ... players.

Highlighting: the top five clubs in the WSL table as of 4 December 2026, plus Arsenal (6th),
are shown in club colours. The other eight clubs are grey.

Input (keep the repo's folder structure):
    data/wsl-followers.csv   (follower counts are stored with thousands separators)

Run from anywhere:
    pip install pandas plotly
    python graphs/marketability_charts.py
"""

import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent   # repo root (this file is in graphs/)
DATA_FILE = ROOT / "data" / "wsl-followers.csv"
OUT_DIR = ROOT / "graphs"

FONT = "Times New Roman, Times, serif"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

# Dark chart surface
CHART_BG = "#333333"
INK = "#F2F0EF"          # titles, labels, legend text
INK_MUTED = "#C8C8C8"    # axis ticks
GRID = "#4A4A4A"
OTHER_FILL = "#9A9A9A"
OTHER_SIZE = 7
CLUB_SIZE = 10
GOLD = "#99824c"

TABLE_DATE = "4 December 2026"

# Highlighted clubs, in WSL table order (as of TABLE_DATE). Arsenal is the focus club.
HIGHLIGHT = [
    # club name in CSV,        legend label,                      fill,      outline,   outline width
    ("Chelsea",               "Chelsea (1st)",                    "#034694", "#DBA111", 2),
    ("Manchester City",       "Manchester City (2nd)",            "#6CABDD", "#FFFFFF", 1),
    ("London City Lionesses", "London City Lionesses (3rd)",      "#06B1C5", "#FFFFFF", 1),
    ("Manchester United",     "Manchester United (4th)",          "#DA291C", "#FBE122", 1.5),
    ("Tottenham",             "Tottenham (5th)",                  "#132257", "#FFFFFF", 1),
    ("Arsenal",               "Arsenal (6th)",                    "#ce0041", "#99824c", 2),
]
STYLE = {c: dict(label=l, fill=f, outline=o, width=w) for c, l, f, o, w in HIGHLIGHT}
OTHER_LABEL = "Other clubs"

# Players labelled on the dot plot (the five most-followed)
LABELLED = ["Alexia Putellas", "Chloe Kelly", "Leah Williamson", "Alessia Russo", "Lauren James"]
# Label offsets in pixels (ax, ay) so the three Arsenal labels do not overlap
LABEL_OFFSET = {
    "Alexia Putellas": (0, -28),
    "Chloe Kelly":     (34, -30),
    "Leah Williamson": (-10, 30),
    "Alessia Russo":   (-62, -30),
    "Lauren James":    (-30, -28),
}


# ----------------------------------------------------------------------------
# Shared page template (same header/footer as the other chart pages)
# ----------------------------------------------------------------------------
def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | Talent Dispersion</title>
  <link rel="stylesheet" href="../css/style.css">
  <script>
    // Inside another page's frame, hide the site header and footer (that page has its own).
    if (window.self !== window.top) document.documentElement.classList.add("embedded");
  </script>
  <style>
    .wrap {{ flex: 1; width: 100%; max-width: 1200px; margin: 0 auto; padding: 16px 24px 32px; }}
    .text {{ max-width: 900px; color: #000000; }}
    .embedded .site-header, .embedded .site-footer {{ display: none; }}
    .embedded body {{ min-height: 0; }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="container">
      <a class="site-title" href="../index.html"><span class="mark">&#9632;</span> Talent Dispersion</a>
      <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">Menu</button>
      <nav class="site-nav" id="site-nav" aria-label="Main">
        <ul>
          <li><a href="../index.html">Home</a></li>
          <li class="has-dropdown">
            <button class="dropdown-toggle" type="button" aria-expanded="false" aria-controls="case-menu">Case Studies</button>
            <ul class="dropdown" id="case-menu">
              <li><a href="../case-arsenal.html">Women's Arsenal FC</a></li>
              <li><a href="../case-barcelona.html">Barcelona Femení</a></li>
              <li><a href="../case-kang.html">Michele Kang</a></li>
            </ul>
          </li>
          <li><a href="../methodology.html">Methodology</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <div class="wrap">
{body}
  </div>

  <footer class="site-footer">
    <div class="container">
      <span>Talent Dispersion</span>
    </div>
  </footer>
  <script src="../js/main.js"></script>
</body>
</html>
"""


def paragraphs_html(paragraphs):
    return "\n".join(f"      <p>{p}</p>" for p in paragraphs)


def fmt(n):
    """3700000 -> '3.7M', 226000 -> '226k', 960 -> '960'."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{n / 1_000:.0f}k"
    return f"{n:,.0f}"


def base_layout(fig, title, height):
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=22, color=INK)),
        font=dict(family=FONT, size=15, color=INK),
        paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG, height=height,
        hoverlabel=dict(font_family=FONT, bgcolor="white", bordercolor=GOLD,
                        font=dict(color="#000000")),
        legend=dict(x=1.02, y=1, xanchor="left", yanchor="top", font=dict(size=14, color=INK),
                    bgcolor="rgba(0,0,0,0)", itemclick="toggle", itemdoubleclick="toggleothers"),
        dragmode=False,
    )


def caption_text():
    return (f"Highlighted: top five in the WSL table as of {TABLE_DATE}, plus Arsenal (6th). "
            "Instagram follower counts were recorded on 2 December 2026 for the 304 players who meet the "
            "inclusion rule described in the <a href=\"../methodology.html#followers\">methodology</a>.")


def _log10(x):
    return math.log10(x)


def load():
    df = pd.read_csv(DATA_FILE, thousands=",")
    df["instagram_followers"] = pd.to_numeric(df["instagram_followers"])
    return df


# ----------------------------------------------------------------------------
# Chart 1: dot plot, one row per club, log scale
# ----------------------------------------------------------------------------
def chart_dotplot(df):
    clubs = (df.groupby("club_2026_27")["instagram_followers"].median()
               .sort_values(ascending=True).index.tolist())   # bottom-to-top: highest median on top
    row = {c: i for i, c in enumerate(clubs)}

    # Deterministic vertical jitter: spread each club's players evenly within its row
    df = df.sort_values(["club_2026_27", "instagram_followers"]).copy()
    df["k"] = df.groupby("club_2026_27").cumcount()
    df["n"] = df.groupby("club_2026_27")["player"].transform("count")
    pattern = [0, 0.18, -0.18, 0.09, -0.09, 0.27, -0.27]
    df["y"] = [row[c] + pattern[k % len(pattern)] for c, k in zip(df["club_2026_27"], df["k"])]
    df["hover"] = [f"<b>{p}</b><br>{c} &middot; {pos}<br>{f:,.0f} followers"
                   for p, c, pos, f in zip(df["player"], df["club_2026_27"], df["position"],
                                           df["instagram_followers"])]

    fig = go.Figure()

    other = df[~df["club_2026_27"].isin(STYLE)]
    fig.add_trace(go.Scatter(
        x=other["instagram_followers"], y=other["y"], mode="markers", name=OTHER_LABEL,
        marker=dict(size=OTHER_SIZE, color=OTHER_FILL, opacity=0.85,
                    line=dict(color=CHART_BG, width=1)),
        text=other["hover"], hovertemplate="%{text}<extra></extra>",
    ))
    for club, *_ in HIGHLIGHT:
        s, d = STYLE[club], df[df["club_2026_27"] == club]
        fig.add_trace(go.Scatter(
            x=d["instagram_followers"], y=d["y"], mode="markers", name=s["label"],
            marker=dict(size=CLUB_SIZE, color=s["fill"], line=dict(color=s["outline"], width=s["width"])),
            text=d["hover"], hovertemplate="%{text}<extra></extra>",
        ))

    med = df.groupby("club_2026_27")["instagram_followers"].median()
    fig.add_trace(go.Scatter(
        x=[med[c] for c in clubs], y=[row[c] for c in clubs], mode="markers", name="Club median",
        marker=dict(symbol="line-ns-open", size=26, color=INK, line=dict(color=INK, width=2.5)),
        text=[f"<b>{c}</b><br>Median: {med[c]:,.0f} followers" for c in clubs],
        hovertemplate="%{text}<extra></extra>",
    ))

    for name in LABELLED:
        r = df[df["player"] == name].iloc[0]
        ax, ay = LABEL_OFFSET[name]
        fig.add_annotation(x=_log10(r["instagram_followers"]), y=r["y"], text=name.split()[-1],
                           showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=INK_MUTED,
                           ax=ax, ay=ay, font=dict(size=14, color=INK))

    base_layout(fig, "Instagram followers of every counted WSL player, 2026–27", 780)
    fig.update_layout(margin=dict(t=80, r=260, b=70, l=190))
    fig.update_xaxes(type="log", title_text="Instagram followers (log scale)",
                     tickvals=[1e3, 3e3, 1e4, 3e4, 1e5, 3e5, 1e6, 3e6],
                     ticktext=["1k", "3k", "10k", "30k", "100k", "300k", "1M", "3M"],
                     range=[_log10(700), _log10(5_000_000)],
                     color=INK_MUTED, gridcolor=GRID, zeroline=False, showline=False, fixedrange=True)
    fig.update_yaxes(tickvals=list(range(len(clubs))), ticktext=clubs, range=[-0.6, len(clubs) - 0.4],
                     color=INK, gridcolor=GRID, zeroline=False, showline=False, fixedrange=True)

    paragraphs = [
        caption_text(),
        "Each dot is one player; hover for her name, position and follower count. Clubs are ordered by "
        "median followers, which is marked on each row by a white line. The x-axis is logarithmic, so each "
        "gridline step is a multiple rather than a fixed amount. Click a club in the legend to hide or show it.",
    ]
    body = (f"{fig.to_html(full_html=False, include_plotlyjs='cdn', config=PLOT_CONFIG)}\n"
            f"    <div class=\"text\">\n{paragraphs_html(paragraphs)}\n    </div>")
    (OUT_DIR / "followers_dotplot.html").write_text(
        page("Instagram followers by club", body), encoding="utf-8")
    return med


# ----------------------------------------------------------------------------
# Chart 2: follower concentration curve
# ----------------------------------------------------------------------------
def chart_concentration(df):
    fig = go.Figure()

    def curve(club):
        f = df.loc[df["club_2026_27"] == club, "instagram_followers"].sort_values(ascending=False)
        share = (f.cumsum() / f.sum() * 100).round(1).tolist()
        return list(range(1, len(share) + 1)), share, f.sum()

    first_other = True
    for club in sorted(df["club_2026_27"].unique()):
        if club in STYLE:
            continue
        x, y, total = curve(club)
        fig.add_trace(go.Scatter(
            x=x, y=y, mode="lines", name=OTHER_LABEL, legendgroup="other", showlegend=first_other,
            line=dict(color=OTHER_FILL, width=1.5), opacity=0.8,
            hovertemplate=f"<b>{club}</b><br>Top %{{x}} players: %{{y}}% of {fmt(total)}<extra></extra>",
        ))
        first_other = False

    for club, *_ in HIGHLIGHT:
        s = STYLE[club]
        x, y, total = curve(club)
        fig.add_trace(go.Scatter(
            x=x, y=y, mode="lines+markers", name=s["label"],
            line=dict(color=s["fill"], width=3),
            marker=dict(size=7, color=s["fill"], line=dict(color=s["outline"], width=s["width"])),
            hovertemplate=f"<b>{club}</b><br>Top %{{x}} players: %{{y}}% of {fmt(total)}<extra></extra>",
        ))

    base_layout(fig, "How much of each club's following belongs to its best-known players", 680)
    fig.update_layout(margin=dict(t=80, r=260, b=70, l=80))
    fig.update_xaxes(title_text="Number of players, most-followed first", range=[0.5, 26.5], dtick=5,
                     color=INK_MUTED, gridcolor=GRID, zeroline=False, fixedrange=True)
    fig.update_yaxes(title_text="Share of club's total followers (%)", range=[0, 101], ticksuffix="%",
                     color=INK_MUTED, gridcolor=GRID, zeroline=False, fixedrange=True)

    paragraphs = [
        caption_text(),
        "Each line starts with a club's most-followed player and adds players one at a time in order of "
        "followers. A line that rises steeply near the start belongs to a club whose following is concentrated "
        "in a few players; a line that rises gradually belongs to a club whose following is spread across "
        "the squad. Hover for each club's total.",
    ]
    body = (f"{fig.to_html(full_html=False, include_plotlyjs='cdn', config=PLOT_CONFIG)}\n"
            f"    <div class=\"text\">\n{paragraphs_html(paragraphs)}\n    </div>")
    (OUT_DIR / "followers_concentration.html").write_text(
        page("Follower concentration by club", body), encoding="utf-8")


if __name__ == "__main__":
    data = load()
    medians = chart_dotplot(data)
    chart_concentration(data)
    print("Wrote followers_dotplot.html and followers_concentration.html")
    print("Club medians:")
    print(medians.sort_values(ascending=False).map(lambda v: f"{v:,.0f}").to_string())