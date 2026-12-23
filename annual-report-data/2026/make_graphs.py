"""Linux Australia LinkedIn graphs, 2026.
Usage: python make_graphs.py CONTENT.xls VISITORS.xls   (needs matplotlib pandas xlrd)"""
import re, sys, warnings
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.path import Path as P
from matplotlib.patheffects import withStroke
warnings.filterwarnings("ignore")

HOME, OUT = Path.home(), Path(__file__).resolve().parent
BRAND = HOME / "brand-guidelines"
PAL = {m[1]: m[2] for m in re.finditer(r"(\w+) \((#\w{6})\)", (BRAND / "linux-australia-palette.gpl").read_text())}
def cairo(weight, size):
    base = HOME / ".local/share/fonts"
    f = base / f"Cairo-{weight}.ttf"
    if weight == "Regular":
        f = base / "Kief Type Foundry/TrueType/Cairo/Cairo_Regular.ttf"
    return FontProperties(fname=str(f), size=size)

def monthly(path, sheet, header, col):
    d = pd.read_excel(path, sheet_name=sheet, header=header)
    d["Date"] = pd.to_datetime(d["Date"], format="%m/%d/%Y")
    d = d[d.Date.dt.year == 2026]
    return d.groupby(d.Date.dt.month)[col].sum(), d.Date.max()

def column(ax, x, h, w, colour, px, py, y0=0):
    """Column with rounded top; px, py = corner radius in data units."""
    py = min(py, h - y0); l, r = x - w / 2, x + w / 2
    ax.add_patch(PathPatch(P([(l, y0), (l, h - py), (l, h), (l + px, h), (r - px, h), (r, h), (r, h - py), (r, y0), (l, y0)],
        [P.MOVETO, P.LINETO, P.CURVE3, P.CURVE3, P.LINETO, P.CURVE3, P.CURVE3, P.LINETO, P.CLOSEPOLY]), fc=colour, lw=0))

def graph(series, last, title, subtitle, step, notes, footer, name):
    """series: {label: (monthly values, colour)}, stacked bottom to top; step: gridline interval."""
    values = sum(v for v, _ in series.values())
    black, grey = PAL["Black"], PAL["Grey"]
    fig = plt.figure(figsize=(16, 9), facecolor=PAL["White"])
    fig.text(.05, .915, title, fontproperties=cairo("Bold", 34), color=black, va="center")
    fig.text(.05, .845, subtitle, fontproperties=cairo("Regular", 19), color=black, va="center")
    ax = fig.add_axes([.05, .17, .90, .60])
    top = values.max() * 1.12
    ax.set_xlim(.45, 12.55); ax.set_ylim(0, top)
    for s in ("top", "left", "right"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(grey); ax.spines["bottom"].set_linewidth(1.5)
    ax.set_yticks([])
    for y in range(0, int(top) + 1, step):  # offsets centre the digits on each line (Cairo's own centring sits low)
        ax.annotate(f"{y:,}", (0, y), xycoords=("axes fraction", "data"), xytext=(-8, -4), textcoords="offset points",
                    ha="right", va="baseline", fontproperties=cairo("Regular", 12), color=black)
    for y in range(step, int(top) + 1, step): ax.axhline(y, color=black, lw=.5, alpha=.3, zorder=0)
    clear = [withStroke(linewidth=5, foreground=PAL["White"])]  # keeps gridlines out of text
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    ax.set_xticks([])
    def below(x, y, text):  # baseline-aligned label, y in axes fraction
        ax.text(x, y, text, transform=ax.get_xaxis_transform(), ha="center", va="baseline",
                fontproperties=cairo("Regular", 17), color=black)
    for i, n in enumerate(names, 1): below(i, -.07, n)
    if last.day < last.days_in_month: below(last.month, -.133, f"(to {last.day} {last:%b})")
    for m, v in values.items():
        base, parts = 0, [(vals[m], c) for vals, c in series.values() if vals[m]]
        for i, (n, c) in enumerate(parts):
            if i == len(parts) - 1:
                column(ax, m, base + n, .5, c, .06, top * .013, base)
            else:
                ax.add_patch(plt.Rectangle((m - .25, base), .5, n, fc=c, lw=0))
            if i: ax.plot([m - .25, m + .25], [base, base], color=PAL["White"], lw=2, solid_capstyle="butt", zorder=3)
            if len(series) > 1 and n >= top * .055:
                ax.annotate(f"{n:,}", (m, base + n / 2), xytext=(0, -4.7), textcoords="offset points", ha="center", va="baseline", fontproperties=cairo("Regular", 14), color=black, zorder=4)
            base += n
        ax.text(m, v + top * .025, f"{v:,}", ha="center", va="baseline", fontproperties=cairo("SemiBold", 18), color=black, path_effects=clear, zorder=4)
    for m, text in notes.items():
        for i, line in enumerate(text.split("\n")):
            ax.annotate(line, (m + .36, values[m]), xytext=(0, -9 - 21 * i), textcoords="offset points", va="baseline",
                        fontproperties=cairo("Regular", 15), color=black, path_effects=clear, zorder=4 - i * .1)
    if len(series) > 1:
        ax_l = fig.add_axes([.717, .772, .25, .05]); ax_l.axis("off"); ax_l.set_xlim(0, 1); ax_l.set_ylim(0, 1)
        for x, (label, (_, c)) in zip((.12, .68), series.items()):
            ax_l.add_patch(plt.Rectangle((x, .28), .055, .49, fc=c, lw=0))
            ax_l.text(x + .08, .36, label, va="baseline", fontproperties=cairo("Regular", 17), color=black)
    fig.text(.05, .045, footer, fontproperties=cairo("Regular", 13), color=black, va="center", linespacing=1.4)
    logo = fig.add_axes([.82, .835, .13, .125]); logo.axis("off"); logo.set_anchor("E")
    logo.imshow(plt.imread(BRAND / "logo/Options/PNG/Linux-Logo-primary.png"), interpolation="lanczos")
    for ext in ("png", "svg"): fig.savefig(OUT / f"{name}.{ext}", dpi=200)
    plt.close(fig)

# Shared by both graphs: web and mobile always wear these colours. "All devices" is for data with no device split.
WEB, MOBILE, ALL_DEVICES = PAL["Aqua"], PAL["Pomegranate"], PAL["Citron"]
JANUARY = "25 Jan: incoming Council announced, and\nelections held December 2025-January 2026"

content, visitors = sys.argv[1:3]
v, last = monthly(content, "Metrics", 1, "Impressions (total)")
graph({"All devices": (v, ALL_DEVICES)}, last, "Linux Australia content views over 2026",
      f"LinkedIn post impressions per month · {v.sum():,} in total", 100,
      {1: JANUARY, 3: "12 Mar: Grants Program\napplications open"},
      f"Source: LinkedIn page analytics, 1 January to {last.day} {last:%B %Y}. All impressions were organic. LinkedIn's content export does not separate web and mobile.",
      "linux-australia-content-views-2026")
web, last = monthly(visitors, "Visitor metrics", 0, "Total unique visitors (desktop)")
mob, _ = monthly(visitors, "Visitor metrics", 0, "Total unique visitors (mobile)")
graph({"Web (desktop)": (web, WEB), "Mobile": (mob, MOBILE)}, last, "Linux Australia LinkedIn visitors over 2026",
      f"Daily unique visitors to the LinkedIn page, summed per month · {web.sum():,} web + {mob.sum():,} mobile = {(web + mob).sum():,}", 5,
      {1: JANUARY},
      f"Source: LinkedIn page analytics, 1 January to {last.day} {last:%B %Y}. Someone who visits on several days is counted once for each day.",
      "linux-australia-linkedin-visitors-2026")
