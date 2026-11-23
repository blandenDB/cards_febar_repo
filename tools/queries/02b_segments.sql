-- title: Featured segments, gasoline rule and generations: qualified acceptance by campaign year (pipeline tables)
WITH f AS (
  SELECT g.*, (g.generation IN ('millennial','gen_x') AND g.city IN ('Cary','Raleigh','Charlotte','Greenville','Durham','Wilmington','Charleston')
      AND g.card_product = 'Platinum' AND g.qualified AND g.monthly_household_pmt > 1400) AS plat_seg,
    (g.own_rent_home = 'own' AND g.residence_year >= 2020 AND g.age_at_solicitation BETWEEN 30 AND 50 AND g.annual_income BETWEEN 50000 AND 125000
      AND g.credit_score >= 700 AND g.monthly_household_pmt > 1000 AND g.city IN ('Apex','Holly Springs','Greensboro','Winston-Salem')
      AND g.offer_code = 'GLD_GROC5' AND g.qualified) AS gold_seg,
    (g.generation IN ('millennial','gen_x') AND NOT g.mass_affluent AND g.market_type IN ('suburban','exurban','suburban_style_metro','fast_growing_mid_size')
      AND g.offer_code = 'CB_ALL3' AND g.qualified) AS gas_seg
  FROM c360_bank.cards.gold_features g
),
r AS (
  SELECT 'Platinum 0% balance transfer segment' segment, * FROM f WHERE plat_seg AND offer_code = 'PLT_BT12' UNION ALL
  SELECT 'Same segment, travel and entertainment', * FROM f WHERE plat_seg AND offer_code = 'PLT_TE5' UNION ALL
  SELECT 'Gold grocery segment', * FROM f WHERE gold_seg UNION ALL
  SELECT concat('Generation: ', generation), * FROM f WHERE qualified UNION ALL
  SELECT 'All qualified offers', * FROM f WHERE qualified
)
SELECT segment, count(*) n,
  round(avg(CASE WHEN campaign_year = 1 THEN CAST(accepted AS INT) END), 4) y1,
  round(avg(CASE WHEN campaign_year = 2 THEN CAST(accepted AS INT) END), 4) y2,
  round(avg(CASE WHEN campaign_year = 3 THEN CAST(accepted AS INT) END), 4) y3
FROM r GROUP BY segment ORDER BY segment;
-- title: Gasoline rule: Cashback acceptance for non mass affluent Millennials and Gen X in suburban, exurban, suburban-style metro and fast-growing mid-size markets, by previous month's gasoline price
SELECT CASE WHEN gasoline_usd_per_gallon <= 3.00 THEN '1: <= $3.00' WHEN gasoline_usd_per_gallon <= 3.25 THEN '2: $3.00 to $3.25' ELSE '3: > $3.25' END AS gas_band,
  count(*) n, round(avg(CAST(accepted AS INT)), 4) acceptance
FROM c360_bank.cards.gold_features
WHERE generation IN ('millennial','gen_x') AND NOT mass_affluent AND market_type IN ('suburban','exurban','suburban_style_metro','fast_growing_mid_size')
  AND offer_code = 'CB_ALL3' AND qualified
GROUP BY 1 ORDER BY 1;
-- title: Offers per customer and repeat offers
SELECT prior_offers + 1 AS offer_number, count(*) offers, round(avg(CAST(accepted AS INT)), 4) acceptance FROM c360_bank.cards.gold_features GROUP BY 1 ORDER BY 1;
