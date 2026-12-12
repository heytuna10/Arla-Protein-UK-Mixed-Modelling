"""Section 2 · Simulate a plan: change spend, price and promotions; see revenue, profit and what it means."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import ui
from arla_mmm.interface import profit_gain, scale_plan, shift_budget
from ui import CHANNELS, CHANNEL_COLORS, money, pct

BASE_NAME, MINE = "Current plan", "Your plan"
PROMO_OPTIONS = ["As in the current plan", "No price promotions", "Lighter: 15% off", "Deeper: 30% off"]
PRESETS = {
    "Current plan": ({}, "As in the current plan"),
    "Recommended: TV −10%, digital +10%": ({"tv": -10, "instagram": 10, "tiktok": 10, "influencer": 10}, "As in the current plan"),
    "Cut TV by 20%": ({"tv": -20}, "As in the current plan"),
    "No price promotions": ({}, "No price promotions"),
}
model = ui.get_model()
T = ui.get_tables()
coef = T["coefficients"].set_index("term")
SHELF = float(model.ranges["regular_price"]["last"])


def apply_preset(name: str) -> None:
    changes, promo = PRESETS[name]
    for ch in CHANNELS:
        st.session_state[f"sim_{ch}"] = changes.get(ch, 0)
    st.session_state["sim_promo"], st.session_state["sim_price"] = promo, SHELF
    st.session_state["sim_move"] = 0
    st.session_state["sim_version"] = st.session_state.get("sim_version", 0) + 1     # drops single-week edits
    st.session_state["sim_preset"] = name
    st.session_state["sim_name"] = "My scenario" if name == BASE_NAME else name


for ch in CHANNELS:
    st.session_state.setdefault(f"sim_{ch}", 0)
st.session_state.setdefault("sim_promo", PROMO_OPTIONS[0])
st.session_state.setdefault("sim_price", SHELF)
st.session_state.setdefault("sim_move", 0)
st.session_state.setdefault("saved", {})
st.session_state.setdefault("sim_name", "My scenario")

ui.header("Section 2 · Simulate a plan", "Test a plan before you spend it",
          "Start from the current plan (the same weeks a year earlier, at today's shelf price) or a preset, change spend, price "
          "and promotions, and see what happens to revenue and profit. Every result is a range, and the tool tells you when a "
          "plan leaves what the data can support.")

st.markdown("**Start from**")
pcols = st.columns(len(PRESETS))
for col, name in zip(pcols, PRESETS):
    active = st.session_state.get("sim_preset") == name
    col.button(name, key=f"preset_{name}", on_click=apply_preset, args=(name,), width="stretch",
               type="primary" if active else "secondary")

left, right = st.columns([0.92, 1.6], gap="large")

# ================================================================== inputs
with left:
    with st.container(border=True):
        weeks = st.radio("Planning horizon", [12, 26, 52], format_func=lambda w: f"{w} weeks", horizontal=True, key="sim_weeks",
                         help="The plan starts on 30 Dec 2024, the week after the data end.")
        base = ui.get_baseline(weeks)

        st.markdown("**Media spend** · change against the current plan, every week")
        factors, zones = {}, {}
        for ch, label in CHANNELS.items():
            v = st.slider(label, -50, 50, step=5, format="%+d%%", key=f"sim_{ch}")
            factors[ch] = 1 + v / 100
            zones[ch] = st.empty()
        plan = scale_plan(base, factors)

        with st.expander("Move budget between channels (total unchanged)"):
            a, b = st.columns(2)
            src = a.selectbox("Take from", list(CHANNELS), format_func=CHANNELS.get, key="sim_from")
            dst = b.selectbox("Give to", list(CHANNELS), index=3, format_func=CHANNELS.get, key="sim_to")
            share = st.slider(f"Share of the {CHANNELS[src]} budget", 0, 50, step=5, format="%d%%", key="sim_move")
            if share:
                try:
                    moved = share / 100 * plan[src].sum()
                    plan = shift_budget(plan, src, dst, share / 100)
                    st.caption(f"Moves {money(moved)} from {CHANNELS[src]} to {CHANNELS[dst]}.")
                except ValueError as err:
                    st.warning(f"Nothing was moved: {err}.")

        st.markdown("**Price & promotions**")
        price = st.slider("Shelf price (£, without promotion)", 1.30, 1.90, step=0.01, format="£%.2f", key="sim_price",
                          help=f"Shelf prices in the data: £{model.ranges['regular_price']['min']:.2f} to "
                               f"£{model.ranges['regular_price']['max']:.2f}. Above that the model extrapolates.")
        promo = st.selectbox("Price promotions", PROMO_OPTIONS, key="sim_promo",
                             help="In the current plan, promotions fall in the same weeks as a year earlier (about 24% off).")
        plan["regular_price"] = price
        planned = base["promo_discount"] > 0
        if promo == "No price promotions":
            plan["promo_discount"] = 0.0
        elif promo.startswith("Lighter"):
            plan["promo_discount"] = np.where(planned, 0.15, 0.0)
        elif promo.startswith("Deeper"):
            plan["promo_discount"] = np.where(planned, 0.30, 0.0)

        margin = st.slider("Gross margin for profit (assumption)", 10, 60, value=25, step=5, format="%d%%", key="sim_margin",
                           help="Margin is not in the data. Profit = margin × revenue − advertising.") / 100

        with st.expander("Edit single weeks"):
            cols = {"week_beg": "Week", **CHANNELS, "regular_price": "Shelf price", "promo_discount": "Promotion % off"}
            view = plan[list(cols)].rename(columns=cols).assign(**{"Week": plan["week_beg"].dt.strftime("%d %b %Y"),
                                                                   "Promotion % off": plan["promo_discount"] * 100})
            cfg = {"Week": st.column_config.TextColumn(disabled=True),
                   **{l: st.column_config.NumberColumn(min_value=0, step=1000, format="£%d") for l in CHANNELS.values()},
                   "Shelf price": st.column_config.NumberColumn(min_value=0.5, max_value=5.0, step=0.01, format="£%.2f"),
                   "Promotion % off": st.column_config.NumberColumn(min_value=0, max_value=90, step=1, format="%.0f%%")}
            edited = st.data_editor(view, key=f"sim_weeks_{weeks}_{st.session_state.get('sim_version', 0)}", hide_index=True,
                                    column_config=cfg, num_rows="fixed", width="stretch")
            edited = edited.fillna(view)
            for ch, l in CHANNELS.items():
                plan[ch] = edited[l].to_numpy(dtype=float)
            plan["regular_price"] = edited["Shelf price"].to_numpy(dtype=float)
            plan["promo_discount"] = edited["Promotion % off"].to_numpy(dtype=float) / 100
            st.caption("A cell you edit here overrides the controls above until you pick a preset.")

# ================================================================== model run
try:
    gains, detail = ui.run({BASE_NAME: base, MINE: plan}, BASE_NAME)
except ValueError as err:
    right.error(f"This plan cannot be calculated: {err}")
    st.stop()
tab, fcs = detail["model"]
g, r = gains.loc[MINE], tab.loc[MINE]
fc, fc0 = fcs[MINE], fcs[BASE_NAME]
flags = fc.flags
sustained = flags[flags["sustained_out"]]
weekly_out = flags[flags["weekly_out"]]
pg = profit_gain(gains, margin).loc[MINE]

# per-channel zone: the highest / lowest 13-week average the plan holds, against what the brand ever held
for ch in CHANNELS:
    f = flags[flags["input"] == ch]
    lo, hi = f["sustained_min"].iloc[0], f["sustained_max"].iloc[0]
    held = f["avg_13w"].max() if f["avg_13w"].max() > hi else f["avg_13w"].min()
    out = bool(f["sustained_out"].any())
    status = "<b class='out'>outside</b>" if out else "<b class='in'>inside</b>"
    zones[ch].html(f"<div class='zone'>Held level {money(held)}/wk · history {money(lo)}–{money(hi)} · {status}</div>")

# ================================================================== results
with right:
    # ---- warnings first
    if len(sustained):
        names = ", ".join(CHANNELS.get(c, c) for c in sustained["input"].unique())
        worst = sustained.loc[sustained["sustained_excess_pct"].abs().idxmax()]
        ui.callout("Outside anything the brand has done: read as a what-if, not a forecast",
                   f"<b>{names}</b>: the 13-week average spend goes up to {abs(worst['sustained_excess_pct']):.0f}% "
                   f"{'above the highest' if worst['sustained_excess_pct'] > 0 else 'below the lowest'} level ever held, in "
                   f"{sustained['week_beg'].nunique()} of {weeks} weeks. The model has no evidence there. Try a smaller change, "
                   "a shorter horizon, or treat it as the design of a test.", "bad")
    elif len(weekly_out):
        names = ", ".join({"regular_price": "Shelf price", "promo_discount": "Promotion discount"}.get(c, CHANNELS.get(c, c))
                          for c in weekly_out["input"].unique())
        ui.callout("Some weeks are outside the data", f"<b>{names}</b> in {weekly_out['week_beg'].nunique()} week(s) goes beyond "
                   "any single week observed. Results are indicative.", "warn")

    low, high = g["delta_revenue_pct_low"], g["delta_revenue_pct_high"]
    flat = max(abs(low), abs(high)) < 0.3
    tone = "" if flat else "good" if low > 0 else "bad" if high < 0 else "warn"
    if len(sustained):
        tone = "warn"
    ui.verdict(f"Revenue against the current plan · {weeks} weeks",
               "No meaningful change" if flat else f"{pct(low)} to {pct(high)}",
               "" if flat else f"{money(g['delta_revenue_low'], signed=True)} to {money(g['delta_revenue_high'], signed=True)}. "
               "Low end: advertising works as published studies find. High end: as our model measured on Arla's data.",
               tone)
    st.write("")

    k1, k2 = st.columns(2)
    d_spend = g["delta_spend"]
    with k1:
        ui.kpi("Advertising budget", money(d_spend, signed=True) if abs(d_spend) >= 500 else "Unchanged",
               f"{money(fc.totals['media_spend'])} in total", small=True)
    with k2:
        ui.kpi("Units sold", f"{pct(g['delta_units_pct_low'], 0)} to {pct(g['delta_units_pct_high'], 0)}" if not flat else "≈ 0%",
               f"{ui.count(fc.totals['units_p50'])} most likely", small=True)
    st.write("")
    k3, k4 = st.columns(2)
    with k3:
        pl, ph_ = pg["delta_profit_low"], pg["delta_profit_high"]
        ui.kpi(f"Profit at {margin:.0%} margin", f"{money(pl, signed=True)} to {money(ph_, signed=True)}" if abs(pl) + abs(ph_) > 1000 else "≈ £0",
               "after advertising, against the current plan", "good" if pl > 0 else "bad" if ph_ < 0 else "warn", small=True)
    with k4:
        ui.kpi("Return on media", f"£{fc.totals['media_roi_mean']:.1f}",
               f"revenue per £ above minimum spend · current plan £{fc0.totals['media_roi_mean']:.1f}", small=True)

    # ---- what this means
    bullets = []
    model_ci = (r["delta_revenue_p5"], r["delta_revenue_p95"])
    if not flat:
        if low > 0:
            bullets.append(f"<b>The gain is robust.</b> It stays positive even if advertising works only as well as published "
                           f"studies find ({pct(low)}), and the model's 90% interval ({money(model_ci[0], signed=True)} to "
                           f"{money(model_ci[1], signed=True)}) excludes zero.")
        elif high < 0:
            bullets.append(f"<b>This plan loses revenue under both views</b> ({pct(low)} to {pct(high)}).")
        else:
            bullets.append(f"<b>The result depends on how strong advertising really is:</b> {pct(high if abs(high) > abs(low) else low)} "
                           f"as our model measured, {pct(low if abs(high) > abs(low) else high)} at literature size. "
                           "Test before committing the budget.")
    by = (fc.contributions.groupby("component")["revenue_mean"].sum() - fc0.contributions.groupby("component")["revenue_mean"].sum())
    by = by.rename(index={"base": "Base (price, promotions, carry-over)", **CHANNELS})
    movers = by[by.abs() > 0.05 * max(by.abs().max(), 1)].sort_values(key=np.abs, ascending=False).head(2)
    if len(movers) and not flat:
        bullets.append("<b>Where it comes from:</b> " + " and ".join(f"{n} {money(v, signed=True)}" for n, v in movers.items()) + ".")
    if abs(d_spend) > 0.01 * fc0.totals["media_spend"] and not np.isnan(r["roi_vs_baseline"]):
        per = r["roi_vs_baseline"]                     # change in revenue per £ change in media budget
        if d_spend > 0:
            gain = margin * per - 1
            bullets.append(f"<b>Each extra £ brings £{per:.2f} of revenue;</b> at a {margin:.0%} margin that is "
                           f"{'+' if gain >= 0 else '−'}£{abs(gain):.2f} of profit per £, so the extra spend "
                           f"{'pays back' if gain > 0 else 'does not pay back'}.")
        else:
            keep = 1 - margin * per
            bullets.append(f"<b>Each £ saved costs £{per:.2f} of revenue;</b> at a {margin:.0%} margin you "
                           f"{'keep' if keep >= 0 else 'lose'} £{abs(keep):.2f} of profit per £ saved, so the cut "
                           f"{'pays' if keep > 0 else 'does not pay'} in profit terms.")
    if abs(price - SHELF) >= 0.005:
        bullets.append(f"<b>Shelf price £{price:.2f} ({pct((price / SHELF - 1) * 100)}):</b> units respond clearly to price "
                       f"({ui.pval(coef.loc['regular_price', 'p_value'])}), but demand is not very price-sensitive, so the revenue "
                       "effect is small and not statistically clear. Test it in one region first.")
    if promo != PROMO_OPTIONS[0]:
        bullets.append("<b>Promotions:</b> in the data they add volume (+6% units) but cost revenue (−3.7%), both statistically "
                       "significant. Fewer or shallower promotions trade units for revenue.")
    if len(sustained):
        bullets.append("<b>Beyond past spend levels:</b> the model's curves were only observed within historical held levels. "
                       "Read the numbers as the design of a test, not a forecast.")
    if not bullets:
        bullets.append("This is the current plan. Pick a preset above or move a slider to see the effect.")
    ui.callout("What this means", ui.ul(bullets), tone if tone else "")

    # ---- week by week
    measure = st.radio("Week by week", ["Revenue", "Units sold"], horizontal=True, key="sim_measure")
    m = "revenue" if measure == "Revenue" else "units"
    wk = pd.concat([f.weekly[["week_beg", f"{m}_p5", f"{m}_p50", f"{m}_p95"]].set_axis(["week", "low", "likely", "high"], axis=1)
                    .assign(name=n) for n, f in [(BASE_NAME, fc0), (MINE, fc)]])
    cmap = {BASE_NAME: ui.CURRENT, MINE: ui.SCENARIO}
    base_ch = alt.Chart(wk).encode(x=alt.X("week:T", title=None, axis=alt.Axis(format="%d %b", grid=False)))
    band = base_ch.mark_area(opacity=.14).encode(y="low:Q", y2="high:Q", color=ui.color_scale(cmap))
    line = base_ch.mark_line(strokeWidth=2.5, interpolate="monotone").encode(
        y=alt.Y("likely:Q", title="£ per week" if m == "revenue" else "Units per week", scale=alt.Scale(zero=False),
                axis=alt.Axis(format="~s")), color=ui.color_scale(cmap),
        tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("week:T", format="%d %b %Y", title="Week"),
                 alt.Tooltip("likely:Q", format=",.0f", title="Most likely"), alt.Tooltip("low:Q", format=",.0f", title="Low (5%)"),
                 alt.Tooltip("high:Q", format=",.0f", title="High (95%)")])
    ui.chart(band + line, height=290)
    st.caption("Lines: most likely value, as our model measured. Shaded: 90% range (coefficients and weekly noise).")

    # ---- by channel
    d = by.rename("delta").reset_index().rename(columns={"component": "name"})
    d["name"] = d["name"].astype(str)
    cols = {**CHANNEL_COLORS, "Base (price, promotions, carry-over)": "#9aa1ab"}
    bars = alt.Chart(d).mark_bar(height=16, cornerRadius=3).encode(
        y=alt.Y("name:N", sort=list(cols), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260)),
        x=alt.X("delta:Q", title=f"Change in revenue over {weeks} weeks (£)", axis=alt.Axis(format="~s")),
        color=ui.color_scale(cols, legend=False),
        tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("delta:Q", format=",.0f", title="Change (£)")])
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=ui.MUTED).encode(x="x:Q")
    st.markdown("**What each driver adds or loses against the current plan**")
    ui.chart(bars + zero, height=200)
    st.caption("As our model measured. Channels amplify each other: when one lifts sales, every £ on the others works on a "
               "larger base, so a channel can add more revenue even when its own spend is cut.")

    # ---- save for comparison
    a, b = st.columns([2, 1])
    sname = a.text_input("Name this scenario", key="sim_name", label_visibility="collapsed", placeholder="Scenario name")
    if b.button("Save for comparison", icon=":material/bookmark_add:", width="stretch", key="sim_save"):
        name = (sname or "My scenario").strip()
        stem, i = (name + " (copy)" if name == BASE_NAME else name), 1
        name = stem
        while name in st.session_state["saved"]:
            i += 1
            name = f"{stem} ({i})"
        st.session_state["saved"][name] = {"plan": plan.copy(), "weeks": weeks}
        st.toast(f"Saved “{name}”")

# ================================================================== comparison
saved = {n: v["plan"] for n, v in st.session_state["saved"].items() if v["weeks"] == weeks}
if saved:
    st.divider()
    st.markdown(f"### Your saved scenarios · {weeks} weeks")
    sg, sd = ui.run({BASE_NAME: base, **saved}, BASE_NAME)
    stab, sfc = sd["model"]
    spg = profit_gain(sg, margin)
    rows, pts = [], []
    for n in saved:
        x = sg.loc[n]
        out = bool(sfc[n].flags["sustained_out"].any())
        rows.append([f"<b>{n}</b>", money(x["delta_spend"], signed=True) if abs(x["delta_spend"]) >= 500 else "unchanged",
                     f"{pct(x['delta_revenue_pct_low'])} to {pct(x['delta_revenue_pct_high'])}",
                     f"{money(x['delta_revenue_low'], signed=True)} to {money(x['delta_revenue_high'], signed=True)}",
                     f"{money(spg.loc[n, 'delta_profit_low'], signed=True)} to {money(spg.loc[n, 'delta_profit_high'], signed=True)}",
                     ui.badge("outside data", "bad") if out else ui.badge("inside data", "good")])
        pts.append({"name": n, "low": x["delta_revenue_pct_low"], "high": x["delta_revenue_pct_high"],
                    "studies": x["delta_revenue_pct_benchmark"], "model": x["delta_revenue_pct_model"]})
    ui.table(["Scenario", "Budget", "Revenue", "Revenue (£)", f"Profit at {margin:.0%}", "Data support"], rows, numeric={1, 2, 3, 4})
    pdf = pd.DataFrame(pts)
    cmap = dict(zip(pdf["name"], ui.SAVED_COLORS * 4))
    y = alt.Y("name:N", sort=list(pdf["name"]), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260, labelFontSize=13))
    rng = alt.Chart(pdf).mark_bar(height=8, cornerRadius=4, opacity=.35).encode(
        x=alt.X("low:Q", title="Revenue against the current plan (%)", axis=alt.Axis(format="+.0f")), x2="high:Q", y=y,
        color=ui.color_scale(cmap, legend=False))
    ring = alt.Chart(pdf).mark_point(size=170, filled=False, strokeWidth=2.5, opacity=1, fill=ui.SURFACE).encode(
        x="studies:Q", y=y, stroke=alt.Stroke("name:N", scale=alt.Scale(domain=list(cmap), range=list(cmap.values())), legend=None))
    dotm = alt.Chart(pdf).mark_point(size=160, filled=True, opacity=1).encode(x="model:Q", y=y, color=ui.color_scale(cmap, legend=False))
    ui.chart(rng + dotm + ring + zero, height=max(130, 60 * len(pdf)))
    st.caption("○ advertising as strong as published studies find · ● as our model measured. The truth is most likely in between.")
    if st.button("Clear saved scenarios", key="sim_clear"):
        st.session_state["saved"] = {}
        st.rerun()

others = [n for n, v in st.session_state["saved"].items() if v["weeks"] != weeks]
if others:
    st.caption(f"Saved for another horizon (switch to see them): {', '.join(others)}.")

with st.expander("How this simulator works, and its limits", icon=":material/info:"):
    st.markdown(
        "- **Current plan:** spend and promotions of the same weeks a year earlier, at today's shelf price (£1.61).\n"
        "- **The model:** the final part-2 model (log sales with repeat purchase, per-channel carry-over and diminishing "
        "returns, trend, seasonality, shelf price and promotion depth), chosen from 20 candidates; 12-week forecasts were "
        "about 4% off in 2024.\n"
        "- **Ranges:** 1,000 simulations drawing the coefficients (Newey-West) and weekly noise. The revenue change runs from "
        "literature-sized advertising effects to the effects as measured, because our digital effects are 2–7× published studies.\n"
        "- **Data support:** a plan is flagged when it holds a 13-week spend level the brand never held. Influencer spend was only "
        "ever held between about £18k and £22k a week, so even small sustained increases leave the data on long horizons.\n"
        "- **Not included:** competitor actions, distribution, margin (an assumption you set), and effects after the last plan week.")
    st.download_button("Download weekly results (CSV)",
                       pd.concat([f.weekly.assign(scenario=n) for n, f in fcs.items()]).to_csv(index=False),
                       file_name="arla_scenario_weekly.csv", mime="text/csv")
