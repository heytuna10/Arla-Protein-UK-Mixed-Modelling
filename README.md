# Arla Protein UK – Marketing Mix Model

DSBA term project (ESSEC × CentraleSupélec). A weekly marketing mix model for Arla Protein UK (156 weeks, Jan 2022 – Dec 2024): what each channel (TV, Instagram, TikTok, influencers, in-store promotion) contributes, what the next £ of each returns, and how to reallocate the budget. A Streamlit dashboard lets managers read the findings and simulate their own plans.

Data: `data/arla_protein_mmm_weekly.csv` (units, shelf price, revenue, promotion depth and weekly spend per channel). Variables are described in [docs/part2/BRIEF.md](docs/part2/BRIEF.md).

## Status

| part | what | who | status |
|---|---|---|---|
| 1 | Baseline model and data preparation (`notebooks/01_exploratory_analysis.ipynb`) | Ketan, Quentin | done |
| 2 | Model extension: final model, ROI with intervals, scenarios, critical review, interface for the dashboard | Jakob, Elvira | done |
| 3 | Scenario dashboard (Streamlit, `app/`) | Quentin, Ketan, Paola | built, in team review |
| 4 | Slides | team | in progress |
| 5 | Pitch video | team | in progress |

Deadline for slides and dashboard: 22 Dec 2026, 1pm CET.

## What we did

1. **Baseline (part 1).** Log-log regression with lagged sales, as in the course's FourTex example: elasticities, unit effects, contributions and ROI per channel.
2. **Model extension (part 2).** 20 candidate models, built one change at a time and kept only if fit, forecast error, residual checks and plausibility all improved. The final model (M14) is a regression on log sales with:
   - lagged sales (repeat purchase),
   - a separate carry-over (adstock) rate and diminishing-returns (Hill) curve per channel,
   - trend, two pairs of seasonality terms and a January effect,
   - shelf price and promotion depth as separate effects, plus the dip after a promotion.

   Standard errors are Newey-West (robust to autocorrelation); intervals come from 1,000 simulations of the coefficients. Forecast error on the last 26 weeks fell from 11.4% (part 1) to 4.2%. Blind 12-week forecasts, refitted on earlier weeks only at four starting points in 2024, are off by 4.0% on average, with 92% of weeks inside the 90% band.
3. **Dashboard (part 3).** Two pages built on the part 2 model (no model logic in the app):
   - *Model results*: the recommendation, three headline numbers, evidence on demand.
   - *Scenario simulator*: change TV, digital, price and promotions, and read a verdict on revenue and profit.

## Findings

All figures are for the next 13 weeks, per extra £ of spend, with the **literature-adjusted estimates** (each channel's long-term elasticity fixed at 0.24, the average of published studies). Every channel effect is statistically significant (p < 0.001); 14 of the 15 model terms are significant at 5%.

| channel | share of media spend | marginal ROI (literature-adjusted) | model estimates |
|---|---|---|---|
| TikTok | 12% | £14.3 | £27.9 |
| Influencers | 13% | £11.4 | £72.4 |
| Instagram | 15% | £10.8 | £32.8 |
| Point-of-sale (POS) | 20% | £7.3 | £5.2 |
| TV | 39% | £4.3 | £1.8 |

- **Ranking:** digital channels first, in-store promotion second, TV last. It did not change in any robustness check.
- **Recommendation:** the part 2 plan: TV −10%, Instagram, TikTok and influencers +10% each, total budget unchanged, run as a 13-week test against the model's forecast for the unchanged plan, then eight weeks back on the old plan. Expected with the literature-adjusted estimates: +4.4% revenue (about +£614k) and +£151k profit at an assumed 25% margin; with the model estimates about +29%. The direction holds with both sets of estimates; the test measures the size (13 weeks detect a change of about 3–6%). Decision rules: [results/part2/step9_critical_review.md](results/part2/step9_critical_review.md).
- **Price promotions buy volume, not revenue:** about +6.2% units but −3.7% revenue (−£5.2m over three years), including the lower sales in the week after. Every discount depth sells about half the extra units it needs to keep revenue flat.
- **Shelf price:** +1% price means about 0.8% fewer units once repeat purchase settles. A small rise probably adds revenue, but the shelf price changed only three times, always upwards, so test +5p with one retailer before deciding.
- **Caveat on size:** our digital effects (long-term elasticities of 0.5–1.7) are 2–7× the published average of 0.24 (Sethuraman, Tellis & Briesch 2011); TV and in-store are in line. We could not explain the gap away, so the dashboard uses the literature-adjusted estimates by default and the simulator result always checks both. Plan on the literature-adjusted ones.
- **Not in the data:** margin (an assumption you set in the dashboard), trade terms (revenue is at shelf price), competitor actions and distribution.

Full write-up: [results/part2/SUMMARY.md](results/part2/SUMMARY.md).

## Run it

Python ≥ 3.11 (built with 3.12).

```bash
git clone https://github.com/heytuna10/Arla-Protein-UK-Mixed-Modelling.git
cd Arla-Protein-UK-Mixed-Modelling
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt && pip install -e .
streamlit run app/dashboard.py                          # opens at http://localhost:8501
```

The fitted model (`models/arla_mmm_final.json`) and all result tables are committed, so nothing has to be trained to run the dashboard or read the results.

To rebuild the results from the data (about 5 minutes, mostly the first script):

```bash
python scripts/run_part2.py && python scripts/run_insights.py && python scripts/run_interface.py && python scripts/run_review.py
python scripts/run_dashboard_data.py                    # findings tables for the dashboard, about 10 seconds
```

## Deploy it

The dashboard runs on Streamlit Community Cloud with no extra setup: the cloud installs `requirements.txt`, reads
`.streamlit/config.toml` and uses the committed model file and data. The repository owner (`heytuna10`) deploys it at
https://share.streamlit.io with branch `dashboard` (then `main` after the merge), main file `app/dashboard.py` and
Python 3.12. Step by step: [app/README.md](app/README.md#deploy-on-streamlit-community-cloud).

## Test it

```bash
python -m pytest -q -W ignore                           # 45 tests, about 1–2 minutes
```

The tests cover the model package, the dashboard tables, and both dashboard pages run headless (verdicts, warnings, presets, saved scenarios, the view switch). On some Macs you may see `RuntimeWarning: ... encountered in matmul` messages; they come from the numerical library and are harmless (`-W ignore` hides them).

## Review the dashboard

Checklist for a reviewer (details in [app/README.md](app/README.md)):

1. Tests pass and `streamlit run app/dashboard.py` opens on "Model results". The first screen should answer "what should we do?" without scrolling.
2. In the simulator, switch **Literature-adjusted ↔ Model** (top right): the numbers change, the result line does not.
3. Simulator: press each preset; set the horizon to 52 weeks on the recommended plan (expect "Outside the historical range"); drag TV to −100% (expect a warning, never a green verdict); save two scenarios and compare them.
4. Do the numbers agree across screens, and with the part 1 and part 2 results?
5. Is any wording unclear to a non-technical manager, or any claim we cannot back up?

## Where to look

- Summary for the slides: [results/part2/SUMMARY.md](results/part2/SUMMARY.md)
- The model story with charts, runnable: [notebooks/02_model_extension.ipynb](notebooks/02_model_extension.ipynb)
- Model comparison (20 candidates): [results/part2/model_comparison.md](results/part2/model_comparison.md)
- Critical review (what we can claim, profit view, test design): [results/part2/step9_critical_review.md](results/part2/step9_critical_review.md); literature-sized effects: [results/part2/step9_anchored.md](results/part2/step9_anchored.md)
- Dashboard: [app/README.md](app/README.md) (pages, views, how it is built, deployment)
- Findings tables used by the dashboard: `results/part3/`
- Map of the code in `src/arla_mmm/`: [docs/part2/ARCHITECTURE.md](docs/part2/ARCHITECTURE.md)
- How the dashboard calls the model: [docs/part2/INTERFACE.md](docs/part2/INTERFACE.md)

## Repository layout

```
data/            the weekly dataset
app/             Streamlit dashboard (dashboard.py, ui.py, views/findings.py, views/simulate.py)
src/arla_mmm/    the model package (data, features, engine, candidates, contributions, evaluate, final,
                 insights, scenarios, review, interface, dashboard_data, figures, ...)
scripts/         run_*.py rebuild everything in results/
models/          the fitted final model (arla_mmm_final.json) that the dashboard loads
notebooks/       01 = part 1, 02 = part 2 story
results/         part2/ tables and slide figures, part3/ tables for the dashboard
docs/part2/      brief, log, interface description, code map
tests/           pytest
```

## Working in this repo

- Reusable logic lives in `src/arla_mmm/`; notebooks only call it and draw charts, and run top to bottom from a fresh kernel.
- Tables others need go in `results/`, charts for the slides in `results/part2/figures/`.
- Work on your own branch and merge through a pull request; never commit to `main` or to someone else's branch.
- Commit messages start with the part, in the imperative: `part3: add scenario export`.
