"""Smoke tests of the dashboard (app/dashboard.py): both sections run, the simulator's verdict and range warning
follow the inputs, and saved scenarios are compared."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")
REC = "Recommended 13-week test"


def html_text(at) -> str:
    return " ".join(h.proto.body for h in at.get("html"))


def simulator() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    at.switch_page("views/simulate.py").run()
    assert not at.exception
    return at


def test_findings_page_shows_results_with_significance():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    text = html_text(at)
    assert "Recommendation" in text and "Significant" in text and "90% interval includes zero" in text
    at.select_slider(key="margin").set_value(15).run()
    at.radio(key="curve_ch").set_value("influencer").run()
    assert not at.exception


def test_simulator_verdict_and_warning_follow_the_inputs():
    at = simulator()
    assert "Profit increases with both sets of estimates" in html_text(at)                 # opens on the recommendation
    at.button(key="preset_Current plan").click().run()
    assert "Almost no change" in html_text(at)                      # current plan against itself

    at.button(key=f"preset_{REC}").click().run()                         # inside the data at 13 weeks
    text = html_text(at)
    assert not at.exception and "Profit increases with both sets of estimates" in text and "Outside the historical range" not in text
    assert "Unchanged" in text                                           # the recommendation keeps the budget

    at.radio(key="sim_weeks").set_value(52).run()                        # influencer held above any past level
    assert not at.exception and "Outside the historical range" in html_text(at)

    at.button(key=f"preset_{REC}").click().run()
    at.slider(key="sim_digital").set_value(50).run()                     # far above past levels at any horizon
    assert "Outside the historical range" in html_text(at) and "Profit increases with both" not in html_text(at)

    at.button(key="preset_Current plan").click().run()
    assert "Almost no change" in html_text(at)


def test_price_promotions_and_budget_move():
    at = simulator()
    at.selectbox(key="sim_promo").set_value("No price promotions").run()
    assert not at.exception and "Price promotions</b> increase units" in html_text(at)
    at.slider(key="sim_price").set_value(1.70).run()                     # above any shelf price in the data
    text = html_text(at)
    assert "Shelf price £1.70" in text and "Outside the price range" in text
    at.selectbox(key="sim_to").set_value("tv").run()                     # moving TV to itself is refused, not a crash
    at.slider(key="sim_move").set_value(10).run()
    assert not at.exception and any("Nothing was moved" in w.value for w in at.warning)


def test_saved_scenarios_are_compared():
    at = simulator()
    at.button(key=f"preset_{REC}").click().run()
    at.button(key="sim_save").click().run()
    at.button(key="preset_TV budget −20%").click().run()
    at.button(key="sim_save").click().run()
    assert not at.exception
    assert len(at.session_state["saved"]) == 2
    assert "Saved scenarios" in " ".join(m.value for m in at.markdown)


def test_view_switch_and_per_channel_sliders():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception and not at.get("segmented_control")             # findings: cautious view only, no switch
    at.switch_page("views/simulate.py").run()
    at.segmented_control(key="view_simulate").set_value("model").run()
    assert not at.exception and at.session_state["view_pref"] == "model"
    at.button(key=f"preset_{REC}").click().run()
    at.toggle(key="sim_split").set_value(True).run()
    assert at.slider(key="sim_influencer").value == 10                       # starts from the common digital value
    at.slider(key="sim_influencer").set_value(50).run()
    assert not at.exception and "Outside the historical range" in html_text(at)


def test_manual_change_leaves_the_preset():
    at = simulator()                                                         # opens on the recommendation
    at.radio(key="sim_weeks").set_value(52).run()
    assert not at.exception and at.session_state["sim_preset"] is None
    assert at.session_state["sim_name"] == "My scenario"
    assert "extrapolation, not a forecast" in html_text(at)


def test_recommended_plan_is_at_the_edge_not_outside():
    at = simulator()                                                         # opens on the 13-week recommendation
    text = html_text(at)
    assert not at.exception and "Outside the historical range" not in text
    assert "Influencers at its edge" in text and "Profit increases with both sets of estimates" in text
