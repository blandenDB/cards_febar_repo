# Credit card adoption by tier: Arkterus Bank (FE Bar prototype)

[YOUR WORDS] One paragraph: the problem, who it is for and what changes. (Draft: Arkterus Bank pays an outside vendor to choose its credit card campaign targets and can only report new cards by city after the fact. This prototype finds, in-house and every morning, which customer cohorts are adopting which card tier, picks the next campaign's targets with reasons, and lets the campaign team review them before offers go out.)

All customer data is synthetic. Public price data comes from BLS (CPI, South region), EIA (Lower Atlantic gasoline) and FHFA (metro house price index). No real customers, names or contact details are used anywhere.

## The journey (one connected flow)

| Stage | What it does here | Evidence |
|---|---|---|
| Lakeflow | Lands the daily customer system (ecif) and campaign system (crm) files and the public price data; joins the two systems through a customer key cross-reference; quarantines bad rows, drops duplicates from a resent file, picks up a late file | `evidence/01_data_generation.txt`, `evidence/02_pipeline.txt` |
| Unity Catalog | Personas from an entitlement table (D&A analyst, campaign team by region, CDO totals only); masks on address and SSN tokens; region row filters; PII and protected-attribute tags; the model reads a view without age, generation, marital status or gender | `evidence/03_governance.txt`, `evidence/12_access_test.txt` |
| ML and GenAI | One acceptance model per offer (MLflow, Unity Catalog model `cards_acceptance_model`), judged against a vendor-style rule baseline; plain-English explanations with `ai_query`; an LLM judge; a fairness monitor | `evidence/04_model.txt`, `evidence/05_explanations.txt`, `evidence/10_eval_protocol.txt`, `evidence/11_genai_judge.txt`, `evidence/13_fairness.txt` |
| Lakebase | Serves the next campaign's target list and stores the campaign team's accept or exclude decisions (Postgres views and row-level security by region); decisions copied back to Unity Catalog nightly | `evidence/06_lakebase.txt`, `evidence/09_review_loop.txt` |
| Genie | CDO and analyst questions on new cards and penetration by city, tier and cohort, growing cohorts, price trends and review outcomes; 10 benchmark questions | `evidence/07_genie.txt` |
| App | Streamlit app `cards-campaigns`: new cards by city, growing cohorts, target review with an age-group fairness check, target detail | `evidence/08_app.txt`, `evidence/09_review_loop.txt` |

One job, `cards_daily`, runs all 12 tasks in order after the 12:01 am file drop (19 minutes end to end) (schedule 12:30 am America/New_York, paused outside evidence runs): `evidence/00_setup.txt`.

## Results (judged by `EVAL_PROTOCOL.md`, committed before any data or results)

Run 6 is the current design: 36 months (November 2023 to October 2026) in 12 quarterly drives, 1 to 4 offers per customer, the model trained on years 1 and 2 and tested on year 3 for customers it never saw. Runs 1 to 5 used a 24-month window with one offer per customer; all are kept.

| Question | Run 6 | Across runs | Verdict |
|---|---|---|---|
| Do in-house targets beat a vendor-style rule list? (bar 1.2x, 3 of 4 tiers) | 1.79x, all four tiers (top 20%: 10.3% vs 5.7%) | 1.56x to 2.47x in all six runs | Met in every run |
| Does public cost-of-living data improve targeting? (bar +0.01 ROC AUC) | -0.0025 | Met in 2 of 6 runs | Not shown. The gasoline effect is clear for its segment (below), but too small a share of offers to move the overall score |
| Which cohorts grow above 10% a year in both year 2 vs year 1 and year 3 vs year 2? | 6 cohorts, 5 of them mass affluent Millennials and Gen X (for example suburban Millennials on Gold: 11.0%, 13.0%, 18.2%) | Run 5 had 1 on the 24-month design | Met |
| Are the explanations grounded, free of protected attributes and relevant? (bar 95% each) | Met (every judge run kept) | Met since the fourth judge run | Met |
| Fairness monitor (adverse impact ratio, flag below 0.8) | Silent 0.08, Boomers 0.21, widowed 0.56, Gen Z 0.63, Gen X 0.72 | Similar in every run | Flagged and shown on the review screen; not adjusted by age |

What the data shows directly (pipeline and Genie, not a model claim): Cashback acceptance for non mass affluent Millennials and Gen X in suburban, exurban, suburban-style metro and fast-growing mid-size markets is 5.6% when the previous month's gasoline price was $3.00 or less, 13.7% at $3.00 to $3.25 and 23.1% above $3.25 (`evidence/02_pipeline.txt`, `evidence/07_genie.txt`).

Every run and every change is kept: `evidence/*_run1..4.txt`, `evidence/*_final_before_715.txt`, the dated change notes in `EVAL_PROTOCOL.md`, git history and `BUILD_LOG.md`.

## Data

How the synthetic dataset is built is in `DATA_DESIGN.md`: an authored synthetic customer profile (175,885 customers in North Carolina and South Carolina) plus 6,250 added and about 80 adjusted synthetic customers, all flagged in the data (`record_origin`), with the planted adoption patterns and data problems the pipeline must handle.

## How to run

Prerequisites: Databricks CLI, a workspace with Unity Catalog, serverless compute, Lakebase and Databricks Apps, and a CLI profile.

```
databricks bundle validate --profile <profile>
databricks bundle deploy --profile <profile>
databricks bundle run cards_setup --profile <profile>      # one time: generate the source files
databricks bundle run cards_pipeline --full-refresh-all --profile <profile>
databricks bundle run cards_daily --profile <profile>       # land files, govern, train, explain, judge, serve
databricks bundle run cards_app --profile <profile>
```

The generator reads an authored synthetic profile file from the `seed` volume (`seed/source/customer_profile.csv`) and the public price CSVs in `data/public/` (download script: `tools/download_public_data.py`). The access test (`tools/access_test.py`), app test (`tools/test_app.py`) and Genie evidence (`tools/genie_evidence.py`) run from a laptop with the CLI profile.

## Limits

[YOUR WORDS] What this prototype does not prove. (Draft: synthetic data with planted patterns, so the results show the platform can detect and act on such patterns, not that they exist in a real bank; customer profile attributes are a single snapshot; public price indexes are regional, so city differences come only from house prices; the cost-of-living test pools all offers, so effects confined to one segment barely move it; no credit decisioning, pricing or real campaign sending; no comparison with a real vendor's list.)

## Repository

`FEBAR_CONTEXT.md` (rules), `USE_CASE.md`, `BUILD_PLAN.md`, `EVAL_PROTOCOL.md`, `DATA_DESIGN.md`, `DECISIONS.md`, `BUILD_LOG.md`, `databricks.yml`, `resources/`, `src/` (data, pipeline, governance, ai, serve, genie, app), `tools/`, `evidence/`.
