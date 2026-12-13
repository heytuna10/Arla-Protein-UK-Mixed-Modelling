"""Tables behind the dashboard's findings page (arla_mmm.dashboard_data)."""
import numpy as np

from arla_mmm.dashboard_data import carryover_table, coefficient_table, load_tables
from arla_mmm.interface import load_model


def test_coefficient_table_uses_the_saved_newey_west_covariance():
    m = load_model()
    t = coefficient_table(m).set_index("term")
    assert "Intercept" not in t.index and len(t) == len(m.columns) - 1
    i = m.columns.index("tv")
    assert np.isclose(t.loc["tv", "std_error"], np.sqrt(m.cov[i][i]))
    assert t.loc[["tv", "instagram", "tiktok", "influencer", "pos_promotion"], "significant"].all()
    assert (t["p_value"].between(0, 1)).all() and (t["ci90_low"] < t["ci90_high"]).all()


def test_carryover_shares_are_increasing_and_bounded():
    c = carryover_table(load_model()).set_index("channel")
    assert (c["share_week_of_spend"] < c["share_within_4_weeks"]).all()
    assert (c["share_within_4_weeks"] <= 1).all() and (c["weeks_to_90pct"] >= 1).all()


def test_saved_tables_load():
    t = load_tables()
    assert {"roi", "coefficients", "decomposition_weekly", "backtest", "carryover"} <= set(t)
    assert len(t["roi"]) == 5 and t["backtest"]["week_beg"].dtype.kind == "M"
