-- title: EVAL_PROTOCOL.md results (sections 6 and 7), table cards_eval_results
SELECT tier, n_test, top20_n, base_rate, model_top20_rate, baseline_top20_rate, model_no_macro_top20_rate, ratio_vs_baseline FROM c360_bank.cards.cards_eval_results ORDER BY tier;
SELECT DISTINCT pooled_model_top20_rate, pooled_baseline_top20_rate, pooled_ratio, tiers_at_or_above_baseline, auc_pooled, auc_pooled_no_macro,
  round(auc_pooled - auc_pooled_no_macro, 4) AS auc_gain_from_prices, claim_beats_vendor_style_list, claim_cost_of_living, mlflow_run_id, evaluated_at FROM c360_bank.cards.cards_eval_results;
-- title: Cohort growth claim (section 8, run 7): 2025 vs 2024 and Jan-Oct 2026 vs Jan-Oct 2025 both above 10%, at least 200 qualified offers in each period
SELECT generation, geo_designation, income_band, tier, n_2024, n_2025, n_2025_jan_oct, n_2026, round(rate_2024,4) rate_2024, round(rate_2025,4) rate_2025,
  round(rate_2025_jan_oct,4) rate_2025_jan_oct, round(rate_2026,4) rate_2026, round(growth_train,3) growth_2025_vs_2024, round(growth_test,3) growth_2026_vs_2025_jan_oct
FROM c360_bank.cards.gold_cohort_growth WHERE growing_above_10pct ORDER BY tier, generation, geo_designation, income_band;
SELECT count(*) AS cohorts, count_if(least(n_2024, n_2025, n_2025_jan_oct, n_2026) >= 200) AS cohorts_with_enough_volume, count_if(growing_above_10pct) AS growing_above_10pct FROM c360_bank.cards.gold_cohort_growth;
-- title: Follow-up 1 (added after the run 7 result): cohorts growing above 5% a year (same periods and volume rule)
SELECT generation, geo_designation, income_band, tier, n_2024, n_2025, n_2025_jan_oct, n_2026, round(rate_2024,4) rate_2024, round(rate_2025,4) rate_2025,
  round(rate_2025_jan_oct,4) rate_2025_jan_oct, round(rate_2026,4) rate_2026, round(growth_train,3) growth_2025_vs_2024, round(growth_test,3) growth_2026_vs_2025_jan_oct
FROM c360_bank.cards.gold_cohort_growth WHERE growing_above_5pct ORDER BY tier, generation, geo_designation, income_band;
SELECT count_if(growing_above_10pct) AS growing_above_10pct, count_if(growing_above_5pct) AS growing_above_5pct FROM c360_bank.cards.gold_cohort_growth;
-- title: Follow-up 2a (added after the run 7 result): cash-flow strain model test, pooled test AUC with and without the two cash-flow features (bar +0.01)
SELECT DISTINCT auc_pooled, auc_pooled_no_cash_flow, round(auc_pooled - auc_pooled_no_cash_flow, 4) AS auc_gain_from_cash_flow, claim_cash_flow_strain FROM c360_bank.cards.cards_eval_results;
-- title: Follow-up 2b (added after the run 7 result): suburban middle class, Gold groceries, January to October 2026, 3 months vs 0 months of strain (bar 1.5x, at least 200 offers each)
WITH r AS (
  SELECT sum(CASE WHEN cash_flow_strain_months = '3' THEN qualified_targeted END) AS n_3m, sum(CASE WHEN cash_flow_strain_months = '3' THEN new_cards END) AS acc_3m,
         sum(CASE WHEN cash_flow_strain_months = '0' THEN qualified_targeted END) AS n_0m, sum(CASE WHEN cash_flow_strain_months = '0' THEN new_cards END) AS acc_0m
  FROM c360_bank.cards.gold_cash_flow_strain WHERE segment = 'suburban_middle_class' AND offer_code = 'GLD_GROC5' AND year = 2026
)
SELECT n_3m, round(acc_3m / n_3m, 4) AS rate_3m, n_0m, round(acc_0m / n_0m, 4) AS rate_0m, round((acc_3m / n_3m) / (acc_0m / n_0m), 3) AS ratio_3m_vs_0m,
  ((acc_3m / n_3m) / (acc_0m / n_0m) >= 1.5 AND least(n_3m, n_0m) >= 200) AS claim_met FROM r;
-- title: Suburban middle class versus everyone else: Gold groceries acceptance by year and months of strain
SELECT segment, year, cash_flow_strain_months, sum(qualified_targeted) n, round(sum(new_cards) / sum(qualified_targeted), 4) acceptance
FROM c360_bank.cards.gold_cash_flow_strain WHERE offer_code = 'GLD_GROC5' GROUP BY ALL ORDER BY 1, 2, 3;
