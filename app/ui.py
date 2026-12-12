"""Shared look and building blocks for the dashboard pages: theme CSS, colours, formatting, cards, callouts.

No model logic here: numbers come from arla_mmm.interface (simulator) and arla_mmm.dashboard_data (findings).
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import altair as alt
import streamlit as st

try:
    import arla_mmm  # noqa: F401
except ModuleNotFoundError:      # not installed with `pip install -e .` (e.g. Streamlit Community Cloud)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# ------------------------------------------------------------------ palette
INK, TEXT, MUTED, FAINT = "#0f1b2d", "#1f2328", "#5b6270", "#8a8f98"
BORDER, SURFACE, BG, SUBTLE = "#e3e5e8", "#ffffff", "#f6f7f9", "#eef0f3"
ACCENT, GOOD, BAD, WARN = "#1f5fae", "#147d4e", "#b42318", "#a15c07"

CHANNELS = {"tv": "TV", "instagram": "Instagram", "tiktok": "TikTok", "influencer": "Influencers",
            "pos_promotion": "In-store (POS)"}
CHANNEL_COLORS = {"TV": "#2a78d6", "Instagram": "#eb6834", "TikTok": "#1baf7a", "Influencers": "#eda100",
                  "In-store (POS)": "#e87ba4"}
DRIVER_COLORS = {"Base demand": "#c9ccd1", "Growth": "#9aa1ab", "Price promotions": "#7c5cc4", **CHANNEL_COLORS}
CURRENT, SCENARIO = "#9aa1ab", ACCENT
SAVED_COLORS = ["#1f5fae", "#7c5cc4", "#0e7490", "#a15c07", "#5b6270"]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {{
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding-top: 5.2rem; padding-bottom: 4rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ color: {INK}; letter-spacing: -0.015em; }}
h1 {{ font-weight: 700 !important; font-size: 2.15rem !important; line-height: 1.15 !important; }}
h2 {{ font-weight: 650 !important; font-size: 1.35rem !important; margin-top: .6rem !important; }}
h3 {{ font-weight: 600 !important; font-size: 1.05rem !important; }}
.stMarkdown p, .stMarkdown li {{ color: {TEXT}; }}
[data-testid="stBaseButton-primary"] p {{ color: white !important; }}
[data-testid="stCaptionContainer"] p {{ color: {MUTED}; }}

.kicker {{ text-transform: uppercase; letter-spacing: .08em; font-size: .72rem; font-weight: 600; color: {ACCENT}; margin-bottom: .25rem; }}
.lead {{ font-size: 1.04rem; color: {MUTED}; max-width: 860px; margin: .2rem 0 1.2rem 0; line-height: 1.55; }}

.kpi {{ background: {BG}; border-radius: 12px; padding: 16px 18px 14px 18px; height: 100%; }}
.kpi .label {{ font-size: .78rem; font-weight: 600; color: {MUTED}; text-transform: uppercase; letter-spacing: .05em; }}
.kpi .value {{ font-size: 2.1rem; font-weight: 700; color: {INK}; margin: 4px 0 2px 0; letter-spacing: -0.02em; line-height: 1.15; }}
.kpi .value.good {{ color: {GOOD}; }} .kpi .value.bad {{ color: {BAD}; }} .kpi .value.warn {{ color: {WARN}; }}
.kpi.sm .value {{ font-size: 1.6rem; }}
.kpi .sub {{ font-size: .84rem; color: {MUTED}; line-height: 1.4; }}
.kpi .foot {{ margin-top: 8px; }}

.badge {{ display: inline-block; font-size: .72rem; font-weight: 600; padding: 2px 8px; border-radius: 999px; margin-right: 4px;
          border: 1px solid transparent; white-space: nowrap; }}
.badge.good {{ background: #e7f4ec; color: {GOOD}; border-color: #c6e6d3; }}
.badge.bad {{ background: #fdecea; color: {BAD}; border-color: #f6cdc8; }}
.badge.warn {{ background: #fdf3e3; color: {WARN}; border-color: #f3dcb4; }}
.badge.neutral {{ background: {SUBTLE}; color: {MUTED}; border-color: {BORDER}; }}

.callout {{ border-left: 3px solid {ACCENT}; background: transparent; padding: 4px 0 4px 16px; margin: .4rem 0 1rem 0; }}
.callout.good {{ border-left-color: {GOOD}; }} .callout.bad {{ border-left-color: {BAD}; }} .callout.warn {{ border-left-color: {WARN}; }}
.callout .title {{ font-weight: 650; color: {INK}; margin-bottom: 6px; font-size: .95rem; }}
.callout .body {{ color: {TEXT}; font-size: .92rem; line-height: 1.55; }}
.callout .body ul {{ margin: 0; padding-left: 1.1rem; }} .callout .body li {{ margin: 2px 0; }}

.hero {{ background: linear-gradient(135deg, #0f1b2d 0%, #1f3b63 100%); color: white; border-radius: 14px; padding: 22px 26px; margin: .2rem 0 1.2rem 0; }}
.hero .k {{ text-transform: uppercase; letter-spacing: .08em; font-size: .72rem; font-weight: 600; color: #9cc3f5; }}
.hero .t {{ font-size: 1.45rem; font-weight: 650; margin: 4px 0 6px 0; color: white; line-height: 1.35; }}
.hero .s {{ font-size: .92rem; color: #d5dfec; line-height: 1.5; }}

.verdict {{ border-radius: 14px; padding: 18px 22px; border: 1px solid {BORDER}; background: {SURFACE}; }}
.verdict.good {{ background: #f1f9f4; border-color: #c6e6d3; }} .verdict.bad {{ background: #fdf3f2; border-color: #f6cdc8; }}
.verdict.warn {{ background: #fdf8ee; border-color: #f3dcb4; }}
.verdict .k {{ font-size: .75rem; font-weight: 600; text-transform: uppercase; letter-spacing: .06em; color: {MUTED}; }}
.verdict .v {{ font-size: 2rem; font-weight: 700; color: {INK}; letter-spacing: -0.02em; margin: 2px 0; }}
.verdict .s {{ font-size: .9rem; color: {TEXT}; }}

.zone {{ font-size: .76rem; color: {MUTED}; margin: -10px 0 8px 0; }}
.zone b.out {{ color: {BAD}; }} .zone b.in {{ color: {GOOD}; }}

div[data-testid="stExpander"] details {{ border-radius: 10px; border-color: {BORDER}; background: {SURFACE}; }}
div[data-testid="stExpander"] summary p {{ font-weight: 600; color: {INK}; }}
button[data-baseweb="tab"] p {{ font-weight: 600; font-size: .95rem; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 12px; }}
[data-testid="stDataFrame"] {{ border-radius: 10px; }}
.tbl {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: .88rem; background: {SURFACE};
        border: 1px solid {BORDER}; border-radius: 12px; overflow: hidden; }}
.tbl th {{ text-align: left; font-weight: 600; color: {MUTED}; font-size: .74rem; text-transform: uppercase; letter-spacing: .04em;
           padding: 10px 12px; background: {BG}; border-bottom: 1px solid {BORDER}; }}
.tbl td {{ padding: 10px 12px; border-bottom: 1px solid {SUBTLE}; color: {TEXT}; vertical-align: middle; }}
.tbl tr:last-child td {{ border-bottom: none; }}
.tbl td.num, .tbl th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.tbl td .rng {{ color: {FAINT}; font-size: .78rem; display: block; }}
.tbl .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 8px; }}
</style>
"""


def apply_theme() -> None:
    st.html(CSS)


def chart(c, height: int | None = None) -> None:
    """Render an Altair chart in the dashboard's style (our own config, not Streamlit's theme)."""
    if height is not None:
        c = c.properties(height=height)
    c = (c.configure(font="Inter, sans-serif", background="transparent")
         .configure_view(stroke=None)
         .configure_axis(labelColor=MUTED, titleColor=MUTED, labelFontSize=12, titleFontSize=12, titleFontWeight=500,
                         gridColor="#eceef1", domainColor=BORDER, tickColor=BORDER)
         .configure_legend(labelColor=TEXT, titleColor=MUTED, labelFontSize=12, symbolType="circle")
         .configure_title(color=INK, fontSize=14, fontWeight=600, anchor="start"))
    st.altair_chart(c, theme=None, width="stretch")


# ------------------------------------------------------------------ formatting

def money(x: float, signed: bool = False, digits: int | None = None) -> str:
    sign = "−" if x < 0 else ("+" if signed else "")
    x = abs(x)
    if x >= 1e6:
        return f"{sign}£{x / 1e6:.{1 if digits is None else digits}f}m"
    if x >= 1e3:
        return f"{sign}£{x / 1e3:.0f}k"
    return f"{sign}£{x:.0f}"


def count(x: float, signed: bool = False) -> str:
    sign = "−" if x < 0 else ("+" if signed else "")
    x = abs(x)
    return f"{sign}{x / 1e6:.2f}m" if x >= 1e6 else f"{sign}{x / 1e3:.0f}k" if x >= 1e3 else f"{sign}{x:.0f}"


def pct(x: float, digits: int = 1) -> str:
    return f"{'−' if x < 0 else '+'}{abs(x):.{digits}f}%"


def pval(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}" if p < 0.1 else f"p = {p:.2f}"


def sig_badge(p: float) -> str:
    if p < 0.001:
        return badge("Significant · p < 0.001", "good")
    if p < 0.05:
        return badge(f"Significant · {pval(p)}", "good")
    if p < 0.10:
        return badge(f"Weak · {pval(p)}", "warn")
    return badge(f"Not significant · {pval(p)}", "bad")


# ------------------------------------------------------------------ building blocks

def badge(text: str, tone: str = "neutral", tip: str = "") -> str:
    t = f' title="{html.escape(tip)}"' if tip else ""
    return f'<span class="badge {tone}"{t}>{html.escape(text)}</span>'


def evidence(p: float) -> str:
    """Plain-language significance badge; the p-value is in the tooltip and in the reliability table."""
    tip = f"{pval(p)} · z-test, Newey-West standard errors"
    if p < 0.05:
        return badge("Significant", "good", tip)
    if p < 0.10:
        return badge("Weakly significant", "warn", tip)
    return badge("Not significant", "bad", tip)


def range_evidence(lo: float, hi: float) -> str:
    """Significance of a simulated quantity: does its 90% range exclude zero?"""
    tip = f"90% range {lo:+.1f} to {hi:+.1f}"
    return badge("Significant", "good", tip) if lo * hi > 0 else badge("Not significant", "bad", tip)


def header(kicker: str, title: str, lead: str) -> None:
    st.html(f'<div class="kicker">{html.escape(kicker)}</div>')
    st.title(title, anchor=False)
    st.html(f'<div class="lead">{lead}</div>')


def kpi(label: str, value: str, sub: str = "", tone: str = "", foot: str = "", small: bool = False) -> None:
    st.html(f'<div class="kpi{" sm" if small else ""}"><div class="label">{html.escape(label)}</div>'
            f'<div class="value {tone}">{html.escape(value)}</div><div class="sub">{sub}</div>'
            f'{f"<div class=foot>{foot}</div>" if foot else ""}</div>')


def callout(title: str, body: str, tone: str = "") -> None:
    """A 'so what' box. `body` is trusted HTML written in this app (may contain <ul>, <b>)."""
    st.html(f'<div class="callout {tone}"><div class="title">{html.escape(title)}</div><div class="body">{body}</div></div>')


def hero(kicker: str, title: str, sub: str) -> None:
    st.html(f'<div class="hero"><div class="k">{html.escape(kicker)}</div><div class="t">{title}</div><div class="s">{sub}</div></div>')


def verdict(label: str, value: str, sub: str, tone: str) -> None:
    st.html(f'<div class="verdict {tone}"><div class="k">{html.escape(label)}</div><div class="v">{html.escape(value)}</div>'
            f'<div class="s">{sub}</div></div>')


def ul(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def table(headers: list[str], rows: list[list[str]], numeric: set[int] | None = None) -> None:
    """A styled HTML table. Cells are trusted HTML written in this app."""
    numeric = numeric or set()
    head = "".join(f'<th class="{"num" if i in numeric else ""}">{h}</th>' for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"num" if i in numeric else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in rows)
    st.html(f'<table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def dot(color: str) -> str:
    return f'<span class="dot" style="background:{color}"></span>'


def with_rng(value: str, low: str, high: str) -> str:
    return f'{value}<span class="rng">{low} – {high}</span>'


# ------------------------------------------------------------------ cached data and model calls

@st.cache_resource(show_spinner=False)
def get_model():
    from arla_mmm.interface import load_model
    return load_model()


@st.cache_data(show_spinner="Loading the model results…")
def get_tables() -> dict:
    from arla_mmm.dashboard_data import load_tables
    return load_tables()


@st.cache_data(show_spinner=False)
def get_baseline(weeks: int):
    from arla_mmm.interface import baseline_plan
    return baseline_plan(get_model(), weeks=weeks)


@st.cache_data(show_spinner="Simulating…")
def run(plans: dict, baseline: str):
    """Both effect sizes for every plan: (gain table, {mode: (comparison table, forecasts)})."""
    from arla_mmm.interface import gain_range
    return gain_range(get_model(), plans, baseline=baseline)


DIGITAL = ["instagram", "tiktok", "influencer"]


def recommended_change(base, tv_cut: float = 0.10) -> dict[str, float]:
    """The recommendation as % changes: TV −10%, the freed £ spread over the three digital channels in proportion
    to their spend, so the total budget is unchanged."""
    moved = tv_cut * base["tv"].sum()
    up = moved / base[DIGITAL].sum().sum()
    return {"tv": -tv_cut * 100, **{c: up * 100 for c in DIGITAL}}


def recommended_plan(base):
    from arla_mmm.interface import scale_plan
    return scale_plan(base, {c: 1 + v / 100 for c, v in recommended_change(base).items()})


VIEWS = {"benchmark": "Cautious view (published-study effect sizes)", "model": "Model view (likely overstated)"}
VIEW_SHORT = {"benchmark": "cautious", "model": "model"}
VIEW_BUTTON = {"benchmark": "Cautious", "model": "Model estimate"}


def top(kicker: str, title: str, lead: str, page: str, switch: bool = True) -> str:
    """Page header with the effect-size switch on the right. Returns the chosen view ("benchmark" or "model").

    The choice is kept across pages in `view_pref` (widget state is dropped when a page is left)."""
    pref = st.session_state.setdefault("view_pref", "benchmark")
    if not switch:                                         # findings page: always the cautious view
        header(kicker, title, lead)
        data_strip()
        return "benchmark"
    key = f"view_{page}"
    st.session_state.setdefault(key, pref)

    def sync():
        if st.session_state[key] is None:                 # clicking the selected option again clears it: keep the old one
            st.session_state[key] = st.session_state["view_pref"]
        st.session_state["view_pref"] = st.session_state[key]

    left, right = st.columns([3, 1], vertical_alignment="bottom")
    with left:
        header(kicker, title, lead)
    with right:
        st.segmented_control(
            "Effect sizes", list(VIEWS), format_func=VIEW_BUTTON.get, key=key, on_change=sync, width="stretch",
            help="Cautious: advertising effects sized like published studies. Model estimate: as our model measured them, 2–7× higher for digital and likely overstated. Plan on Cautious; the simulator's verdict checks both.")
    data_strip()
    return st.session_state[key] or pref


def data_strip() -> None:
    """What the numbers are and are not: shown on both pages."""
    st.html(
        f"<div style='display:flex;flex-wrap:wrap;gap:6px;margin:-6px 0 18px 0'>"
        + "".join(badge(t, "neutral") for t in [
            "Weekly data, Jan 2022 – Dec 2024",
            "Revenue at shelf price, before trade terms",
            "Profit uses a margin you assume",
        ]) + "</div>")


def color_scale(mapping: dict, legend: bool = True, title=None, field: str = "name:N") -> alt.Color:
    return alt.Color(field, title=title, sort=list(mapping),
                     scale=alt.Scale(domain=list(mapping), range=list(mapping.values())),
                     legend=alt.Legend(orient="top", symbolOpacity=1, labelLimit=240) if legend else None)
