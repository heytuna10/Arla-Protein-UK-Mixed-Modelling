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

**1 · Model results** (`views/findings.py`): the answer first, evidence on demand.
- Recommendation banner (the part 2 plan: TV −10%, Instagram, TikTok and influencers +10% each, 13-week test, budget unchanged),
  with a collapsed "How to run the 13-week test" panel: read-out against the forecast, detectable effect, eight weeks back, decision rules
  and three headline numbers: digital return per extra £, TV return per extra £, price promotions.
- Two tabs:
  - *Channels*: bar chart of revenue per extra £ with 90% ranges and a break-even line at an assumed margin; table with
    "pays back at your margin?" (share of 1,000 simulated models). "Look deeper" expanders: where weekly sales come from,
    response curves, our effects against published studies.
  - *Price & promotions*: what promotions add and cost, shelf-price elasticity and +5p in units and revenue.
- One expander at the bottom, "How reliable is this?": blind 12-week forecasts, the 20-model ladder, residual checks,
  every coefficient with its Newey-West p-value, and what we can and cannot claim.

**2 · Scenario simulator** (`views/simulate.py`)
- Opens on the recommended plan. Presets: current plan, recommended test, cut TV 20%, no promotions.
- Up front: horizon (13/26/52 weeks), TV, digital (Instagram + TikTok + influencers together), shelf price, promotions.
- Under "Advanced": gross margin, each digital channel separately, in-store, budget move between channels, single-week editor.
- Results: verdict, revenue / profit / budget cards, "What this means" (at most two lines), what each change does to revenue,
  week-by-week chart, save scenarios to compare, CSV download.
- Red warning when a plan holds a spend level the brand never held (13-week average more than 2% beyond the levels seen);
  within 2% it is shown as "at its edge" (the 13-week recommendation puts influencers 0.8% above). Yellow for the price range.

## Two sets of estimates (switch at the top right of the simulator)

Our digital elasticities are 2 to 7 times those in published studies (Sethuraman, Tellis & Briesch 2011), so every number exists twice:
- **Literature-adjusted** (default): the model re-estimated with each channel's long-term elasticity fixed at 0.24. Plan on this one.
- **Model**: elasticities as estimated; probably overestimated for digital.

The switch changes the numbers shown. The simulator's **result line is always decided with both sets** ("Profit increases with
both sets of estimates", "The two sets of estimates disagree", "Outside the historical range", ...), so it never depends on the
switch. The model results page always uses the literature-adjusted estimates.

## Significance

Every effect is tested (z-test, Newey-West standard errors). On the findings page this is stated in one line under the headline
cards and under the channel table; p-values are in the "How reliable is this?" table and in badge tooltips. Significance says an
effect exists, not that it pays: the "pays back" column is the payback test.

## Review checklist (Ketan, Paola)

1. `pip install -e . && python -m pytest -q -W ignore` shows 45 passed. (The matmul RuntimeWarnings seen on some Macs are harmless.)
2. `streamlit run app/dashboard.py`: the first screen answers "what should we do?" without scrolling on a laptop.
3. In the simulator, switch Literature-adjusted ↔ Model (top right): numbers change, the result line does not.
4. Simulator: press each preset; set horizon to 52 weeks on the recommended plan (expect "Outside the historical range");
   drag TV to −100% (expect a warning, never a green result); save two scenarios and compare.
5. Numbers agree across screens (budget share, forecast error 4.0%, price elasticity).
6. Wording: anything a manager would not understand, or any claim we cannot back? Comment on the PR.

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
3. Repository `heytuna10/Arla-Protein-UK-Mixed-Modelling`, branch `dashboard` until the pull request is merged, then `main`; main file path `app/dashboard.py`.
4. **Advanced settings** → Python version **3.12**. No secrets are needed.
5. Choose the app URL (for example `arla-protein-mmm`), press **Deploy**, and wait for the first build (a few minutes).
6. After the merge into `main`: in the app's **Settings**, switch the branch to `main` (or delete the app and deploy it again from `main`).

Things to know:

- The repository belongs to `heytuna10`, so that account deploys it (Streamlit Community Cloud needs admin rights on the repo). Alternatively, `heytuna10` can make a teammate an admin collaborator, or a teammate can deploy from their own fork.
- The app redeploys on every push to the chosen branch. Anyone with the link can open it; inputs are per visitor and nothing is stored.
- Free apps go to sleep after a period without visitors and take about half a minute to wake up. Open the link shortly before a presentation.

## Ideas and open points

See the entries "Dashboard starter" and "Dashboard, second round" in `docs/part2/LOG.md`.
