"""Arla Protein UK · marketing mix dashboard (part 3).

Run from the repo root:  streamlit run app/dashboard.py

Two sections:
  1. Model results      (app/views/findings.py)  the model's results for managers, most important first
  2. Scenario simulator (app/views/simulate.py)  scenario planner on top of arla_mmm.interface

The app holds no model logic: the simulator calls arla_mmm.interface (docs/part2/INTERFACE.md), the findings page reads
the tables of arla_mmm.dashboard_data (results/part3/, rebuilt by scripts/run_dashboard_data.py).
"""
from pathlib import Path

import streamlit as st

_logo = Path(__file__).resolve().parent / "assets" / "arla_logo.png"
st.set_page_config(page_title="Arla Protein UK · Marketing mix",
                   page_icon=str(_logo) if _logo.exists() else "https://www.arlafoods.fr/UI/img/arla-logo@2x.02d13ae2.png",
                   layout="wide", initial_sidebar_state="collapsed")

import ui  # noqa: E402  (after set_page_config; puts src/ on the path when the package is not installed)

ui.apply_theme()

pages = [
    st.Page("views/findings.py", title="Model results", icon=":material/insights:", default=True),
    st.Page("views/simulate.py", title="Scenario simulator", icon=":material/tune:"),
]
st.navigation(pages, position="top").run()

st.html(f"<div style='margin-top:3rem;padding-top:1rem;border-top:1px solid {ui.BORDER};color:{ui.FAINT};font-size:.78rem'>"
        "Arla Protein UK marketing mix model. DSBA project, ESSEC and CentraleSupélec: Elvira, Jakob, Ketan, Paola and Quentin. "
        "Weekly data from January 2022 to December 2024. Profit is based on an assumed gross margin. "
        "Code: github.com/heytuna10/Arla-Protein-UK-Mixed-Modelling</div>")
