# Project Report: IPL / Cricket Player Performance Dashboard

**Project No.:** 21  
**Course / Level:** B.Tech 2nd-Year Data Analytics  
**Domain:** Sports & Cricket Performance Analytics  

---

## 1. Abstract

This report documents the end-to-end design, engineering, validation, and visualization of the **IPL / Cricket Player Performance Dashboard (Project No. 21)**. Using a reproducible synthetic IPL dataset spanning 8 seasons (`2018–2025`), `220` matches, and `18` star players (`992` raw performance rows cleaned to `977` unique match-player-innings records), the system resolves common cricket analytics pitfalls—including duplicate records, inconsistent franchise/venue naming, negative entry typos, missing ball counts, not-out batting average denominators, and leaderboard rank ties. Cleaned datasets are modeled in a 3-table Star Schema (`dim_players`, `dim_matches`, `fact_player_performance`), stored in SQLite (`data/cricket_analytics.db`) with Oracle SQL migration parity, queried via 7 window-function-enabled SQL queries, verified through a 7-case automated test suite (`7/7 PASS`, `0.00%` Python-vs-SQL discrepancy), and delivered through an interactive Streamlit dashboard, annotated Jupyter Notebook, and Power BI implementation guide.

---

## 2. Problem Statement & Objectives

### Problem Statement
Franchise analysts, coaches, and cricket fans struggle to evaluate IPL batting and bowling consistency across multiple seasons because raw match records are fragmented and lack standardized aggregation logic. Simple season totals often misrepresent player efficiency when edge cases—such as not-out innings in batting averages, rank ties in leaderboard standings, and missing or zero ball counts in strike-rate calculations—are handled inconsistently. This project builds an end-to-end data pipeline, star-schema database, and interactive analytics dashboard to produce reconciled, transparent, and season-comparable player performance metrics.

### Measurable Objectives
1. **100% Data Reconciliation:** Achieve exact match-level and player-level reconciliation (`0.00%` discrepancy) between Python (Pandas) and SQLite query outputs for runs, wickets, and dismissals.
2. **Accurate Metric Computation (15+ Players):** Compute standardized batting averages, strike rates, and true bowling economy rates across all `18` players without zero-division or `NaN` errors.
3. **Multi-Season Trend Tracking:** Track Year-over-Year (YoY) player trajectories, Orange/Purple Cap races, and venue scoring trends across Seasons `2018–2025`.
4. **Interactive Dashboard Delivery:** Provide a responsive multi-tab Streamlit application alongside a reproducible Power BI Star Schema specification.

---

## 3. Data Description & Cleaning Audit

### Dataset Overview
- **Raw Data (`data/raw/`):** Generated deterministically with random seed `42` via `src/01_generate_data.py`:
  - `dim_players.csv`: `18` rows × `7` columns
  - `dim_matches.csv`: `220` rows × `8` columns (`2018–2025`, 8 canonical teams and venues)
  - `fact_player_performance.csv`: `992` rows × `13` columns (containing intentionally injected anomalies)
- **Clean Data (`data/clean/`):** Produced via `src/02_clean_data.py`:
  - `dim_players.csv`: `18` rows
  - `dim_matches.csv`: `220` rows
  - `fact_player_performance.csv`: `977` rows

### Data Cleaning Audit (`data/clean/data_quality_log.csv`)
Across 8 validation and cleaning rules, **75 anomalous field/row occurrences** were repaired cleanly without silently dropping valid match records:

| issue | rule_applied | rows_affected | explanation |
| :--- | :--- | :---: | :--- |
| Inconsistent casing/whitespace in dim_players.player_name | Strip whitespace and map to canonical player_name casing | 6 | Standardizes player names so grouping and filters never split the same player. |
| Inconsistent casing/whitespace in dim_players.team | Strip whitespace and map to canonical franchise name | 4 | Standardizes franchise names across dimension records for accurate team slicing. |
| Inconsistent casing/whitespace in dim_matches.venue | Strip whitespace and map to canonical stadium name | 16 | Prevents duplicate stadium buckets when aggregating venue scoring trends. |
| Inconsistent casing/whitespace in dim_matches team1/team2/winner | Strip whitespace and map team1, team2, and winner to canonical names | 16 | Ensures match participants and winners reconcile cleanly with dim_players. |
| Exact duplicate rows in fact_player_performance | Drop duplicate perf_id and (match_id, player_id, innings_no) keeping first | 15 | Prevents double-counting runs, wickets, and innings across duplicated rows. |
| Negative values in runs_scored or balls_faced | Convert negative runs_scored and balls_faced to absolute values | 8 | Repairs sign-entry errors while preserving actual innings magnitude. |
| Missing or zero balls_faced when runs_scored > 0 | Impute balls_faced using max(1, round(runs_scored / 1.35)) | 10 | Prevents division-by-zero errors in Strike Rate using a 135 SR baseline. |
| Boundary runs exceeding runs_scored (fours*4 + sixes*6 > runs_scored) | Verify boundary invariant and trim excess sixes/fours if violated | 0 | Guarantees boundary totals never exceed total runs scored in an innings. |

---

## 4. Star Schema & Database Design

The analytical store follows a classic **Star Schema** defined in `sql/schema.sql` and `docs/Data_Dictionary.md`:

- **`dim_players` (18 rows):** Primary Key `player_id`. Attributes: `player_name`, `team`, `role` (`CHECK` in `'Batsman'`, `'Bowler'`, `'All-Rounder'`, `'Wicketkeeper'`), `batting_style`, `bowling_style`, `nationality`.
- **`dim_matches` (220 rows):** Primary Key `match_id`. Attributes: `season` (`CHECK` `2008..2030`), `match_date`, `venue`, `city`, `team1`, `team2` (`CHECK team1 <> team2`), `winner`.
- **`fact_player_performance` (977 rows):** Primary Key `perf_id`, Foreign Keys `match_id` and `player_id`, unique grain `(match_id, player_id, innings_no)`, and `CHECK` constraints (`runs_scored >= 0`, `balls_faced >= 0`, `is_not_out IN (0, 1)`, `wickets_taken BETWEEN 0 AND 10`, `fours * 4 + sixes * 6 <= runs_scored`).

```text
  dim_players (1) ────────< (N) fact_player_performance (N) >──────── (1) dim_matches
```

All SQLite DDL and query logic include documented **Oracle SQL (19c/21c)** migration notes (`VARCHAR2`, `NUMBER`, `GENERATED ALWAYS AS IDENTITY`, `NVL`, `TRUNC`, and `FETCH FIRST N ROWS ONLY`).

---

## 5. Implementation Pipeline

1. **Data Generation (`src/01_generate_data.py`):** Produces deterministic IPL data (seed `42`) with realistic role-based distributions, engineered tie-handling cases, not-out edge cases, and raw data anomalies.
2. **ETL Cleaning (`src/02_clean_data.py`):** Standardizes strings, deduplicates fact records, repairs sign errors, imputes missing ball counts safely, enforces boundary invariants, preserves `"None"` in `bowling_style` (`keep_default_na=False`), and logs every fix to `data/clean/data_quality_log.csv`.
3. **Database & Analytical SQL (`src/03_load_sql.py`, `sql/schema.sql`, `sql/queries.sql`):** Builds `data/cricket_analytics.db` with `PRAGMA foreign_keys = ON` and executes 7 analytical SQL queries (`query_1.csv`–`query_7.csv`) leveraging `DENSE_RANK()`, `LAG()`, `NULLIF()`, and `CASE`.
4. **KPI & Chart Generation (`src/04_analysis_charts.py`):** Computes Pandas KPIs using half-up rounding (`ROUND_HALF_UP`) to match SQLite `ROUND()`, exports `reports/kpis.json`, and saves 4 high-resolution (`300 DPI`) PNG charts in `reports/`.
5. **Interactive Delivery & Verification (`app/streamlit_app.py`, `notebooks/Analysis.ipynb`, `tests/test_pipeline.py`, `docs/PowerBI_Guide.md`):** Delivers a 3-tab Streamlit dashboard, executed Jupyter Notebook, Power BI DAX/layout blueprint, and 7-case automated verification suite.

---

## 6. Key Results & KPI Summary

### Overall Tournament KPIs (`reports/kpis.json`)
| Metric | Verified Value |
| :--- | :---: |
| Total Matches Analyzed | `220` |
| Total Star Players | `18` |
| Total Cleaned Innings Records | `977` |
| Total Runs Scored | `22,429` |
| Total Wickets Taken | `595` |
| Total Fours / Sixes | `841` / `920` |
| Overall Batting Strike Rate | `138.05` |
| Overall Bowling Economy Rate | `8.03` |

### Top 5 Run Scorers (`reports/query_1.csv`)
| Rank | Player | Team | Innings | Not-Outs | Dismissals | Runs | Batting Avg | Strike Rate |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Virat Kohli | Royal Challengers Bengaluru | 58 | 18 | 40 | 2,279 | 56.98 | 136.71 |
| 2 | Rohit Sharma | Mumbai Indians | 56 | 16 | 40 | 1,982 | 49.55 | 138.12 |
| 3 | Suryakumar Yadav | Mumbai Indians | 56 | 12 | 44 | 1,955 | 44.43 | 133.45 |
| 4 | MS Dhoni | Chennai Super Kings | 62 | 32 | 30 | 1,920 | 64.00 | 138.13 |
| 5 | KL Rahul | Lucknow Super Giants | 54 | 16 | 38 | 1,862 | 49.00 | 134.63 |

### Top 5 Wicket Takers (`reports/query_2.csv`)
| Rank | Player | Team | Bowling Style | Wickets | Overs | Runs Conceded | Economy | Bowling SR |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | Rashid Khan | Gujarat Titans | Right-Arm Legbreak | 98 | 212.2 | 1,572 | 7.40 | 13.00 |
| 2 | Jasprit Bumrah | Mumbai Indians | Right-Arm Fast | 83 | 211.1 | 1,533 | 7.26 | 15.27 |
| 3 | Yuzvendra Chahal | Rajasthan Royals | Right-Arm Legbreak | 77 | 190.5 | 1,629 | 8.54 | 14.87 |
| 4 | Mohammed Shami | Gujarat Titans | Right-Arm Fast | 75 | 207.5 | 1,700 | 8.18 | 16.63 |
| 5 | Trent Boult | Rajasthan Royals | Left-Arm Fast | 66 | 188.3 | 1,568 | 8.32 | 17.14 |

---

## 7. Insights & Recommendations

1. **Batting Volume vs. Finishing Consistency:** **Virat Kohli** led the tournament in total runs (`2,279` runs, `56.98` average, `136.71` SR), while **MS Dhoni** recorded the highest career batting average (`64.00`) across `1,920` runs because `32` of his `62` innings were not-out—demonstrating why excluding not-out innings from the denominator is essential for evaluating finishers.
2. **Bowling Strike & Containment Leaders:** **Rashid Khan** claimed the most wickets (`98` wickets in `212.2` overs at `7.40` economy and `13.00` bowling SR), whereas **Jasprit Bumrah** posted the best career economy among frontline bowlers (`7.26` economy across `211.1` overs, `83` wickets).
3. **Dual-Discipline All-Rounder Impact:** In `reports/query_7.csv` (`runs + wickets * 25`), **Ravindra Jadeja** (`1,648` runs, `52` wickets, impact score `2,948`) and **Hardik Pandya** (`1,460` runs at `148.37` SR, `51` wickets at `8.13` economy, impact score `2,735`) outscore specialist single-discipline stars, supporting roster strategies that prioritize two-way all-rounders.
4. **Rank Tie Handling via `DENSE_RANK()`:** In `reports/query_2.csv`, **Sunil Narine** and **Hardik Pandya** both share Rank `7` with `51` wickets, with **Andre Russell** (`42` wickets) placed cleanly at Rank `8` without skipping numbers. Similarly, in `reports/query_3.csv`, the Season `2024` Purple Cap race ties **Jasprit Bumrah** and **Rashid Khan** at Rank `1` (`15` wickets each).
5. **Venue Scoring Disparities:** According to `reports/query_6.csv`, **Wankhede Stadium, Mumbai** (`137.57` avg runs/match across `30` matches) and **Sawai Mansingh Stadium, Jaipur** (`115.30` avg runs/match across `23` matches) favor aggressive batting lineups, while **Narendra Modi Stadium, Ahmedabad** (`71.15` avg runs/match, `114` wickets across `26` matches) rewards wicket-taking bowling attacks.

---

## 8. Software Testing & Validation

All 7 automated verification checks in `tests/test_pipeline.py` were executed via both `python tests/test_pipeline.py` and `pytest tests/test_pipeline.py -v` (`7 passed in 0.89s`). Full results from `reports/test_results.csv`:

| test_id | test_name | expected | actual | status |
| :--- | :--- | :--- | :--- | :---: |
| TC01 | TC01_No_Duplicate_Primary_Keys | 0 duplicate keys across all tables | dup_player=0, dup_match=0, dup_perf=0, dup_grain=0 | PASS |
| TC02 | TC02_No_Missing_Required_Fields | 0 nulls in critical columns | dim_players=0, dim_matches=0, fact=0 | PASS |
| TC03 | TC03_Valid_Value_Ranges | 0 domain or boundary violations | neg_runs=0, neg_balls=0, bad_no=0, bad_wkts=0, zero_balls=0, bad_bnd=0 | PASS |
| TC04 | TC04_Referential_Integrity | 0 orphan foreign keys | orphan_player_id=0, orphan_match_id=0 | PASS |
| TC05 | TC05_Python_vs_SQL_Reconciliation | Runs=22429, Wickets=595 (0.0% diff) | SQL Runs=22429, Wickets=595 (diff=0.00% / 0.00%) | PASS |
| TC06 | TC06_Not_Out_Batting_Average_Accuracy | 5/5 sample players exact match against query_1.csv | 5/5 matched (mismatches=[]) | PASS |
| TC07 | TC07_Rank_Tie_Handling | Tied players share rank & next rank increments by +1 | q2_tie_rank=[7] -> next=8; q3_2024_purple_tied=2 | PASS |

---

## 9. Limitations & Future Scope

### Limitations
- **Curated Star-Player Scope:** The dataset models `18` marquee players across `220` simulated matches rather than full 11-player playing XIs per innings.
- **Match-Innings Grain:** Analytics operate at player-match-innings granularity (`fact_player_performance`) rather than ball-by-ball delivery telemetry, preventing phase-split metrics (Powerplay vs. Death overs).
- **Static Local Storage:** Queries run against local CSVs and SQLite rather than a live cloud warehouse or streaming API.

### Future Scope
- Extend the fact schema with a `phase` dimension (`Powerplay`, `Middle`, `Death`) or ball-by-ball `fact_deliveries` table.
- Add automated ingestion connectors for public Cricsheet JSON/CSV archives.
- Implement rolling form indicators (last 5 innings moving average) and Power BI Row-Level Security (RLS) for team-specific views.

---

## 10. Conclusion

The **IPL / Cricket Player Performance Dashboard (Project No. 21)** satisfies every functional, non-functional, and acceptance requirement established in `docs/01_Synopsis.md` and `docs/02_SRS.md`. Through deterministic ETL cleaning, Star Schema modeling, window-function SQL analytics, half-up rounding alignment, interactive Streamlit and Power BI visualization layers, and `7/7` passing automated reconciliation tests, the project establishes a reliable foundation for multi-season cricket performance evaluation.

---

## 11. References

1. Kimball, R., & Ross, M. *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (3rd ed.). Wiley.
2. SQLite Documentation — Window Functions (`DENSE_RANK`, `LAG`) and Foreign Key Support: https://www.sqlite.org/windowfunctions.html
3. Oracle SQL Language Reference — Analytic Functions & `NULLIF`/`NVL`: https://docs.oracle.com/en/database/oracle/oracle-database/
4. Pandas Documentation — DataFrame Cleaning & Aggregation: https://pandas.pydata.org/docs/
5. Streamlit & Plotly Documentation — Interactive Dashboards & `AppTest`: https://docs.streamlit.io/
6. Microsoft Learn — Star Schema Modeling & DAX `DIVIDE` Best Practices: https://learn.microsoft.com/en-us/power-bi/guidance/star-schema
