# Project Synopsis: IPL / Cricket Player Performance Dashboard

**Project No.:** 21  
**Course / Level:** B.Tech 2nd-Year Data Analytics Project  
**Role:** Senior Data Analyst  

---

## 1. Problem Statement

Franchise analysts, coaches, and cricket fans struggle to evaluate IPL batting and bowling consistency across multiple seasons because raw match records are fragmented and lack standardized aggregation logic. Simple season totals often misrepresent player efficiency when edge cases—such as not-out innings in batting averages, rank ties in leaderboard standings, and missing or zero ball counts in strike-rate calculations—are handled inconsistently. This project builds an end-to-end data pipeline, star-schema database, and interactive analytics dashboard to produce reconciled, transparent, and season-comparable player performance metrics.

---

## 2. Measurable Objectives

1. **100% Data Reconciliation:** Achieve 100% match-level and player-level reconciliation between Python (Pandas) transformation outputs and SQLite / Oracle SQL analytical queries for total runs, wickets, and innings played.
2. **Accurate Metric Computation (15+ Players):** Compute standardized batting averages (handling not-out innings), strike rates (guarding against zero or missing balls faced), and bowling economy rates across at least 15 active IPL players covering multiple roles.
3. **Multi-Season Trend Tracking:** Track season-over-season (YoY) player performance growth and team/venue scoring trends across at least 3 IPL seasons without duplicate or orphan records.
4. **Interactive Dashboard Delivery:** Build a responsive, multi-filter analytics dashboard in Streamlit (with Power BI-ready clean datasets) supporting player comparisons, season filtering, and leaderboard tie-handling in under 2 seconds per query.

---

## 3. Business Questions

The analytics pipeline and dashboard are designed to answer the following 7 core business questions:

1. **Top Run-Scorers:** Who are the highest overall and per-season run-scorers, and how do their batting averages and strike rates compare?
2. **Top Wicket-Takers:** Which bowlers lead in total wickets taken, and who maintains the best bowling economy and strike rate under high-volume overs?
3. **Orange & Purple Cap Leaders:** Who wins the season-wise Orange Cap (most runs) and Purple Cap (most wickets), and how are tie-breakers (e.g., better strike rate or economy) resolved?
4. **Year-over-Year (YoY) Player Growth:** Which players show the strongest season-over-season improvement or decline in batting strike rate, average, or wicket-taking efficiency?
5. **Player Tier Classification:** How can players be segmented into performance tiers (e.g., Elite, Consistent, Emerging, Impact) using composite batting and bowling thresholds?
6. **Venue Scoring Trends:** How do average innings scores, boundary percentages (fours and sixes), and wicket rates vary across different IPL stadiums and cities?
7. **All-Rounder Impact:** Which players deliver balanced dual-discipline impact (contributing meaningful runs and wickets in the same season or match) compared to pure specialists?

---

## 4. Project Scope

### In-Scope
- Designing a clean 3-table Star Schema (`dim_players`, `dim_matches`, `fact_player_performance`).
- Building a reproducible Python/Pandas ETL pipeline to clean raw match/player data, handle nulls, standardize team/venue names, and enforce validation rules.
- Loading cleaned data into SQLite (compatible with Oracle SQL syntax standards) and writing analytical SQL views/queries for all 7 business questions.
- Implementing automated data-quality and Python-vs-SQL reconciliation tests using `pytest`.
- Developing an interactive Streamlit dashboard and exporting clean CSV/Parquet tables for Power BI reporting.

### Out-of-Scope
- Live ball-by-ball streaming or real-time match API scraping during active broadcasts.
- Predictive machine learning models for match outcome forecasting or fantasy-point optimization.
- Player auction pricing, contract valuation, or injury/fitness medical analytics.
- User authentication, role-based access control, or cloud multi-tenant deployment.

---

## 5. Tools & Technology Stack

| Layer | Tools / Technologies | Purpose |
| :--- | :--- | :--- |
| **Programming & ETL** | Python 3.x, Pandas, NumPy | Data ingestion, cleaning, edge-case handling, and KPI calculation |
| **Database & Querying** | SQLite / Oracle SQL | Star-schema storage, constraints, views, window functions, and rankings |
| **BI & Visualization** | Streamlit, Power BI (Desktop) | Interactive player comparison, season filtering, and executive dashboards |
| **Exploration & Testing** | Jupyter Notebooks, Pytest | Exploratory Data Analysis (EDA), unit tests, and SQL-vs-Python reconciliation |
| **Documentation** | Markdown, Git | Synopsis, SRS, Data Dictionary, and version-controlled project tracking |

---

## 6. 6-Week Work Plan

| Week | Phase | Key Deliverables | Milestone / Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Week 1** | **Project Setup & Design** | Directory structure, Synopsis (`01_Synopsis.md`), SRS (`02_SRS.md`), Data Dictionary (`Data_Dictionary.md`) | Approved Star Schema and requirements baseline |
| **Week 2** | **Data Sourcing & EDA** | Raw datasets in `data/raw/`, EDA notebook in `notebooks/` profiling nulls, duplicates, and edge cases | Complete data quality report with cleaning rules defined |
| **Week 3** | **ETL Pipeline & Cleaning** | Modular Python ETL scripts in `src/`, validated datasets in `data/clean/` | Zero schema violations; all not-out and zero-ball edge cases handled |
| **Week 4** | **SQL Schema & Analytics** | DDL scripts, views, and 7 business-question queries in `sql/` (SQLite & Oracle-compatible SQL) | All 7 business queries tested with window functions (`DENSE_RANK`) |
| **Week 5** | **Testing & Dashboarding** | `pytest` reconciliation suite in `tests/`, interactive Streamlit app in `app/`, Power BI model | 100% Python-vs-SQL reconciliation pass; working dashboard filters |
| **Week 6** | **Reporting & Final Review** | Executive analytical summary in `reports/`, Power BI/Streamlit screenshots, final demo prep | All acceptance criteria verified and project sign-off complete |

---

## 7. Expected Outcome

By the end of Week 6, the project will deliver a well-documented, test-verified analytics solution that transforms raw IPL player performance records into reliable, actionable insights. Users will be able to explore season-by-season Orange and Purple Cap races, inspect venue scoring patterns, compare players side-by-side, and verify every metric against transparent SQL and Python logic.
