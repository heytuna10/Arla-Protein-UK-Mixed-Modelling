"""Section 1 · What we found: the model's results for managers, most important first, details on demand.

One return metric throughout: revenue from the NEXT £ on a channel over the coming year, shown in two views
(published-study effect size → as our model measured), because our digital effects are 2–7× the literature."""
import altair as alt
import pandas as pd
import streamlit as st

import ui
from ui import CHANNELS, CHANNEL_COLORS, DIGITAL, DRIVER_COLORS, money, pct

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
VIEWS = {"benchmark": "Published-study size", "model": "As our model measured"}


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


def gbp(v: float) -> str:
    return f"£{v:.1f}" if v < 100 else f"£{v:.0f}"


med = {(c, m): nq(c, m, .5) for c in CHANNELS for m in VIEWS}
m14 = ladder[ladder["model"].str.startswith("M14")].iloc[0]
m0 = ladder[ladder["model"].str.startswith("M0")].iloc[0]
bt_error, bt_cover = bt["abs_pct_error"].mean(), bt["inside_band"].mean() * 100
years = f"{hist['week_beg'].dt.year.min()}–{hist['week_beg'].dt.year.max()}"
dig_lo = min(med[(c, "benchmark")] for c in DIGITAL)
dig_hi = max(med[(c, "model")] for c in DIGITAL)
tv_s, tv_m = med[("tv", "benchmark")], med[("tv", "model")]

# the recommended test, from the same engine as the simulator: 12 weeks, budget unchanged
base12 = ui.get_baseline(12)
rec = ui.recommended_change(base12)
gains, rec_detail = ui.run({"Current plan": base12, "Recommended": ui.recommended_plan(base12)}, "Current plan")
g = gains.loc["Recommended"]
rec_inside = not bool(rec_detail["model"][1]["Recommended"].flags["sustained_out"].any())

# ================================================================== header
ui.header(f"Arla Protein UK · Marketing mix model · {years}", "Where the next £ of marketing earns the most",
          "The answer first, the evidence below. Every effect is tested for significance and shown as a range.")
ui.data_strip()

ui.hero("Recommendation · a 12-week test, budget unchanged",
        f"Move 10% of the TV budget into Instagram, TikTok and influencers (+{rec['instagram']:.0f}% each).",
        f"The next £ on digital earns more than on TV in both views: {gbp(dig_lo)}–{gbp(max(med[(c, 'benchmark')] for c in DIGITAL))} "
        f"vs {gbp(tv_s)} at published-study size, and {gbp(min(med[(c, 'model')] for c in DIGITAL))}–{gbp(dig_hi)} vs "
        f"{gbp(tv_m)} as our model measured. Expected over 12 weeks: <b>{pct(g['delta_revenue_pct_benchmark'])}</b> revenue at "
        f"study size, {pct(g['delta_revenue_pct_model'])} as measured. Plan on the first figure; the test tells us which is right.")

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui.kpi("Digital · next £", f"{gbp(dig_lo)} – {gbp(dig_hi)}",
           "revenue per extra £ over the next 12 weeks<br>lowest at study size, highest as measured",
           "good", ui.badge("beats TV in both views", "good"))
with c2:
    ui.kpi("TV · next £", f"{gbp(tv_m)} – {gbp(tv_s)}",
           f"revenue per extra £ · {roi.loc['tv', 'share of media spend %']:.0f}% of the budget<br>"
           f"pays back above a {100 / tv_s:.0f}% (studies) to {100 / tv_m:.0f}% (measured) margin",
           "warn", ui.badge("weakest channel in both views", "warn"))
with c3:
    ui.kpi("Price promotions", pct(ph.loc["revenue %", "estimate"]) + " revenue",
           f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over {years} for "
           f"{pct(ph.loc['units %', 'estimate'])} units · 51 promotion weeks", "bad",
           ui.badge(f"revenue range {pct(ph.loc['revenue %', 'p5'])} to {pct(ph.loc['revenue %', 'p95'])}", "bad"))
with c4:
    ui.kpi("Recommended test · 12 weeks", f"{pct(g['delta_revenue_pct_benchmark'])} to {pct(g['delta_revenue_pct_model'])}",
           f"revenue vs current plan, same budget<br>{money(g['delta_revenue_benchmark'], signed=True)} to "
           f"{money(g['delta_revenue_model'], signed=True)}", "good",
           ui.badge("inside past spend levels" if rec_inside else "outside past spend levels", "good" if rec_inside else "bad"))

st.page_link("views/simulate.py", label="Try the recommendation, or your own plan, in the simulator", icon=":material/arrow_forward:")
st.write("")

tab_ch, tab_price, tab_drivers, tab_trust = st.tabs(
    ["Channels: return on the next £", "Price & promotions", "What drives sales", "How reliable is this?"])

# ================================================================== channels
with tab_ch:
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        margin = st.select_slider("Your gross margin (assumption)", [10, 15, 20, 25, 30, 40, 50], value=25, key="margin",
                                  format_func=lambda v: f"{v}%",
                                  help="Margin is not in the data. The next £ pays for itself when revenue per £ × margin > 1.") / 100
        d = pd.DataFrame([{"name": lab(c), "studies": med[(c, "benchmark")], "model": med[(c, "model")],
                           "label": f"{gbp(med[(c, 'benchmark')])} → {gbp(med[(c, 'model')])}"} for c in CHANNELS])
        d["lo"], d["hi"] = d[["studies", "model"]].min(axis=1), d[["studies", "model"]].max(axis=1)
        order = d.sort_values("hi", ascending=False)["name"].tolist()
        y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13, labelPadding=8, ticks=False, domain=False))
        x = alt.X("lo:Q", title="Revenue from the next £ (£), log scale", scale=alt.Scale(type="log", domain=[1, 150]),
                  axis=alt.Axis(values=[1, 2, 5, 10, 20, 50, 100], format="~s"))
        tip = [alt.Tooltip("name:N", title="Channel"), alt.Tooltip("studies:Q", format=".2f", title="Published-study size (£)"),
               alt.Tooltip("model:Q", format=".2f", title="As our model measured (£)")]
        cs = ui.color_scale(CHANNEL_COLORS, legend=False)
        stroke = alt.Stroke("name:N", scale=alt.Scale(domain=list(CHANNEL_COLORS), range=list(CHANNEL_COLORS.values())), legend=None)
        span = alt.Chart(d).mark_bar(height=8, cornerRadius=4, opacity=.35).encode(x=x, x2="hi:Q", y=y, color=cs, tooltip=tip)
        ring = alt.Chart(d).mark_point(size=180, filled=False, strokeWidth=2.5, fill=ui.SURFACE, opacity=1).encode(
            x="studies:Q", y=y, stroke=stroke, tooltip=tip)
        dot = alt.Chart(d).mark_point(size=180, filled=True, opacity=1).encode(x="model:Q", y=y, color=cs, tooltip=tip)
        text = alt.Chart(d).mark_text(align="left", dx=14, color=ui.INK, fontWeight=600).encode(x="hi:Q", y=y, text="label:N")
        be = pd.DataFrame({"x": [1 / margin], "t": [f"pays back above £{1 / margin:.2f} ({margin:.0%} margin)"]})
        rule = alt.Chart(be).mark_rule(color=ui.BAD, strokeDash=[5, 4], strokeWidth=1.5).encode(x="x:Q")
        rtext = alt.Chart(be).mark_text(align="left", dx=5, dy=-8, color=ui.BAD, fontSize=11, fontWeight=600).encode(
            x="x:Q", y=alt.value(0), text="t:N")
        ui.chart(span + ring + dot + text + rule + rtext, height=270)
        st.caption("○ published-study effect size · ● as our model measured. Revenue from 10% more spend on one channel over the "
                   "next 12 weeks of the current plan, per extra £ (inside past spend levels, except in-store, which +10% slightly exceeds). Log scale.")
    with right:
        wins = [lab(c) for c in DIGITAL if all(pays(c, m, margin) > .95 for m in VIEWS)]
        tv_view = [{"benchmark": "at published-study size", "model": "as our model measured"}[m] for m in VIEWS if pays("tv", m, margin) > .5]
        ui.callout("So what", ui.ul([
            "<b>Digital beats TV on the next £ in both views.</b> The case for moving budget does not depend on which "
            "effect size is right.",
            f"<b>At a {margin:.0%} margin</b>, {', '.join(wins) or 'no digital channel'} pay back in both views. TV pays back "
            + (f"only {' and '.join(tv_view)}." if tv_view else "in neither view."),
            "<b>Sizes are uncertain.</b> Our digital effects are 2–7× published studies: plan on the study-size figure.",
        ]), "good")

    rows = []
    for ch in CHANNELS:
        r = roi.loc[ch]
        cell = lambda m: ui.with_rng(gbp(med[(ch, m)]), gbp(nq(ch, m, .05)), gbp(nq(ch, m, .95)))      # noqa: E731
        pb = " · ".join(f"{'✓' if pays(ch, m, margin) > .5 else '✗'} {pays(ch, m, margin):.0%}" for m in VIEWS)
        rows.append([f"{ui.dot(CHANNEL_COLORS[lab(ch)])}<b>{lab(ch)}</b>",
                     f"{money(r['spend £m'] * 1e6)} <span class='rng'>{r['share of media spend %']:.0f}% of spend</span>",
                     ui.with_rng(f"{yr.loc['all', ch]:.1f}%", f"{yr.loc['all, p5', ch]:.1f}%", f"{yr.loc['all, p95', ch]:.1f}%"),
                     cell("benchmark"), cell("model"), pb, ui.sig_badge(p(ch))])
    ui.table(["Channel", f"Spend {years}", "Share of units", "Next £ · study size", "Next £ · as measured",
              f"Pays back at {margin:.0%}? (studies · measured)", "Effect ≠ 0"], rows, numeric={1, 2, 3, 4})
    st.caption("Next £: revenue per extra £ (90% range from 1,000 draws of the coefficients). Pays back: share of draws in which "
               "the next £ × margin > £1. Share of units: what the channel added in 2022–24 on the model's own estimates, as on "
               "the “What drives sales” tab. Effect ≠ 0: z-test on the coefficient, standard errors robust to autocorrelation.")

    st.markdown("#### Look deeper")
    with st.expander("How revenue responds to weekly spend (as our model measured)", icon=":material/show_chart:"):
        rc = T["response_curves"]
        ch = st.radio("Channel", list(CHANNELS), format_func=lab, horizontal=True, key="curve_ch")
        c = rc[rc["channel"] == ch].sort_values("weekly_spend")
        lo_obs, hi_obs, mean_sp = c["observed_min"].iloc[0], c["observed_max"].iloc[0], c["mean_spend"].iloc[0]
        lo_obs = 0 if ch == "tv" else lo_obs
        color = CHANNEL_COLORS[lab(ch)]
        zone = alt.Chart(pd.DataFrame({"a": [lo_obs], "b": [hi_obs]})).mark_rect(color=ui.SUBTLE, opacity=.9).encode(x="a:Q", x2="b:Q")
        band = alt.Chart(c).mark_area(color=color, opacity=.18).encode(
            x=alt.X("weekly_spend:Q", title="Weekly spend (£)", axis=alt.Axis(format="~s")), y="p5:Q", y2="p95:Q")
        line_in = alt.Chart(c[c["in_observed_range"]]).mark_line(color=color, strokeWidth=3).encode(
            x="weekly_spend:Q", y=alt.Y("incremental_revenue:Q", title="Revenue added per week (£)", axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("weekly_spend:Q", title="Weekly spend", format=",.0f"),
                     alt.Tooltip("incremental_revenue:Q", title="Revenue added", format=",.0f")])
        line_out = alt.Chart(c).mark_line(color=color, strokeWidth=1.5, strokeDash=[4, 4]).encode(x="weekly_spend:Q", y="incremental_revenue:Q")
        avg = alt.Chart(pd.DataFrame({"x": [mean_sp], "t": [f"average {money(mean_sp)}/week"]}))
        ui.chart(zone + band + line_out + line_in + avg.mark_rule(color=ui.INK, strokeDash=[2, 3]).encode(x="x:Q")
                 + avg.mark_text(align="left", dx=5, dy=-6, color=ui.INK, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=300)
        st.caption("Grey zone: weekly spend levels seen in 2022–24; dashed: extrapolation. The % lift flattens as spend rises, but a "
                   "% lift on a growing sales base is worth more £, which is why some £ curves bend upwards.")
        k = carry.loc[ch]
        st.markdown(f"**How long a £ on {lab(ch)} keeps working:** {k['share_week_of_spend']:.0%} of the effect in the week of "
                    f"spend, {k['share_within_4_weeks']:.0%} within four weeks. A 12-week test is long enough to see it.")

    with st.expander("Too good to be true? Our effects against published studies", icon=":material/fact_check:"):
        e = pd.DataFrame({"name": [lab(c) for c in el.index], "value": el["long-term"].to_numpy(),
                          "low": el["long p5"].to_numpy(), "high": el["long p95"].to_numpy(),
                          "ratio": el["long-term vs benchmark ×"].to_numpy()})
        e["label"] = e.apply(lambda r: f"{r['value']:.2f}  ({r['ratio']:.1f}× studies)", axis=1)
        y = alt.Y("name:N", sort=e.sort_values("value", ascending=False)["name"].tolist(), title=None,
                  axis=alt.Axis(labelFontSize=13, ticks=False, domain=False, labelPadding=8))
        bars = alt.Chart(e).mark_bar(height=20, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Long-term advertising elasticity (% sales per 1% more spend)"), y=y,
            color=ui.color_scale(CHANNEL_COLORS, legend=False))
        wh = alt.Chart(e).mark_rule(color=ui.INK).encode(x="low:Q", x2="high:Q", y=y)
        tx = alt.Chart(e).mark_text(align="left", dx=8, color=ui.INK, fontWeight=600).encode(x="high:Q", y=y, text="label:N")
        bm = alt.Chart(pd.DataFrame({"x": [0.24], "t": ["published average 0.24"]}))
        ui.chart(bars + wh + tx + bm.mark_rule(color=ui.MUTED, strokeDash=[5, 4]).encode(x="x:Q")
                 + bm.mark_text(align="left", dx=5, dy=-8, color=ui.MUTED, fontSize=11).encode(x="x:Q", y=alt.value(0), text="t:N"),
                 height=240)
        ui.callout("What this means for a decision", ui.ul([
            "<b>TV and in-store are in line with the literature</b> (Sethuraman, Tellis & Briesch 2011); <b>digital is 2–7× higher.</b>",
            "We could not explain the gap away (budgets do not follow demand; the three digital budgets are uncorrelated).",
            "Forcing study-size effects makes forecasts three times worse (12.2% error vs 4.2%), yet digital still beats TV. "
            "That is why every number here is a range between the two views.",
        ]), "warn")

    with st.expander("Do channels reinforce each other?", icon=":material/hub:"):
        syn = ladder[ladder["model"].str.match(r"M1[5-9]")]
        rows = [[r["description"].split(": ")[0].replace("M14 + ", "+ "), f"{r['ho26_mape']:.2f}%",
                 f"{r['aic'] - m14['aic']:+.1f}", ui.badge("rejected", "neutral")] for _, r in syn.iterrows()]
        ui.table(["Synergy tested", "Forecast error (26 wks)", "Δ AIC vs final", "Decision"],
                 [["<b>Final model (no extra synergy)</b>", f"{m14['ho26_mape']:.2f}%", "0.0", ui.badge("kept", "good")]] + rows,
                 numeric={1, 2})
        st.caption("No synergy improved both fit (AIC) and forecasts, so channels can be planned separately.")

# ================================================================== price & promotions
with tab_price:
    st.markdown("### Price promotions buy volume, not revenue")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.kpi("Promotion weeks", f"{ph.loc['promo weeks', 'estimate']:.0f}", f"of {len(hist)} weeks, about 24% off on average")
    with k2:
        ui.kpi("Extra units", pct(ph.loc["units %", "estimate"]),
               f"90% range {pct(ph.loc['units %', 'p5'])} to {pct(ph.loc['units %', 'p95'])}", "good", ui.sig_badge(p("promo_depth")))
    with k3:
        ui.kpi("Revenue", pct(ph.loc["revenue %", "estimate"]),
               f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over three years · range "
               f"{pct(ph.loc['revenue %', 'p5'])} to {pct(ph.loc['revenue %', 'p95'])}", "bad")
    with k4:
        ui.kpi("Per promotion week", money(ph.loc["revenue per promo week £k", "estimate"] * 1e3, signed=True),
               "revenue given up, incl. the dip the week after", "bad", ui.sig_badge(p("promo_depth_lag1")))

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        pc = T["promotion_curve"]
        d = pd.concat([pd.DataFrame({"discount": pc["discount"], "name": "Extra units the promotion sells", "value": pc["total units %"]}),
                       pd.DataFrame({"discount": pc["discount"], "name": "Extra units needed to keep revenue flat",
                                     "value": pc["units uplift needed to break even %"]})])
        colors = {"Extra units the promotion sells": ui.ACCENT, "Extra units needed to keep revenue flat": "#c9ccd1"}
        ch = alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("discount:N", title="Discount in one promotion week", sort=pc["discount"].tolist(), axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("name:N", sort=list(colors)),
            y=alt.Y("value:Q", title="% of a normal week's units"), color=ui.color_scale(colors),
            tooltip=[alt.Tooltip("discount:N"), alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", format=".1f", title="%")])
        ui.chart(ch, height=290)
        st.caption("One promotion week from a normal week, counting the dip the week after and repeat purchase.")
    with right:
        gap24 = pc.set_index("discount").loc["24% off"]
        ui.callout("So what", ui.ul([
            f"<b>Every depth sells about half the units it needs.</b> 24% off: +{gap24['total units %']:.0f}% units vs "
            f"+{gap24['units uplift needed to break even %']:.0f}% needed.",
            "<b>Not in the model:</b> retailer deals that may require promotions. Check before cutting.",
            "<b>Next step:</b> fewer or shallower promotions in one retailer, then compare.",
        ]), "bad")

    st.markdown("### Shelf price: a small increase most likely adds revenue, but the evidence is weak")
    tot = pe.loc["total elasticity (incl. repeat purchase)"]
    s5 = steps.loc["+5p"]
    rev_sig = (s5["revenue p5"] > 0) or (s5["revenue p95"] < 0)
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Price elasticity", f"{tot['estimate']:.2f}",
               f"+1% shelf price → {abs(tot['estimate']):.1f}% fewer units once repeat purchase settles "
               f"({coef.loc['regular_price', 'estimate']:.2f} in the week of the change)", "", ui.sig_badge(p("regular_price")))
    with k2:
        ui.kpi(f"+5p on £{ctx['price']:.2f} · units", f"{s5['units per week'] / 1e3:+.0f}k / week",
               f"range {s5['units p5'] / 1e3:+.0f}k to {s5['units p95'] / 1e3:+.0f}k", "bad", ui.badge("clearly negative", "good"))
    with k3:
        ui.kpi("+5p · revenue", f"{money(s5['revenue per week £'], signed=True)} / week",
               f"range {money(s5['revenue p5'], signed=True)} to {money(s5['revenue p95'], signed=True)}", "warn",
               ui.badge("significant" if rev_sig else "not significant: range includes zero", "good" if rev_sig else "warn"))
    ui.callout("So what", "Demand falls less than the price rises, but the shelf price only ever moved four times, always up. "
               "Treat a price rise as a hypothesis for a regional test (e.g. +5p), not a decision.", "warn")

# ================================================================== drivers
with tab_drivers:
    dw = T["decomposition_weekly"].copy()
    names = {"base": "Base demand", "growth": "Growth", "promotions": "Price promotions", **{c: lab(c) for c in CHANNELS}}
    long = dw.melt(id_vars=["week_beg", "sales_units"], value_vars=list(names), var_name="key", value_name="units")
    long["name"] = long["key"].map(names)
    order = list(DRIVER_COLORS)
    long["o"] = long["name"].map({n: i for i, n in enumerate(order)})
    st.markdown("### Where weekly sales come from (as our model measured)")
    area = alt.Chart(long).mark_area(opacity=.92).encode(
        x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)),
        y=alt.Y("units:Q", stack=True, title="Units sold per week", axis=alt.Axis(format="~s")),
        color=ui.color_scale(DRIVER_COLORS), order=alt.Order("o:Q"),
        tooltip=[alt.Tooltip("week_beg:T", title="Week", format="%d %b %Y"), alt.Tooltip("name:N", title="Driver"),
                 alt.Tooltip("units:Q", format=",.0f", title="Units")])
    actual = alt.Chart(dw).mark_line(color=ui.INK, strokeWidth=1.2).encode(x="week_beg:T", y="sales_units:Q")
    ui.chart(area + actual, height=340)
    st.caption("Layers add up exactly to actual sales (black line). Base demand includes seasonality, the shelf price and the minimum "
               "spend the always-on channels never went below.")

    left, right = st.columns([1.4, 1], gap="large")
    with left:
        yl = yr.loc[["2022", "2023", "2024"]].reset_index().melt(id_vars="period", value_vars=list(names), var_name="key", value_name="share")
        yl["name"] = yl["key"].map(names)
        yl["o"] = yl["name"].map({n: i for i, n in enumerate(order)})
        bar = alt.Chart(yl).mark_bar(height=26).encode(
            y=alt.Y("period:N", title=None, axis=alt.Axis(labelFontSize=13, ticks=False, domain=False)),
            x=alt.X("share:Q", stack="normalize", title="Share of units sold", axis=alt.Axis(format="%")),
            color=ui.color_scale(DRIVER_COLORS, legend=False), order=alt.Order("o:Q"),
            tooltip=[alt.Tooltip("period:N", title="Year"), alt.Tooltip("name:N", title="Driver"),
                     alt.Tooltip("share:Q", format=".1f", title="% of units")])
        ui.chart(bar, height=150)
    with right:
        a = yr.loc["all"]
        media = sum(a[c] for c in CHANNELS)
        ui.callout("So what", ui.ul([
            f"<b>Influencers: {a['influencer']:.0f}% of units on {roi.loc['influencer', 'share of media spend %']:.0f}% of the "
            f"budget;</b> TV: {a['tv']:.0f}% on {roi.loc['tv', 'share of media spend %']:.0f}%.",
            f"<b>Real underlying growth:</b> +{coef.loc['trend', 'estimate'] * 100:.0f}% a year beyond media and price "
            f"({ui.pval(p('trend'))}).",
            f"<b>Read the media share ({media:.0f}%) as an upper bound:</b> it uses our model's effect sizes, which are above published studies.",
        ]), "warn")

# ================================================================== reliability
with tab_trust:
    st.markdown("### Can we trust these numbers?")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.kpi("Blind 12-week forecasts", f"{bt_error:.1f}% error",
               f"model re-fitted on earlier weeks only, four starts in 2024; no actual sales used after the start · "
               f"{bt_cover:.0f}% of weeks inside the 90% band", "good")
    with k2:
        ui.kpi("26-week hold-out", f"{m14['ho26_mape']:.1f}% error",
               f"used to choose among 20 models, so not a clean test · Part 1 model: {m0['ho26_mape']:.1f}%")
    with k3:
        ui.kpi("Explained variation", f"R² {m14['r2']:.3f}", "of weekly log sales; high partly because last week's sales help predict this week")
    with k4:
        ok = (m14["lb13_p"] > .05) and (m14["bp_p"] > .05) and (m14["jb_p"] > .05)
        ui.kpi("Residual checks", "Pass" if ok else "Review",
               f"no autocorrelation (p = {m14['lb13_p']:.2f}), constant variance (p = {m14['bp_p']:.2f}), "
               f"normal errors (p = {m14['jb_p']:.2f})", "good" if ok else "warn")

    left, right = st.columns(2, gap="large")
    short = {"M0": "Part 1 baseline", "M1": "+ trend", "M2": "+ seasonality", "M3": "+ shelf price & promo depth",
             "M4": "+ post-promotion dip", "M5": "+ January", "M6": "carry-over, 1 rate", "M7": "carry-over, 3 rates",
             "M8": "carry-over, 5 rates", "M9": "+ repeat purchase", "M10": "log response curve", "M11": "Hill curve",
             "M12": "neg.-exp. curve", "M13": "TV as on/off", "M14": "Final model", "M15": "+ TV × influencer",
             "M16": "+ TV × social", "M17": "+ influencer × social", "M18": "+ POS × promo", "M19": "+ all synergies"}
    with left:
        lad = ladder.copy()
        lad["id"] = lad["model"].str.split("_").str[0]
        lad["name"] = lad["id"].map(short)
        lad["kind"] = lad["id"].map(lambda i: "Final" if i == "M14" else "Part 1" if i == "M0" else "Candidate")
        kc = {"Final": ui.INK, "Part 1": ui.FAINT, "Candidate": "#d5d8dd"}
        bar = alt.Chart(lad).mark_bar(height=11, cornerRadiusEnd=3).encode(
            y=alt.Y("name:N", sort=lad["name"].tolist(), title=None, axis=alt.Axis(labelFontSize=11, ticks=False, domain=False)),
            x=alt.X("ho26_mape:Q", title="Forecast error on the last 26 weeks (%)"),
            color=ui.color_scale(kc, legend=False, field="kind:N"),
            tooltip=[alt.Tooltip("description:N", title="Model"), alt.Tooltip("ho26_mape:Q", format=".2f", title="Error %"),
                     alt.Tooltip("aic:Q", format=".0f", title="AIC")])
        st.markdown("**20 candidate models, one change at a time**")
        ui.chart(bar, height=420)
        st.caption("A change was kept only if it improved fit (AIC), forecast error, residual checks and plausibility.")
    with right:
        h24 = hist[hist["week_beg"].dt.year == hist["week_beg"].dt.year.max()]
        base = alt.Chart(bt)
        band = base.mark_area(color=ui.ACCENT, opacity=.15).encode(
            x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)), y="units_p5:Q", y2="units_p95:Q", detail="origin:T")
        fc_line = base.mark_line(color=ui.ACCENT, strokeWidth=2).encode(x="week_beg:T", y="units_p50:Q", detail="origin:T")
        act = alt.Chart(h24).mark_line(color=ui.INK, strokeWidth=1.5, point=alt.OverlayMarkDef(size=14, color=ui.INK)).encode(
            x="week_beg:T", y=alt.Y("sales_units:Q", title="Units sold per week", axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("week_beg:T", format="%d %b %Y", title="Week"), alt.Tooltip("sales_units:Q", format=",.0f", title="Actual")])
        st.markdown("**Blind 12-week forecasts against what happened in 2024**")
        ui.chart(band + fc_line + act, height=420)
        st.caption("Blue: forecast with 90% band from a model re-fitted on the weeks before each start. Black: actual sales.")

    st.markdown("#### Is each effect different from zero?")
    rows = [[f"<b>{r['label']}</b>", r["group"], f"{r['estimate']:+.3f}", f"{r['ci90_low']:+.3f} to {r['ci90_high']:+.3f}",
             ui.sig_badge(r["p_value"])] for _, r in coef.iterrows()]
    ui.table(["Effect", "Group", "Coefficient (log sales)", "90% interval", "Evidence"], rows, numeric={2, 3})
    st.caption(f"{int(coef['significant'].sum())} of {len(coef)} effects are significant at 5% (Newey-West standard errors). "
               "Significance says an effect exists, not that it pays: for that, see “Pays back?” on the Channels tab. The one "
               "non-significant term belongs to a seasonal pair that is significant as a whole.")

    ui.callout("What we can and cannot claim", ui.ul([
        "<b>Can:</b> digital beats TV on the next £ in both views; promotions cost revenue; 12-week forecasts within about 4%.",
        "<b>Cannot:</b> the exact size of the digital gain; whether TV pays back (depends on effect size and margin); anything "
        "about spend levels the brand never held; profit on net revenue (trade terms and margin are not in the data).",
        "<b>Would settle it:</b> a 12-week test, then impressions or reach, competitor prices and distribution data.",
    ]), "warn")
