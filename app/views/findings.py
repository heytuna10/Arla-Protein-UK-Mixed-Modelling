"""Page 1 · Model results: the recommendation first, the evidence on demand.

One return metric throughout: marginal ROI, the revenue from the NEXT £ on a channel over the next 13 weeks. This page uses
the literature-adjusted estimates only, because our digital elasticities are several times the literature; the simulator
shows both sets of estimates."""
import altair as alt
import pandas as pd
import streamlit as st

import ui
from arla_mmm.interface import profit_gain
from ui import CHANNELS, DIGITAL, DRIVER_COLORS, VIEWS, money, pct

T = ui.get_tables()
roi = T["roi"].set_index("channel")
coef = T["coefficients"].set_index("term")
el = T["elasticities"].set_index("channel")
carry = T["carryover"].set_index("channel")
ph = T["promotions_history"].set_index("measure")
pe = T["price_elasticity"].set_index("measure")
steps = T["price_steps"].set_index("step")
ladder = T["model_ladder"]
bt = T["backtest"]
hist = T["history"]
ctx = T["price_context"].iloc[0]
yr = T["decomposition_yearly"].assign(period=lambda d: d["period"].astype(str)).set_index("period")
npd = T["next_pound"]


def p(term: str) -> float:
    return float(coef.loc[term, "p_value"])


def lab(ch: str) -> str:
    return CHANNELS[ch]


def nq(ch: str, mode: str, q: float) -> float:
    return float(npd[(npd["channel"] == ch) & (npd["mode"] == mode)]["revenue_per_pound"].quantile(q))


def pays(ch: str, mode: str, margin: float) -> float:
    """Probability (over coefficient draws) that the next £ pays for itself at this margin."""
    r = npd[(npd["channel"] == ch) & (npd["mode"] == mode)]["revenue_per_pound"]
    return float((r * margin > 1).mean())


def likely(x: float) -> str:
    return ">99%" if x > .99 else "<1%" if x < .01 else f"{x:.0%}"


def gbp(v: float) -> str:
    return f"£{v:.1f}" if v < 100 else f"£{v:.0f}"


m14 = ladder[ladder["model"].str.startswith("M14")].iloc[0]
m0 = ladder[ladder["model"].str.startswith("M0")].iloc[0]
bt_error, bt_cover = bt["abs_pct_error"].mean(), bt["inside_band"].mean() * 100
years = f"{hist['week_beg'].dt.year.min()}–{hist['week_beg'].dt.year.max()}"
xlit = ui.digital_vs_literature()                     # e.g. "2 to 7": digital elasticities vs the literature average
discount = f"{ctx['avg_discount']:.0%}"
n_steps = int(ctx["shelf_price_steps"])
bt_origins = bt["origin"].nunique()
bt_year = pd.to_datetime(bt["origin"]).dt.year.max()

# ================================================================== header
v = ui.top(f"Arla Protein UK · Marketing mix model · {years}", "Return on marketing investment by channel",
           f"Results of our marketing mix model on weekly sales, {years} (log sales, with a diminishing-returns curve for each "
           "channel), using literature-adjusted estimates. The tabs show the details and the statistical tests.",
           "findings", switch=False, brand=True)
o = "model" if v == "benchmark" else "benchmark"
med = {c: nq(c, v, .5) for c in CHANNELS}
dig_lo, dig_hi = min(med[c] for c in DIGITAL), max(med[c] for c in DIGITAL)
both_views = all(min(nq(c, m, .5) for c in DIGITAL) > nq("tv", m, .5) for m in VIEWS)

# the recommended test (part 2 plan), from the same engine as the simulator: 13 weeks, budget unchanged
W = ui.TEST_WEEKS
base_t = ui.get_baseline(W)
gains, rec_detail = ui.run({"Current plan": base_t, "Recommended": ui.recommended_plan(base_t)}, "Current plan")
g = gains.loc["Recommended"]
gm = gains.loc["Recommended"]
rec_profit = profit_gain(gains, 0.25).loc["Recommended", f"delta_profit_{v}"]

ui.hero(f"Recommendation: {W}-week test with the same total budget",
        "Reallocate 10% of the TV budget to Instagram, TikTok and influencers.",
        f"Expected change over {W} weeks at the same total spend (literature-adjusted estimates): "
        f"<b>{money(rec_profit, signed=True)} profit</b> at an assumed 25% gross margin "
        f"({pct(g[f'delta_revenue_pct_{v}'])} revenue, {money(g[f'delta_revenue_{v}'], signed=True)}). Digital channels have a "
        f"higher marginal ROI than TV {'with both sets of estimates' if both_views else 'with these estimates only'}. "
        f"Comparing actual sales during the {W} weeks with the model's forecast for the unchanged plan will measure how "
        "large the gain is.")
with st.expander(f"How to run the {W}-week test", icon=":material/science:"):
    st.markdown(
        f"1. **Weeks 1–{W}:** TV −10% within its flights; Instagram, TikTok and influencers +10% each. Keep the price and "
        "promotion calendar and record what actually ran.\n"
        f"2. **Read-out:** compare actual sales with the simulator's forecast for the current plan, using the prices and "
        f"promotions that actually ran. There are no regional data, so the comparison is over time.\n"
        f"3. **What {W} weeks can detect:** a change in sales of about 3–6% (80% power, 5% one-sided test). The "
        "literature-adjusted estimates expect about +5%, the model estimates about +30%.\n"
        f"4. **Weeks {W + 1}–{W + 8}:** return to the current plan for eight weeks. The uplift should fade within about four "
        "weeks; if it does not, the change in sales was not caused by the test.\n"
        "5. **Optional:** raise one digital channel at a time (influencers first, eight weeks each) to measure each channel "
        "separately.")
    ui.table(["Uplift against the forecast", "Reading", "Decision"], [
        ["+15% or more", "Effects of the size the model estimated", "Take the next +10% step and re-estimate the model"],
        ["+6% to +15%", "Real, but smaller than the model estimated", "Keep the new mix; rescale the response curves first"],
        ["0 to +6%", "Literature-sized or smaller", "Keep the new mix only if it adds profit; extend the test to 26 weeks"],
        ["Zero or negative", "The digital effects are not causal", "Return to the current plan"],
    ])
    st.caption("Test design and thresholds from the part 2 analysis (results/part2/step9_critical_review.md).")
st.page_link("views/simulate.py", label="Test this plan, or your own plan, in the simulator", icon=":material/arrow_forward:")
st.write("")

c1, c2, c3 = st.columns(3)
with c1:
    lo_ch, hi_ch = (lab(min(DIGITAL, key=med.get)), lab(max(DIGITAL, key=med.get)))
    ui.kpi("Marginal ROI, digital channels", f"{gbp(dig_lo)} to {gbp(dig_hi)}",
           f"Lowest ({lo_ch}) and highest ({hi_ch}) of the three digital channels, over {W} weeks", "good")
with c2:
    ui.kpi("Marginal ROI, TV", gbp(med["tv"]),
           f"{roi.loc['tv', 'share of media spend %']:.0f}% of media spend, the lowest marginal ROI of the five channels")
with c3:
    ui.kpi("Revenue effect of price promotions", pct(ph.loc["revenue %", "estimate"]),
           f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over {years}, with "
           f"{pct(ph.loc['units %', 'estimate'])} units sold", "bad")
st.write("")

tab_ch, tab_price = st.tabs(["Channels", "Price & promotions"])

# ================================================================== channels
with tab_ch:
    left, right = st.columns([1.6, 1], gap="large")
    with right:
        margin = st.select_slider("Gross margin (assumption)", [10, 15, 20, 25, 30, 40, 50], value=25, key="margin",
                                  format_func=lambda x: f"{x}%",
                                  help="The margin is not in the data. A channel breaks even when marginal ROI × margin is "
                                       "above 1.") / 100
        wins = [lab(c) for c in DIGITAL if pays(c, v, margin) > .9]
        tv_pays = pays("tv", v, margin) > .5
        win_txt = (" and ".join([", ".join(wins[:-1]), wins[-1]]) if len(wins) > 1 else wins[0]) if wins else "No digital channel"
        ui.callout("Implications", ui.ul([
            f"<b>At a {margin:.0%} margin</b>, {win_txt} break{'s' if len(wins) == 1 else ''} even with a probability above 90%. "
            f"TV breaks even with a probability of {likely(pays('tv', v, margin))}"
            + (", but it has the lowest marginal ROI." if tv_pays else "."),
            "<b>The total budget does not need to increase:</b> the gain comes from a better split between channels.",
        ]), "good")
    with left:
        d = pd.DataFrame([{"name": lab(c), "value": med[c], "lo": nq(c, v, .05), "hi": nq(c, v, .95),
                           "kind": "Digital" if c in DIGITAL else "Other", "label": gbp(med[c])} for c in CHANNELS])
        order = d.sort_values("value", ascending=False)["name"].tolist()
        ratio = dig_lo / med["tv"]
        y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13, labelPadding=8, ticks=False, domain=False))
        color = alt.Color("kind:N", scale=alt.Scale(domain=["Digital", "Other"], range=[ui.CHART, ui.OTHER]), legend=None)
        tip = [alt.Tooltip("name:N", title="Channel"), alt.Tooltip("value:Q", format=".2f", title="Marginal ROI (median)"),
               alt.Tooltip("lo:Q", format=".2f", title="Lower bound (5th percentile)"),
               alt.Tooltip("hi:Q", format=".2f", title="Upper bound (95th percentile)")]
        bars = alt.Chart(d).mark_bar(height=22, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Marginal ROI (£ revenue per additional £1)"), y=y, color=color, tooltip=tip)
        whisk = alt.Chart(d).mark_rule(color=ui.INK, opacity=.5).encode(x="lo:Q", x2="hi:Q", y=y)
        text = alt.Chart(d).mark_text(align="left", dx=6, dy=-12, color=ui.INK, fontWeight=600).encode(x="value:Q", y=y, text="label:N")
        be = pd.DataFrame({"x": [1 / margin], "t": [f"break-even at {margin:.0%} margin"]})
        rule = alt.Chart(be).mark_rule(color=ui.BAD, strokeDash=[5, 4], strokeWidth=1.5).encode(x="x:Q")
        rtext = alt.Chart(be).mark_text(align="left", dx=5, dy=-8, color=ui.BAD, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N")
        st.markdown(f"#### The marginal ROI of each digital channel is at least {ratio:.1f} times that of TV")
        if v == "model":
            st.html(ui.badge(f"Model estimates: digital elasticities are {xlit} times the literature average and are "
                             "probably overestimated", "warn"))
        ui.chart(bars + whisk + text + rule + rtext, height=260)
        st.caption(f"{VIEWS[v]}. Marginal ROI = extra revenue over {W} weeks from a 10% increase in spend, divided by the extra "
                   "spend. Black line: 90% interval.")

    rows = []
    for ch in CHANNELS:
        pr = pays(ch, v, margin)
        rows.append([f"<b>{lab(ch)}</b>", f"{roi.loc[ch, 'share of media spend %']:.0f}%",
                     ui.with_rng(gbp(med[ch]), gbp(nq(ch, v, .05)), gbp(nq(ch, v, .95))),
                     ui.badge(f"Yes ({likely(pr)})", "good") if pr > .9 else
                     ui.badge(f"Uncertain ({likely(pr)})", "warn") if pr > .5 else ui.badge(f"No ({likely(pr)})", "bad")])
    ui.table(["Channel", "Share of media spend", "Marginal ROI (90% interval)", f"Breaks even at {margin:.0%} margin?"], rows,
             numeric={1, 2})
    st.caption("All channel effects are significant at p < 0.001: each effect exists, but its size is less certain (see the "
               "comparison with the literature below). The percentage is the share of 1,000 simulations of the coefficients in "
               "which the channel breaks even at the chosen margin.")

    st.markdown("#### Details")
    with st.expander("Sales decomposition by driver", icon=":material/stacked_line_chart:"):
        dw = T["decomposition_weekly"].copy()
        names = {"base": "Base demand", "growth": "Growth", "promotions": "Price promotions", **{c: lab(c) for c in CHANNELS}}
        long = dw.melt(id_vars=["week_beg", "sales_units"], value_vars=list(names), var_name="key", value_name="units")
        long["name"] = long["key"].map(names)
        long["o"] = long["name"].map({n: i for i, n in enumerate(DRIVER_COLORS)})
        area = alt.Chart(long).mark_area(opacity=.92).encode(
            x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)),
            y=alt.Y("units:Q", stack=True, title="Units sold per week", axis=alt.Axis(format="~s")),
            color=ui.color_scale(DRIVER_COLORS), order=alt.Order("o:Q"),
            tooltip=[alt.Tooltip("week_beg:T", title="Week", format="%d %b %Y"), alt.Tooltip("name:N", title="Driver"),
                     alt.Tooltip("units:Q", format=",.0f", title="Units")])
        ui.chart(area + alt.Chart(dw).mark_line(color=ui.INK, strokeWidth=1.2).encode(x="week_beg:T", y="sales_units:Q"), height=320)
        a = yr.loc["all"]
        st.caption(f"Model estimates. Shapley decomposition. The areas add up to actual sales (black line). Influencers contribute "
                   f"{a['influencer']:.0f}% of units with {roi.loc['influencer', 'share of media spend %']:.0f}% of media spend; TV "
                   f"contributes {a['tv']:.0f}% with {roi.loc['tv', 'share of media spend %']:.0f}%. Trend: "
                   f"+{coef.loc['trend', 'estimate'] * 100:.0f}% per year ({ui.pval(p('trend'))}).")

    with st.expander("Response curves (diminishing returns)", icon=":material/show_chart:"):
        rc = T["response_curves"]
        ch = st.radio("Channel", list(CHANNELS), format_func=lab, horizontal=True, key="curve_ch")
        c = rc[rc["channel"] == ch].sort_values("weekly_spend")
        lo_obs, hi_obs, mean_sp = c["observed_min"].iloc[0], c["observed_max"].iloc[0], c["mean_spend"].iloc[0]
        lo_obs = 0 if ch == "tv" else lo_obs
        zone = alt.Chart(pd.DataFrame({"a": [lo_obs], "b": [hi_obs]})).mark_rect(color=ui.SUBTLE, opacity=.9).encode(x="a:Q", x2="b:Q")
        band = alt.Chart(c).mark_area(color=ui.CHART, opacity=.15).encode(
            x=alt.X("weekly_spend:Q", title="Weekly spend (£)", axis=alt.Axis(format="~s")), y="p5:Q", y2="p95:Q")
        line_in = alt.Chart(c[c["in_observed_range"]]).mark_line(color=ui.CHART, strokeWidth=3).encode(
            x="weekly_spend:Q", y=alt.Y("incremental_revenue:Q", title="Revenue added per week (£)", axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("weekly_spend:Q", title="Weekly spend", format=",.0f"),
                     alt.Tooltip("incremental_revenue:Q", title="Revenue added", format=",.0f")])
        line_out = alt.Chart(c).mark_line(color=ui.CHART, strokeWidth=1.5, strokeDash=[4, 4]).encode(x="weekly_spend:Q", y="incremental_revenue:Q")
        avg = alt.Chart(pd.DataFrame({"x": [mean_sp], "t": [f"average {money(mean_sp)}/week"]}))
        ui.chart(zone + band + line_out + line_in + avg.mark_rule(color=ui.INK, strokeDash=[2, 3]).encode(x="x:Q")
                 + avg.mark_text(align="left", dx=5, dy=-6, color=ui.INK, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=280)
        k = carry.loc[ch]
        st.caption(f"Model estimates. Grey area: spend levels observed in {years}. Dashed line: outside this range "
                   f"(extrapolation). Carry-over: {k['share_week_of_spend']:.0%} of the effect happens in the week of spend and "
                   f"{k['share_within_4_weeks']:.0%} within four weeks, so a {W}-week test captures most of it.")

    with st.expander("Comparison of our elasticities with the literature", icon=":material/fact_check:"):
        e = pd.DataFrame({"name": [lab(c) for c in el.index], "value": el["long-term"].to_numpy(),
                          "low": el["long p5"].to_numpy(), "high": el["long p95"].to_numpy(),
                          "ratio": el["long-term vs benchmark ×"].to_numpy(),
                          "kind": ["Digital" if c in DIGITAL else "Other" for c in el.index]})
        e["label"] = e.apply(lambda r: f"{r['value']:.2f}  ({r['ratio']:.1f}× studies)", axis=1)
        y = alt.Y("name:N", sort=e.sort_values("value", ascending=False)["name"].tolist(), title=None,
                  axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelPadding=8))
        bars = alt.Chart(e).mark_bar(height=20, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Long-term advertising elasticity (% change in sales for a 1% increase in spend)"), y=y,
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Digital", "Other"], range=[ui.CHART, ui.OTHER]), legend=None))
        wh = alt.Chart(e).mark_rule(color=ui.INK).encode(x="low:Q", x2="high:Q", y=y)
        tx = alt.Chart(e).mark_text(align="left", dx=8, color=ui.INK, fontWeight=600).encode(x="high:Q", y=y, text="label:N")
        bm = alt.Chart(pd.DataFrame({"x": [0.24], "t": ["Literature average: 0.24 (Sethuraman, Tellis & Briesch 2011)"]}))
        ui.chart(bars + wh + tx + bm.mark_rule(color=ui.MUTED, strokeDash=[5, 4]).encode(x="x:Q")
                 + bm.mark_text(align="left", dx=5, dy=-8, color=ui.MUTED, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=230)
        mm = {c: nq(c, "model", .5) for c in CHANNELS}
        st.caption("TV and point-of-sale elasticities are close to the average in Sethuraman, Tellis & Briesch (2011). Digital "
                   f"elasticities are {xlit} times higher, and our robustness checks did not explain the difference. For this "
                   "reason the dashboard uses literature-adjusted estimates by default. With these estimates, digital channels "
                   "still have a higher marginal ROI than TV. With the model estimates, the marginal ROI of digital would be "
                   f"{gbp(min(mm[c] for c in DIGITAL))} to {gbp(max(mm[c] for c in DIGITAL))} and the recommendation "
                   f"{pct(gm['delta_revenue_pct_model'])} revenue; the simulator shows both.")

# ================================================================== price & promotions
with tab_price:
    st.markdown("#### Price promotions increase units sold but reduce revenue")
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Extra units", pct(ph.loc["units %", "estimate"]), f"{ph.loc['promo weeks', 'estimate']:.0f} promotion weeks "
               f"in {years}, average discount about {discount}", "good", ui.evidence(p("promo_depth")))
    with k2:
        ui.kpi("Revenue", pct(ph.loc["revenue %", "estimate"]),
               f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over three years", "bad",
               ui.range_evidence(ph.loc["revenue %", "p5"], ph.loc["revenue %", "p95"]))
    with k3:
        ui.kpi("Revenue change per promotion week", money(ph.loc["revenue per promo week £k", "estimate"] * 1e3, signed=True),
               "Includes the lower sales in the week after the promotion", "bad", ui.evidence(p("promo_depth_lag1")))
    st.write("")
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        pc = T["promotion_curve"]
        d = pd.concat([pd.DataFrame({"discount": pc["discount"], "name": "Extra units sold", "value": pc["total units %"]}),
                       pd.DataFrame({"discount": pc["discount"], "name": "Unit uplift needed to keep revenue constant",
                                     "value": pc["units uplift needed to break even %"]})])
        colors = {"Extra units sold": ui.CHART, "Unit uplift needed to keep revenue constant": ui.OTHER}
        ch = alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("discount:N", title="Discount in one promotion week", sort=pc["discount"].tolist(), axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("name:N", sort=list(colors)),
            y=alt.Y("value:Q", title="% of a normal week's units"), color=ui.color_scale(colors),
            tooltip=[alt.Tooltip("discount:N"), alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", format=".1f", title="%")])
        st.markdown("**At every discount level, the unit uplift is about half of what is needed to keep revenue constant**")
        ui.chart(ch, height=270)
    with right:
        ui.callout("Implications", ui.ul([
            f"<b>Test fewer or smaller discounts</b> with one retailer for {W} weeks and compare with the other retailers.",
            "<b>Check the agreements with retailers first.</b> Some contracts may require promotions, and this information is "
            "not in our data.",
        ]), "bad")

    st.markdown("#### A small increase in shelf price may increase revenue, but the 90% interval includes zero")
    tot = pe.loc["total elasticity (incl. repeat purchase)"]
    s5 = steps.loc["+5p"]
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Price elasticity", f"{tot['estimate']:.2f}", f"A 1% higher shelf price reduces units by {abs(tot['estimate']):.1f}%",
               "", ui.evidence(p("regular_price")))
    with k2:
        ui.kpi("Units with a +5p shelf price", f"{s5['units per week'] / 1e3:+.0f}k / week", "Decrease (90% interval below zero)", "bad",
               ui.range_evidence(s5["units p5"], s5["units p95"]))
    with k3:
        ui.kpi("Revenue with a +5p shelf price", f"{money(s5['revenue per week £'], signed=True)} / week",
               f"90% interval: {money(s5['revenue p5'], signed=True)} to {money(s5['revenue p95'], signed=True)}", "",
               ui.range_evidence(s5["revenue p5"], s5["revenue p95"]))
    st.caption(f"In the data, the shelf price changed only {n_steps} times, always upwards, so the price elasticity is "
               "estimated from little variation. We suggest testing +5p with one retailer before deciding.")

# ================================================================== reliability (on demand)
st.write("")
with st.expander(f"Model quality and diagnostics (12-week forecast error {bt_error:.1f}%, "
                 f"{int(coef['significant'].sum())} of {len(coef)} effects significant)", icon=":material/verified:"):
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Out-of-sample forecast error (12 weeks)", f"{bt_error:.1f}%",
               f"Model re-estimated on earlier weeks only, {bt_origins} forecast origins in {bt_year}. {bt_cover:.0f}% of weeks "
               "fall inside the 90% interval.", "good", small=True)
    with k2:
        ui.kpi("Forecast error: first model vs. final model", f"{m0['ho26_mape']:.1f}% → {m14['ho26_mape']:.1f}%",
               "MAPE on the last 26 weeks. These weeks were used to choose the model, so this is not an independent test.",
               small=True)
    with k3:
        ok = (m14["lb13_p"] > .05) and (m14["bp_p"] > .05) and (m14["jb_p"] > .05)
        ui.kpi("Residual checks", "Pass" if ok else "Review", "Ljung-Box (autocorrelation), Breusch-Pagan (constant variance) and Jarque-Bera (normality): "
               + ("all p > 0.05" if ok else "see the model comparison"),
               "good" if ok else "warn", small=True)

    left, right = st.columns(2, gap="large")
    short = {"M0": "Part 1 baseline", "M1": "+ trend", "M2": "+ seasonality", "M3": "+ shelf price & promo depth",
             "M4": "+ post-promotion dip", "M5": "+ January", "M6": "carry-over, 1 rate", "M7": "carry-over, 3 rates",
             "M8": "carry-over, 5 rates", "M9": "+ repeat purchase", "M10": "log response curve", "M11": "Hill curve",
             "M12": "Negative exponential curve", "M13": "TV as on/off", "M14": "Final model", "M15": "+ TV × influencer",
             "M16": "+ TV × social", "M17": "+ influencer × social", "M18": "+ POS × promo", "M19": "+ all interactions (rejected)"}
    with left:
        lad = ladder.copy()
        lad["id"] = lad["model"].str.split("_").str[0]
        lad["name"] = lad["id"].map(short)
        lad["kind"] = lad["id"].map(lambda i: "Final" if i == "M14" else "Other")
        bar = alt.Chart(lad).mark_bar(height=10, cornerRadiusEnd=3).encode(
            y=alt.Y("name:N", sort=lad["name"].tolist(), title=None, axis=alt.Axis(labelFontSize=11, ticks=False, domain=False)),
            x=alt.X("ho26_mape:Q", title="Forecast error on the last 26 weeks (%)"),
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Final", "Other"], range=[ui.CHART, ui.OTHER]), legend=None),
            tooltip=[alt.Tooltip("description:N", title="Model"), alt.Tooltip("ho26_mape:Q", format=".2f", title="Error %")])
        st.markdown(f"**Model selection: {len(ladder)} specifications, adding one element at a time. Interaction effects did not improve the forecast.**")
        ui.chart(bar, height=400)
    with right:
        h24 = hist[hist["week_beg"].dt.year == hist["week_beg"].dt.year.max()]
        base = alt.Chart(bt)
        band = base.mark_area(color=ui.CHART, opacity=.15).encode(
            x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)), y="units_p5:Q", y2="units_p95:Q", detail="origin:T")
        fc_line = base.mark_line(color=ui.CHART, strokeWidth=2).encode(x="week_beg:T", y="units_p50:Q", detail="origin:T")
        act = alt.Chart(h24).mark_line(color=ui.INK, strokeWidth=1.5, point=alt.OverlayMarkDef(size=14, color=ui.INK)).encode(
            x="week_beg:T", y=alt.Y("sales_units:Q", title="Units sold per week", axis=alt.Axis(format="~s")))
        st.markdown(f"**Out-of-sample forecasts for {bt_year} (green) and actual sales (black)**")
        ui.chart(band + fc_line + act, height=400)

    st.markdown("**Estimated coefficients and significance**")
    rows = [[f"<b>{r['label']}</b>", r["group"], f"{r['estimate']:+.3f}", f"{r['ci90_low']:+.3f} to {r['ci90_high']:+.3f}",
             ui.sig_badge(r["p_value"])] for _, r in coef.iterrows()]
    ui.table(["Effect", "Group", "Coefficient", "90% interval", "Significance"], rows, numeric={2, 3})
    st.caption("Newey-West standard errors (robust to autocorrelation). A significant effect is not necessarily profitable: see "
               "the break-even column in the Channels tab.")
    ui.callout("Limitations", ui.ul([
        "<b>Supported by the results:</b> digital channels have a higher marginal ROI than TV with both sets of estimates; "
        f"price promotions reduce revenue; 12-week forecasts are within about {bt_error:.0f}%.",
        "<b>Not supported by the data:</b> the exact size of the digital gain; spend levels the brand never held; profit net "
        "of trade terms.",
        f"<b>Next steps:</b> the {W}-week test, then reach data, competitor prices and distribution.",
    ]), "warn")
