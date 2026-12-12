# Arla Protein UK dashboard (part 3)

A two-section Streamlit app for managers: first what the model found, then a simulator to test plans. Built on the
part-2 model; no model logic lives in the app.

## Run it

From the repo root, Python ≥ 3.11:

```bash
pip install -r requirements.txt
pip install -e .
streamlit run app/dashboard.py
```

The browser opens at http://localhost:8501. The fitted model (`models/arla_mmm_final.json`) and the findings tables
(`results/part3/*.csv`) are committed, so nothing has to be trained.

## The two sections

**1 · What we found** (`views/findings.py`): answer first, evidence on demand.
- Recommendation banner and four headline numbers: best channel return, TV, price promotions, forecast accuracy.
- Four tabs, each with a main chart, a "So what" box and "Look deeper" expanders:
  - *Channels*: revenue per £ (average or next £) with 90% ranges and a break-even line at an assumed margin; table with
    share of sales, break-even margin and significance; response curves; effects against published studies; synergies tested.
  - *Price & promotions*: what promotions add and cost, uplift vs. the uplift needed to break even; shelf-price elasticity
    and +5p in units and revenue, with which effects are and are not statistically clear.
  - *What drives sales*: weekly decomposition and shares per year.
  - *How reliable is this*: R², hold-out and back-test errors, residual checks, the 20-model ladder, blind 2024 forecasts,
    and every coefficient with its Newey-West p-value.

**2 · Simulate a plan** (`views/simulate.py`)
- Presets (current plan, recommended shift, cut TV, no promotions), horizon 12/26/52 weeks.
- Media sliders with a live "held level vs. history" indicator under each channel; budget move; shelf price; promotions;
  margin; single-week editor.
- Results: verdict as a range (literature-sized effects to the effects as measured), budget, units, profit and return on
  media, an automatic "What this means", weekly chart with bands, what each driver adds, and saved scenarios to compare.
- Red warning when a plan holds a spend level the brand never held (13-week averages); yellow for single weeks.

## How it is built

- `app/dashboard.py`: page config, theme, top navigation. `app/ui.py`: palette, CSS, cards, tables, formatting, cached calls.
- Simulator numbers come from `arla_mmm.interface` (`baseline_plan`, `scale_plan`, `shift_budget`, `gain_range`, `profit_gain`).
- Findings numbers come from `arla_mmm.dashboard_data`, written to `results/part3/` by `python scripts/run_dashboard_data.py`
  (about ten seconds; rerun after the model changes). Significance uses the saved Newey-West covariance.
- `tests/test_app.py` runs both sections headless (verdict, warnings, presets, saved scenarios); `tests/test_dashboard_data.py`
  checks the tables.

## Deploy on Streamlit Community Cloud

The repo is ready: `requirements.txt` at the root has every pinned dependency, `.streamlit/config.toml` sets the look, the model file and the data are committed, and the app finds `src/arla_mmm` by itself when the package is not installed (the cloud only runs `pip install -r requirements.txt`). Tested locally in a fresh environment built that way.

Steps in the browser (about five minutes):

1. Go to https://share.streamlit.io and sign in with GitHub. Allow access to the repository when asked.
2. **Create app** → **Deploy a public app from GitHub**.
3. Repository `heytuna10/Arla-Protein-UK-Mixed-Modelling`, branch `main` (or your branch while testing), main file path `app/dashboard.py`.
4. **Advanced settings** → Python version **3.12**. No secrets are needed.
5. Choose the app URL, press **Deploy**, and wait for the first build (a few minutes).

Things to know:

- The repository belongs to Quentin's account. If it does not show up in the list or the deploy is refused, Streamlit needs someone with admin rights on the repo: ask Quentin to deploy, or to add you as an admin collaborator. Deploying from a fork of your own also works.
- The app redeploys on every push to the chosen branch. Anyone with the link can open it; inputs are per visitor and nothing is stored.
- Free apps go to sleep after a period without visitors and take about half a minute to wake up. Open the link shortly before a presentation.

## Ideas and open points

See the entries "Dashboard starter" and "Dashboard, second round" in `docs/part2/LOG.md`.
