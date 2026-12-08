# Evaluation protocol

Written and committed on 2026-11-20, before any data was generated or any result produced. Any later change is added as a dated note at the end; original results are kept.

> **Current version (run 7), summarizing the dated notes at the end; nothing above them is edited.**
> - **Split:** 80% of customers (fixed hash) train on January 2022 to December 2025; the other 20% are tested on January to October 2026. Only qualified offers count.
> - **Features** use only what was known at the prior month-end, including months in a row of negative checking net flow; no age, generation, marital status or gender.
> - **Claim 1, beats the vendor-style list:** pooled top-20% acceptance at least 1.2x the baseline's and at least 3 of 4 tiers at or above it. Run 7: met (1.60x, 4 of 4).
> - **Claim 2, public price data:** pooled test AUC at least +0.01. Run 7: not met (-0.0026).
> - **Claim 2b, cash-flow strain (added after the run 7 result):** model test, AUC at least +0.01: not met (+0.0068); descriptive test, suburban middle class Gold acceptance at 3 months of strain at least 1.5x the 0-month rate in 2026: met (2.45x).
> - **Claim 3, cohort growth:** generation x geo designation x income band x tier; bar 5% a year from run 7 (set after the 10% result was seen; reason in the 2026-12-08 note): 2025 vs 2024 and January to October 2026 vs January to October 2025, at least 200 qualified offers per period. Run 7: 16 cohorts at 5%; 13 at the original 10%.
> - **Explanations:** at least 95% grounded, free of protected attributes and relevant. Run 7: 100%, 100%, 99.5%.
> - **Fairness monitor:** adverse impact ratio flagged below 0.8. Run 7: Boomers 0.22, Silent 0.23, Gen X 0.67 flagged.

## 1. Question

Do in-house acceptance scores pick card targets that accept more often than a vendor-style rule list, by tier, on customers and months the model never saw? Does public cost-of-living data add to that? Which cohorts are consistently growing above 10% a year?

## 2. Data split

- **Customers:** a fixed hash of `customer_id` assigns 80% to train and 20% to test.
- **Time:** campaign months 1 to 18 are the training period; months 19 to 24 are the test period.
- **Training set:** solicitations to train customers in months 1 to 18.
- **Test set:** solicitations to test customers in months 19 to 24. Nothing from the test set is used for training, tuning or feature design.
- Only qualified solicitations (customer met the tier rules on the solicitation date) count toward the measures, matching the metric definition.

## 3. Timing rule

Every feature for a solicitation uses only what was known the day before its solicitation date:
- balances and account counts up to the prior month end;
- public price data shifted by one month to allow for publication delay;
- no information from the response or anything after the solicitation date;
- the customer's own earlier solicitations and responses only if they happened before that date.

## 4. Fair lending rule

The model's features exclude age, generation, date of birth, marital status and gender. The feature list is printed in the evidence. These attributes are used only in the fairness monitor (section 8).

## 5. Baseline

**Vendor-style rule score:** for each tier, among qualified customers, the sum of standardized income, credit score and 6-month average deposit balance. Higher is targeted first. It follows the same timing rule.

## 6. Main measure and bar

- **Main measure:** acceptance rate among the top 20% of test-set qualified solicitations ranked by each method, per tier (Silver, Gold, Platinum, Cashback), and pooled across tiers.
- **Claim "in-house targets beat the vendor-style list" only if:** the pooled top-20% acceptance rate is at least 1.2 times the baseline's, and at least 3 of the 4 tiers are at or above 1.0 times the baseline.
- **Secondary (reported, no bar):** area under the ROC curve per offer; acceptance-rate lift by decile.

## 7. Cost-of-living claim

- Train the same model without the public price features.
- **Claim "cost-of-living data improves targeting" only if** the pooled test-set ROC AUC with price features is at least 0.01 higher than without.
- Otherwise the cost-of-living story is described as context only.

## 8. Cohort growth claim

- **Cohort (descriptive, not used for targeting):** generation x market type x mass affluent flag x tier.
- **Growth:** acceptance rate in one 6-month period divided by the rate in the same months a year earlier, minus 1.
- **Claim "cohort is consistently growing above 10% a year" only if** growth is above 10% for months 13 to 18 versus 1 to 6 (training period) and again for months 19 to 24 versus 7 to 12 (test period), with at least 200 qualified solicitations in each period.

## 9. Fairness monitor (reported, flagged)

For each age group and marital status, the share selected into the top 20% divided by the share of the most-selected group (adverse impact ratio). Any ratio below 0.8 is flagged in the evidence and the README. This is a monitor, not a pass bar.

## 10. Explanations (GenAI)

- A random sample of 200 generated explanations is scored by an LLM judge on: grounded (uses only the listed facts), no protected attributes mentioned, relevant to the offer.
- **Bar:** at least 95% on each check.
- Any rerun after a prompt fix is recorded with the reason; every run's result is kept.

## 11. No claim

A result below any bar means no claim for that question. The result is recorded in `evidence/` and stated as such in the README and deck. The bars in this file are not changed after results are seen; any change is a dated note below, and the original results stay.

## Change notes

### 2026-11-20: change before run 2 (run 1 results kept)

- **Run 1 result (kept):** cost-of-living claim not met (test ROC AUC 0.6044 with price features, 0.6053 without). Evidence: `evidence/10_eval_protocol_run1.txt`, `evidence/04_model_run1.txt`, `evidence/13_fairness_run1.txt`.
- **Change:** for run 2, calendar month of year is removed from the features of both models (with and without price data). Reason: the price series are region-wide, so in a 6-month test window month of year identifies each month as well as the prices do, and the comparison in section 7 cannot separate them.
- **Also changed before run 2:** the synthetic data's planted segments no longer use marital status (fair lending review); see `DATA_DESIGN.md`. The bars in sections 6 to 10 are unchanged.
- Any cost-of-living claim from run 2 is reported as a follow-up test added after run 1, next to the run 1 result.

### 2026-11-20: data change before run 3 (runs 1 and 2 kept)

- **Run 2 result (kept):** beats the vendor-style list (pooled 1.65x, 4 of 4 tiers); cost-of-living claim not met (test ROC AUC 0.5732 with price features, 0.5761 without); 8 cohorts meet the growth rule. Evidence: `evidence/*_run2.txt`.
- **Change:** 355 synthetic customers matching the Gold grocery segment are added (Greensboro 120, Winston-Salem 120, Apex 60, Holly Springs 55) so the segment is more visible in Genie and the app. Purpose is demo visibility, not the claims; the bars in sections 6 to 10 are unchanged.
- Run 3 results are reported as on revised data, next to runs 1 and 2.

### 2026-11-20: data change before run 4 (runs 1 to 3 kept)

- **Run 3 result (kept):** beats the vendor-style list (pooled 1.74x, 4 of 4 tiers); cost-of-living claim met (test ROC AUC 0.5866 vs 0.5728, +0.0138) after not being met in runs 1 and 2. The gap is within chance variation for a test set of about 3,800 qualified offers, so across runs the cost-of-living result is treated as inconclusive. Evidence: `evidence/*_run3.txt`.
- **Change:** 622 more Gold segment customers in Apex and 514 in Holly Springs (author's request, demo visibility); income for the Apex and Holly Springs boost set to $75,000 to $125,000 to match the mass affluent band for those suburbs. Bars unchanged.

### 2026-11-23: rule change before run 5 (runs 1 to 4 and the end-to-end rerun kept)

- **Result before the change (kept):** the end-to-end rerun of run 4's data gave the same results as run 4 (pooled 1.56x, 3 of 4 tiers; cost-of-living +0.0136; judge 99.5% / 100% / 100%). Evidence: `evidence/*_final_before_715.txt`, `evidence/11_genai_judge_run6.txt`.
- **Change:** the Platinum card's minimum credit score is lowered from 750 to 715 (author's request, a product rule). This changes which customers qualify for Platinum and the Platinum balance transfer segment, so the data is regenerated and every stage rerun. Bars unchanged.
- Run 5 results are reported next to runs 1 to 4.

### 2026-11-23: design and protocol change before run 6 (runs 1 to 5 kept)

- **Run 5 result (kept):** beats the vendor-style list 2.47x, 4 of 4 tiers; cost-of-living not met (-0.0018); 1 cohort met the growth rule. Evidence: `evidence/*` as committed at the run 5 commit.
- **Data and campaign design changes (author's choices):** the campaign window is extended to 36 months (November 2023 to October 2026) in 12 quarterly drives; customers receive 1 to 4 offers (mean 2), at most one per drive, none after accepting a card; a repeat offer of a declined tier converts at 70% (not applied to the featured segment rules); the featured Gold and Platinum segments rise across three years; a new gasoline rule for Cashback offers (see `DATA_DESIGN.md`). Bug fixed: offers and balances no longer occur before a customer joined the bank (in runs 1 to 5, about 17,400 customers who joined after November 2024 could receive offers or balances before joining).
- **Protocol changes:**
  - Section 2 (split): train = 80% of customers (same hash) in months 1 to 24 (years 1 and 2); test = the other 20% in months 25 to 36 (year 3).
  - Section 3 (timing): the customer's earlier offers (count, and count for the same card) are features; they are known at the time of each offer.
  - Section 8 (cohort growth): periods are campaign years. Growing above 10% a year = year 2 vs year 1 above 10% (training) and year 3 vs year 2 above 10% (test), at least 200 qualified offers in each year. Results by quarterly drive are reported, not claimed.
  - All bars (sections 6, 7, 9, 10) are unchanged.
- Run 6 results are reported next to runs 1 to 5.

### 2026-12-07: data and protocol change before run 7 (runs 1 to 6 kept)

- **Run 6 result (kept):** as committed at the run 6 commit (`evidence/*` at de13313).
- **Data and campaign design changes (author's choices, see `DATA_DESIGN.md`):** the source is the updated synthetic profile and monthly deposit history (381,230 customers, January 2021 to October 2026), with no added or adjusted customers. The campaign window is January 2021 to October 2026 (70 months) in 24 calendar-quarter drives, one offer per drive until a card is accepted. Card rules: no deposit minimum for any card; Gold minimum credit score 675 (was 700); Silver and Cashback 600 (were 650). Baseline acceptance about 3% (Platinum 3% to 4%); the earlier featured segments and the gasoline rule are removed; one planted cost-of-living cohort is added (Millennial and Gen X, medium and high income, Prime and Near Prime, outside Urban Core), whose Gold groceries acceptance rises with months of negative checking net flow, peaking at 3 months, and is higher for recent movers.
- **Protocol changes:**
  - Section 2 (split): train = 80% of customers (same hash) in campaign months 1 to 60 (2021 to 2025); test = the other 20% in months 61 to 70 (January to October 2026).
  - Section 3 (timing): new features, all known at the prior month-end: months in a row of negative checking net flow, last month's checking net flow, and geo designation. Years at residence is floored at 0.
  - Section 5 (baseline): unchanged; the 6-month average balance now includes CDs.
  - Section 8 (cohort growth): cohort = generation x geo designation x income band x tier. Growing above 10% a year = 2025 vs 2024 above 10% (training) and January to October 2026 vs January to October 2025 above 10% (test), at least 200 qualified offers in each of the four periods.
  - Generation bands follow the source profile (age on 2026-10-31: Gen Z under 30, Millennial 30 to 46, Gen X 47 to 60, Boomer 61 to 68, Silent 69 and over).
  - All bars (sections 6, 7, 9, 10) are unchanged.
- Run 7 results are reported next to runs 1 to 6.
- **Amended 2026-12-07, before any run 7 result was recorded:** offers start in January 2022 instead of January 2021; 2021 stays in the balance history only, so every offer has a full count of months of negative net flow. The window is January 2022 to October 2026 (58 months, 20 calendar-quarter drives). Section 2: train = months 1 to 48 (2022 to 2025), test = months 49 to 58 (January to October 2026). Section 8 is unchanged (2025 vs 2024; January to October 2026 vs January to October 2025). A first run 7 attempt on the January 2021 window was cancelled before evaluation results were read.

### 2026-12-07: follow-up tests added after the run 7 results (run 7 results kept)

- **Run 7 result (kept):** beats the vendor-style list (pooled 1.60x, 4 of 4 tiers); cost-of-living price claim not met (test ROC AUC 0.5532 with price features, 0.5558 without, -0.0026); 13 of 182 cohorts with enough volume meet the 10% growth rule. Evidence: `evidence/archive/10_eval_protocol_run7_initial.txt`.
- **Follow-up 1, cohort growth at 5% (author's choice, added after the result):** with acceptance now around a 3% baseline, a 5% yearly growth bar is also reported: 2025 vs 2024 above 5% and January to October 2026 vs January to October 2025 above 5%, at least 200 qualified offers in each period. The 10% result is still reported next to it.
- **Follow-up 2, cash-flow strain claim (author's choice, added after the result; replaces the price claim as the headline cost-of-living test, and the price result stays reported):**
  - **Model test:** train the same model without the two cash-flow features (months in a row of negative checking net flow, last month's checking net flow). Claim "cash-flow strain improves targeting" only if the pooled test-set ROC AUC with them is at least 0.01 higher than without (the section 7 bar).
  - **Descriptive test:** for Millennials and Gen X, medium and high income, in Suburban, Urban/Suburban and Small City markets, qualified Gold groceries acceptance in the test period (January to October 2026) at 3 months of strain is at least 1.5 times the rate at 0 months, with at least 200 qualified offers in each group. Claim "middle and upper middle class suburban households show financial stress that tracks consecutive months of negative checking net flow" only if met. This pattern is planted in the synthetic data (`DATA_DESIGN.md` section 5); the test shows it reaches the governed tables, not that it was discovered.
- Both follow-ups are labelled in the README, deck and evidence as added after the run 7 result.

### 2026-12-08: cohort growth bar set to 5% from run 7 (after the run 7 result; the 10% result is kept)

- **Change (author's decision):** the section 8 bar becomes 5% a year (from 10%), for run 7 onward, with the same periods and the 200-offer volume rule.
- **Reason:** run 7 rebuilt the data and the model: about twice the customers, monthly deposit history and cash-flow inputs, a 58-month window, and a baseline acceptance about half of earlier runs (about 3% instead of about 6%). At a 3% base, 10% relative growth is 0.3 points a year, which earlier runs' bar was not calibrated for.
- **Timing, stated plainly:** this bar was set after the run 7 result under 10% was seen (13 cohorts). Both counts are reported: 16 cohorts at 5%, 13 at 10% (`evidence/10_eval_protocol.txt`). The planted suburban cohort does not meet either bar, because its rise follows months of cash-flow strain more than the calendar; that pattern is tested by claim 2b.

### 2026-12-08: run 7b, source data refreshed before any run 7b result (run 7 results kept)

- **Change (author's decision, data only):** the authored synthetic source was regenerated and re-exported (`source/profile_20261208`): population reweighted toward the suburbs (Suburban 19% to 30% of customers, Urban Core 24% to 20%), and for Millennials, medium income, Prime in Urban/Suburban, Small City, Exurban and Suburban, part of the 3-month negative checking runs move from May-July to August-October (25% of the group in 2022 rising to 33% in 2026) and November-January (15% rising to 22%), with a 1 or 2-month refund shortfall after April for 60% of the moved customers (`DATA_DESIGN.md`).
- **Card rules (author's decision, added the same day before any run 7b claim result; only the generator's offer counts had been seen):** Silver credit score 600+, income $40,000 to $60,000; Gold credit score 650+ (was 675), income $50,000 to $750,000; Platinum 715+, income $150,000 and up (was $125,000); Cashback 600+, income $50,000 to $79,999. Qualification in the generator and the pipeline uses these ranges.
- **Unchanged:** split, features, claims, bars and periods, exactly as in the current-version summary at the top. This note is written before any run 7b claim result.
- **Kept:** the run 7 evidence is in `evidence/archive/*_run7a.txt`.
