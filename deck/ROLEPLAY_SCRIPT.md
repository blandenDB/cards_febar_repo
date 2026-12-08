# AI role-play script (draft)

[YOUR WORDS] Every line below is a draft to say in your own words. The FE Bar FAQ is explicit: the decisions and the value story must be yours, and an AI narrator may not do the role-play. Read it, rewrite it, practice it out loud.

**Format (FE Bar FAQ):** 20 to 30 minutes with two AI personas, a **business stakeholder** (play them as the CDO) and a **technical stakeholder** (a data platform or analytics engineering lead). It is scored on **demo setup, value communication, reading the room and professionalism**, with a 75% pass mark, and feeds the four FE Bar domains: Industry, Product, Build + AI Mindset and Customer Skills.

## 1. Before you start (demo setup)

- [ ] App open on **New cards by city**, signed in, roster set to Triangle and Triad.
- [ ] Genie space "Card adoption by tier" open in a second tab, a fresh conversation.
- [ ] Deck open on slide 1; slide 4 (strain table) and slide 10 (proof) bookmarked.
- [ ] One synthetic target picked for the review demo: Triangle, Gold, rank 1 (its reasons include cash-flow strain).
- [ ] Numbers on a card in front of you (section 6).

## 2. Opening (about 2 minutes)

**Agenda and permission (reading the room):**
"Thanks for the time. I'd like to take ten minutes to show what we built and why, then spend most of our time on your questions. Before I start: what would make this a good use of your hour? Is it the business case, or how it would run on our platform?"

*Listen. If the business persona says value, lead with slides 3, 4 and 9. If the technical persona says architecture, lead with slide 7 and the pipeline.*

**The one-line story:**
"Our middle and upper middle class suburban households are under real cash-flow pressure, and they're choosing cards that help them cover groceries and everyday bills, not travel. Today we can't see that, because a vendor picks our targets. This prototype shows how we see it ourselves, every morning, and target better."

## 3. Discovery questions to ask early (Customer Skills)

Ask two or three, then tie your demo to the answers.

- Business: "How do you report card performance to the executive committee today, and what question can't you answer?"
- Business: "If you could see which customers are under financial strain, what would you do differently, in targeting and in how you treat them?"
- Technical: "Where do the customer, deposit and campaign data live today, and how do files arrive?"
- Technical: "Who would own this pipeline and model after a pilot?"

## 4. Demo path (about 8 minutes)

1. **New cards by city:** "3.4% of qualified offers become cards. Pick a city to see which cohorts drive it." *(value framing)*
2. **Strain insight (slide 4 or Genie):** ask Genie: *"How does Gold penetration change with months of negative cash flow, by year, for medium income Millennials and Gen X in Suburban, Urban/Suburban and Small City markets?"* Say: "Three months of strain is the pressure point, and it rises every year: 4.6% in 2022 to 7.6% in 2026, against about 3% for everyone else."
3. **Essentials vs travel (slide 5):** "The same households take more grocery cards and fewer travel cards each year."
4. **Target review:** open Triangle, Gold; point at the **age-mix check**; open the top target: score, three reasons (one is "checking outflows have exceeded inflows for 3 months in a row") and the explanation. Accept it.
5. **Close the loop:** in Genie, ask *"How have campaign reviewers decided on the next campaign's targets, by region?"* Say: "The decision I just made flows back so you can see it."

*Check in after step 2: "Is this the kind of view you were missing?"*

## 5. Value (about 3 minutes, value communication)

"Today 3.4% of qualified offers become cards. If targeting the strained cohorts lifts that by a fifth, to about 4.1%, that's about $7 million a year more toward the expansion plan. That 20% is an assumption, and a cautious one: on held-out synthetic data the model's top fifth converted at 1.60 times a vendor-style list, in every tier. We'd also free about 5,000 hours a year of analyst time and could retire a $1.2 million vendor fee after one side-by-side campaign."

Always say "illustrative" and "assumption" once. Never present $7M as a forecast.

## 6. Numbers card

| What | Number | Source |
|---|---|---|
| Customers, offers | 381,230 customers; 5.1M offers, January 2022 to October 2026 | `evidence/01`, `evidence/02` |
| Penetration today | 3.4% (138,022 cards / 4,036,744 qualified offers) | `evidence/02_pipeline.txt` |
| Strain test | 7.6% vs 3.1% (2.45x), 3 vs 0 months, 2026 | `evidence/10_eval_protocol.txt` |
| Recent movers | 14.7% vs 9.7% at 3 months of strain, 2026 | `evidence/02_pipeline.txt` |
| Model vs vendor-style list | 1.60x, 4 of 4 tiers (5.0% vs 3.1%) | `evidence/10_eval_protocol.txt` |
| Cash-flow model gain | +0.0068 AUC (bar +0.01, not met) | `evidence/10_eval_protocol.txt` |
| Growing cohorts | 16 above 5% a year (13 at 10%) | `evidence/10_eval_protocol.txt` |
| Explanations judge | 100%, 100%, 99.5% (bar 95%) | `evidence/11_genai_judge.txt` |
| Genie benchmarks | 10 of 10 | `evidence/07_genie.txt` |
| Fairness | Boomers 0.22, Silent 0.23 adverse impact ratio (flagged) | `evidence/13_fairness.txt` |
| Daily run | 12 tasks, about 20 minutes, serverless | `evidence/00_setup.txt` |

## 7. Likely questions

### Business stakeholder

| Question | Draft answer (rewrite) |
|---|---|
| What changes for my team on Monday? | Your analysts stop building vendor files; reviewers approve each campaign list in the app; you ask Genie instead of waiting for a report. |
| Where does $7M come from? | Up to $35M of card revenue goes to expansion; a 20% relative lift on 3.4% penetration adds about $7M. Every input is labeled as an assumption. |
| Why should I believe the targeting works? | We wrote the tests down before running them. On customers and months the model never saw, its top fifth converted at 1.6 times a vendor-style list in all four tiers. We kept the tests it failed too. |
| Is targeting stressed customers responsible? | That's the right question. We're offering cards that help with essentials and balance transfers, reviewed by a person before any list goes out, and we'd bring in a fair lending reviewer before a pilot. |
| What do you need from me? | One campaign run side by side with the vendor, access to three systems, and a fair lending reviewer. If we don't beat the vendor in six months, we stop. |

### Technical stakeholder

| Question | Draft answer (rewrite) |
|---|---|
| How does the data flow? | Daily files land in a Unity Catalog volume; a Lakeflow declarative pipeline in SQL goes bronze, silver, gold, with quality rules that quarantine bad rows or stop the update. |
| How is "months of strain" computed? | In silver, from monthly checking net flow: each zero or positive month starts a new group, negative months extend it. It matches the source count in every bucket, 22.9 million rows. |
| How do you avoid leakage? | Every feature uses only what was known at the month-end before the offer. Train on 80% of customers in 2022 to 2025, test on the other 20% in 2026. |
| Why didn't the cash-flow test pass? | It added 0.0068 AUC, under our 0.01 bar. Strain matters for part of the customer base, and the model never sees age, so the pooled gain is diluted. We report it as not met. |
| How is access enforced? | Row filters and masks in Unity Catalog, tested with a non-admin service principal; the app reads Lakebase, where Postgres row-level security enforces regions again. |
| Why Lakebase and not the warehouse? | The app writes review decisions as transactions and needs fast lookups; those decisions flow back to Unity Catalog nightly. |
| What does it cost and who runs it? | One bundle, one 20-minute serverless job, one pipeline in SQL. I'd confirm a cost estimate before quoting one. |

## 8. Hard objections (honest answers)

| Objection | Honest facts |
|---|---|
| "This is synthetic. Why believe any of it?" | You shouldn't believe the numbers, only the method. The strain pattern is planted; the prototype shows the platform carries it from raw files to a reviewed offer, with tests written first. The pilot measures it on real data. |
| "You changed your growth bar after seeing results." | Yes, and it's dated. We rebuilt the data and model and the baseline halved, so 10% relative growth meant 0.3 points a year. Both counts are shown: 16 at 5%, 13 at 10%. |
| "Your model selects older customers far less often." | Correct, Boomers at 0.22. The model never sees age, but the strain pattern sits in younger households. We show the age mix on the review screen and would not launch without a fair lending review. |
| "Two of your model claims failed." | They did, and we kept them. The headline claims, beating the vendor-style list and the strain test, passed. |

## 9. Close (about 1 minute)

"To recap: our suburban middle class is showing strain in its own checking accounts, and choosing essentials. We can see that every morning and target it better than the vendor, worth about $7 million a year on cautious assumptions. The ask is one side-by-side campaign. What would you need to see to say yes?"

## 10. Professionalism reminders

- Listen more than you talk; pause after every question and answer the one asked.
- Name the persona's concern back to them before answering ("So the worry is fairness...").
- Say "I don't know, I'll follow up" rather than guessing, for example on cost.
- Keep to time: check the clock at 10 and 20 minutes.
