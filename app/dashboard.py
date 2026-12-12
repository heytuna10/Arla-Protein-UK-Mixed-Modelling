"""Arla Protein UK · marketing mix dashboard (part 3).

Run from the repo root:  streamlit run app/dashboard.py

Two sections:
  1. What we found   (app/views/findings.py)  the model's results for managers, most important first
  2. Simulate a plan (app/views/simulate.py)  scenario planner on top of arla_mmm.interface

The app holds no model logic: the simulator calls arla_mmm.interface (docs/part2/INTERFACE.md), the findings page reads
the tables of arla_mmm.dashboard_data (results/part3/, rebuilt by scripts/run_dashboard_data.py).
"""
import streamlit as st

st.set_page_config(page_title="Arla Protein UK · Marketing mix", page_icon=":material/insights:", layout="wide",
                   initial_sidebar_state="collapsed")

import ui  # noqa: E402  (after set_page_config; puts src/ on the path when the package is not installed)

ui.apply_theme()

pages = [
    st.Page("views/findings.py", title="What we found", icon=":material/insights:", default=True),
    st.Page("views/simulate.py", title="Simulate a plan", icon=":material/tune:"),
]
st.navigation(pages, position="top").run()

st.html(f"<div style='margin-top:3rem;padding-top:1rem;border-top:1px solid {ui.BORDER};color:{ui.FAINT};font-size:.78rem'>"
        "Arla Protein UK marketing mix model · DSBA term project (ESSEC × CentraleSupélec) · Weekly data Jan 2022 – Dec 2024 · "
        "Revenue figures; profit uses an assumed margin · Code: github.com/heytuna10/Arla-Protein-UK-Mixed-Modelling</div>")
