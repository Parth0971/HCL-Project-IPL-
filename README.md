# IPL / Cricket Player Performance Dashboard (Project No. 21)

An end-to-end **B.Tech 2nd-Year Data Analytics** project implementing reproducible ETL data cleaning, Star Schema relational modeling (SQLite with Oracle SQL parity), window-function SQL analytics, automated `pytest` reconciliation, an annotated Jupyter Notebook, a Power BI blueprint, and a 3-tab interactive **Streamlit** dashboard.

---

## Key Results & Verified KPIs

All metrics below are verified from [`reports/kpis.json`](reports/kpis.json), [`data/clean/data_quality_log.csv`](data/clean/data_quality_log.csv), and [`reports/test_results.csv`](reports/test_results.csv):

- **Coverage:** `220` matches across IPL seasons `2018–2025`, `18` star players, `977` cleaned match-player-innings records (from `992` raw rows).
- **Tournament Totals:** `22,429` runs (`841` fours, `920` sixes), `595` wickets, overall batting Strike Rate `138.05`, overall bowling Economy `8.03`.
- **Top Run Scorer:** **Virat Kohli** — `2,279` runs (`58` innings, `18` not-outs, `40` dismissals, `56.98` Batting Average, `136.71` Strike Rate).
- **Top Wicket Taker:** **Rashid Khan** — `98` wickets in `212.2` overs (`7.40` Economy Rate, `13.00` Bowling Strike Rate).
- **Best Frontline Economy:** **Jasprit Bumrah** — `7.26` Economy across `211.1` overs (`83` wickets).
- **Not-Out Edge Case Leader:** **MS Dhoni** — `1,920` runs with `32` not-outs (`30` dismissals) yielding a `64.00` Batting Average.
- **Data Quality & Testing:** `75` anomalous entries repaired across 8 cleaning rules; `7/7` automated tests passed (`0.00%` Python-vs-SQL discrepancy).

---

## Folder Structure

```text
HCL Project (IPL)/
├── app/
│   └── streamlit_app.py              # 3-tab interactive Streamlit & Plotly dashboard
├── data/
│   ├── raw/                          # Raw generated CSVs with intentional anomalies
│   ├── clean/                        # Cleaned Star Schema CSVs + data_quality_log.csv
│   └── cricket_analytics.db          # SQLite Star Schema database
├── docs/
│   ├── 01_Synopsis.md                # Problem statement, 4 objectives, 7 business questions, 6-week plan
│   ├── 02_SRS.md                     # Functional (FR1-FR8), Non-Functional (NFR1-NFR5), Acceptance Criteria
│   ├── 03_Report.md                  # Formal final project report (Sections 1-11)
│   ├── Data_Dictionary.md            # Star Schema table definitions & KPI edge-case rules
│   └── PowerBI_Guide.md              # Power BI Desktop setup, DAX measures, 3-page layout
├── notebooks/
│   └── Analysis.ipynb                # Executed notebook with embedded tables & 4 charts
├── reports/
│   ├── chart_1_season_runs_trend.png # Season runs & boundary scoring trend
│   ├── chart_2_top_batsmen.png       # Top 10 run scorers horizontal bar chart
│   ├── chart_3_top_bowlers.png       # Top 10 wicket takers & economy comparison
│   ├── chart_4_venue_performance.png # Venue-wise average runs per match
│   ├── kpis.json                     # Reconciled overall & 5-player verification KPIs
│   ├── query_1.csv .. query_7.csv    # Exported SQL query results for 7 business questions
│   └── test_results.csv              # Automated test pass/fail audit table
├── sql/
│   ├── schema.sql                    # SQLite Star Schema DDL + ER diagram + Oracle SQL notes
│   └── queries.sql                   # 7 analytical SQL queries (DENSE_RANK, LAG, CASE, NULLIF)
├── src/
│   ├── 01_generate_data.py           # Seed-42 synthetic IPL generator + anomaly injection
│   ├── 02_clean_data.py              # Deterministic cleaning pipeline & quality logging
│   ├── 03_load_sql.py                # SQLite loader & query_1..7 CSV exporter
│   └── 04_analysis_charts.py         # KPI computation (kpis.json) & 300 DPI chart generator
├── tests/
│   └── test_pipeline.py              # 7-case pytest & standalone reconciliation suite
└── README.md                         # Project overview, run guide, & Viva Q&A
```

---

## How to Run in 5 Steps

Ensure Python 3.10+ is installed with `pandas`, `numpy`, `matplotlib`, `plotly`, `streamlit`, and `pytest`.

```bash
# Step 1: Generate raw IPL datasets (seed 42) with controlled anomalies
python src/01_generate_data.py

# Step 2: Clean raw data into data/clean/ and generate data_quality_log.csv
python src/02_clean_data.py

# Step 3: Build SQLite Star Schema (data/cricket_analytics.db) and export query_1..7.csv
python src/03_load_sql.py

# Step 4: Generate reports/kpis.json, 4 PNG charts, and run the 7 automated tests
python src/04_analysis_charts.py
pytest tests/test_pipeline.py -v

# Step 5: Launch the interactive Streamlit dashboard
streamlit run app/streamlit_app.py
```

*(Optional)* Execute the standalone test table runner (`python tests/test_pipeline.py`) to regenerate `reports/test_results.csv`.

---

## Data Source & Assumptions

- **Data Source:** Deterministically generated synthetic IPL dataset (`Seasons 2018–2025`, random seed `42`) modeled around `18` real-world star players and `8` canonical IPL franchises/venues.
- **Key Assumptions:**
  1. Each row in `fact_player_performance` represents a single player's batting and bowling summary for one match and innings (`UNIQUE (match_id, player_id, innings_no)`).
  2. Overs bowled use standard cricket `X.Y` notation where `Y` (`0–5`) denotes legal deliveries in an incomplete over, converted to exact balls (`X * 6 + Y`) before computing Economy Rate.
  3. Rows with `runs_scored = 0, balls_faced = 0, is_not_out = 1` represent "Did Not Bat" appearances and are excluded from batting innings and not-out counts.

---

## AI Usage Disclosure

AI assistance was used during this project to help structure modular Python ETL boilerplate, format Markdown technical documentation (`Synopsis`, `SRS`, `Data Dictionary`, `Power BI Guide`, and `Report`), and scaffold `pytest` assertions. All data generation, cleaning rules, SQL window queries, rounding parity checks, notebook execution, and dashboard verification runs were executed locally and validated strictly against actual script and database outputs.

---

## Power BI & Streamlit Preview Notes

- **Streamlit Dashboard (`app/streamlit_app.py`):** Features global sidebar filters (Season, Team, Role, Minimum Innings), **Tab 1: Tournament Overview** (5 KPI cards + 3 interactive Plotly charts), **Tab 2: Head-to-Head Player Comparison** (Player A vs. Player B stat cards + normalized 0–100 Radar and Grouped Bar charts), and **Tab 3: Data Quality & SQL Explorer** (`data_quality_log.csv` + downloadable `query_1..7.csv`).
- **Power BI Implementation (`docs/PowerBI_Guide.md`):** Documents Power Query ingestion of `data/clean/`, `1:*` single-direction Star Schema relationships, `dim_date` marking, 7 error-safe DAX measures (`DIVIDE`, `BLANK()`), and a 3-page report layout with drill-through.
- **Static Analytical Charts (`reports/`):** High-resolution `300 DPI` PNG previews are available in `reports/chart_1_season_runs_trend.png` through `reports/chart_4_venue_performance.png` and embedded inside `notebooks/Analysis.ipynb`.

---

## Viva Readiness Q&A (10 Technical Questions)

1. **Q: Why did you choose a Star Schema (`dim_players`, `dim_matches`, `fact_player_performance`) instead of a single flat CSV?**  
   **A:** A Star Schema eliminates redundant storage of player bio and stadium metadata across `977` fact rows, enforces `PRIMARY KEY` and `FOREIGN KEY` integrity, speeds up slicing by `season`, `team`, `role`, and `venue`, and maps directly to Power BI's optimal `1:*` single-direction filter model.

2. **Q: How does your Batting Average calculation handle the `is_not_out` edge case?**  
   **A:** In cricket, undefeated innings do not count as dismissals. We compute `Dismissals = Innings Batted - Not-Outs` (`SUM(CASE WHEN is_not_out = 0 THEN 1 ELSE 0 END)`) and wrap the denominator in `NULLIF(dismissals, 0)` in SQL (and `DIVIDE(..., [Dismissals], BLANK())` in DAX) so zero dismissals never causes a division-by-zero crash. For example, MS Dhoni's `32` not-outs across `62` innings raise his batting average to `64.00`.

3. **Q: How did you handle missing or zero `balls_faced` when `runs_scored > 0`?**  
   **A:** Rather than silently dropping valid run-scoring innings, `src/02_clean_data.py` imputes `balls_faced = max(1, round(runs_scored / 1.35))` (a 135.0 Strike Rate baseline) for the `10` affected rows and logs the exact count in `data_quality_log.csv`, ensuring Strike Rate never divides by zero.

4. **Q: Why did you use `DENSE_RANK()` instead of `RANK()` or `ROW_NUMBER()` for leaderboards?**  
   **A:** `ROW_NUMBER()` arbitrarily breaks ties, and `RANK()` skips subsequent rank numbers after a tie (e.g., `7, 7, 9`). `DENSE_RANK()` assigns tied players the exact same rank without skipping the next rank (`7, 7, 8` in `query_2.csv` for Sunil Narine and Hardik Pandya tied at `51` wickets, followed by Andre Russell at `8`).

5. **Q: How does `LAG()` help track Year-over-Year (YoY) player growth in `query_4.csv`?**  
   **A:** `LAG(total_runs) OVER (PARTITION BY player_id ORDER BY season)` fetches each player's previous season run total on the same row without a self-join, enabling clean computation of `run_diff` and `yoy_growth_pct` (`NULL` for a player's first season, avoiding misleading `0%` spikes).

6. **Q: Why is `overs_bowled` converted into balls before calculating Bowling Economy?**  
   **A:** Cricket overs use base-6 partial notation (`3.4` overs means 3 overs and 4 balls = `3.67` decimal overs, not `3.40`). Converting `overs_bowled` into `balls_bowled = whole * 6 + part` and computing `(runs_conceded * 6.0) / balls_bowled` guarantees exact Economy Rates (`7.26` for Bumrah, `7.40` for Rashid Khan).

7. **Q: What subtle rounding mismatch did you discover between Python and SQLite, and how did you fix it?**  
   **A:** Python's built-in `round()` uses round-half-to-even (`105.625 -> 105.62` for Jasprit Bumrah's Strike Rate), whereas SQLite's `ROUND()` uses round-half-away-from-zero (`105.625 -> 105.63`). Using `Decimal(..., ROUND_HALF_UP)` in Python achieved `0.00` discrepancy across all metrics.

8. **Q: Why did you pass `keep_default_na=False` when reading `dim_players.csv`?**  
   **A:** Pandas automatically parses the literal string `"None"` (used for `bowling_style` of pure batters/wicketkeepers like Virat Kohli and MS Dhoni) as `NaN` unless `keep_default_na=False` is specified. Disabling default NA coercion keeps `"None"` intact for both SQL constraints and dashboard filters.

9. **Q: What SQL changes are required to run `sql/schema.sql` and `sql/queries.sql` on Oracle SQL?**  
   **A:** In Oracle, replace `TEXT` with `VARCHAR2(100)`, `INTEGER`/`REAL` with `NUMBER`, `CAST(... AS INTEGER)` with `TRUNC(...)`, `COALESCE` with `NVL` (optional since `COALESCE` is ANSI), and `LIMIT 10` with `FETCH FIRST 10 ROWS ONLY`. Window functions (`DENSE_RANK`, `LAG`) and `NULLIF` work identically.

10. **Q: How does `tests/test_pipeline.py` prove the pipeline is production-reliable?**  
    **A:** It runs 7 automated checks (`TC01`–`TC07`) after cleaning and SQL loading—verifying zero duplicate PKs, zero nulls in required fields, valid numeric/boundary ranges, 100% foreign-key integrity, `0.00%` Python-vs-SQL total discrepancy (`22,429` runs and `595` wickets), exact 5-player KPI accuracy, and `DENSE_RANK()` tie handling.
