"""Section 1 · What we found: the model's results for managers, most important first, details on demand."""
import altair as alt
import pandas as pd
import streamlit as st

import ui
from ui import CHANNELS, CHANNEL_COLORS, DRIVER_COLORS, money, pct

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


def p(term: str) -> float:
    return float(coef.loc[term, "p_value"])


def lab(ch: str) -> str:
    return CHANNELS[ch]


digital = ["instagram", "tiktok", "influencer"]
best = roi["ROI"].idxmax()
m14 = ladder[ladder["model"].str.startswith("M14")].iloc[0]
m0 = ladder[ladder["model"].str.startswith("M0")].iloc[0]
bt_error, bt_cover = bt["abs_pct_error"].mean(), bt["inside_band"].mean() * 100
years = f"{hist['week_beg'].dt.year.min()}–{hist['week_beg'].dt.year.max()}"

# the recommended plan's gain, from the same engine as the simulator (12 weeks)
base12 = ui.get_baseline(12)
gains, _ = ui.run({"Current plan": base12, "Recommended": ui.recommended_plan(base12)}, "Current plan")
rec_low, rec_high = gains.loc["Recommended", "delta_revenue_pct_low"], gains.loc["Recommended", "delta_revenue_pct_high"]

# ================================================================== header
ui.header(f"Arla Protein UK · Marketing mix model · {len(hist)} weeks, {years}",
          "Where the next £ of marketing earns the most",
          f"We modelled three years of weekly sales against TV, Instagram, TikTok, influencer and in-store spend, shelf price "
          f"and promotions. Below: the answer first, then the evidence. Every effect is tested for statistical "
          f"significance; every number carries a 90% range.")

ui.hero("Recommendation",
        "Move about 10% of the TV budget into Instagram, TikTok and influencers, and validate it with a 13-week test.",
        f"Digital channels return £{roi.loc[digital, 'ROI'].min():.0f}–£{roi.loc[digital, 'ROI'].max():.0f} "
        f"of revenue per £ (above their minimum spend), TV £{roi.loc['tv', 'ROI']:.2f}. Over 12 weeks the shift is worth "
        f"<b>{pct(rec_low)} to {pct(rec_high)}</b> revenue at an unchanged budget: the low end if advertising works as "
        f"published studies find, the high end as our model measured. Plan on the low end.")

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui.kpi(f"Best return · {lab(best)}", f"£{roi.loc[best, 'ROI']:.1f}",
           f"revenue per £ above minimum spend<br>90% range £{roi.loc[best, 'ROI p5']:.1f} – £{roi.loc[best, 'ROI p95']:.1f}",
           "good", ui.sig_badge(p(best)))
with c2:
    ui.kpi("TV · weakest return", f"£{roi.loc['tv', 'ROI']:.2f}",
           f"revenue per £ · {roi.loc['tv', 'share of media spend %']:.0f}% of the budget<br>"
           f"next £ needs a {roi.loc['tv', 'break-even margin % (marginal £)']:.0f}% margin to pay back",
           "bad", ui.sig_badge(p("tv")))
with c3:
    ui.kpi("Price promotions", pct(ph.loc["revenue %", "estimate"]),
           f"revenue over {years} ({money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)}) "
           f"for {pct(ph.loc['units %', 'estimate'])} units, in {ph.loc['promo weeks', 'estimate']:.0f} promotion weeks",
           "bad", ui.sig_badge(p("promo_depth")))
with c4:
    ui.kpi("Forecast accuracy", f"{bt_error:.1f}%",
           f"average error of 12-week forecasts made blind in 2024<br>{bt_cover:.0f}% of weeks inside the 90% band",
           "good", ui.badge(f"Part 1 model: {m0['ho26_mape']:.1f}% → {m14['ho26_mape']:.1f}%", "neutral"))

st.page_link("views/simulate.py", label="Try the recommendation, or your own plan, in the simulator", icon=":material/arrow_forward:")
st.write("")

tab_ch, tab_price, tab_drivers, tab_trust = st.tabs(
    ["Channels: return per £", "Price & promotions", "What drives sales", "How reliable is this"])

# ================================================================== channels
with tab_ch:
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        a, b = st.columns([1.2, 1])
        mode = a.radio("Return measured on", ["Average £ above the minimum spend", "The next £ (10% more spend)"],
                       key="roi_mode", help="Average: what the money spent above the channel's lowest weekly level "
                       "brought in. Next £: what one more £ would bring, which is what a budget decision changes.")
        margin = b.select_slider("Your gross margin (assumption)", [15, 20, 25, 30, 40, 50], value=25, key="margin",
                                 format_func=lambda v: f"{v}%",
                                 help="Margin is not in the data. A channel pays for itself when revenue per £ is "
                                      "above 1 / margin.") / 100
        col, lo, hi = ("ROI", "ROI p5", "ROI p95") if mode.startswith("Average") else ("marginal ROI", "mROI p5", "mROI p95")
        d = pd.DataFrame({"name": [lab(c) for c in roi.index], "value": roi[col].to_numpy(),
                          "low": roi[lo].to_numpy(), "high": roi[hi].to_numpy()})
        d["label"] = d["value"].map(lambda v: f"£{v:.2f}" if v < 10 else f"£{v:.1f}")
        order = d.sort_values("value", ascending=False)["name"].tolist()
        y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelFontSize=13, labelPadding=8, ticks=False, domain=False))
        tip = [alt.Tooltip("name:N", title="Channel"), alt.Tooltip("value:Q", title="Revenue per £", format=".2f"),
               alt.Tooltip("low:Q", title="Low (5%)", format=".2f"), alt.Tooltip("high:Q", title="High (95%)", format=".2f")]
        bars = alt.Chart(d).mark_bar(height=22, cornerRadiusEnd=4).encode(
            x=alt.X("value:Q", title="Revenue per £1 spent (£)"), y=y,
            color=ui.color_scale(CHANNEL_COLORS, legend=False), tooltip=tip)
        whisk = alt.Chart(d).mark_rule(color=ui.INK, strokeWidth=1.5).encode(x="low:Q", x2="high:Q", y=y)
        text = alt.Chart(d).mark_text(align="left", dx=8, fontWeight=600, color=ui.INK).encode(x="high:Q", y=y, text="label:N")
        be = pd.DataFrame({"x": [1 / margin], "t": [f"pays back above £{1 / margin:.2f} ({margin:.0%} margin)"]})
        rule = alt.Chart(be).mark_rule(color=ui.BAD, strokeDash=[5, 4], strokeWidth=1.5).encode(x="x:Q")
        rtext = alt.Chart(be).mark_text(align="left", dx=5, dy=-8, color=ui.BAD, fontSize=11, fontWeight=600).encode(
            x="x:Q", y=alt.value(0), text="t:N")
        ui.chart((bars + whisk + text + rule + rtext), height=260)
        st.caption("Bars: most likely value. Black lines: 90% range from 2,000 draws of the model's coefficients "
                   "(Newey-West). TV is measured against no TV; the always-on channels against their lowest weekly spend, "
                   "because they were never switched off.")

    with right:
        tv_be = roi.loc["tv", "break-even margin % (marginal £)"]
        weakest_dig = roi.loc[digital, "ROI"].idxmin()
        ui.callout("So what", ui.ul([
            f"<b>Digital pays back under any realistic margin.</b> Even the weakest digital channel "
            f"({lab(weakest_dig)}, £{roi.loc[weakest_dig, 'ROI']:.1f} per £) needs only a "
            f"{roi.loc[weakest_dig, 'break-even margin % (average £ above floor)']:.0f}% margin.",
            f"<b>TV is the biggest budget and the weakest return.</b> {roi.loc['tv', 'share of media spend %']:.0f}% of "
            f"spend; the next £ brings £{roi.loc['tv', 'marginal ROI']:.2f} and needs a {tv_be:.0f}% margin to pay back. "
            "It is the safest place to find budget.",
            f"<b>In-store (POS) is borderline:</b> £{roi.loc['pos_promotion', 'ROI']:.1f} per £ pays back at a margin above "
            f"{roi.loc['pos_promotion', 'break-even margin % (average £ above floor)']:.0f}%. POS spend is higher in "
            "promotion weeks, so it is the hardest effect to separate.",
            "<b>All five channel effects are statistically significant</b> (p < 0.001, standard errors robust to "
            "autocorrelation). The ranking digital > POS > TV held in all 20 model versions we tried.",
        ]), "good")
    with left:
        ui.callout("Why digital looks so strong, and why we stay careful", ui.ul([
            "Digital budgets are small compared with the sales they move, so each £ goes a long way.",
            f"But the size of the digital effects is {el.loc[digital, 'long-term vs benchmark ×'].min():.0f}–"
            f"{el.loc[digital, 'long-term vs benchmark ×'].max():.0f}× what published studies find. "
            "We recommend the <b>direction</b>, not the full size. See “Too good to be true?” below.",
        ]), "warn")

    rows = []
    for ch in roi.index:
        r = roi.loc[ch]
        rows.append([
            f"{ui.dot(CHANNEL_COLORS[lab(ch)])}<b>{lab(ch)}</b>",
            f"{money(r['spend £m'] * 1e6)} <span class='rng'>{r['share of media spend %']:.0f}% of spend</span>",
            ui.with_rng(f"{r['% of sales']:.1f}%", f"{r['% of sales p5']:.1f}%", f"{r['% of sales p95']:.1f}%"),
            ui.with_rng(f"£{r['ROI']:.2f}", f"£{r['ROI p5']:.2f}", f"£{r['ROI p95']:.2f}"),
            ui.with_rng(f"£{r['marginal ROI']:.2f}", f"£{r['mROI p5']:.2f}", f"£{r['mROI p95']:.2f}"),
            f"{r['break-even margin % (marginal £)']:.0f}%",
            ui.sig_badge(p(ch)),
        ])
    ui.table(["Channel", f"Spend {years}", "Share of sales", "Revenue per £", "Next £", "Break-even margin", "Evidence"],
             rows, numeric={1, 2, 3, 4, 5})
    st.caption("Share of sales: units the channel adds above its minimum level, split fairly between channels (Shapley). "
               "Break-even margin: the gross margin at which the next £ pays for itself (1 / revenue per next £). "
               "Evidence: z-test on the channel's coefficient with Newey-West standard errors.")

    st.markdown("#### Look deeper")
    with st.expander("Diminishing returns: how revenue responds to weekly spend", icon=":material/show_chart:"):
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
        st.caption("Grey zone: weekly spend levels seen in 2022–24 (solid line). Dashed: the model extrapolating, read with care. "
                   "Curve: extra weekly revenue if that spend level were held, against the channel's minimum level.")
        k = carry.loc[ch]
        ui.callout(f"How long a £ on {lab(ch)} keeps working", (
            f"{k['share_week_of_spend']:.0%} of the effect arrives in the week of spend, {k['share_within_4_weeks']:.0%} "
            f"within four weeks (channel memory {k['decay']:.0%} per week, plus repeat purchase: "
            f"{k['repeat_purchase']:.0%} of any week's extra sales come back the next week, {ui.pval(p('lagged_sales'))}). "
            "Effects last weeks, not months, so a test of 13 weeks is long enough to see them."))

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
            f"<b>TV ({el.loc['tv', 'long-term']:.2f}) and POS ({el.loc['pos_promotion', 'long-term']:.2f}) are in line with "
            "the literature</b> (Sethuraman, Tellis & Briesch 2011, 402 long-term estimates): “TV does not pay back” is our most "
            "believable single result.",
            "<b>Digital is 2–7× the benchmark.</b> We tried to explain it away (budgets following demand, planning ahead of "
            "demand, one shared digital effect) and could not.",
            "<b>Forced to literature-sized effects, the model forecasts three times worse</b> (12.2% error instead of 4.2%), "
            "and the ranking still holds: an extra £ returns about £9–11 on each digital channel, £6.9 on POS and £3.5 on TV.",
            "So: <b>act on the direction, size the bet on the low end, and let a 13-week test settle the size.</b>",
        ]), "warn")
        st.caption("Benchmark-sized figures: results/part2/step9_anchored.md (model re-estimated with each media effect tied to "
                   "the literature average).")

    with st.expander("Do channels reinforce each other?", icon=":material/hub:"):
        syn = ladder[ladder["model"].str.match(r"M1[5-9]")]
        rows = [[r["description"].split(": ")[0].replace("M14 + ", "+ "), f"{r['ho26_mape']:.2f}%",
                 f"{r['aic'] - m14['aic']:+.1f}",
                 ui.badge("rejected", "neutral")] for _, r in syn.iterrows()]
        ui.table(["Synergy tested", "Forecast error (26 wks)", "Δ AIC vs final", "Decision"],
                 [[f"<b>Final model (no extra synergy)</b>", f"{m14['ho26_mape']:.2f}%", "0.0", ui.badge("kept", "good")]] + rows,
                 numeric={1, 2})
        st.caption("Lower AIC and lower forecast error are better. None of the four synergies improved both, so none was kept. "
                   "The model is multiplicative, so channels already amplify each other in £: when one lifts sales, every £ "
                   "on the others works on a larger base.")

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
               f"{money(ph.loc['revenue £m', 'estimate'] * 1e6, signed=True)} over three years", "bad",
               ui.badge(f"range {pct(ph.loc['revenue %', 'p5'])} to {pct(ph.loc['revenue %', 'p95'])}", "bad"))
    with k4:
        ui.kpi("Per promotion week", money(ph.loc["revenue per promo week £k", "estimate"] * 1e3, signed=True),
               "revenue given up, after the dip the week after", "bad", ui.sig_badge(p("promo_depth_lag1")))

    left, right = st.columns([1.5, 1], gap="large")
    with left:
        pc = T["promotion_curve"]
        d = pd.concat([pd.DataFrame({"discount": pc["discount"], "name": "Extra units the promotion sells", "value": pc["total units %"]}),
                       pd.DataFrame({"discount": pc["discount"], "name": "Extra units needed to keep revenue flat",
                                     "value": pc["units uplift needed to break even %"]})])
        colors = {"Extra units the promotion sells": ui.ACCENT, "Extra units needed to keep revenue flat": "#d9a5a0"}
        ch = alt.Chart(d).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("discount:N", title="Discount in one promotion week", sort=pc["discount"].tolist(), axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("name:N", sort=list(colors)),
            y=alt.Y("value:Q", title="% of a normal week's units"), color=ui.color_scale(colors),
            tooltip=[alt.Tooltip("discount:N"), alt.Tooltip("name:N", title=" "), alt.Tooltip("value:Q", format=".1f", title="%")])
        ui.chart(ch, height=300)
        st.caption("One promotion week, starting from a normal week, counting the dip the week after and repeat purchase.")
    with right:
        gap24 = pc.set_index("discount").loc["24% off"]
        ui.callout("So what", ui.ul([
            f"<b>At every discount depth the uplift is about half of what is needed.</b> At 24% off the promotion sells "
            f"{gap24['total units %']:.0f}% more units but would need {gap24['units uplift needed to break even %']:.0f}% to hold revenue.",
            "Deeper discounts sell more, but lose more revenue: no depth in the data pays for itself.",
            "Margin on a discounted unit is lower still, so promotions lose profit too.",
            "<b>Not in the model:</b> retailer listing or shelf-space deals that may require promotions, and any long-run "
            "effect on the price shoppers expect. Check these before cutting.",
            "<b>Next step:</b> run fewer or shallower promotions in one retailer or region and compare.",
        ]), "bad")

    st.markdown("### Shelf price: demand is not very price-sensitive, but this is our weakest number")
    tot = pe.loc["total elasticity (incl. repeat purchase)"]
    s5 = steps.loc["+5p"]
    rev_sig = (s5["revenue p5"] > 0) or (s5["revenue p95"] < 0)
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.kpi("Price elasticity", f"{tot['estimate']:.2f}",
               f"1% higher shelf price → {abs(tot['estimate']):.1f}% fewer units<br>90% range {tot['p5']:.2f} to {tot['p95']:.2f}",
               "", ui.sig_badge(p("regular_price")))
    with k2:
        ui.kpi(f"+5p on £{ctx['price']:.2f}", f"{s5['units per week'] / 1e3:+.0f}k units",
               f"per week · range {s5['units p5'] / 1e3:+.0f}k to {s5['units p95'] / 1e3:+.0f}k", "bad",
               ui.badge("units effect significant", "good"))
    with k3:
        ui.kpi("+5p: revenue per week", money(s5["revenue per week £"], signed=True),
               f"range {money(s5['revenue p5'], signed=True)} to {money(s5['revenue p95'], signed=True)}", "warn",
               ui.badge("significant" if rev_sig else "not significant: range includes zero", "good" if rev_sig else "warn"))
    ui.callout("So what", ui.ul([
        "Because demand falls by less than the price rises, a small price increase would most likely add a little revenue.",
        "<b>But the revenue effect is not statistically clear</b>, and the shelf price only ever moved four times, always upwards, "
        "so the model has seen little price variation.",
        "Treat it as a hypothesis for a controlled test (e.g. +5p in one region), not as a decision.",
    ]), "warn")

# ================================================================== drivers
with tab_drivers:
    dw = T["decomposition_weekly"].copy()
    names = {"base": "Base demand", "growth": "Growth", "promotions": "Price promotions", **{c: lab(c) for c in CHANNELS}}
    long = dw.melt(id_vars=["week_beg", "sales_units"], value_vars=list(names), var_name="key", value_name="units")
    long["name"] = long["key"].map(names)
    order = list(DRIVER_COLORS)
    long["o"] = long["name"].map({n: i for i, n in enumerate(order)})
    st.markdown("### Where weekly sales come from")
    area = alt.Chart(long).mark_area(opacity=.92).encode(
        x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b %Y", grid=False)),
        y=alt.Y("units:Q", stack=True, title="Units sold per week", axis=alt.Axis(format="~s")),
        color=ui.color_scale(DRIVER_COLORS), order=alt.Order("o:Q"),
        tooltip=[alt.Tooltip("week_beg:T", title="Week", format="%d %b %Y"), alt.Tooltip("name:N", title="Driver"),
                 alt.Tooltip("units:Q", format=",.0f", title="Units")])
    actual = alt.Chart(dw).mark_line(color=ui.INK, strokeWidth=1.2).encode(x="week_beg:T", y="sales_units:Q")
    ui.chart(area + actual, height=360)
    st.caption("Coloured layers: what each driver adds (Shapley split; the layers add up exactly to actual sales, black line). "
               "Base demand includes seasonality, the shelf price and the minimum spend the always-on channels never went below.")

    yr = T["decomposition_yearly"].set_index("period")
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
            f"<b>Media above the minimum spend drives about {media:.0f}% of units</b> on the model's own estimates; base demand {a['base']:.0f}%, "
            f"growth {a['growth']:.0f}%, promotions {a['promotions']:.0f}%.",
            f"<b>Influencers alone drive about {a['influencer']:.0f}%</b> on {roi.loc['influencer', 'share of media spend %']:.0f}% "
            f"of the budget; TV {a['tv']:.0f}% on {roi.loc['tv', 'share of media spend %']:.0f}%.",
            f"<b>Underlying growth is real:</b> about {coef.loc['trend', 'estimate'] * 100:.0f}% a year beyond media and price "
            f"({ui.pval(p('trend'))}); January is {coef.loc['january', 'estimate'] * 100:.0f}% stronger ({ui.pval(p('january'))}).",
        ]))

# ================================================================== reliability
with tab_trust:
    st.markdown("### Can we trust these numbers?")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.kpi("Explained variation", f"{m14['r2']:.3f}", "R² of weekly log sales", "good")
    with k2:
        ui.kpi("Forecast error, unseen weeks", f"{m14['ho26_mape']:.1f}%",
               f"last 26 weeks, model fitted without them<br>Part 1 model: {m0['ho26_mape']:.1f}%", "good")
    with k3:
        ui.kpi("12-week forecasts", f"{bt_error:.1f}%", f"average error from 4 starting points in 2024<br>{bt_cover:.0f}% inside the 90% band", "good")
    with k4:
        ok = (m14["lb13_p"] > .05) and (m14["bp_p"] > .05) and (m14["jb_p"] > .05)
        ui.kpi("Residual checks", "Pass" if ok else "Review",
               f"no autocorrelation (Ljung-Box p = {m14['lb13_p']:.2f}), constant variance (p = {m14['bp_p']:.2f}), "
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
        lad["name"] = lad["id"] + " · " + lad["id"].map(short)
        lad["kind"] = lad["id"].map(lambda i: "Final" if i == "M14" else "Part 1" if i == "M0" else "Candidate")
        kc = {"Final": ui.ACCENT, "Part 1": ui.BAD, "Candidate": "#c9ccd1"}
        bar = alt.Chart(lad).mark_bar(height=11, cornerRadiusEnd=3).encode(
            y=alt.Y("name:N", sort=lad["name"].tolist(), title=None, axis=alt.Axis(labelFontSize=11, ticks=False, domain=False)),
            x=alt.X("ho26_mape:Q", title="Forecast error on the last 26 weeks (%)"),
            color=ui.color_scale(kc, legend=False, field="kind:N"),
            tooltip=[alt.Tooltip("description:N", title="Model"), alt.Tooltip("ho26_mape:Q", format=".2f", title="Error %"),
                     alt.Tooltip("aic:Q", format=".0f", title="AIC")])
        st.markdown("**20 candidate models, one change at a time**")
        ui.chart(bar, height=420)
        st.caption("Each step was kept only if it improved information criteria, forecast error on unseen weeks, residual checks "
                   "and plausibility.")
    with right:
        h24 = hist[hist["week_beg"].dt.year == hist["week_beg"].dt.year.max()]
        base = alt.Chart(bt)
        band = base.mark_area(color=ui.ACCENT, opacity=.15).encode(
            x=alt.X("week_beg:T", title=None, axis=alt.Axis(format="%b", grid=False)), y="units_p5:Q", y2="units_p95:Q", detail="origin:T")
        fc_line = base.mark_line(color=ui.ACCENT, strokeWidth=2).encode(x="week_beg:T", y="units_p50:Q", detail="origin:T")
        act = alt.Chart(h24).mark_line(color=ui.INK, strokeWidth=1.5, point=alt.OverlayMarkDef(size=14, color=ui.INK)).encode(
            x="week_beg:T", y=alt.Y("sales_units:Q", title="Units sold per week", axis=alt.Axis(format="~s")),
            tooltip=[alt.Tooltip("week_beg:T", format="%d %b %Y", title="Week"), alt.Tooltip("sales_units:Q", format=",.0f", title="Actual")])
        st.markdown("**Blind 12-week forecasts against what happened in 2024**")
        ui.chart(band + fc_line + act, height=420)
        st.caption("Blue: forecasts from a model re-fitted only on the weeks before each start (Jan, Apr, Jul, Oct), with 90% band. "
                   "Black: actual sales.")

    st.markdown("#### Statistical significance of every effect")
    rows = []
    for t, r in coef.iterrows():
        rows.append([f"<b>{r['label']}</b>", r["group"], f"{r['estimate']:+.3f}",
                     f"{r['ci90_low']:+.3f} to {r['ci90_high']:+.3f}", f"{r['z']:+.1f}", ui.sig_badge(r["p_value"])])
    ui.table(["Effect", "Group", "Coefficient", "90% interval", "z", "Evidence"], rows, numeric={2, 3, 4})
    n_sig = int(coef["significant"].sum())
    st.caption(f"{n_sig} of {len(coef)} effects are significant at 5%. Standard errors are Newey-West (robust to autocorrelation "
               "and changing variance). The one non-significant term is part of a seasonal pair that is significant as a whole, so it "
               "stays. Coefficients are on log sales: media terms act through a diminishing-returns curve, so read their size through "
               "the ROI table, not the raw number.")

    ui.callout("What we can and cannot claim", ui.ul([
        "<b>We can claim:</b> the ranking of channels, that TV does not pay back at the margin, that promotions cost revenue, "
        "and forecasts within about 4% for 12 weeks.",
        "<b>We cannot claim:</b> the exact size of the digital gain (effects 2–7× the literature), anything about spend levels the "
        "brand never held, or profit (margin is not in the data).",
        "<b>Missing data that would settle it:</b> impressions or reach, competitor prices, distribution. Until then, a 13-week test "
        "is the cheapest way to learn the true size.",
    ]), "warn")
