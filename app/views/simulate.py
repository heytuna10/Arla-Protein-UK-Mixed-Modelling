"""Section 2 · Simulate a plan: change spend, price and promotions; see revenue, profit and what it means.

Every result is given in two views, named as such (never "low/high", which can swap): published-study effect size and
as our model measured. The verdict is decided on profit at the margin the user sets, and is never "robust" when the
plan leaves spend levels the brand has held."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import ui
from arla_mmm.interface import profit_gain, scale_plan, shift_budget
from ui import CHANNELS, CHANNEL_COLORS, money, pct

BASE_NAME, MINE = "Current plan", "Your plan"
REC = "Recommended 12-week test"
PROMO_OPTIONS = ["As in the current plan", "No price promotions", "Lighter: 15% off", "Deeper: 30% off"]
PRESETS = {
    "Current plan": ({}, "As in the current plan"),
    REC: (None, "As in the current plan"),                          # computed: TV −10%, digital up, budget unchanged
    "Cut TV by 20%": ({"tv": -20}, "As in the current plan"),
    "No price promotions": ({}, "No price promotions"),
}
VIEW = {"benchmark": "study size", "model": "as measured"}
model = ui.get_model()
T = ui.get_tables()
coef = T["coefficients"].set_index("term")
SHELF = float(model.ranges["regular_price"]["last"])
PRICE_LO, PRICE_HI = model.ranges["regular_price"]["min"], model.ranges["regular_price"]["max"]


def apply_preset(name: str) -> None:
    changes, promo = PRESETS[name]
    if changes is None:
        st.session_state["sim_weeks"] = 12
        exact = ui.recommended_change(ui.get_baseline(12))
        st.session_state["sim_exact"] = exact                         # used while the sliders still show the preset
        changes = {c: round(v) for c, v in exact.items()}
    for ch in CHANNELS:
        st.session_state[f"sim_{ch}"] = changes.get(ch, 0)
    st.session_state["sim_promo"], st.session_state["sim_price"] = promo, SHELF
    st.session_state["sim_move"] = 0
    if PRESETS[name][0] is not None:
        st.session_state.pop("sim_exact", None)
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
          "Pick a starting point, change spend, price or promotions, and read the verdict. The current plan repeats the same "
          "weeks a year earlier at today's shelf price.")
ui.data_strip()

st.markdown("**Start from**")
pcols = st.columns(len(PRESETS))
for col, name in zip(pcols, PRESETS):
    col.button(name, key=f"preset_{name}", on_click=apply_preset, args=(name,), width="stretch",
               type="primary" if st.session_state.get("sim_preset") == name else "secondary")

left, right = st.columns([0.92, 1.6], gap="large")

# ================================================================== inputs
with left:
    with st.container(border=True):
        weeks = st.radio("Planning horizon", [12, 26, 52], format_func=lambda w: f"{w} weeks", horizontal=True, key="sim_weeks",
                         help="The plan starts on 30 Dec 2024, the week after the data end.")
        base = ui.get_baseline(weeks)

        st.markdown("**Media spend** · % change against the current plan, every week")
        factors, zones = {}, {}
        for ch, label in CHANNELS.items():
            v = st.slider(label, -100 if ch == "tv" else -50, 50, step=1, format="%+d%%", key=f"sim_{ch}")
            exact = st.session_state.get("sim_exact", {}).get(ch)
            factors[ch] = 1 + (exact if exact is not None and round(exact) == v and weeks == 12 else v) / 100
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
                          help=f"Shelf prices in the data: £{PRICE_LO:.2f} to £{PRICE_HI:.2f}, always rising. "
                               "Outside that range the model extrapolates.")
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

        margin = st.slider("Gross margin for profit (assumption)", 5, 60, value=25, step=5, format="%d%%", key="sim_margin",
                           help="Margin is not in the data, and revenue is at shelf price, not net of trade terms. "
                                "Profit = margin × revenue − advertising.") / 100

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

# ================================================================== model runs
try:
    gains, detail = ui.run({BASE_NAME: base, MINE: plan}, BASE_NAME)
except ValueError as err:
    right.error(f"This plan cannot be calculated: {err}")
    st.stop()
tab, fcs = detail["model"]
g = gains.loc[MINE]
fc, fc0 = fcs[MINE], fcs[BASE_NAME]
flags = fc.flags
sustained = flags[flags["sustained_out"]]
weekly_out = flags[flags["weekly_out"]]
pg = profit_gain(gains, margin).loc[MINE]
total_spend = fc.totals["media_spend"]
d_spend = g["delta_spend"]
same_budget = abs(d_spend) < 0.002 * fc0.totals["media_spend"]

# lever by lever: the effect of each change on its own, against the current plan (both views)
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
    lever_tab = pd.DataFrame({"name": list(levers),
                              "benchmark": lg.loc[list(levers), "delta_revenue_benchmark"].to_numpy(),
                              "model": lg.loc[list(levers), "delta_revenue_model"].to_numpy()})
    if len(levers) > 1:
        lever_tab.loc[len(lever_tab)] = ["Combined effect (channels amplify each other)",
                                         g["delta_revenue_benchmark"] - lever_tab["benchmark"].sum(),
                                         g["delta_revenue_model"] - lever_tab["model"].sum()]

# per-channel data-support line under each slider
for ch in CHANNELS:
    f = flags[flags["input"] == ch]
    lo, hi = f["sustained_min"].iloc[0], f["sustained_max"].iloc[0]
    held = f["avg_13w"].max() if f["avg_13w"].max() > hi or f["avg_13w"].min() >= lo else f["avg_13w"].min()
    status = "<b class='out'>outside</b>" if bool(f["sustained_out"].any()) else "<b class='in'>inside</b>"
    zones[ch].html(f"<div class='zone'>13-week average in your plan up to {money(held)}/wk · brand has held "
                   f"{money(lo)}–{money(hi)} · {status}</div>")

# ================================================================== results
with right:
    price_out = weekly_out[weekly_out["input"].isin(["regular_price", "promo_discount"])]
    if len(sustained):
        names = ", ".join(CHANNELS.get(c, c) for c in sustained["input"].unique())
        worst = sustained.loc[sustained["sustained_excess_pct"].abs().idxmax()]
        ui.callout("Not supported by the data: read as a what-if, not a forecast",
                   f"<b>{names}</b>: the 13-week average spend goes up to {abs(worst['sustained_excess_pct']):.0f}% "
                   f"{'above the highest' if worst['sustained_excess_pct'] > 0 else 'below the lowest'} level ever held, in "
                   f"{sustained['week_beg'].nunique()} of {weeks} weeks. Try a smaller change or a shorter horizon, or treat "
                   "it as the design of a test.", "bad")
    if len(price_out):
        what = "The shelf price" if "regular_price" in set(price_out["input"]) else "The promotion discount"
        ui.callout("Outside the price range in the data", f"{what} goes beyond anything observed (shelf prices £{PRICE_LO:.2f}–"
                   f"£{PRICE_HI:.2f}). Price effects are the model's weakest numbers; results are indicative.", "warn")
    ch_weekly = weekly_out[~weekly_out["input"].isin(["regular_price", "promo_discount"])]
    if len(ch_weekly) and not len(sustained):
        ui.callout("Some weeks are outside the data", f"{ch_weekly['week_beg'].nunique()} week(s) have spend beyond any single "
                   "week observed. Results are indicative.", "warn")

    s, m_ = g["delta_revenue_pct_benchmark"], g["delta_revenue_pct_model"]
    flat = max(abs(s), abs(m_)) < 0.3
    ps, pm = pg["delta_profit_benchmark"], pg["delta_profit_model"]
    if flat:
        status, tone = "No meaningful change", ""
    elif len(sustained):
        status, tone = "Not supported by the data", "warn"
    elif ps > 0 and pm > 0 and min(ps, pm) < 0.01 * margin * fc0.totals["revenue_mean"]:
        status, tone = f"Small profit gain for {pct(min(s, m_))} revenue: not worth the risk without a test", "warn"
    elif ps > 0 and pm > 0:
        status, tone = f"Adds profit in both views at a {margin:.0%} margin", "good"
    elif ps < 0 and pm < 0:
        status, tone = f"Loses profit in both views at a {margin:.0%} margin", "bad"
    else:
        status, tone = f"Adds profit only {'as our model measured' if pm > 0 else 'at study size'}: test before committing", "warn"

    ui.verdict(f"Verdict · {weeks} weeks against the current plan", status,
               "" if flat else (f"Revenue <b>{pct(s)}</b> at published-study size ({money(g['delta_revenue_benchmark'], signed=True)}) · "
                                f"<b>{pct(m_)}</b> as our model measured ({money(g['delta_revenue_model'], signed=True)}). "
                                "Plan on the first figure. Each view is compared with its own forecast of the current plan."),
               tone)
    st.write("")

    k1, k2 = st.columns(2)
    with k1:
        ui.kpi("Advertising budget", "Unchanged" if same_budget else money(d_spend, signed=True),
               f"{money(total_spend)} in total over {weeks} weeks", small=True)
    with k2:
        ui.kpi(f"Profit at {margin:.0%} margin", "≈ £0" if flat else f"{money(ps, signed=True)} · {money(pm, signed=True)}",
               "after advertising · study size · as measured", tone if not flat else "", small=True)
    st.write("")
    k3, k4 = st.columns(2)
    with k3:
        ui.kpi("Units sold", "≈ 0%" if flat else f"{pct(g['delta_units_pct_benchmark'], 1)} · {pct(g['delta_units_pct_model'], 1)}",
               "study size · as measured", small=True)
    with k4:
        r = tab.loc[MINE]
        ui.kpi("Revenue per £ of advertising", f"£{fc.totals['media_roi_mean']:.1f}",
               f"as measured, above minimum spend · current plan £{fc0.totals['media_roi_mean']:.1f}", small=True)

    # ---- what this means
    bullets = []
    if flat:
        bullets.append("This is the current plan. Pick a preset above or move a slider to see the effect.")
    else:
        if len(sustained):
            bullets.append("<b>The plan holds spend levels the brand never held,</b> so neither view is a forecast. Use it to "
                           "design a test, not to commit budget.")
        elif tone == "good":
            bullets.append("<b>The plan pays in both views,</b> so the decision does not depend on which effect size is right.")
        elif tone == "warn" and ps > 0 and pm > 0:
            bullets.append("<b>The profit gain is small next to the revenue at stake</b>, and within the model's uncertainty. "
                           "Not a reason to change the plan on its own.")
        elif tone == "warn":
            bullets.append(f"<b>The two views disagree on profit</b> ({money(ps, signed=True)} at study size, "
                           f"{money(pm, signed=True)} as measured). A test would settle it.")
        else:
            bullets.append("<b>The plan loses profit in both views.</b>")
        if lever_tab is not None and len(lever_tab):
            top = lever_tab.reindex(lever_tab["model"].abs().sort_values(ascending=False).index).head(2)
            bullets.append("<b>Biggest levers</b> (study size · as measured): " + "; ".join(
                f"{r_['name']} {money(r_['benchmark'], signed=True)} · {money(r_['model'], signed=True)}" for _, r_ in top.iterrows()) + ".")
        if not same_budget and not np.isnan(tab.loc[MINE, "roi_vs_baseline"]):
            per = tab.loc[MINE, "roi_vs_baseline"]
            if d_spend > 0:
                bullets.append(f"<b>Each extra £ brings £{per:.2f} of revenue</b> as measured; it pays back above a "
                               f"{100 / per:.0f}% margin." if per > 0 else "<b>The extra spend brings no extra revenue.</b>")
            else:
                bullets.append(f"<b>Each £ saved costs £{per:.2f} of revenue</b> as measured; cutting pays when your margin is "
                               f"below {100 / per:.0f}%." if per > 0 else "<b>The cut does not reduce revenue.</b>")
        if abs(price - SHELF) >= 0.005:
            bullets.append(f"<b>Shelf price £{price:.2f}:</b> units respond clearly ({ui.pval(coef.loc['regular_price', 'p_value'])}), "
                           "the revenue effect is not statistically clear. Test in one region first.")
        if promo != PROMO_OPTIONS[0]:
            bullets.append("<b>Promotions</b> add volume (+6% units) but cost revenue (−3.7%) in the data; both effects are significant.")
    ui.callout("What this means", ui.ul(bullets), tone)

    # ---- effect of each change
    st.markdown("**Effect of each change you made** · revenue over the horizon, against the current plan")
    if lever_tab is None:
        st.caption("No change yet: move a slider or pick a preset.")
    else:
        lt = lever_tab.copy()
        lt["lo"], lt["hi"] = lt[["benchmark", "model"]].min(axis=1), lt[["benchmark", "model"]].max(axis=1)
        y = alt.Y("name:N", sort=lt["name"].tolist(), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=280))
        tip = [alt.Tooltip("name:N", title=" "), alt.Tooltip("benchmark:Q", format=",.0f", title="Study size (£)"),
               alt.Tooltip("model:Q", format=",.0f", title="As measured (£)")]
        span = alt.Chart(lt).mark_bar(height=8, cornerRadius=4, color=ui.FAINT, opacity=.4).encode(
            x=alt.X("lo:Q", title="Change in revenue (£)", axis=alt.Axis(format="~s")), x2="hi:Q", y=y, tooltip=tip)
        ring = alt.Chart(lt).mark_point(size=150, filled=False, strokeWidth=2.5, color=ui.INK, fill=ui.SURFACE).encode(x="benchmark:Q", y=y, tooltip=tip)
        dot = alt.Chart(lt).mark_point(size=150, filled=True, color=ui.INK).encode(x="model:Q", y=y, tooltip=tip)
        zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=ui.MUTED).encode(x="x:Q")
        ui.chart(span + zero + ring + dot, height=max(110, 42 * len(lt)))
        st.caption("Each change on its own, everything else as in the current plan. ○ study size · ● as measured.")

    # ---- week by week
    a_, b_ = st.columns(2)
    measure = a_.radio("Week by week", ["Revenue", "Units sold"], horizontal=True, key="sim_measure")
    view = b_.radio("View", ["Published-study size", "As our model measured"], horizontal=True, key="sim_view")
    vf = detail["benchmark" if view.startswith("Published") else "model"][1]
    m = "revenue" if measure == "Revenue" else "units"
    wk = pd.concat([f.weekly[["week_beg", f"{m}_p5", f"{m}_p50", f"{m}_p95"]].set_axis(["week", "low", "likely", "high"], axis=1)
                    .assign(name=n) for n, f in [(BASE_NAME, vf[BASE_NAME]), (MINE, vf[MINE])]])
    cmap = {BASE_NAME: ui.CURRENT, MINE: ui.SCENARIO}
    base_ch = alt.Chart(wk).encode(x=alt.X("week:T", title=None, axis=alt.Axis(format="%d %b %y", grid=False)))
    band = base_ch.mark_area(opacity=.14).encode(y="low:Q", y2="high:Q", color=ui.color_scale(cmap))
    line = base_ch.mark_line(strokeWidth=2.5, interpolate="monotone").encode(
        y=alt.Y("likely:Q", title="£ per week" if m == "revenue" else "Units per week", scale=alt.Scale(zero=False),
                axis=alt.Axis(format="~s")), color=ui.color_scale(cmap),
        tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("week:T", format="%d %b %Y", title="Week"),
                 alt.Tooltip("likely:Q", format=",.0f", title="Most likely"), alt.Tooltip("low:Q", format=",.0f", title="Low (5%)"),
                 alt.Tooltip("high:Q", format=",.0f", title="High (95%)")])
    ui.chart(band + line, height=270)
    st.caption(f"{view}: line = most likely, shaded = 90% range from coefficient and weekly-noise uncertainty.")

    # ---- save and export
    a, b, c = st.columns([1.6, 1, 1])
    sname = a.text_input("Name this scenario", key="sim_name", label_visibility="collapsed", placeholder="Scenario name")
    if b.button("Save to compare", icon=":material/bookmark_add:", width="stretch", key="sim_save"):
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
saved = {n: v["plan"] for n, v in st.session_state["saved"].items() if v["weeks"] == weeks}
if saved:
    st.divider()
    st.markdown(f"### Your saved scenarios · {weeks} weeks")
    sg, sd = ui.run({BASE_NAME: base, **saved}, BASE_NAME)
    sfc = sd["model"][1]
    spg = profit_gain(sg, margin)
    rows, pts = [], []
    for n in saved:
        x = sg.loc[n]
        out = bool(sfc[n].flags["sustained_out"].any())
        rows.append([f"<b>{n}</b>", "unchanged" if abs(x["delta_spend"]) < 0.002 * fc0.totals["media_spend"] else money(x["delta_spend"], signed=True),
                     f"{pct(x['delta_revenue_pct_benchmark'])} · {pct(x['delta_revenue_pct_model'])}",
                     f"{money(spg.loc[n, 'delta_profit_benchmark'], signed=True)} · {money(spg.loc[n, 'delta_profit_model'], signed=True)}",
                     ui.badge("outside data", "bad") if out else ui.badge("inside data", "good")])
        pts.append({"name": n, "lo": min(x["delta_revenue_pct_benchmark"], x["delta_revenue_pct_model"]),
                    "hi": max(x["delta_revenue_pct_benchmark"], x["delta_revenue_pct_model"]),
                    "studies": x["delta_revenue_pct_benchmark"], "model": x["delta_revenue_pct_model"]})
    ui.table(["Scenario", "Budget", "Revenue · study size · as measured", f"Profit at {margin:.0%} · study size · as measured",
              "Data support"], rows, numeric={1, 2, 3})
    pdf = pd.DataFrame(pts)
    cmap = dict(zip(pdf["name"], ui.SAVED_COLORS * 4))
    y = alt.Y("name:N", sort=list(pdf["name"]), title=None, axis=alt.Axis(ticks=False, domain=False, labelLimit=260, labelFontSize=13))
    rng = alt.Chart(pdf).mark_bar(height=8, cornerRadius=4, opacity=.35).encode(
        x=alt.X("lo:Q", title="Revenue against the current plan (%)", axis=alt.Axis(format="+.0f")), x2="hi:Q", y=y,
        color=ui.color_scale(cmap, legend=False))
    ring = alt.Chart(pdf).mark_point(size=170, filled=False, strokeWidth=2.5, opacity=1, fill=ui.SURFACE).encode(
        x="studies:Q", y=y, stroke=alt.Stroke("name:N", scale=alt.Scale(domain=list(cmap), range=list(cmap.values())), legend=None))
    dotm = alt.Chart(pdf).mark_point(size=160, filled=True, opacity=1).encode(x="model:Q", y=y, color=ui.color_scale(cmap, legend=False))
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=ui.MUTED).encode(x="x:Q")
    ui.chart(rng + zero + dotm + ring, height=max(130, 60 * len(pdf)))
    st.caption("○ published-study size · ● as our model measured.")
    if st.button("Clear saved scenarios", key="sim_clear"):
        st.session_state["saved"] = {}
        st.rerun()

others = [n for n, v in st.session_state["saved"].items() if v["weeks"] != weeks]
if others:
    st.caption(f"Saved for another horizon (switch to see them): {', '.join(others)}.")

with st.expander("How this simulator works, and its limits", icon=":material/info:"):
    st.markdown(
        "- **Current plan:** spend and promotions of the same weeks a year earlier, at today's shelf price (£1.61).\n"
        "- **Two views:** *published-study size* re-estimates the model with each advertising effect tied to the literature "
        "average; *as measured* is our model as estimated. Our digital effects are 2–7× the literature, so both are shown.\n"
        "- **Verdict:** decided on profit after advertising at the margin you set, in both views. It never calls a plan safe "
        "when it holds spend levels the brand never held (13-week averages).\n"
        "- **Ranges:** 1,000 simulations of the coefficients (Newey-West) and weekly noise.\n"
        "- **Not included:** competitor actions, distribution, trade terms (revenue is at shelf price), effects after the last week.")
