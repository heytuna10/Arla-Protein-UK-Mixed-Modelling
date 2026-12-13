"""Tables behind the dashboard's "What we found" page (part 3).

Everything here is computed from the part-2 final model; nothing new is estimated. The tables take about
ten seconds to build, so `scripts/run_dashboard_data.py` writes them once to `results/part3/` and the app
reads the CSVs (instant on Streamlit Community Cloud). `load_tables()` rebuilds them if the folder is missing.

Significance: every p-value and interval uses the Newey-West (HAC) covariance saved with the model, i.e.
standard errors that allow for autocorrelation in the weekly residuals.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .data import CHANNELS, load_data

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "part3"

# coefficient -> (name for managers, group)
COEF_LABELS = {
    "lagged_sales": ("Repeat purchase (last week's sales carry over)", "Demand"),
    "regular_price": ("Shelf price (week of the change; −0.76 once repeat purchase settles)", "Price & promotions"),
    "promo_depth": ("Promotion depth, week of the promotion", "Price & promotions"),
    "promo_depth_lag1": ("Dip in the week after a promotion", "Price & promotions"),
    "trend": ("Underlying growth", "Demand"),
    "season_sin1": ("Seasonality (annual, term 1)", "Demand"),
    "season_cos1": ("Seasonality (annual, term 2)", "Demand"),
    "season_sin2": ("Seasonality (half-year, term 1)", "Demand"),
    "season_cos2": ("Seasonality (half-year, term 2)", "Demand"),
    "january": ("January boost", "Demand"),
    "tv": ("TV", "Media"),
    "instagram": ("Instagram", "Media"),
    "tiktok": ("TikTok", "Media"),
    "influencer": ("Influencers", "Media"),
    "pos_promotion": ("In-store promotion (POS)", "Media"),
}


def coefficient_table(model) -> pd.DataFrame:
    """Every coefficient of the saved final model with its Newey-West standard error, z, two-sided p-value,
    90% interval and a plain verdict. `model` is an `arla_mmm.interface.SavedModel`."""
    se = np.sqrt(np.diag(np.asarray(model.cov)))
    b = np.asarray(model.params)
    z = b / se
    p = 2 * stats.norm.sf(np.abs(z))
    k = stats.norm.ppf(0.95)
    out = pd.DataFrame({"term": model.columns, "estimate": b, "std_error": se, "z": z, "p_value": p,
                        "ci90_low": b - k * se, "ci90_high": b + k * se})
    out = out[out["term"] != "Intercept"].reset_index(drop=True)
    out["label"] = out["term"].map(lambda t: COEF_LABELS.get(t, (t, "Other"))[0])
    out["group"] = out["term"].map(lambda t: COEF_LABELS.get(t, (t, "Other"))[1])
    out["significant"] = out["p_value"] < 0.05
    out["verdict"] = np.select([out["p_value"] < 0.001, out["p_value"] < 0.01, out["p_value"] < 0.05],
                               ["very strong evidence", "strong evidence", "evidence"], "not significant")
    return out


def carryover_table(model, horizon: int = 52) -> pd.DataFrame:
    """How a one-week burst of spend plays out over time, per channel: channel memory (adstock decay) followed
    by repeat purchase (the lagged-sales coefficient). Shares of the total long-run effect."""
    lam = model.coef("lagged_sales")
    rows = []
    for ch in CHANNELS:
        d = float(model.config.decay.get(ch, 0.0))
        a = (1 - d) * d ** np.arange(horizon)                      # adstock weights of the burst
        r = np.array([sum(a[j] * lam ** (k - j) for j in range(k + 1)) for k in range(horizon)]) * (1 - lam)
        cum = np.cumsum(r)
        rows.append({"channel": ch, "decay": d, "repeat_purchase": lam, "share_week_of_spend": r[0],
                     "share_within_4_weeks": cum[3], "weeks_to_90pct": int(np.argmax(cum >= 0.9)) + 1})
    return pd.DataFrame(rows)


def next_pound_draws(model, weeks: int = 52, bump: float = 0.10) -> pd.DataFrame:
    """Revenue per extra £ on each channel over the next `weeks` weeks, in both effect sizes.

    The current plan (`baseline_plan`) against the same plan with one channel's spend `bump` higher in every week,
    simulation by simulation (same coefficient draws and shocks), for effects="model" (as estimated) and
    effects="benchmark" (literature-sized advertising effects). One row per channel, mode and draw. Unlike the
    historical ROI it needs no reference level: it is the return of the next £, which is what a budget decision changes."""
    from .interface import baseline_plan, forecast, scale_plan

    base = baseline_plan(model, weeks=weeks)
    rows = []
    for mode in ("benchmark", "model"):
        f0 = forecast(model, base, effects=mode)
        for ch in CHANNELS:
            f1 = forecast(model, scale_plan(base, {ch: 1 + bump}), effects=mode)
            d_rev = f1.revenue_draws.sum(axis=1) - f0.revenue_draws.sum(axis=1)
            d_spend = f1.totals["media_spend"] - f0.totals["media_spend"]
            rows.append(pd.DataFrame({"channel": ch, "mode": mode, "draw": np.arange(len(d_rev)),
                                      "revenue_per_pound": d_rev / d_spend}))
    return pd.concat(rows, ignore_index=True)


def _quant_frame(d: dict) -> pd.DataFrame:
    """{name: {estimate, p5, p50, p95}} -> long table; plain numbers are kept as `estimate`."""
    rows = []
    for k, v in d.items():
        rows.append({"measure": k, **(v if isinstance(v, dict) else {"estimate": v})})
    return pd.DataFrame(rows)


def build_tables() -> dict[str, pd.DataFrame]:
    """Compute every table of the findings page from the final model (about ten seconds)."""
    from . import insights as I
    from .final import final_model
    from .interface import backtest, load_model

    m = final_model()
    tables: dict[str, pd.DataFrame] = {}

    roi = I.roi_summary(m)
    roi.index = [k for k in CHANNELS]          # roi_summary is indexed by label in channel order
    base = roi.attrs.get("base", {})
    tables["roi"] = roi.rename_axis("channel").reset_index()
    tables["base_share"] = pd.DataFrame([base])

    weekly, yearly = I.decomposition(m)
    tables["decomposition_weekly"] = weekly
    tables["decomposition_yearly"] = yearly.rename_axis("period").reset_index()

    tables["promotions_history"] = _quant_frame(I.promotions_history(m))
    tables["promotion_curve"] = I.promotion_curve(m).rename_axis("discount").reset_index()
    tables["price_elasticity"] = I.price_elasticity(m).rename_axis("measure").reset_index()
    ps = I.price_steps(m)
    tables["price_steps"] = ps.rename_axis("step").reset_index()
    tables["price_context"] = pd.DataFrame([{**ps.attrs, **price_facts()}])

    el = I.elasticities(m)
    el.index = [k for k in CHANNELS]
    tables["elasticities"] = el.rename_axis("channel").reset_index()
    tables["response_curves"] = I.response_curves(m)

    bt = backtest()
    tables["backtest"] = bt
    saved = load_model()
    tables["coefficients"] = coefficient_table(saved)
    tables["carryover"] = carryover_table(saved)
    tables["next_pound"] = next_pound_draws(saved, weeks=12)          # the horizon of the recommended test

    ladder = pd.read_csv(ROOT / "results" / "part2" / "model_comparison.csv")
    tables["model_ladder"] = ladder[["model", "description", "r2", "aic", "ho26_mape", "cv_mape", "dw", "lb13_p", "bp_p", "jb_p"]]
    tables["history"] = load_data()
    return tables


def save_tables(tables: dict[str, pd.DataFrame], out: Path = OUT) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
    return out


def price_facts(data: pd.DataFrame | None = None) -> dict:
    """Facts quoted in the dashboard text: average discount in promotion weeks, and how often the shelf price changed
    (shelf price rounded to 5p, so the pence noise in the weekly average price is not counted)."""
    from .features import promo_depth, regular_price
    data = load_data() if data is None else data
    level = (regular_price(data) / 0.05).round() * 0.05
    depth = promo_depth(data)[data["price_promo"] == 1]
    return {"avg_discount": float((1 - np.exp(-depth)).mean()),
            "shelf_price_steps": int((level.diff().abs() > 1e-9).sum())}


def load_tables(out: Path = OUT) -> dict[str, pd.DataFrame]:
    """Read the saved tables; build (and save) them if any is missing."""
    names = ["roi", "base_share", "decomposition_weekly", "decomposition_yearly", "promotions_history",
             "promotion_curve", "price_elasticity", "price_steps", "price_context", "elasticities",
             "response_curves", "backtest", "coefficients", "carryover", "next_pound", "model_ladder", "history"]
    if not all((out / f"{n}.csv").exists() for n in names):
        tables = build_tables()
        try:
            save_tables(tables, out)
        except OSError:                       # read-only file system: use the tables without saving
            pass
        return tables
    tables = {n: pd.read_csv(out / f"{n}.csv") for n in names}
    for n in ("decomposition_weekly", "backtest", "history"):
        for col in ("week_beg", "origin"):
            if col in tables[n]:
                tables[n][col] = pd.to_datetime(tables[n][col])
    return tables
