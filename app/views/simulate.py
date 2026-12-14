"""Page 2 · Scenario simulator: change spend, price and promotions; see revenue, profit and what it means.

Four controls up front (TV, digital, price, promotions); per-channel spend, margin, budget moves and single weeks under
"Advanced settings". Numbers are shown with one set of estimates (switch at the top right), but the result always checks
both sets and never says profit increases when the plan leaves the spend levels the brand has held."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import ui
from arla_mmm.interface import profit_gain, scale_plan, shift_budget
from ui import CHANNELS, DIGITAL, VIEWS, money, pct

BASE_NAME, MINE = "Current plan", "Your plan"
REC = f"Recommended {ui.TEST_WEEKS}-week test"
PROMO_OPTIONS = ["As in the current plan", "No price promotions", "Smaller discount (15%)", "Larger discount (30%)"]
PRESETS = {
    "Current plan": ({}, "As in the current plan"),
    REC: (None, "As in the current plan"),                          # computed: TV −10%, digital up, budget unchanged
    "TV budget −20%": ({"tv": -20}, "As in the current plan"),
    "No price promotions": ({}, "No price promotions"),
}
model = ui.get_model()
T = ui.get_tables()
coef = T["coefficients"].set_index("term")
SHELF = float(model.ranges["regular_price"]["last"])
PRICE_LO, PRICE_HI = model.ranges["regular_price"]["min"], model.ranges["regular_price"]["max"]
ctx = T["price_context"].iloc[0]
DISCOUNT = f"{ctx['avg_discount']:.0%}"
ph = T["promotions_history"].set_index("measure")
START = ui.get_baseline(ui.TEST_WEEKS)["week_beg"].iloc[0]                 # first week of every plan
YEARS = f"{T['history']['week_beg'].dt.year.min()}–{T['history']['week_beg'].dt.year.max()}"


def apply_preset(name: str) -> None:
    changes, promo = PRESETS[name]
    exact = None
    if changes is None:
        st.session_state["sim_weeks"] = ui.TEST_WEEKS
        exact = ui.recommended_change()
        changes = {c: round(x) for c, x in exact.items()}
    st.session_state["sim_exact"] = exact or {}                      # used while the sliders still show the preset
    for ch in CHANNELS:
        st.session_state[f"sim_{ch}"] = changes.get(ch, 0)
    st.session_state["sim_digital"] = changes.get("instagram", 0)
    st.session_state["sim_split"] = False
    st.session_state["sim_promo"], st.session_state["sim_price"] = promo, SHELF
    st.session_state["sim_move"] = 0
    st.session_state["sim_version"] = st.session_state.get("sim_version", 0) + 1     # drops single-week edits
    st.session_state["sim_preset"] = name
    st.session_state["sim_name"] = "My scenario" if name == BASE_NAME else name


def changed() -> None:
    """A manual change leaves the preset: un-highlight it and stop using its name."""
    if st.session_state.get("sim_preset") and st.session_state.get("sim_name") == st.session_state["sim_preset"]:
        st.session_state["sim_name"] = "My scenario"
    st.session_state["sim_preset"] = None


def toggle_split() -> None:
    """Switching per-channel digital sliders on starts them at the common digital value, and back."""
    if st.session_state["sim_split"]:
        for c in DIGITAL:
            st.session_state[f"sim_{c}"] = st.session_state["sim_digital"]
    else:
        st.session_state["sim_digital"] = round(np.mean([st.session_state[f"sim_{c}"] for c in DIGITAL]))


if "sim_preset" not in st.session_state:            # open on the recommendation, not on an empty "no change"
    apply_preset(REC)
for ch in CHANNELS:
    st.session_state.setdefault(f"sim_{ch}", 0)
for k, val in {"sim_digital": 0, "sim_split": False, "sim_promo": PROMO_OPTIONS[0], "sim_price": SHELF, "sim_move": 0,
               "saved": {}, "sim_name": "My scenario", "sim_exact": {}}.items():
    st.session_state.setdefault(k, val)

v = ui.top("Scenario simulator", "Simulate the effect of a marketing plan",
           "Choose a starting scenario or change the sliders. The result is computed with both the literature-adjusted estimates "
           "and the model estimates.", "simulate")
o = "model" if v == "benchmark" else "benchmark"

pcols = st.columns(len(PRESETS))
for col, name in zip(pcols, PRESETS):
    col.button(name, key=f"preset_{name}", on_click=apply_preset, args=(name,), width="stretch",
               type="primary" if st.session_state.get("sim_preset") == name else "secondary")
st.write("")

left, right = st.columns([0.9, 1.6], gap="large")

# ================================================================== inputs
with left:
    with st.container(border=True):
        weeks = st.radio("Planning horizon", [ui.TEST_WEEKS, 26, 52], format_func=lambda w: f"{w} weeks", horizontal=True, key="sim_weeks", on_change=changed,
                         help=f"The plan starts on {START.day} {START:%B %Y}, the first week "
                              "after the end of the data.")
        base = ui.get_baseline(weeks)
        split = st.session_state["sim_split"]
        pct_fmt = "%+d%%"
        st.slider("TV spend", -100, 50, step=1, format=pct_fmt, key="sim_tv", on_change=changed, help="Change in % compared with the current plan, applied to every week")
        if not split:
            st.slider("Digital spend (Instagram, TikTok, influencers)", -50, 50, step=1, format=pct_fmt, key="sim_digital",
                      on_change=changed, help="The same % change is applied to the three channels. To set each channel "
                                              "separately, open the advanced settings.")
        price = st.slider("Shelf price", 1.30, 1.90, step=0.01, format="£%.2f", key="sim_price", on_change=changed,
                          help=f"Shelf prices observed in the data: £{PRICE_LO:.2f} to £{PRICE_HI:.2f}. The price only increased over "
                               "the period.")
        promo = st.selectbox("Price promotions", PROMO_OPTIONS, key="sim_promo", on_change=changed,
                             help="In the current plan, promotions take place in the same weeks as one year earlier, with an "
                                  f"average discount of about {DISCOUNT}.")
        support = st.empty()

    with st.expander("Advanced settings: margin, channel budgets, reallocation, weekly values", icon=":material/tune:"):
        margin = st.slider("Gross margin (assumption)", 5, 60, value=25, step=5, format="%d%%", key="sim_margin",
                           help="The margin is not in the data. Revenue is valued at shelf price. Profit = margin × revenue − media spend.") / 100
        st.toggle("Set each digital channel separately", key="sim_split", on_change=toggle_split)
        if split:
            for c in DIGITAL:
                st.slider(CHANNELS[c], -50, 50, step=1, format=pct_fmt, key=f"sim_{c}")
        st.slider(CHANNELS["pos_promotion"], -50, 50, step=1, format=pct_fmt, key="sim_pos_promotion")

        values = {c: st.session_state[f"sim_{c}"] if (split or c not in DIGITAL) else st.session_state["sim_digital"]
                  for c in CHANNELS}
        exact = st.session_state["sim_exact"]
        factors = {c: 1 + (exact[c] if c in exact and round(exact[c]) == values[c] and weeks == ui.TEST_WEEKS else values[c]) / 100
                   for c in CHANNELS}
        plan = scale_plan(base, factors)

        st.markdown("**Reallocate budget between channels** (total budget unchanged)")
        a, b = st.columns(2)
        src = a.selectbox("From", list(CHANNELS), format_func=CHANNELS.get, key="sim_from")
        dst = b.selectbox("To", list(CHANNELS), index=3, format_func=CHANNELS.get, key="sim_to")
        share = st.slider(f"Share of the {CHANNELS[src]} budget to move", 0, 50, step=5, format="%d%%", key="sim_move")
        if share:
            try:
                moved = share / 100 * plan[src].sum()
                plan = shift_budget(plan, src, dst, share / 100)
                st.caption(f"{money(moved)} is moved from {CHANNELS[src]} to {CHANNELS[dst]}.")
            except ValueError as err:
                st.warning(f"Nothing was moved: {err}.")

        plan["regular_price"] = price
        planned = base["promo_discount"] > 0
        if promo == "No price promotions":
            plan["promo_discount"] = 0.0
        elif promo.startswith("Smaller"):
            plan["promo_discount"] = np.where(planned, 0.15, 0.0)
        elif promo.startswith("Larger"):
            plan["promo_discount"] = np.where(planned, 0.30, 0.0)

        st.markdown("**Edit single weeks.** These values replace the slider settings until you select a starting scenario again.")
        cols = {"week_beg": "Week", **CHANNELS, "regular_price": "Shelf price", "promo_discount": "Promotion % off"}
        view = plan[list(cols)].rename(columns=cols).assign(**{"Week": plan["week_beg"].dt.strftime("%d %b %Y"),
                                                               "Promotion % off": plan["promo_discount"] * 100})
        cfg = {"Week": st.column_config.TextColumn(disabled=True),
               **{l: st.column_config.NumberColumn(min_value=0, step=1000, format="£%d") for l in CHANNELS.values()},
               "Shelf price": st.column_config.NumberColumn(min_value=0.5, max_value=5.0, step=0.01, format="£%.2f"),
               "Promotion % off": st.column_config.NumberColumn(min_value=0, max_value=90, step=1, format="%.0f%%")}
        edited = st.data_editor(view, key=f"sim_weeks_{weeks}_{st.session_state.get('sim_version', 0)}", hide_index=True,
                                column_config=cfg, num_rows="fixed", width="stretch", height=260)
        edited = edited.fillna(view)
        for ch, l in CHANNELS.items():
            plan[ch] = edited[l].to_numpy(dtype=float)
        plan["regular_price"] = edited["Shelf price"].to_numpy(dtype=float)
        plan["promo_discount"] = edited["Promotion % off"].to_numpy(dtype=float) / 100

# ================================================================== model runs
try:
    gains, detail = ui.run({BASE_NAME: base, MINE: plan}, BASE_NAME)
except ValueError as err:
    right.error(f"This plan cannot be calculated: {err}")
    st.stop()
fcs = detail["model"][1]
g = gains.loc[MINE]
fc, fc0 = fcs[MINE], fcs[BASE_NAME]
flags = fc.flags
sustained = ui.outside(flags)
edge = ui.at_edge(flags)
weekly_out = flags[flags["weekly_out"]]
pg = profit_gain(gains, margin).loc[MINE]
d_spend = g["delta_spend"]
same_budget = abs(d_spend) < 0.002 * fc0.totals["media_spend"]
out_names = [CHANNELS.get(c, c) for c in sustained["input"].unique()]
support.html(f"<div class='zone' style='margin:4px 0 0 0'>Spend compared with historical levels: "
             + (f"<b class='out'>outside the observed range for {', '.join(out_names)}</b>" if out_names
                else ("<b class='in'>within the observed range</b>, "
                      + ", ".join(f"{CHANNELS.get(r['input'], r['input'])} at its edge ({r['sustained_excess_pct']:+.1f}%)"
                                  for _, r in edge.groupby("input", sort=False)["sustained_excess_pct"]
                                  .apply(lambda s: s.loc[s.abs().idxmax()]).reset_index().iterrows())
                      if len(edge) else "<b class='in'>within the observed range for all channels</b>"))
             + "</div>")

# lever by lever: the effect of each change on its own, against the current plan
levers = {}
for ch, label in CHANNELS.items():
    if np.abs(plan[ch].to_numpy() - base[ch].to_numpy()).sum() > 1:
        one = base.copy()
        one[ch] = plan[ch].to_numpy()
        levers[label] = one
if (np.abs(plan["regular_price"].to_numpy() - base["regular_price"].to_numpy()).max() > 1e-6
        or np.abs(plan["promo_discount"].to_numpy() - base["promo_discount"].to_numpy()).max() > 1e-6):
    one = base.copy()
    one[["regular_price", "promo_discount"]] = plan[["regular_price", "promo_discount"]].to_numpy()
    levers["Price & promotions"] = one
lever_tab = None
if levers:
    lg, _ = ui.run({BASE_NAME: base, **levers}, BASE_NAME)
    lever_tab = pd.DataFrame({"name": list(levers), "value": lg.loc[list(levers), f"delta_revenue_{v}"].to_numpy()})
    rest = g[f"delta_revenue_{v}"] - lever_tab["value"].sum()
    if len(levers) > 1 and abs(rest) > 0.05 * max(abs(g[f"delta_revenue_{v}"]), 1):
        lever_tab.loc[len(lever_tab)] = ["Combined effect (interaction)", rest]

# ================================================================== results
with right:
    price_out = weekly_out[weekly_out["input"].isin(["regular_price", "promo_discount"])]
    if len(price_out):
        what = "The shelf price" if "regular_price" in set(price_out["input"]) else "The promotion discount"
        ui.callout("Outside the price range in the data", f"{what} is outside the range observed in the data (shelf prices "
                   f"£{PRICE_LO:.2f}–£{PRICE_HI:.2f}). Interpret the results with caution.", "warn")

    s, m_ = g["delta_revenue_pct_benchmark"], g["delta_revenue_pct_model"]
    flat = max(abs(s), abs(m_)) < 0.3
    ps, pm = pg["delta_profit_benchmark"], pg["delta_profit_model"]
    if flat:
        status, tone = "Almost no change (below 0.3% of revenue)", ""
    elif len(sustained):
        status, tone = "Outside the historical range", "warn"
    elif ps > 0 and pm > 0 and min(ps, pm) < 0.01 * margin * fc0.totals["revenue_mean"]:
        status, tone = f"Small profit gain ({pct(min(s, m_))} revenue): a test is recommended first", "warn"
    elif ps > 0 and pm > 0:
        status, tone = "Profit increases with both sets of estimates", "good"
    elif ps < 0 and pm < 0:
        status, tone = "Profit decreases with both sets of estimates", "bad"
    else:
        status, tone = "The two sets of estimates disagree on profit: test before deciding", "warn"

    rv, pv_ = g[f"delta_revenue_pct_{v}"], pg[f"delta_profit_{v}"]
    note = "" if flat else f"Checked with both sets of estimates. The numbers below use the {ui.VIEW_SHORT[v]} estimates."
    if len(sustained) and not flat:
        worst = sustained.loc[sustained["sustained_excess_pct"].abs().idxmax()]
        note = (f"<b>{', '.join(out_names)}</b>: average spend over 13 weeks is {abs(worst['sustained_excess_pct']):.0f}% "
                f"{'above the highest' if worst['sustained_excess_pct'] > 0 else 'below the lowest'} 13-week average observed in "
                f"{YEARS}, so the numbers below are an extrapolation, not a forecast. "
                + (f"Try a smaller change or a shorter horizon ({ui.TEST_WEEKS} weeks)." if weeks > ui.TEST_WEEKS
                   else "Try a smaller change."))
    ui.verdict(f"Result over {weeks} weeks compared with the current plan ({margin:.0%} margin)", status, note, tone)
    st.write("")

    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Revenue", "≈ 0%" if flat else pct(rv), "" if flat else money(g[f"delta_revenue_{v}"], signed=True),
               "" if flat or len(sustained) else ("good" if rv > 0 else "bad"), small=True)
    with k2:
        ui.kpi(f"Profit at {margin:.0%}", "≈ £0" if flat else money(pv_, signed=True), "after media spend",
               "" if flat or len(sustained) else ("good" if pv_ > 0 else "bad"), small=True)
    with k3:
        ui.kpi("Advertising budget", "Unchanged" if same_budget else money(d_spend, signed=True),
               f"{money(fc.totals['media_spend'])} over {weeks} weeks", small=True)

    # ---- what this means: at most two lines
    bullets = []
    if flat:
        bullets.append("The change compared with the current plan is very small (below 0.3% of revenue). Choose a starting scenario "
                       "above or change a slider.")
    else:
        if len(sustained):
            pass                                            # already explained in the verdict
        elif tone == "good":
            bullets.append("<b>Profit increases with both sets of estimates,</b> so the conclusion does not depend on which estimates "
                           "are used.")
        elif tone == "warn" and ps > 0 and pm > 0:
            bullets.append("<b>The profit gain is small:</b> less than 1% of gross profit over the plan.")
        elif tone == "warn":
            bullets.append(f"<b>The two sets of estimates disagree</b> ({money(ps, signed=True)} literature-adjusted, "
                           f"{money(pm, signed=True)} model estimates). A field test is needed to decide.")
        else:
            bullets.append("<b>Profit decreases with both sets of estimates.</b>")
        if abs(price - SHELF) >= 0.005:
            bullets.append(f"<b>Shelf price £{price:.2f}:</b> the effect on units is significant, but the 90% interval of the "
                           "revenue effect includes zero. We suggest a test with one retailer first.")
        if promo != PROMO_OPTIONS[0]:
            bullets.append(f"<b>Price promotions</b> increase units ({pct(ph.loc['units %', 'estimate'])}) but reduce revenue "
                           f"({pct(ph.loc['revenue %', 'estimate'])}). Both effects are significant.")
    if bullets:
        ui.callout("Interpretation", ui.ul(bullets[:2]), tone)

    # ---- effect of each change
    if lever_tab is not None:
        lt = lever_tab.assign(sign=np.where(lever_tab["value"] >= 0, "gain", "loss"),
                              label=[money(x, signed=True) for x in lever_tab["value"]])
        y = alt.Y("name:N", sort=lt["name"].tolist(), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260))
        bars = alt.Chart(lt).mark_bar(height=18, cornerRadius=3).encode(
            x=alt.X("value:Q", title="Change in revenue (£)", axis=alt.Axis(format="~s", tickCount=5)), y=y,
            color=alt.Color("sign:N", scale=alt.Scale(domain=["gain", "loss"], range=[ui.GOOD, ui.BAD]), legend=None),
            tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", format=",.0f", title="Revenue (£)")])
        zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=ui.MUTED).encode(x="x:Q")
        st.markdown("**Revenue effect of each change separately** (other inputs as in the current plan)")
        ui.chart(bars + zero, height=max(90, 38 * len(lt)))

    with st.expander("Weekly forecast", icon=":material/show_chart:"):
        measure = st.radio("Show", ["Revenue", "Units sold"], horizontal=True, key="sim_measure", label_visibility="collapsed")
        vf = detail[v][1]
        m = "revenue" if measure == "Revenue" else "units"
        wk = pd.concat([f.weekly[["week_beg", f"{m}_p5", f"{m}_p50", f"{m}_p95"]].set_axis(["week", "low", "likely", "high"], axis=1)
                        .assign(name=n) for n, f in [(BASE_NAME, vf[BASE_NAME]), (MINE, vf[MINE])]])
        cmap = {BASE_NAME: ui.CURRENT, MINE: ui.SCENARIO}
        base_ch = alt.Chart(wk).encode(x=alt.X("week:T", title=None, axis=alt.Axis(format="%d %b %y", grid=False)))
        band = base_ch.mark_area(opacity=.14).encode(y="low:Q", y2="high:Q", color=ui.color_scale(cmap))
        dash = alt.StrokeDash("name:N", scale=alt.Scale(domain=[BASE_NAME, MINE], range=[[5, 4], [1, 0]]), legend=None)
        line = base_ch.mark_line(strokeWidth=2.5, interpolate="monotone").encode(strokeDash=dash,
            y=alt.Y("likely:Q", title="£ per week" if m == "revenue" else "Units per week", scale=alt.Scale(zero=False),
                    axis=alt.Axis(format="~s")), color=ui.color_scale(cmap),
            tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("week:T", format="%d %b %Y", title="Week"),
                     alt.Tooltip("likely:Q", format=",.0f", title="Median"),
                     alt.Tooltip("low:Q", format=",.0f", title="5th percentile"),
                     alt.Tooltip("high:Q", format=",.0f", title="95th percentile")])
        ui.chart(band + line, height=260)
        st.caption(f"{VIEWS[v]}. Line: median forecast. Shaded area: 90% interval.")

    # ---- save and export
    a, b, c = st.columns([1.6, 1, 1])
    sname = a.text_input("Name this scenario", key="sim_name", label_visibility="collapsed", placeholder="Scenario name")
    if b.button("Save scenario", icon=":material/bookmark_add:", width="stretch", key="sim_save"):
        name = (sname or "My scenario").strip()
        stem, i = (name + " (copy)" if name == BASE_NAME else name), 1
        name = stem
        while name in st.session_state["saved"]:
            i += 1
            name = f"{stem} ({i})"
        st.session_state["saved"][name] = {"plan": plan.copy(), "weeks": weeks}
        st.toast(f"Saved “{name}”")
    export = pd.concat([f.weekly.assign(scenario=n) for n, f in fcs.items()])
    c.download_button("Download CSV", export.to_csv(index=False), file_name="arla_scenario_weekly.csv", mime="text/csv",
                      icon=":material/download:", width="stretch", key="sim_download")

# ================================================================== comparison
saved = {n: x["plan"] for n, x in st.session_state["saved"].items() if x["weeks"] == weeks}
if saved:
    st.divider()
    st.markdown(f"### Saved scenarios ({weeks} weeks)")
    sg, sd = ui.run({BASE_NAME: base, **saved}, BASE_NAME)
    sfc = sd["model"][1]
    spg = profit_gain(sg, margin)
    rows, pts = [], []
    for n in saved:
        x = sg.loc[n]
        out = bool(len(ui.outside(sfc[n].flags)))
        both = spg.loc[n, "delta_profit_benchmark"] > 0 and spg.loc[n, "delta_profit_model"] > 0
        rows.append([f"<b>{n}</b>", "unchanged" if abs(x["delta_spend"]) < 0.002 * fc0.totals["media_spend"] else money(x["delta_spend"], signed=True),
                     pct(x[f"delta_revenue_pct_{v}"]), money(spg.loc[n, f"delta_profit_{v}"], signed=True),
                     ui.badge("Outside historical range", "bad") if out else
                     ui.badge("Profit up with both estimates", "good") if both else ui.badge("Loss, or estimates disagree", "warn")])
        pts.append({"name": n, "value": x[f"delta_revenue_pct_{v}"]})
    ui.table(["Scenario", "Budget", "Revenue", f"Profit at {margin:.0%}", "Status"], rows, numeric={1, 2, 3})
    pdf = pd.DataFrame(pts).assign(sign=lambda d: np.where(d["value"] >= 0, "gain", "loss"))
    bars = alt.Chart(pdf).mark_bar(height=18, cornerRadius=3).encode(
        x=alt.X("value:Q", title="Revenue against the current plan (%)", axis=alt.Axis(format="+.1~f", tickMinStep=1)),
        y=alt.Y("name:N", sort=list(pdf["name"]), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260, labelFontSize=13)),
        color=alt.Color("sign:N", scale=alt.Scale(domain=["gain", "loss"], range=[ui.GOOD, ui.BAD]), legend=None))
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=ui.MUTED).encode(x="x:Q")
    ui.chart(bars + zero, height=max(100, 44 * len(pdf)))
    st.caption(f"{VIEWS[v]}.")
    if st.button("Clear saved scenarios", key="sim_clear"):
        st.session_state["saved"] = {}
        st.rerun()

others = [n for n, x in st.session_state["saved"].items() if x["weeks"] != weeks]
if others:
    st.caption(f"Scenarios saved with another planning horizon (change the horizon to see them): {', '.join(others)}.")

with st.expander("How to use the simulator, and its limits", icon=":material/info:"):
    st.markdown(
        "- **How to use it:** choose a starting scenario, change the sliders, and read the result. Save a scenario to compare "
        "it with others, or download the weekly numbers as a CSV file.\n"
        f"- **Current plan:** the spend and promotions of the same weeks one year earlier, at the latest shelf price "
        f"(£{SHELF:.2f}).\n"
        "- **Two sets of estimates:** the *literature-adjusted* estimates fix each channel's long-term elasticity at 0.24, the "
        f"average of published studies; the *model* estimates are as estimated. Our digital elasticities are "
        f"{ui.digital_vs_literature()} times the literature average. The result is computed with both.\n"
        "- **Intervals:** 1,000 simulations of the coefficients (Newey-West covariance) and of the weekly noise.\n"
        "- **Historical range:** a plan whose 13-week average spend is outside the range observed in the data is an "
        "extrapolation, not a forecast.\n"
        "- **Not included:** competitors, distribution, trade terms (revenue is at shelf price), and effects after the last "
        "week of the plan.")
