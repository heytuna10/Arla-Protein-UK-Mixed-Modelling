"""Section 1 · What we found: the answer first, the evidence on demand.

One return metric throughout: revenue from the NEXT £ on a channel over the next 12 weeks. One effect-size view at a time
(switch at the top right): published-study size by default, because our digital effects are 2–7× the literature."""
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

# ================================================================== header
v = ui.top(f"Arla Protein UK · Marketing mix model · {years}", "Where the next £ of marketing earns the most",
           "The recommendation first, the evidence in the tabs. All figures use the cautious effect sizes.", "findings", switch=False)
o = "model" if v == "benchmark" else "benchmark"
med = {c: nq(c, v, .5) for c in CHANNELS}
dig_lo, dig_hi = min(med[c] for c in DIGITAL), max(med[c] for c in DIGITAL)
both_views = all(min(nq(c, m, .5) for c in DIGITAL) > nq("tv", m, .5) for m in VIEWS)

# the recommended test, from the same engine as the simulator: 12 weeks, budget unchanged
base12 = ui.get_baseline(12)
rec = ui.recommended_change(base12)
gains, rec_detail = ui.run({"Current plan": base12, "Recommended": ui.recommended_plan(base12)}, "Current plan")
g = gains.loc["Recommended"]
gm = gains.loc["Recommended"]
rec_profit = profit_gain(gains, 0.25).loc["Recommended", f"delta_profit_{v}"]

ui.hero("Recommendation · 12-week test · budget unchanged",
        "Move 10% of the TV budget into Instagram, TikTok and influencers.",
        f"Expected over 12 weeks, same spend: <b>{money(rec_profit, signed=True)} profit</b> at an assumed 25% margin "
        f"({pct(g[f'delta_revenue_pct_{v}'])} revenue, {money(g[f'delta_revenue_{v}'], signed=True)}). Digital beats TV in "
        f"{'every model we tried' if both_views else 'this view only'}, so the direction is solid; the size is not. "
        "Run it in some regions and not others to measure it.")
st.page_link("views/simulate.py", label="Try it, or your own plan, in the simulator", icon=":material/arrow_forward:")
st.write("")

c1, c2, c3 = st.columns(3)
with c1:
    lo_ch, hi_ch = (lab(min(DIGITAL, key=med.get)), lab(max(DIGITAL, key=med.get)))
    ui.kpi("Digital · revenue per extra £", f"{gbp(dig_lo)} to {gbp(dig_hi)}",
           f"{lo_ch} lowest, {hi_ch} highest · next 12 weeks", "good")
with c2:
    ui.kpi("TV · revenue per extra £", gbp(med["tv"]),
           f"{roi.loc['tv', 'share of media spend %']:.0f}% of the budget, lowest return of the five channels")
with c3:
    ui.kpi("Price promotions · revenue", pct(ph.loc["revenue %", "estimate"]),
           f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over {years}, for "
           f"{pct(ph.loc['units %', 'estimate'])} units", "bad")
st.write("")

tab_ch, tab_price = st.tabs(["Channels", "Price & promotions"])

# ================================================================== channels
with tab_ch:
    left, right = st.columns([1.6, 1], gap="large")
    with right:
        margin = st.select_slider("Your gross margin (assumption)", [10, 15, 20, 25, 30, 40, 50], value=25, key="margin",
                                  format_func=lambda x: f"{x}%",
                                  help="Not in the data. The next £ pays for itself when revenue per £ × margin > 1.") / 100
        wins = [lab(c) for c in DIGITAL if pays(c, v, margin) > .9]
        tv_pays = pays("tv", v, margin) > .5
        ui.callout("So what", ui.ul([
            f"<b>At a {margin:.0%} margin</b>, {', '.join(wins) or 'no digital channel'} pay back; TV "
            + (f"probably pays back too ({pays('tv', v, margin):.0%} likely) but returns the least." if tv_pays else
             f"does not ({pays('tv', v, margin):.0%} likely)."),
            "<b>Move budget, don't just add it:</b> the gain comes from the mix, so the total budget can stay the same.",
        ]), "good")
    with left:
        d = pd.DataFrame([{"name": lab(c), "value": med[c], "lo": nq(c, v, .05), "hi": nq(c, v, .95),
                           "kind": "Digital" if c in DIGITAL else "Other", "label": gbp(med[c])} for c in CHANNELS])
        order = d.sort_values("value", ascending=False)["name"].tolist()
        ratio = dig_lo / med["tv"]
        y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13, labelPadding=8, ticks=False, domain=False))
        color = alt.Color("kind:N", scale=alt.Scale(domain=["Digital", "Other"], range=[ui.ACCENT, "#b8bdc5"]), legend=None)
        tip = [alt.Tooltip("name:N", title="Channel"), alt.Tooltip("value:Q", format=".2f", title="Revenue per £ (median)"),
               alt.Tooltip("lo:Q", format=".2f", title="90% range low"), alt.Tooltip("hi:Q", format=".2f", title="90% range high")]
        bars = alt.Chart(d).mark_bar(height=22, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Revenue from the next £ (£)"), y=y, color=color, tooltip=tip)
        whisk = alt.Chart(d).mark_rule(color=ui.INK, opacity=.5).encode(x="lo:Q", x2="hi:Q", y=y)
        text = alt.Chart(d).mark_text(align="left", dx=6, dy=-12, color=ui.INK, fontWeight=600).encode(x="value:Q", y=y, text="label:N")
        be = pd.DataFrame({"x": [1 / margin], "t": [f"break-even at {margin:.0%} margin"]})
        rule = alt.Chart(be).mark_rule(color=ui.BAD, strokeDash=[5, 4], strokeWidth=1.5).encode(x="x:Q")
        rtext = alt.Chart(be).mark_text(align="left", dx=5, dy=-8, color=ui.BAD, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N")
        st.markdown(f"#### Each digital channel returns at least {ratio:.1f}× TV on the next £")
        if v == "model":
            st.html(ui.badge("Model view: digital effects are 2–7× published studies, likely overstated", "warn"))
        ui.chart(bars + whisk + text + rule + rtext, height=260)
        st.caption(f"{VIEWS[v]}. Revenue from 10% more spend over the next 12 weeks, per extra £; line = 90% range.")

    rows = []
    for ch in CHANNELS:
        pr = pays(ch, v, margin)
        rows.append([f"<b>{lab(ch)}</b>", f"{roi.loc[ch, 'share of media spend %']:.0f}%",
                     ui.with_rng(gbp(med[ch]), gbp(nq(ch, v, .05)), gbp(nq(ch, v, .95))),
                     ui.badge(f"Yes · {likely(pr)} likely", "good") if pr > .9 else
                     ui.badge(f"Probably · {likely(pr)} likely", "warn") if pr > .5 else ui.badge(f"No · {likely(pr)} likely", "bad")])
    ui.table(["Channel", "Share of budget", "Revenue per extra £ (90% range)", f"Pays back at {margin:.0%}?"], rows, numeric={1, 2})
    st.caption("Every channel effect is statistically significant: it exists. How big it is is less certain (see “Too good to be "
               "true?”). “Likely” = share of 1,000 simulated models in which the next £ pays back at your margin.")

    st.markdown("#### Look deeper")
    with st.expander("Where weekly sales come from", icon=":material/stacked_line_chart:"):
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
        st.caption(f"As our model measured; layers add up to actual sales (black line). Influencers: {a['influencer']:.0f}% of units on "
                   f"{roi.loc['influencer', 'share of media spend %']:.0f}% of the budget; TV: {a['tv']:.0f}% on "
                   f"{roi.loc['tv', 'share of media spend %']:.0f}%. Underlying growth +{coef.loc['trend', 'estimate'] * 100:.0f}% a "
                   f"year ({ui.pval(p('trend'))}).")

    with st.expander("How revenue responds as weekly spend rises", icon=":material/show_chart:"):
        rc = T["response_curves"]
        ch = st.radio("Channel", list(CHANNELS), format_func=lab, horizontal=True, key="curve_ch")
        c = rc[rc["channel"] == ch].sort_values("weekly_spend")
        lo_obs, hi_obs, mean_sp = c["observed_min"].iloc[0], c["observed_max"].iloc[0], c["mean_spend"].iloc[0]
        lo_obs = 0 if ch == "tv" else lo_obs
        zone = alt.Chart(pd.DataFrame({"a": [lo_obs], "b": [hi_obs]})).mark_rect(color=ui.SUBTLE, opacity=.9).encode(x="a:Q", x2="b:Q")
        band = alt.Chart(c).mark_area(color=ui.ACCENT, opacity=.15).encode(
            x=alt.X("weekly_spend:Q", title="Weekly spend (£)", axis=alt.Axis(format="~s")), y="p5:Q", y2="p95:Q")
        line_in = alt.Chart(c[c["in_observed_range"]]).mark_line(color=ui.ACCENT, strokeWidth=3).encode(
            x="weekly_spend:Q", y=alt.Y("incremental_revenue:Q", title="Revenue added per week (£)", axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("weekly_spend:Q", title="Weekly spend", format=",.0f"),
                     alt.Tooltip("incremental_revenue:Q", title="Revenue added", format=",.0f")])
        line_out = alt.Chart(c).mark_line(color=ui.ACCENT, strokeWidth=1.5, strokeDash=[4, 4]).encode(x="weekly_spend:Q", y="incremental_revenue:Q")
        avg = alt.Chart(pd.DataFrame({"x": [mean_sp], "t": [f"average {money(mean_sp)}/week"]}))
        ui.chart(zone + band + line_out + line_in + avg.mark_rule(color=ui.INK, strokeDash=[2, 3]).encode(x="x:Q")
                 + avg.mark_text(align="left", dx=5, dy=-6, color=ui.INK, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=280)
        k = carry.loc[ch]
        st.caption(f"As our model measured. Grey: spend levels seen in {years}; dashed: beyond them. "
                   f"{k['share_week_of_spend']:.0%} of the effect comes in the week of spend, {k['share_within_4_weeks']:.0%} within "
                   "four weeks, so a 12-week test is long enough to see it.")

    with st.expander("Too good to be true? Our effects against published studies", icon=":material/fact_check:"):
        e = pd.DataFrame({"name": [lab(c) for c in el.index], "value": el["long-term"].to_numpy(),
                          "low": el["long p5"].to_numpy(), "high": el["long p95"].to_numpy(),
                          "ratio": el["long-term vs benchmark ×"].to_numpy(),
                          "kind": ["Digital" if c in DIGITAL else "Other" for c in el.index]})
        e["label"] = e.apply(lambda r: f"{r['value']:.2f}  ({r['ratio']:.1f}× studies)", axis=1)
        y = alt.Y("name:N", sort=e.sort_values("value", ascending=False)["name"].tolist(), title=None,
                  axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelPadding=8))
        bars = alt.Chart(e).mark_bar(height=20, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Long-term advertising elasticity (% sales per 1% more spend)"), y=y,
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Digital", "Other"], range=[ui.ACCENT, "#b8bdc5"]), legend=None))
        wh = alt.Chart(e).mark_rule(color=ui.INK).encode(x="low:Q", x2="high:Q", y=y)
        tx = alt.Chart(e).mark_text(align="left", dx=8, color=ui.INK, fontWeight=600).encode(x="high:Q", y=y, text="label:N")
        bm = alt.Chart(pd.DataFrame({"x": [0.24], "t": ["published average 0.24"]}))
        ui.chart(bars + wh + tx + bm.mark_rule(color=ui.MUTED, strokeDash=[5, 4]).encode(x="x:Q")
                 + bm.mark_text(align="left", dx=5, dy=-8, color=ui.MUTED, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=230)
        mm = {c: nq(c, "model", .5) for c in CHANNELS}
        st.caption("TV and in-store match the literature (Sethuraman, Tellis & Briesch 2011); digital is 2–7× higher and we could not "
                   f"explain the gap away. Taken at face value, our model would put digital at {gbp(min(mm[c] for c in DIGITAL))} to "
                   f"{gbp(max(mm[c] for c in DIGITAL))} per extra £ and the recommendation at {pct(gm['delta_revenue_pct_model'])} "
                   "revenue. We do not plan on that: this page uses the cautious sizes, and the simulator checks both.")

# ================================================================== price & promotions
with tab_price:
    st.markdown("#### Price promotions buy volume, not revenue")
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Extra units", pct(ph.loc["units %", "estimate"]), f"from {ph.loc['promo weeks', 'estimate']:.0f} promotion weeks "
               f"in {years}, about 24% off", "good", ui.evidence(p("promo_depth")))
    with k2:
        ui.kpi("Revenue", pct(ph.loc["revenue %", "estimate"]),
               f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over three years", "bad",
               ui.range_evidence(ph.loc["revenue %", "p5"], ph.loc["revenue %", "p95"]))
    with k3:
        ui.kpi("Per promotion week", money(ph.loc["revenue per promo week £k", "estimate"] * 1e3, signed=True),
               "revenue given up, incl. the dip the week after", "bad", ui.evidence(p("promo_depth_lag1")))
    st.write("")
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        pc = T["promotion_curve"]
        d = pd.concat([pd.DataFrame({"discount": pc["discount"], "name": "Extra units sold", "value": pc["total units %"]}),
                       pd.DataFrame({"discount": pc["discount"], "name": "Extra units needed to keep revenue flat",
                                     "value": pc["units uplift needed to break even %"]})])
        colors = {"Extra units sold": ui.ACCENT, "Extra units needed to keep revenue flat": "#c9ccd1"}
        ch = alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("discount:N", title="Discount in one promotion week", sort=pc["discount"].tolist(), axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("name:N", sort=list(colors)),
            y=alt.Y("value:Q", title="% of a normal week's units"), color=ui.color_scale(colors),
            tooltip=[alt.Tooltip("discount:N"), alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", format=".1f", title="%")])
        st.markdown("**Every discount depth sells about half the extra units it needs**")
        ui.chart(ch, height=270)
    with right:
        ui.callout("So what", ui.ul([
            "<b>Run fewer or shallower promotions</b> in one retailer for 12 weeks and compare.",
            "<b>Check retailer agreements first:</b> some deals may require promotions, and they are not in the data.",
        ]), "bad")

    st.markdown("#### A small shelf-price rise probably adds revenue, but the evidence is weak")
    tot = pe.loc["total elasticity (incl. repeat purchase)"]
    s5 = steps.loc["+5p"]
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Price elasticity", f"{tot['estimate']:.2f}", f"+1% shelf price → {abs(tot['estimate']):.1f}% fewer units",
               "", ui.evidence(p("regular_price")))
    with k2:
        ui.kpi(f"Shelf price +5 pence · units", f"{s5['units per week'] / 1e3:+.0f}k / week", "fewer units, clearly", "bad",
               ui.range_evidence(s5["units p5"], s5["units p95"]))
    with k3:
        ui.kpi("Shelf price +5 pence · revenue", f"{money(s5['revenue per week £'], signed=True)} / week",
               f"range {money(s5['revenue p5'], signed=True)} to {money(s5['revenue p95'], signed=True)}", "",
               ui.range_evidence(s5["revenue p5"], s5["revenue p95"]))
    st.caption("The shelf price only moved four times, always up. Treat +5p as a regional test, not a decision.")

# ================================================================== reliability (on demand)
st.write("")
with st.expander(f"How reliable is this?  ·  blind 12-week forecasts within {bt_error:.1f}%  ·  "
                 f"{int(coef['significant'].sum())} of {len(coef)} effects significant", icon=":material/verified:"):
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Blind 12-week forecasts", f"{bt_error:.1f}% error",
               f"refitted on earlier weeks only, 4 starts in 2024 · {bt_cover:.0f}% of weeks inside the 90% band", "good", small=True)
    with k2:
        ui.kpi("Part 1 baseline → final model", f"{m0['ho26_mape']:.1f}% → {m14['ho26_mape']:.1f}%",
               "error on the last 26 weeks (used to choose the model, so not a clean test)", small=True)
    with k3:
        ok = (m14["lb13_p"] > .05) and (m14["bp_p"] > .05) and (m14["jb_p"] > .05)
        ui.kpi("Residual checks", "Pass" if ok else "Review", "no autocorrelation, constant variance, normal errors",
               "good" if ok else "warn", small=True)

    left, right = st.columns(2, gap="large")
    short = {"M0": "Part 1 baseline", "M1": "+ trend", "M2": "+ seasonality", "M3": "+ shelf price & promo depth",
             "M4": "+ post-promotion dip", "M5": "+ January", "M6": "carry-over, 1 rate", "M7": "carry-over, 3 rates",
             "M8": "carry-over, 5 rates", "M9": "+ repeat purchase", "M10": "log response curve", "M11": "Hill curve",
             "M12": "neg.-exp. curve", "M13": "TV as on/off", "M14": "Final model", "M15": "+ TV × influencer",
             "M16": "+ TV × social", "M17": "+ influencer × social", "M18": "+ POS × promo", "M19": "+ all synergies (rejected)"}
    with left:
        lad = ladder.copy()
        lad["id"] = lad["model"].str.split("_").str[0]
        lad["name"] = lad["id"].map(short)
        lad["kind"] = lad["id"].map(lambda i: "Final" if i == "M14" else "Other")
        bar = alt.Chart(lad).mark_bar(height=10, cornerRadiusEnd=3).encode(
            y=alt.Y("name:N", sort=lad["name"].tolist(), title=None, axis=alt.Axis(labelFontSize=11, ticks=False, domain=False)),
            x=alt.X("ho26_mape:Q", title="Forecast error on the last 26 weeks (%)"),
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Final", "Other"], range=[ui.ACCENT, "#d5d8dd"]), legend=None),
            tooltip=[alt.Tooltip("description:N", title="Model"), alt.Tooltip("ho26_mape:Q", format=".2f", title="Error %")])
        st.markdown("**20 models, one change at a time; synergies did not help**")
        ui.chart(bar, height=400)
    with right:
        h24 = hist[hist["week_beg"].dt.year == hist["week_beg"].dt.year.max()]
        base = alt.Chart(bt)
        band = base.mark_area(color=ui.ACCENT, opacity=.15).encode(
            x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)), y="units_p5:Q", y2="units_p95:Q", detail="origin:T")
        fc_line = base.mark_line(color=ui.ACCENT, strokeWidth=2).encode(x="week_beg:T", y="units_p50:Q", detail="origin:T")
        act = alt.Chart(h24).mark_line(color=ui.INK, strokeWidth=1.5, point=alt.OverlayMarkDef(size=14, color=ui.INK)).encode(
            x="week_beg:T", y=alt.Y("sales_units:Q", title="Units sold per week", axis=alt.Axis(format="~s")))
        st.markdown("**Blind forecasts (blue) track what happened in 2024 (black)**")
        ui.chart(band + fc_line + act, height=400)

    st.markdown("**Is each effect different from zero?**")
    rows = [[f"<b>{r['label']}</b>", r["group"], f"{r['estimate']:+.3f}", f"{r['ci90_low']:+.3f} to {r['ci90_high']:+.3f}",
             ui.sig_badge(r["p_value"])] for _, r in coef.iterrows()]
    ui.table(["Effect", "Group", "Coefficient (log sales)", "90% interval", "Evidence"], rows, numeric={2, 3})
    st.caption("Newey-West standard errors. Significance says an effect exists, not that it pays: see “Pays back?” on the Channels tab.")
    ui.callout("What we can and cannot claim", ui.ul([
        "<b>Can:</b> digital beats TV on the next £ in both views; promotions cost revenue; 12-week forecasts within about 4%.",
        "<b>Cannot:</b> the exact size of the digital gain; spend levels the brand never held; profit net of trade terms.",
        "<b>Would settle it:</b> the 12-week test, then reach data, competitor prices and distribution.",
    ]), "warn")
