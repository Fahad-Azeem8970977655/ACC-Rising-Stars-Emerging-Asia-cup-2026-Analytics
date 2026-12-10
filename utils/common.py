import textwrap
import re
"""Shared UI helpers used by every page."""
import os
import glob
import numpy as np
import pandas as pd
import streamlit as st

from utils.data import build, filter_matches, TEAM_COLORS, SHORT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEBUG = os.environ.get("RS_DEBUG") == "1"

PALETTE = ["#3E9B4F", "#2673A4", "#D6336C", "#E8A900", "#5B2C83", "#DE232D", "#F78225", "#868E96"]
RAINBOW = ["#5B2C83", "#2673A4", "#3E9B4F", "#FEC119", "#F78225", "#DE232D"]      # the fan in the logo
PHASE_COLORS = {"Powerplay": "#1f6fd1", "Middle": "#f0a500", "Death": "#e03131"}
GROUP_COLORS = {"Pace": "#e8590c", "Spin": "#1c7ed6"}

CSS = """
<style>
.block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1400px;}
/* ---------- sidebar (deep navy from the logo) ---------- */
[data-testid="stSidebar"] {background: #121C42;}
[data-testid="stSidebar"] label p, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] .stCaption, [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color: #E8EEFC !important;}
/* ---------- sidebar page list: emoji + name, active page in logo red ---------- */
[data-testid="stSidebarNav"] a, [data-testid="stSidebarNavLink"] {border-radius: 10px; padding: 0.42rem 0.8rem; margin-bottom: 2px;}
[data-testid="stSidebarNav"] a span, [data-testid="stSidebarNavLink"] span {color: #FFFFFF !important; font-size: 1rem;}
[data-testid="stSidebarNav"] a:hover, [data-testid="stSidebarNavLink"]:hover {background: rgba(255,255,255,0.08) !important;}
[data-testid="stSidebarNav"] a[aria-current="page"], [data-testid="stSidebarNavLink"][aria-current="page"] {background: #DE232D !important;}
[data-testid="stSidebarNav"] a[aria-current="page"] span, [data-testid="stSidebarNavLink"][aria-current="page"] span {font-weight: 700;}
/* ---------- heroes: navy panel, with the logo's six fan colours as a stripe along the bottom edge ---------- */
.hero, .hero-home {position: relative; overflow: hidden; border-radius: 16px; margin-bottom: 16px; color: #fff;
       background: linear-gradient(135deg,#121C42 0%,#1D2B5A 62%,#2A3F86 100%);}
.hero::after, .hero-home::after {content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 5px;
       background: linear-gradient(90deg,#5B2C83 0 16.66%,#2673A4 16.66% 33.33%,#3E9B4F 33.33% 50%,#FEC119 50% 66.66%,#F78225 66.66% 83.33%,#DE232D 83.33% 100%);}
.hero {padding: 22px 28px 27px;}
.hero h1 {margin: 0; font-size: 1.9rem; color:#fff;}
.hero p {margin: 4px 0 0 0; color: #c9d8f0; font-size: 0.98rem;}
/* home: the logo panel keeps the logo's own pale background, the title sits on the navy panel */
.hero-home {display: flex; align-items: stretch; border-radius: 18px;}
.hero-home .hh-logo {flex: 0 0 auto; background: #EEF2F5; display: flex;}
.hero-home .hh-logo img {display: block; height: 220px; width: auto;}
.hero-home .hh-text {padding: 24px 34px 29px; display: flex; flex-direction: column; justify-content: center;}
.hero-home h1 {margin: 0; font-size: 2.1rem; color:#fff; line-height: 1.15;}
.hero-home p {margin: 8px 0 0 0; color:#c9d8f0; font-size: 1.02rem;}
@media (max-width: 820px) {.hero-home {flex-direction: column;} .hero-home .hh-logo img {height: auto; width: 100%;}}
/* ---------- KPI cards (white-ice gradient, red left accent) ---------- */
.kpi-grid {display:grid; gap:14px; margin: 4px 0 18px 0; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)) !important;}
.kpi {background: linear-gradient(135deg,#F1F6FC 0%,#FFFFFF 100%); border:1px solid #DCE5F1; border-left: 5px solid #DE232D;
      border-radius: 16px; padding: 18px 20px; box-shadow: 0 1px 4px rgba(18,28,66,0.07); min-height: 96px;}
.kpi {min-width: 0; overflow-wrap: anywhere;}
.kpi-l {font-size: 0.92rem; color:#334155; margin-bottom: 6px;}
.kpi-v {font-size: 1.75rem; font-weight: 800; color:#1D2B5A; line-height: 1.15;}
.kpi-v.sm {font-size: 1.1rem; font-weight: 700; line-height: 1.25;}
.kpi-v.xs {font-size: 0.95rem; font-weight: 700; line-height: 1.3;}
.kpi-help {display:inline-block; margin-left:6px; width:16px; height:16px; line-height:15px; text-align:center; border:1px solid #94a3b8;
           border-radius:50%; font-size:0.7rem; color:#64748b; cursor:help;}
/* ---------- insight + takeaway boxes ---------- */
.insight {background: #EAF2FA; border-left: 4px solid #2673A4; padding: 9px 14px; border-radius: 8px;
          font-size: 0.9rem; color: #121C42; margin: -4px 0 18px 0;}
.takeaway {background:#FFF8E1; border-left:5px solid #FEC119; padding:12px 16px; border-radius:10px;
           color:#3d3000; margin-bottom: 14px;}
.takeaway ul {margin: 6px 0 0 0; padding-left: 20px;}
</style>
"""


# --------------------------------------------------------------------------- data
@st.cache_data(show_spinner="Crunching the ball-by-ball data...")
def _load(path, mtime):
    return build(path)


@st.cache_data(show_spinner=False)
def _read_sheet(path, mtime, name):
    return pd.read_excel(path, sheet_name=name)


def raw_sheet(name):
    """Read one raw sheet of the workbook (for pages that audit the source data)."""
    path = _find_workbook() or os.path.join(ROOT, "data", "uploaded.xlsx")
    return _read_sheet(path, os.path.getmtime(path), name)


def _find_workbook():
    cands = glob.glob(os.path.join(ROOT, "data", "*.xlsx")) + glob.glob(os.path.join(ROOT, "*.xlsx"))
    return cands[0] if cands else None


def load_data():
    path = _find_workbook()
    if path is None:
        up = st.sidebar.file_uploader("Upload the tournament workbook (.xlsx)", type=["xlsx"])
        if up is None:
            st.warning("Put the Excel file in the `data/` folder, or upload it in the sidebar.")
            st.stop()
        os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
        path = os.path.join(ROOT, "data", "uploaded.xlsx")
        with open(path, "wb") as f:
            f.write(up.getbuffer())
    return _load(path, os.path.getmtime(path))


# ------------------------------------------------------------------------ layout
def _tournament_info(M):
    """'8 teams, 15 matches in Qatar, 19 to 29 November 2026' (from the unfiltered match table)."""
    teams = len(set(M.team1) | set(M.team2))
    place = M.venue.iloc[0].rsplit(",", 1)[-1].strip()
    d0, d1 = M.date.min(), M.date.max()
    span = f"{d0:%d} to {d1:%d %B %Y}" if (d0.month, d0.year) == (d1.month, d1.year) else f"{d0:%d %b} to {d1:%d %b %Y}"
    return f"{teams} teams, {len(M)} matches in {place}, {span}"


def page_setup(title, icon, subtitle, home=False):
    """Call first on every page (st.set_page_config is done once in app.py). Returns the (stage-filtered) data dict."""
    st.markdown(CSS, unsafe_allow_html=True)
    D = load_data()
    subtitle = subtitle.replace("{info}", _tournament_info(D["matches"]))
    all_stages = ["Group A", "Group B", "Semi-Final", "Final"]
    st.sidebar.markdown("### Filters")
    stages = st.sidebar.multiselect("Stages included", all_stages, default=all_stages, key="stages")
    if not stages:
        st.sidebar.warning("Pick at least one stage.")
        stages = all_stages
    D = filter_matches(D, stages)
    st.sidebar.caption(f"{len(D['matches'])} matches | {len(D['balls']):,} deliveries")
    logo = _logo_b64() if home else None
    if logo:
        st.markdown(f'<div class="hero-home"><div class="hh-logo"><img src="data:image/jpeg;base64,{logo}" alt="ACC Men\'s Asia Cup Rising Stars 2026"/></div>'
                    f'<div class="hh-text"><h1>{icon} {title}</h1><p>{subtitle}</p></div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="hero"><h1>{icon} {title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)
    return D


def _logo_b64():
    import base64
    path = os.path.join(ROOT, "assets", "rising_stars_logo.jpeg")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def kpi_row(items):
    """items: list of (icon, label, value[, help]). Renders cards like the reference design."""
    cards = []
    for it in items:
        icon, label, value = it[0], it[1], str(it[2])
        helptxt = f'<span class="kpi-help" title="{it[3]}">?</span>' if len(it) > 3 and it[3] else ""
        cls = "kpi-v xs" if len(value) > 28 else ("kpi-v sm" if len(value) > 15 else "kpi-v")
        cards.append(f'<div class="kpi"><div class="kpi-l">{icon} {label}{helptxt}</div><div class="{cls}">{value}</div></div>')
    st.markdown(f'<div class="kpi-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def takeaways(items, title="What the numbers say on this page"):
    items = [i for i in items if i]
    if not items:
        return
    html = "".join(f"<li>{i}</li>" for i in items)
    st.markdown(f'<div class="takeaway"><b>{title}</b><ul>{html}</ul></div>',
                unsafe_allow_html=True)


def insight(text):
    st.markdown(f'<div class="insight">💡 {text}</div>', unsafe_allow_html=True)


def show(fig, height=380):
    """Draw a figure with the shared layout. Every step is guarded so a styling detail can never stop a chart from showing."""
    top = 40
    try:                                                    # long titles wrap onto two or three lines instead of running off the card
        title = fig.layout.title.text or ""
        if title and "<br>" not in title and len(title) > 60:
            lines = textwrap.wrap(title, width=60)[:3]
            fig.update_layout(title_text="<br>".join(lines))
            top = 40 + 20 * (len(lines) - 1)
        fig.update_layout(title_font_size=15)
    except Exception:                                       # noqa: BLE001
        pass
    try:                                                    # tables are not scrollable: give every row its space
        tbl = [x for x in fig.data if x.type == "table"]
        if tbl:
            vals = tbl[0].cells.values
            n = len(vals[0]) if vals is not None and len(vals) else 0
            rh = tbl[0].cells.height or 20
            height = max(height, top + 50 + n * (rh + 3) + 20)
    except Exception:                                       # noqa: BLE001
        pass
    try:                                                    # facet captions read "Metric=Strike rate": keep only the value
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=", 1)[1]) if re.match(r"^[A-Za-z_ ]+=", a.text or "") else None)
    except Exception:                                       # noqa: BLE001
        pass
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=top, b=10), legend=dict(title_text=""),
                      uniformtext=dict(minsize=9, mode="hide"))      # bar labels that do not fit are hidden, never overlapped
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:                      # older Streamlit
        st.plotly_chart(fig, use_container_width=True)


def table(df, height=None):
    kw = {"hide_index": True}
    if height is not None:                       # newer Streamlit rejects height=None; only pass a real value
        kw["height"] = height
    try:
        st.dataframe(df, width="stretch", **kw)
    except TypeError:                            # older Streamlit
        st.dataframe(df, use_container_width=True, **kw)


_THIN = re.compile(r"^(too few|not enough|only \d+ similar|\d+ tracked balls; too few|0 wickets|no (batter|bowler) faced)", re.I)


def block(title, builder, height=380):
    """Render a titled chart plus its data-driven insight. builder() -> (fig, insight_text).
    A chart that cannot be built from the data, or whose own text says the sample is too thin, is left out entirely:
    no title, no placeholder."""
    try:
        fig, text = builder()
    except Exception:                       # noqa: BLE001
        if DEBUG:
            raise
        return
    if fig is None or (text and _THIN.search(str(text).strip())):
        return
    st.markdown(f"##### {title}")
    show(fig, height)
    if text:
        insight(text)


def safe(fn, default=None):
    try:
        return fn()
    except Exception:                       # noqa: BLE001
        if DEBUG:
            raise
        return default


def short(team):
    return SHORT.get(team, team)


def team_color_map():
    return TEAM_COLORS


def pct(x, d=0):
    return f"{x:.{d}f}%"
