"""Smoke tests of the dashboard (app/dashboard.py): both sections run, the simulator's verdict and range warning
follow the inputs, and saved scenarios are compared."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")
REC = "Recommended: TV −10%, digital +10%"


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
    assert "Recommendation" in text and "Significant" in text and "Not significant" in text
    at.radio(key="roi_mode").set_value("The next £ (10% more spend)").run()
    at.radio(key="curve_ch").set_value("influencer").run()
    assert not at.exception


def test_simulator_verdict_and_warning_follow_the_inputs():
    at = simulator()
    assert "No meaningful change" in html_text(at)                      # current plan against itself

    at.button(key=f"preset_{REC}").click().run()                         # inside the data at 12 weeks
    text = html_text(at)
    assert not at.exception and "The gain is robust" in text and "Outside anything" not in text

    at.radio(key="sim_weeks").set_value(52).run()                        # influencer held above any past level
    assert not at.exception and "Outside anything the brand has done" in html_text(at)

    at.radio(key="sim_weeks").set_value(12).run()
    at.slider(key="sim_influencer").set_value(50).run()                  # far above past levels at any horizon
    assert "Outside anything the brand has done" in html_text(at)

    at.button(key="preset_Current plan").click().run()
    assert "No meaningful change" in html_text(at)


def test_price_promotions_and_budget_move():
    at = simulator()
    at.selectbox(key="sim_promo").set_value("No price promotions").run()
    assert not at.exception and "Promotions:" in html_text(at)
    at.slider(key="sim_price").set_value(1.70).run()                     # above any shelf price in the data
    text = html_text(at)
    assert "Shelf price £1.70" in text and "outside the data" in text
    at.selectbox(key="sim_to").set_value("tv").run()                     # moving TV to itself is refused, not a crash
    at.slider(key="sim_move").set_value(10).run()
    assert not at.exception and any("Nothing was moved" in w.value for w in at.warning)


def test_saved_scenarios_are_compared():
    at = simulator()
    at.button(key=f"preset_{REC}").click().run()
    at.button(key="sim_save").click().run()
    at.button(key="preset_Cut TV by 20%").click().run()
    at.button(key="sim_save").click().run()
    assert not at.exception
    assert len(at.session_state["saved"]) == 2
    assert "Your saved scenarios" in " ".join(m.value for m in at.markdown)
