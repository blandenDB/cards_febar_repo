-- title: EVAL_PROTOCOL.md results (sections 6 and 7), table cards_eval_results
SELECT tier, n_test, top20_n, base_rate, model_top20_rate, baseline_top20_rate, model_no_macro_top20_rate, ratio_vs_baseline FROM c360_bank.cards.cards_eval_results ORDER BY tier;
SELECT DISTINCT pooled_model_top20_rate, pooled_baseline_top20_rate, pooled_ratio, tiers_at_or_above_baseline, auc_pooled, auc_pooled_no_macro,
  round(auc_pooled - auc_pooled_no_macro, 4) AS auc_gain_from_prices, claim_beats_vendor_style_list, claim_cost_of_living, mlflow_run_id, evaluated_at FROM c360_bank.cards.cards_eval_results;
-- title: Cohort growth claim (section 8, run 6): Y2 vs Y1 and Y3 vs Y2 both above 10%, at least 200 qualified offers each year
SELECT generation, market_type, mass_affluent, tier, n_y1, n_y2, n_y3, round(rate_y1,4) rate_y1, round(rate_y2,4) rate_y2, round(rate_y3,4) rate_y3,
  round(growth_train,3) growth_y2_vs_y1, round(growth_test,3) growth_y3_vs_y2 FROM c360_bank.cards.gold_cohort_growth WHERE growing_above_10pct ORDER BY tier, generation, market_type;
SELECT count(*) AS cohorts, count_if(least(n_y1, n_y2, n_y3) >= 200) AS cohorts_with_enough_volume, count_if(growing_above_10pct) AS growing_above_10pct FROM c360_bank.cards.gold_cohort_growth;
