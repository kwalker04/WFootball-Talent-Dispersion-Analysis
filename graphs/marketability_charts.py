"""
Talent Dispersion: Instagram followers of WSL players, 2026-27 (Arsenal case study).

Makes two interactive chart pages from data/wsl-followers.csv:

  graphs/followers_dotplot.html        Every counted player's followers, one row per club,
                                       on a log scale, with each club's median marked.
  graphs/followers_concentration.html  Bar chart: for each club, the share of its total followers held
                                       by its top N players (slider, 1-10), with an option to count only
                                       each club's top players up to the smallest squad size.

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
    .chart-box {{ border: 10px solid {GOLD}; background: {CHART_BG}; }}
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
    df["hover"] = [f"<b>{p}</b><br>{c} · {pos}<br>{f:,.0f} followers"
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
    body = (f"    <div class=\"chart-box\">\n{fig.to_html(full_html=False, include_plotlyjs='cdn', config=PLOT_CONFIG)}\n    </div>\n"
            f"    <div class=\"text\">\n{paragraphs_html(paragraphs)}\n    </div>")
    (OUT_DIR / "followers_dotplot.html").write_text(
        page("Instagram followers by club", body), encoding="utf-8")
    return med


# ----------------------------------------------------------------------------
# Chart 2: follower concentration (bar chart with a "top N players" slider)
# ----------------------------------------------------------------------------
SHORT = {"London City Lionesses": "London City", "Manchester City": "Man City",
         "Manchester United": "Man Utd", "Charlton Athletic": "Charlton",
         "Birmingham City": "Birmingham", "Crystal Palace": "Crystal Palace"}
MAX_N = 10   # slider range 1-10; past ~10 players every club is close to 100%


def chart_concentration(df):
    # Fixed bar order: clubs by total followers (all counted players), highest first
    totals = df.groupby("club_2026_27")["instagram_followers"].sum().sort_values(ascending=False)
    clubs = totals.index.tolist()
    smallest = int(df.groupby("club_2026_27").size().min())

    club_data = []
    for c in clubs:
        d = df[df["club_2026_27"] == c].sort_values("instagram_followers", ascending=False)
        s = STYLE.get(c)
        club_data.append(dict(
            club=c, short=SHORT.get(c, c),
            followers=d["instagram_followers"].astype(int).tolist(),
            players=d["player"].tolist(),
            fill=s["fill"] if s else OTHER_FILL,
            outline=s["outline"] if s else CHART_BG,
            width=s["width"] if s else 1,
        ))

    fig = go.Figure(go.Bar(
        x=[c["short"] for c in club_data], y=[0] * len(clubs),
        marker=dict(color=[c["fill"] for c in club_data],
                    line=dict(color=[c["outline"] for c in club_data],
                              width=[c["width"] for c in club_data])),
        text=[""] * len(clubs), textposition="outside", textfont=dict(color=INK, size=14),
        cliponaxis=False, hovertemplate="%{customdata}<extra></extra>", customdata=[""] * len(clubs),
    ))
    base_layout(fig, "", 640)
    fig.update_layout(showlegend=False, bargap=0.25, margin=dict(t=90, r=30, b=110, l=80))
    fig.update_xaxes(tickangle=-35, color=INK, showgrid=False, fixedrange=True)
    fig.update_yaxes(title_text="Share of club's total followers", range=[0, 105], ticksuffix="%",
                     dtick=20, color=INK_MUTED, gridcolor=GRID, zeroline=False, fixedrange=True)

    import json
    controls = f"""    <div class="conc-controls">
      <label for="conc-n">Top <strong id="conc-n-value">1</strong> most-followed player(s) per club</label>
      <input type="range" id="conc-n" min="1" max="{MAX_N}" step="1" value="1">
      <label class="conc-toggle"><input type="checkbox" id="conc-cut">
        Count only each club's top {smallest} players (the smallest squad), so every club has the same number</label>
    </div>"""
    script = f"""    <script>
      (function () {{
        const CLUBS = {json.dumps(club_data)};
        const SMALLEST = {smallest};
        const gd = document.querySelector(".plotly-graph-div");
        const slider = document.getElementById("conc-n");
        const cut = document.getElementById("conc-cut");
        const nValue = document.getElementById("conc-n-value");
        const fmt = (v) => v.toLocaleString("en-GB");
        const sum = (a) => a.reduce((t, v) => t + v, 0);

        function draw() {{
          const n = Number(slider.value);
          nValue.textContent = n;
          const y = [], text = [], hover = [];
          CLUBS.forEach((c) => {{
            const pool = cut.checked ? c.followers.slice(0, SMALLEST) : c.followers;
            const total = sum(pool), top = sum(c.followers.slice(0, n));
            const share = 100 * top / total;
            y.push(share);
            text.push(Math.round(share) + "%");
            hover.push("<b>" + c.club + "</b><br>Top " + n + ": " + c.players.slice(0, n).join(", ") +
                       "<br>" + fmt(top) + " of " + fmt(total) + " followers (" + share.toFixed(1) + "%)" +
                       "<br>Players counted: " + pool.length + " of " + c.followers.length);
          }});
          const who = n === 1 ? "most-followed player" : n + " most-followed players";
          const pool = cut.checked ? " (top " + SMALLEST + " players per club)" : "";
          Plotly.update(gd, {{ y: [y], text: [text], customdata: [hover] }},
                        {{ "title.text": "Share of each club's followers held by its " + who + pool }});
        }}
        slider.addEventListener("input", draw);
        cut.addEventListener("change", draw);
        if (gd.data) draw(); else gd.addEventListener("plotly_afterplot", draw, {{ once: true }});
      }})();
    </script>"""
    style = f"""    <style>
      .conc-controls {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px;
                       margin: 0 0 12px; font-size: 1.05rem; }}
      .conc-controls input[type=range] {{ width: 260px; accent-color: {GOLD}; }}
      .conc-toggle {{ flex-basis: 100%; }}
      .conc-toggle input {{ accent-color: {GOLD}; margin-right: 6px; }}
    </style>"""

    paragraphs = [
        caption_text(),
        "Move the slider to choose how many players to count. Each bar then shows what share of that club's "
        "total following comes from its that-many most-followed players. At 1, a bar at 50% would mean a single "
        "player holds half of her club's total. A club whose bars stay low is one whose following is spread "
        "across the squad; a club whose bars start high depends on a few names.",
        "A club's total is the sum of its individual players' Instagram followers, not the club's own account. "
        "People who follow a club account cannot be separated into fans of the team and fans of particular "
        "players, so the club account is not used.",
        f"Clubs have between {smallest} and {int(df.groupby('club_2026_27').size().max())} counted players, and a "
        "larger squad lowers each player's share of the total slightly. Tick the box to count only each club's "
        f"top {smallest} players, so every club is measured on the same number. Bars are in order of total "
        "followers, highest first.",
    ]
    body = (f"{style}\n{controls}\n"
            f"    <div class=\"chart-box\">\n{fig.to_html(full_html=False, include_plotlyjs='cdn', config=PLOT_CONFIG)}\n    </div>\n"
            f"{script}\n"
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