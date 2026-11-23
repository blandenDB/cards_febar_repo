"""Generate the synthetic Arkterus Bank source files (rules in DATA_DESIGN.md).

Reads the authored synthetic customer profile and public price CSVs from the seed
volume, and writes the source-system files (ecif, crm, macro) to the raw volume,
plus generator ground truth to the seed volume. Deterministic for a given --seed.

Run as a serverless Python file task, or locally with --seed_dir/--raw_dir paths.
"""
import argparse
import json
import shutil
import uuid
from pathlib import Path

import numpy as np
import pandas as pd

AS_OF = pd.Timestamp("2026-11-01")          # extract date
WINDOW = pd.period_range("2023-11", "2026-10", freq="M")   # 36 campaign months = 12 quarterly drives (run 6)
BAL_MONTHS = pd.period_range("2023-05", "2026-10", freq="M")  # 6 months before the window onward
N_DRIVES = 12  # drive d covers window months 3d..3d+2 (Nov-Jan, Feb-Apr, May-Jul, Aug-Oct)

TIERS = {  # min score, min income, min 6-month average deposit
    "Silver": (650, 40_000, 1_000),
    "Gold": (700, 50_000, 2_500),
    "Platinum": (715, 125_000, 5_000),  # lowered from 750 before run 5
    "Cashback": (650, 50_000, 0),
}
RANK = {"Silver": 0, "Cashback": 1, "Gold": 2, "Platinum": 3}
OFFERS = {  # offer_code: (card, description, campaign_code)
    "SIL_BT6": ("Silver", "0% balance transfer for 6 months", "CMP-SIL-BT6"),
    "GLD_GROC5": ("Gold", "5% cashback on groceries for 12 months", "CMP-GLD-GROC5"),
    "PLT_BT12": ("Platinum", "0% balance transfer for 12 months", "CMP-PLT-BT12"),
    "PLT_TE5": ("Platinum", "5% cashback on travel and entertainment", "CMP-PLT-TE5"),
    "CB_ALL3": ("Cashback", "3% cashback on all purchases for 6 months", "CMP-CB-ALL3"),
}
MARKET = {
    "Raleigh": "urban_core", "Durham": "urban_core", "Charlotte": "urban_core", "Columbia": "urban_core",
    "Wilmington": "urban_core", "Charleston": "urban_core",
    "Cary": "suburban", "Apex": "suburban", "Holly Springs": "suburban", "Chapel Hill": "suburban",
    "Greensboro": "suburban_style_metro", "Winston-Salem": "suburban_style_metro",
    "Mebane": "exurban", "Burlington": "exurban", "Salisbury": "exurban",
    "Greenville": "fast_growing_mid_size", "Florence": "highway_corridor",
    "Myrtle Beach": "coastal_resort", "Hilton Head Island": "coastal_resort", "Pawleys Island": "coastal_resort",
    "Asheville": "mountain_tourism",
}
LOW_COST = {"Columbia", "Greensboro", "Winston-Salem", "Mebane", "Burlington", "Salisbury", "Greenville", "Florence"}
METRO = {  # city -> FHFA metro area name in fhfa_hpi_metros.csv
    "Raleigh": "Raleigh-Cary", "Cary": "Raleigh-Cary", "Apex": "Raleigh-Cary", "Holly Springs": "Raleigh-Cary",
    "Durham": "Durham-Chapel Hill", "Chapel Hill": "Durham-Chapel Hill", "Mebane": "Burlington",
    "Charlotte": "Charlotte-Concord-Gastonia", "Salisbury": "Charlotte-Concord-Gastonia",
    "Greensboro": "Greensboro-High Point", "Winston-Salem": "Winston-Salem", "Burlington": "Burlington",
    "Wilmington": "Wilmington", "Charleston": "Charleston-North Charleston", "Columbia": "Columbia",
    "Greenville": "Greenville-Anderson", "Myrtle Beach": "Myrtle Beach-Conway-North Myrtle Beach",
    "Pawleys Island": "Myrtle Beach-Conway-North Myrtle Beach", "Asheville": "Asheville", "Florence": "Florence",
    "Hilton Head Island": "Hilton Head Island-Bluffton-Port Royal",
}
PLAT_BT_CITIES = ["Cary", "Raleigh", "Charlotte", "Greenville", "Durham", "Wilmington", "Charleston"]
GOLD_CITIES = ["Apex", "Holly Springs", "Greensboro", "Winston-Salem"]
SILVER_CITIES = ["Charleston", "Wilmington", "Myrtle Beach"]
CUSTOMER_COLS = ["customer_id", "date_of_birth", "city", "state", "zip_code", "country", "gender", "marital_status",
                 "employment_status", "own_rent_home", "residency_duration_yrs", "residence_year", "annual_income",
                 "monthly_household_pmt", "credit_score", "customer_since", "preferred_channel", "consent_email",
                 "consent_sms", "consent_push", "source_system", "is_residency_imputed"]


def generation(dob):
    """Generation by age at AS_OF, using the source table's bands: 18-28, 29-45, 46-58, 59-68, 69+."""
    age = ((AS_OF - pd.to_datetime(dob)).dt.days // 365).values
    return np.select([age <= 28, age <= 45, age <= 58, age <= 68], ["gen_z", "millennial", "gen_x", "boomer"], "silent")


def new_ids(rng, n):
    return [str(uuid.UUID(bytes=rng.bytes(16), version=4)) for _ in range(n)]


def added(rng, n, group, city, state, zips, age, income, score, marital, own, pmt, residence, employment=None):
    """Build n added synthetic customers. Range args are (low, high); categorical args are (values, probs)."""
    ages = rng.integers(age[0], age[1] + 1, n)
    dob = [AS_OF - pd.DateOffset(years=int(a)) - pd.Timedelta(days=int(d)) for a, d in zip(ages, rng.integers(0, 365, n))]
    res = rng.integers(residence[0], residence[1] + 1, n)
    emp_vals, emp_probs = employment or (["employed", "self_employed"], [0.8, 0.2])
    df = pd.DataFrame({
        "customer_id": new_ids(rng, n),
        "date_of_birth": pd.to_datetime(dob).date,
        "city": city,
        "state": state,
        "zip_code": rng.choice(zips, n),
        "country": "USA",
        "gender": rng.choice(["M", "F"], n, p=[0.52, 0.48]),
        "marital_status": rng.choice(marital[0], n, p=marital[1]),
        "employment_status": rng.choice(emp_vals, n, p=emp_probs),
        "own_rent_home": rng.choice(own[0], n, p=own[1]),
        "residence_year": res,
        "annual_income": rng.integers(income[0], income[1] + 1, n),
        "monthly_household_pmt": np.round(pmt(n, res) if callable(pmt) else rng.uniform(pmt[0], pmt[1], n), 2),
        "credit_score": rng.integers(score[0], score[1] + 1, n),
        "preferred_channel": rng.choice(["mobile", "online", "branch", "phone"], n, p=[0.48, 0.30, 0.18, 0.04]),
        "consent_email": rng.random(n) < 0.8, "consent_sms": rng.random(n) < 0.6, "consent_push": rng.random(n) < 0.7,
        "source_system": "ecif", "is_residency_imputed": False,
    })
    df["residency_duration_yrs"] = 2025 - df["residence_year"]
    since = rng.integers(pd.Timestamp("2008-01-01").value // 86_400_000_000_000, pd.Timestamp("2023-04-30").value // 86_400_000_000_000, n)
    df["customer_since"] = pd.to_datetime(since, unit="D").date
    df["record_origin"], df["origin_group"] = "added_synthetic", group
    return df


def load_prices(seed_dir):
    bls = pd.read_csv(seed_dir / "public" / "bls_cpi_south.csv", parse_dates=["month"])
    hpi = pd.read_csv(seed_dir / "public" / "fhfa_hpi_metros.csv", parse_dates=["month"])
    cpi = bls.pivot_table(index="month", columns="series", values="value").sort_index()
    cpi = cpi.reindex(pd.date_range(cpi.index.min(), cpi.index.max(), freq="MS")).interpolate()  # Oct 2025 not published
    # cost-of-living pressure: trailing 3-month % change of food at home and gasoline, known with a one-month lag
    chg = (cpi[["food_at_home", "gasoline"]].pct_change(3)).mean(axis=1).shift(1)
    w = chg.loc[str(WINDOW[0]): str(WINDOW[-1])]
    z = ((w - w.mean()) / w.std()).clip(-2.5, 2.5)
    macro_z = {pd.Period(m, "M"): v for m, v in z.items()}
    g = hpi.pivot_table(index="month", columns="area", values="value").sort_index()
    growth = g.loc["2025-10-01"] / g.loc["2021-01-01"] - 1
    e = pd.read_csv(seed_dir / "public" / "eia_gasoline_lower_atlantic.csv", parse_dates=["month"])
    gas = {pd.Period(m, "M"): v for m, v in zip(e.month, e.value)}
    return macro_z, growth, gas


def main(a):
    rng = np.random.default_rng(a.seed)
    seed_dir, raw_dir, truth_dir = Path(a.seed_dir), Path(a.raw_dir), Path(a.seed_dir) / "ground_truth"
    src = pd.read_csv(seed_dir / "source" / "customer_profile.csv", dtype={"zip_code": str})
    src["record_origin"], src["origin_group"] = "source", "source"
    zips = src.groupby("city")["zip_code"].agg(lambda s: sorted(set(s))).to_dict()
    summary = {"source_customers": len(src)}

    # Adjusted: Winston-Salem homeowners who moved in 0-5 years ago, 30-50, $50k-$125k, score <= 700 -> 45% raised (DATA_DESIGN 1)
    m = ((src.city == "Winston-salem") & src.residency_duration_yrs.between(0, 5) & (src.own_rent_home == "own")
         & src.age.between(30, 50) & src.annual_income.between(50_000, 125_000) & (src.credit_score <= 700))
    pick = src[m].sample(frac=0.45, random_state=a.seed).index
    src.loc[pick, "credit_score"] = rng.integers(701, 761, len(pick))
    yr = src.loc[pick, "residence_year"].clip(2016, 2025)
    src.loc[pick, "monthly_household_pmt"] = np.round(1000 + (yr - 2016) / 9 * 400 + rng.uniform(0, 100, len(pick)), 2)
    src.loc[pick, ["record_origin", "origin_group"]] = ["adjusted", "ws_gold_uplift"]
    summary["adjusted_winston_salem"] = int(len(pick))

    # Added customers (DATA_DESIGN 1)
    mill_genx = (30, 58)
    gso_med = {2021: 1250, 2022: 1588, 2023: 1996, 2024: 2035, 2025: 2185}
    def gso_pmt(n, res):
        return np.array([gso_med[int(r)] for r in res]) * rng.uniform(0.8, 1.2, n)
    groups = []
    for city, n in (("Raleigh", 650), ("Charlotte", 1020), ("Durham", 489)):
        groups.append(added(rng, n, "platinum_bt", city, "NC", zips[city], mill_genx, (125_000, 300_000), (750, 850),
                            (["married", "single", "divorced"], [0.55, 0.35, 0.10]), (["own", "rent"], [0.6, 0.4]),
                            (1450, 3500), (2015, 2025)))
    n_fit = 300
    groups.append(added(rng, n_fit, "greensboro_homeowner_gold_fit", "Greensboro", "NC", zips["Greensboro"], (30, 50),
                        (50_000, 125_000), (700, 800), (["married", "single", "divorced", "widowed"], [0.55, 0.30, 0.12, 0.03]), (["own"], [1.0]), gso_pmt, (2021, 2025)))
    groups.append(added(rng, 1000 - n_fit, "greensboro_homeowner_mixed", "Greensboro", "NC", zips["Greensboro"], (25, 80),
                        (35_000, 160_000), (600, 820), (["married", "single", "divorced", "widowed"], [0.45, 0.3, 0.15, 0.1]),
                        (["own"], [1.0]), gso_pmt, (2021, 2025),
                        employment=(["employed", "self_employed", "retired"], [0.7, 0.15, 0.15])))
    for city, n in (("Apex", 700), ("Holly Springs", 600)):
        groups.append(added(rng, n, "gold_suburb", city, "NC", zips[city], (30, 50), (75_000, 125_000), (700, 800),
                            (["married", "single", "divorced", "widowed"], [0.55, 0.30, 0.12, 0.03]), (["own"], [1.0]), (1050, 2200), (2020, 2025)))
    # Gold grocery segment boost (added before run 3, EVAL_PROTOCOL.md change note)
    def ws_pmt(n, res):
        return 1000 + (np.asarray(res) - 2020) / 5 * 500 + rng.uniform(0, 150, n)
    # Apex and Holly Springs boosts: 60 + 622 and 55 + 514 (added before run 4); income $75k-$125k in these higher-cost suburbs
    for city, n, pmt, res, inc in (("Greensboro", 120, gso_pmt, (2021, 2025), (50_000, 125_000)), ("Winston-Salem", 120, ws_pmt, (2020, 2025), (50_000, 125_000)),
                                   ("Apex", 682, (1050, 2200), (2020, 2025), (75_000, 125_000)), ("Holly Springs", 569, (1050, 2200), (2020, 2025), (75_000, 125_000))):
        groups.append(added(rng, n, "gold_segment_boost", city, "NC", zips.get(city) or zips["Winston-salem"], (30, 50), inc, (700, 800),
                            (["married", "single", "divorced", "widowed"], [0.55, 0.30, 0.12, 0.03]), (["own"], [1.0]), pmt, res))
    hp_zip = {"27609": ("Raleigh", "NC"), "28211": ("Charlotte", "NC"), "28207": ("Charlotte", "NC"),
              "28405": ("Wilmington", "NC"), "28411": ("Wilmington", "NC"), "29401": ("Charleston", "SC"), "29407": ("Charleston", "SC")}
    hz = rng.choice(list(hp_zip), 300)
    for z in sorted(set(hz)):
        k = int((hz == z).sum())
        g = added(rng, k, "high_payer", hp_zip[z][0], hp_zip[z][1], [z], (30, 70), (250_000, 600_000), (720, 850),
                  (["married", "single", "divorced"], [0.7, 0.2, 0.1]), (["own", "rent"], [0.85, 0.15]), (7000, 15000), (2021, 2025))
        groups.append(g)
    add = pd.concat(groups, ignore_index=True)
    summary["added_customers"] = add.groupby("origin_group").size().to_dict()
    cust = pd.concat([src[CUSTOMER_COLS + ["record_origin", "origin_group"]], add[CUSTOMER_COLS + ["record_origin", "origin_group"]]], ignore_index=True)
    cust["date_of_birth"] = pd.to_datetime(cust["date_of_birth"])
    cust["customer_since"] = pd.to_datetime(cust["customer_since"])
    cust["city_clean"] = cust["city"].replace({"Winston-salem": "Winston-Salem"})
    cust["generation"] = generation(cust["date_of_birth"])
    cust["address_token"] = ["ADDR-" + h[:10].upper() for h in (uuid.uuid5(uuid.NAMESPACE_OID, c).hex for c in cust.customer_id)]
    cust["ssn_last4_token"] = rng.integers(0, 10_000, len(cust)).astype(str)
    cust["ssn_last4_token"] = cust["ssn_last4_token"].str.zfill(4)
    summary["total_customers"] = len(cust)

    # Accounts by generation (checking only / + savings / + savings + money market)
    mix = {"gen_z": [.90, .08, .02], "millennial": [.86, .10, .04], "gen_x": [.68, .25, .07], "boomer": [.58, .33, .09], "silent": [.48, .40, .12]}
    k = np.array([rng.choice(3, p=mix[g]) for g in cust.generation])
    cust["has_savings"], cust["has_mm"] = k >= 1, k >= 2
    cust["n_accounts"] = 1 + k
    acc = []
    for prod, flag in (("checking", np.ones(len(cust), bool)), ("savings", cust.has_savings.values), ("money_market", cust.has_mm.values)):
        c = cust[flag]
        opened = c.customer_since + pd.to_timedelta(rng.integers(0, 900, len(c)) * (prod != "checking"), unit="D")
        opened = opened.where(opened < pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-01"))  # never before the customer joined
        acc.append(pd.DataFrame({"account_id": [f"{prod[:2].upper()}-{i}" for i in new_ids(rng, len(c))], "customer_id": c.customer_id.values,
                                 "product": prod, "open_date": opened.dt.date.values, "status": "open"}))
    accounts = pd.concat(acc, ignore_index=True)

    # Monthly balances (DATA_DESIGN 3)
    inc = cust.annual_income.clip(lower=0).astype(float)
    emp = cust.employment_status
    family = (emp == "student") | (inc < 10_000)
    monthly_in = np.where(family, cust.monthly_household_pmt.clip(lower=400) + rng.uniform(200, 500, len(cust)), inc / 12 * 0.75)
    monthly_in = np.where(emp == "unemployed", np.maximum(monthly_in * 0.4, 600), monthly_in)
    age_now = (AS_OF - cust.date_of_birth).dt.days // 365
    dep_type = np.select([family, emp == "retired", emp == "unemployed", emp == "self_employed"],
                         ["family_support", np.where(age_now >= 73, "social_security_pension_rmd", "social_security_pension"),
                          "unemployment_benefits", "self_employment"], "payroll")
    boost = cust.generation.map({"gen_z": 1.0, "millennial": 1.4, "gen_x": 2.2, "boomer": 3.5, "silent": 4.5}).values
    chk0 = monthly_in * rng.uniform(0.4, 1.2, len(cust))
    sav0 = np.where(cust.has_savings, inc / 12 * rng.uniform(1, 4, len(cust)) * boost, 0.0)
    mm0 = np.where(cust.has_mm, inc / 12 * rng.uniform(3, 8, len(cust)) * boost, 0.0)
    floor = cust.origin_group.map({"platinum_bt": 5500, "high_payer": 20000, "gold_suburb": 2700, "greensboro_homeowner_gold_fit": 2700, "gold_segment_boost": 2700}).fillna(0).values
    scale = np.where((chk0 + sav0 + mm0) < floor, floor / np.maximum(chk0 + sav0 + mm0, 1) * rng.uniform(1.05, 1.6, len(cust)), 1.0)
    chk0, sav0, mm0 = chk0 * scale, sav0 * scale, mm0 * scale
    # Balances exist only from the month each account opened (fix before run 6: no balances before the customer joined)
    first = pd.Period(BAL_MONTHS[0], "M")
    def open_idx(dates):
        return np.array([(pd.Period(d, "M") - first).n for d in dates])
    opn = accounts.pivot_table(index="customer_id", columns="product", values="open_date", aggfunc="min").reindex(cust.customer_id)
    chk_i = open_idx(pd.to_datetime(opn["checking"]).values)
    sav_i = open_idx(pd.to_datetime(opn["savings"].fillna(pd.Timestamp("2099-01-01"))).values) if "savings" in opn else np.full(len(cust), 10**6)
    mm_i = open_idx(pd.to_datetime(opn["money_market"].fillna(pd.Timestamp("2099-01-01"))).values) if "money_market" in opn else np.full(len(cust), 10**6)
    bal_rows = []
    tot_hist = np.full((len(BAL_MONTHS), len(cust)), np.nan)
    for i, p in enumerate(BAL_MONTHS):
        season = 1 + 0.08 * np.sin(2 * np.pi * (p.month - 3) / 12)
        live = chk_i <= i
        chk = np.maximum(chk0 * season * rng.normal(1, 0.12, len(cust)), 5)
        sav = np.where(sav_i <= i, sav0 * (1 + 0.003 * i) * rng.normal(1, 0.03, len(cust)), 0.0)
        mm = np.where(mm_i <= i, mm0 * (1 + 0.004 * i) * rng.normal(1, 0.02, len(cust)), 0.0)
        tot_hist[i] = np.where(live, chk + sav + mm, np.nan)
        dep = monthly_in * rng.normal(1, 0.05, len(cust))
        bal_rows.append(pd.DataFrame({"customer_id": cust.customer_id, "month_end": p.end_time.date(),
                                      "checking_balance": chk.round(2), "savings_balance": np.round(sav, 2), "money_market_balance": np.round(mm, 2),
                                      "monthly_deposits": np.round(dep, 2), "primary_deposit_type": dep_type})[live])

    # Solicitations: 12 quarterly drives over 36 months, 1 to 4 offers per customer (DATA_DESIGN 4 and 5)
    macro_z, hpi_growth, gas = load_prices(seed_dir)
    n = len(cust)
    sc, ic, pm, city = cust.credit_score.values, inc.values, cust.monthly_household_pmt.values, cust.city_clean.values
    gen = cust.generation.values
    mg = np.isin(gen, ["millennial", "gen_x"])
    mass_aff = np.where(np.isin(city, list(LOW_COST)), (ic >= 50_000) & (ic <= 150_000), (ic >= 75_000) & (ic <= 250_000))
    mkt = np.array([MARKET[c] for c in city])
    urban_sub = np.isin(mkt, ["urban_core", "suburban", "suburban_style_metro"])
    gas_mkt = np.isin(mkt, ["suburban", "exurban", "suburban_style_metro", "fast_growing_mid_size"])
    growth = np.array([hpi_growth[METRO[c]] for c in city])
    high_growth = growth >= np.median(list(hpi_growth.values))
    # Plan: each customer is eligible for drives that start after they joined; 1 + Binomial(3, 1/3) offers (mean 2), at most one per drive
    join_idx = np.array([(pd.Period(d, "M") - pd.Period(WINDOW[0], "M")).n for d in cust.customer_since])
    first_drive = np.clip(np.floor_divide(join_idx, 3) + 1, 0, None)
    n_elig = np.clip(N_DRIVES - first_drive, 0, None)
    k = np.minimum(1 + rng.binomial(3, 1 / 3, n), n_elig)
    plan = [np.sort(rng.choice(np.arange(fd, N_DRIVES), kk, replace=False)) if kk else np.array([], int) for fd, kk in zip(first_drive, k)]

    def in_range(lo, hi, pos):
        return lo + (hi - lo) * np.clip(pos, 0, 1)

    done = np.zeros(n, bool)
    declined_tiers = [set() for _ in range(n)]
    rows, sid = [], 0
    for r in range(4):
        idx = np.array([j for j in range(n) if len(plan[j]) > r and not done[j]])
        if not len(idx):
            break
        drive = np.array([plan[j][r] for j in idx])
        mi = drive * 3 + rng.integers(0, 3, len(idx))
        month = [WINDOW[m] for m in mi]
        sent = pd.to_datetime([p_.start_time + pd.Timedelta(days=int(d)) for p_, d in zip(month, rng.integers(0, 28, len(idx)))])
        sent = pd.Series(sent).where(sent > cust.customer_since.values[idx], cust.customer_since.values[idx] + pd.Timedelta(days=1)).values
        sent = pd.to_datetime(sent)
        a6 = np.array([np.nan_to_num(np.nanmean(tot_hist[m: m + 6, j]) if np.isfinite(tot_hist[m: m + 6, j]).any() else 0.0) for j, m in zip(idx, mi)])
        age_at = np.asarray((sent - pd.to_datetime(cust.date_of_birth.values[idx])).days) // 365
        S, I, P, C, G, MG = sc[idx], ic[idx], pm[idx], city[idx], gen[idx], mg[idx]
        qual = {t: (S >= s_) & (S <= 850) & (I >= i_) & (a6 >= d_) for t, (s_, i_, d_) in TIERS.items()}
        seg_plat = MG & np.isin(C, PLAT_BT_CITIES) & qual["Platinum"] & (P > 1400)
        seg_gold = ((cust.residency_duration_yrs.values[idx] <= 5) & (cust.own_rent_home.values[idx] == "own") & (age_at >= 30) & (age_at <= 50)
                    & (I >= 50_000) & (I <= 125_000) & (S >= 700) & (P > 1000) & np.isin(C, GOLD_CITIES))
        seg_silv = (cust.own_rent_home.values[idx] == "rent") & (age_at >= 28) & (age_at <= 35) & (S >= 680) & (S <= 740) & np.isin(C, SILVER_CITIES)
        seg_gas = MG & ~mass_aff[idx] & gas_mkt[idx]
        offer = np.empty(len(idx), object)
        u = rng.random(len(idx))
        for t_, j in enumerate(idx):
            q = [t for t in TIERS if qual[t][t_]]
            if seg_plat[t_] and u[t_] < 0.9:
                offer[t_] = "PLT_BT12" if u[t_] < 0.6 else "PLT_TE5"
            elif seg_gold[t_] and u[t_] < 0.75:
                offer[t_] = "GLD_GROC5"
            elif seg_silv[t_] and u[t_] < 0.75:
                offer[t_] = "SIL_BT6"
            elif seg_gas[t_] and qual["Cashback"][t_] and u[t_] < 0.6:
                offer[t_] = "CB_ALL3"
            else:
                best = max(q, key=RANK.get) if q else None
                tier = rng.choice(list(TIERS)) if (not q or rng.random() < 0.12) else (best if rng.random() < 0.5 else rng.choice(q))
                offer[t_] = {"Silver": "SIL_BT6", "Gold": "GLD_GROC5", "Cashback": "CB_ALL3"}.get(tier) or rng.choice(["PLT_BT12", "PLT_TE5"])
        card = np.array([OFFERS[o][0] for o in offer])
        qualified = np.array([qual[c_][t_] for t_, c_ in enumerate(card)])
        z = np.array([macro_z[p_] for p_ in month])
        yi = mi // 12
        cal = np.array([p_.month for p_ in month])
        g_prev = np.array([gas[p_ - 1] for p_ in month])
        boomer = G == "boomer"
        pr = np.select([G == "gen_z", G == "millennial", G == "gen_x"], [0.08, 0.11, 0.10], 0.0)
        pr = np.where(boomer, np.where(np.isin(C, ["Raleigh", "Charlotte"]), rng.uniform(0.055, 0.06, len(idx)), rng.uniform(0.04, 0.05, len(idx))), pr)
        pr = np.where(G == "silent", rng.uniform(0.02, 0.04, len(idx)), pr)
        older = (age_at > 58) & (cust.n_accounts.values[idx] >= 2) & (S > 700)
        pr = np.where(older, rng.uniform(0.01, 0.015, len(idx)), pr)
        fixed = boomer | (G == "silent") | older
        pr = np.where(MG & high_growth[idx], pr * rng.uniform(1.3, 1.5, len(idx)), pr)
        col = urban_sub[idx] & mass_aff[idx] & ~fixed
        pr = np.where(col & np.isin(offer, ["SIL_BT6", "PLT_BT12", "GLD_GROC5"]), pr * np.exp(0.30 * z), pr)
        pr = np.where(col & (offer == "CB_ALL3"), pr * np.exp(0.15 * z), pr)
        pr = np.where(col & (offer == "PLT_TE5"), pr * np.exp(-0.30 * z), pr)
        macro_pos = np.clip(0.5 + 0.3 * z, 0, 1)
        sp = seg_plat & qualified
        pbt = np.select([yi == 0, yi == 1], [in_range(0.12, 0.15, macro_pos),
                         np.where((cal >= 3) & (cal <= 9), in_range(0.18, 0.24, macro_pos), in_range(0.15, 0.17, macro_pos))], in_range(0.15, 0.24, macro_pos))
        pr = np.where(sp & (offer == "PLT_BT12"), pbt, pr)
        pte = np.select([yi == 0, yi == 1], [in_range(0.02, 0.03, 1 - macro_pos), in_range(0.01, 0.03, 1 - macro_pos)], in_range(0.003, 0.009, macro_pos))
        pr = np.where(sp & (offer == "PLT_TE5"), pte, pr)
        season = np.select([(cal >= 4) & (cal <= 9), cal == 11, cal == 12], [0.2 + (cal - 4) / 5 * 0.7, 0.8, 1.0], 0.3)
        gpos = 0.6 * season + 0.4 * macro_pos
        sg = seg_gold & qualified & (offer == "GLD_GROC5")
        pr = np.where(sg, np.select([yi == 0, yi == 1], [in_range(0.11, 0.13, gpos), in_range(0.14, 0.16, gpos)], in_range(0.17, 0.19, gpos)), pr)
        ss = seg_silv & qualified & (offer == "SIL_BT6")
        pr = np.where(ss, rng.uniform(0.18, 0.22, len(idx)), pr)
        # Gasoline rule (run 6): Cashback offer, non mass affluent Millennial and Gen X in suburban, exurban, suburban-style
        # metro and fast-growing mid-size markets; previous month's gasoline price slides 11% ($3.00) to 23% ($3.25), then 23% to 26%
        sgas = seg_gas & qualified & (offer == "CB_ALL3") & (g_prev > 3.00)
        pgas = np.where(g_prev > 3.25, 0.23 + 0.03 * np.clip((g_prev - 3.25) / 1.0, 0, 1), 0.11 + 0.12 * (g_prev - 3.00) / 0.25)
        pr = np.where(sgas, pgas, pr)
        named = (sp & np.isin(offer, ["PLT_BT12", "PLT_TE5"])) | sg | ss | sgas
        repeat = np.array([card[t_] in declined_tiers[j] for t_, j in enumerate(idx)])
        pr = np.where(repeat & ~named, pr * 0.7, pr)  # a repeat offer of a declined tier converts at 70% (featured segment rules keep their stated ranges)
        free = ~named & ~fixed
        f = (0.06 * len(idx) - pr[~free].sum()) / pr[free].sum()
        pr = np.where(free, np.minimum(pr * max(f, 0.05), 0.45), pr)
        acc_ = rng.random(len(idx)) < pr
        for t_, j in enumerate(idx):
            if acc_[t_]:
                done[j] = True
            else:
                declined_tiers[j].add(card[t_])
        rows.append(pd.DataFrame({
            "solicitation_id": [f"S{sid + t_ + 1:07d}" for t_ in range(len(idx))], "customer_id": cust.customer_id.values[idx],
            "offer_code": offer, "card_product": card, "campaign_code": [OFFERS[o][2] for o in offer], "sent_date": sent.date,
            "response": np.where(acc_, "ACCEPTED", "DECLINED"),
            "response_date": (sent + pd.to_timedelta(np.where(acc_, rng.integers(3, 45, len(idx)), 30), unit="D")).date,
            "channel": rng.choice(["mail", "email", "mobile"], len(idx), p=[0.5, 0.3, 0.2]),
            "_offer_number": r + 1, "_drive": drive + 1, "_year": yi + 1, "_qualified": qualified, "_p": pr.round(5), "_accepted": acc_,
            "_seg_platinum_bt": seg_plat, "_seg_gold": seg_gold, "_seg_silver": seg_silv, "_seg_gasoline": sgas, "_repeat_same_tier": repeat,
            "_calibration": round(float(f), 3), "_avg6": a6.round(2)}))
        sid += len(idx)
    sol = pd.concat(rows, ignore_index=True).sort_values("sent_date").reset_index(drop=True)
    accepted, qualified, card = sol._accepted.values, sol._qualified.values, sol.card_product.values
    summary["acceptance_rate_overall"] = round(float(accepted.mean()), 4)
    summary["offers_per_customer"] = sol.groupby("customer_id").size().value_counts().sort_index().to_dict()

    # crm cross-reference: about 1% of customers have no xref row (planted)
    cust["crm_customer_key"] = [f"C{v:09d}" for v in rng.choice(10**9, n, replace=False)]
    unmapped = rng.random(n) < 0.01
    xref = cust.loc[~unmapped, ["crm_customer_key", "customer_id"]].rename(columns={"customer_id": "ecif_customer_id"})
    xref["linked_date"] = cust.loc[~unmapped, "customer_since"].dt.date.values
    sol = sol.merge(cust[["customer_id", "crm_customer_key"]], on="customer_id")
    truth_cols = [c for c in sol.columns if c.startswith("_")]
    sol_truth = sol[["solicitation_id", "customer_id"] + truth_cols].rename(columns=lambda c: c.lstrip("_"))
    sol = sol.drop(columns=truth_cols + ["customer_id"])

    # Planted bad credit scores in ecif (outside 300-850)
    bad = rng.choice(n, 40, replace=False)
    out_c = cust[CUSTOMER_COLS + ["record_origin", "origin_group", "address_token", "ssn_last4_token"]].copy()
    out_c["date_of_birth"] = out_c.date_of_birth.dt.date
    out_c["customer_since"] = out_c.customer_since.dt.date
    out_c.loc[bad, "credit_score"] = rng.choice([0, 999, 1200], 40)

    # Write raw files
    for sub in ("ecif_customers", "ecif_accounts", "ecif_balances", "crm_campaigns", "crm_customer_xref", "crm_solicitations", "macro_prices"):
        d = raw_dir / sub
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    pend = seed_dir / "pending"
    if pend.exists():
        shutil.rmtree(pend)
    pend.mkdir(parents=True)
    stamp = "20261031"
    out_c.to_csv(raw_dir / "ecif_customers" / f"ecif_customers_{stamp}.csv", index=False)
    accounts.to_csv(raw_dir / "ecif_accounts" / f"ecif_accounts_{stamp}.csv", index=False)
    for p_, df in zip(BAL_MONTHS, bal_rows):
        df.to_csv(raw_dir / "ecif_balances" / f"ecif_balances_{p_.strftime('%Y%m')}.csv", index=False)
    camp = pd.DataFrame([{"campaign_code": v[2], "offer_code": k, "card_product": v[0], "offer_description": v[1],
                          "start_date": WINDOW[0].start_time.date(), "end_date": WINDOW[-1].end_time.date()} for k, v in OFFERS.items()])
    camp.to_csv(raw_dir / "crm_campaigns" / f"crm_campaigns_{stamp}.csv", index=False)
    xref.to_csv(raw_dir / "crm_customer_xref" / f"crm_customer_xref_{stamp}.csv", index=False)
    sol["_m"] = pd.to_datetime(sol.sent_date).dt.strftime("%Y%m")
    late_month, resend_month = "202603", "202506"
    for mth, df in sol.groupby("_m"):
        target_dir = pend if mth == late_month else raw_dir / "crm_solicitations"
        df.drop(columns="_m").to_csv(target_dir / f"crm_solicitations_{mth}.csv", index=False)
    shutil.copy(raw_dir / "crm_solicitations" / f"crm_solicitations_{resend_month}.csv",
                raw_dir / "crm_solicitations" / f"crm_solicitations_{resend_month}_resend.csv")
    for f_ in (seed_dir / "public").glob("*.csv"):
        shutil.copy(f_, raw_dir / "macro_prices" / f_.name)

    # Ground truth (never read by the pipeline)
    truth_dir.mkdir(parents=True, exist_ok=True)
    gt = cust[["customer_id", "crm_customer_key", "record_origin", "origin_group", "generation"]].copy()
    gt["xref_unmapped"] = unmapped
    gt["bad_credit_score"] = False
    gt.loc[bad, "bad_credit_score"] = True
    gt.to_csv(truth_dir / "customer_truth.csv", index=False)
    sol_truth.to_csv(truth_dir / "solicitation_truth.csv", index=False)
    resend_rows = int((sol._m == resend_month).sum())
    summary.update({
        "accounts": len(accounts), "balance_rows": int(sum(len(b) for b in bal_rows)), "balance_months": len(BAL_MONTHS),
        "solicitations": len(sol), "customers_with_offers": int(sol.crm_customer_key.nunique()), "solicitation_files": int(sol._m.nunique()), "late_file_held_back": f"crm_solicitations_{late_month}.csv",
        "late_file_rows": int((sol._m == late_month).sum()), "resend_file_duplicate_rows": resend_rows,
        "xref_unmapped_customers": int(unmapped.sum()), "bad_credit_scores": 40,
        "qualified_solicitations": int(qualified.sum()), "qualified_acceptance_rate": round(float(accepted[qualified].mean()), 4),
        "segment_offers": {k_: int(sol_truth[k_].sum()) for k_ in ["seg_platinum_bt", "seg_gold", "seg_silver", "seg_gasoline", "repeat_same_tier"]},
        "acceptance_by_year": sol_truth.groupby("year").accepted.mean().round(4).to_dict(),
        "acceptance_by_card_qualified": {c: round(float(accepted[qualified & (card == c)].mean()), 4) for c in TIERS},
    })
    (truth_dir / "generation_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed_dir", default="/Volumes/c360_bank/cards/seed")
    ap.add_argument("--raw_dir", default="/Volumes/c360_bank/cards/raw")
    ap.add_argument("--seed", type=int, default=20261120)
    main(ap.parse_args())
