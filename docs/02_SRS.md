# Software Requirements Specification (SRS)
## IPL / Cricket Player Performance Dashboard (Project No. 21)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **IPL / Cricket Player Performance Dashboard**. It serves as the technical contract for building the ETL pipeline, Star Schema database, automated test suite, and interactive dashboard.

### 1.2 Scope
The system ingests raw IPL player and match performance records, cleans and validates them into a Star Schema (`dim_players`, `dim_matches`, `fact_player_performance`), reconciles KPI totals between Python and SQL, and presents interactive visualizations through Streamlit and Power BI.

### 1.3 Definitions & Abbreviations
- **SR (Strike Rate):** $\text{Runs Scored} / \text{Balls Faced} \times 100$ (defined as `0.0` or `NULL` when `balls_faced = 0` to prevent division by zero).
- **Batting Average:** $\text{Total Runs Scored} / \text{Number of Dismissals}$, where dismissals $= \text{Innings Played} - \text{Not Outs}$. If dismissals $= 0$ and runs $> 0$, batting average is reported cleanly (e.g., `N/A` or `Not Out` indicator rather than crashing).
- **Economy Rate:** $\text{Runs Conceded} / \text{Overs Bowled}$ (with valid cricket overs conversion, e.g., `3.4` overs $= 3 + 4/6 = 3.67$ overs).
- **ETL:** Extract, Transform, Load.
- **YoY:** Year-over-Year (season-over-season comparison).

---

## 2. Overall Description

### 2.1 Target Users
1. **Cricket Analysts / Coaches:** Evaluate player consistency, venue matchups, and all-rounder impact across seasons.
2. **Students / Evaluators (Academic Reviewers):** Inspect clean data engineering practices, SQL window functions, Python-vs-SQL reconciliation, and SRS compliance.
3. **Cricket Enthusiasts / Fans:** Explore Orange Cap / Purple Cap leaderboards and compare favorite players interactively.

### 2.2 Assumptions
- Raw input data covers multiple IPL seasons with identifiable match, player, batting, and bowling statistics.
- Each row in `fact_player_performance` represents a single player's performance in a specific match and innings.
- Cricket overs notation in source data uses standard `X.Y` format where `Y` represents balls in the partial over (`0` to `5`).
- Local execution environment supports Python 3.9+, SQLite 3, and Streamlit.

### 2.3 Constraints
- **Data Privacy & Licensing:** Only public, anonymized, or synthetically curated educational IPL datasets are stored in `data/raw/`.
- **Database Compatibility:** SQL scripts must run cleanly on SQLite for local automation while adhering to ANSI/Oracle SQL naming and query conventions.
- **No Live Dependency:** The dashboard must operate completely offline using local cleaned CSVs and the SQLite database once ETL completes.
- **Zero Tolerance for Silent Math Errors:** Division by zero (e.g., `balls_faced = 0`, `dismissals = 0`, `overs_bowled = 0`) must never produce unhandled exceptions, `NaN` leaks in UI tables, or `inf` values.

---

## 3. Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | **Raw Data Ingestion & Schema Validation:** Ingest raw player, match, and performance files from `data/raw/`, verifying required columns and flagging malformed or duplicate records. | High |
| **FR2** | **Data Cleaning & Edge-Case Handling:** Standardize team/venue names, impute or safely isolate missing ball counts, cast `is_not_out` flags cleanly, and validate cricket overs (`0 <= balls <= 5`). | High |
| **FR3** | **Star Schema Database Loading:** Load cleaned data into `dim_players`, `dim_matches`, and `fact_player_performance` tables in SQLite with primary and foreign key integrity. | High |
| **FR4** | **Accurate Batting & Bowling KPI Engine:** Compute total runs, dismissals, batting average (excluding not-out innings from the denominator), strike rate, wickets, maidens, and true bowling economy rate. | High |
| **FR5** | **Season Leaderboards with Tie Handling:** Generate season-wise Orange Cap (top run-scorers) and Purple Cap (top wicket-takers) rankings using `DENSE_RANK()` and deterministic tie-breakers (e.g., higher strike rate or lower economy). | High |
| **FR6** | **YoY Growth & Player Tier Classification:** Calculate season-over-season run/wicket percentage or absolute deltas and classify players into tiers (e.g., Elite, Consistent, Impact, Developing) based on multi-metric rules. | Medium |
| **FR7** | **Venue & All-Rounder Analytics:** Aggregate match scoring trends (average runs, fours, sixes, wickets) by `venue` and `city`, and score all-rounder impact combining batting and bowling contributions. | Medium |
| **FR8** | **Interactive Dashboard & Player Comparison:** Provide a Streamlit UI (and Power BI-compatible clean exports) with filters for `season`, `team`, `role`, and `venue`, plus a dedicated side-by-side Player Comparison page. | High |

---

## 4. Non-Functional Requirements

| ID | Requirement | Metric / How Measured |
| :--- | :--- | :--- |
| **NFR1** | **Calculation Accuracy & Reconciliation** | 100% exact match between Python/Pandas KPI outputs and SQL query results across all players and seasons (`diff == 0.00` for integers, `abs(diff) < 1e-4` for floats), verified via `pytest`. |
| **NFR2** | **Query & Dashboard Responsiveness** | Dashboard filter updates and SQL leaderboard queries complete in `<= 2.0 seconds` on the local dataset. |
| **NFR3** | **Data Integrity & Completeness** | 0 orphan foreign keys (`match_id`, `player_id`), 0 duplicate `perf_id` rows, and 0 `inf` or unhandled `NaN` values in displayed KPI tables. |
| **NFR4** | **Code Modularity & Maintainability** | ETL logic, SQL queries, tests, and UI code separated cleanly into `src/`, `sql/`, `tests/`, and `app/` with docstrings and passing unit tests (`>= 90%` core helper test pass rate, 100% suite pass). |
| **NFR5** | **Usability & Visual Clarity** | All charts and tables include clear titles, formatted numbers (2 decimal places for averages/strike rates), empty-state messages when filters return no rows, and consistent color coding. |

---

## 5. Data Requirements

1. **Star Schema Structure:** Data must conform strictly to the schema defined in `docs/Data_Dictionary.md` (`dim_players`, `dim_matches`, `fact_player_performance`).
2. **Referential Integrity:** Every `player_id` and `match_id` in `fact_player_performance` must exist in `dim_players` and `dim_matches`, respectively.
3. **Domain Constraints:**
   - `runs_scored >= 0`, `balls_faced >= 0`, `fours >= 0`, `sixes >= 0`.
   - Boundary consistency: `(fours * 4 + sixes * 6) <= runs_scored`.
   - `is_not_out` must be boolean/binary (`0` or `1`).
   - `wickets_taken >= 0` and `wickets_taken <= 10`, `runs_conceded >= 0`, `maidens >= 0`.
   - `overs_bowled >= 0` with decimal part `.0` through `.5` only.
4. **Clean Storage:** Processed tables must be saved in `data/clean/` (CSV format) and synchronized with the SQLite database for reproducible querying by both Streamlit and Power BI.

---

## 6. Acceptance Criteria

The project will be accepted as complete when all of the following conditions are verified and documented:

1. **5-Sample-Player KPI Verification:** Manually and programmatically verify total runs, dismissals, batting average, and strike rate for **5 sample players** (including at least one player with not-out innings and one edge case such as zero balls faced or zero dismissals), confirming **100% agreement** across raw expected math, Pandas output, and SQL query output.
2. **Top Performers by Season:** The system accurately outputs the top run-scorers (Orange Cap race) and top wicket-takers (Purple Cap race) for every season in the dataset, properly displaying tied ranks without dropping tied players.
3. **Player Comparison Page:** The Streamlit dashboard includes a working **Player Comparison** view allowing a user to select 2 or more players and compare their career/season runs, batting average, strike rate, wickets, economy rate, and YoY trend charts side-by-side.
4. **Business Question Coverage:** All 7 business questions defined in `docs/01_Synopsis.md` are answered via documented SQL queries in `sql/` and reflected in dashboard views or `reports/`.
5. **Automated Test Suite Pass:** Running `pytest` in `tests/` passes 100% of schema, edge-case, and Python-vs-SQL reconciliation checks with zero failures.
