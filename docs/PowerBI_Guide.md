# Power BI Implementation Guide
## IPL / Cricket Player Performance Dashboard (Project No. 21)

---

## 1. Step-by-Step Setup in Power BI Desktop

### Step 1: Load Cleaned CSV Datasets
1. Open **Power BI Desktop** and select **Home → Get Data → Text/CSV**.
2. Load each of the three cleaned files from `data/clean/`:
   - `dim_players.csv`
   - `dim_matches.csv`
   - `fact_player_performance.csv`
3. In the preview dialog, click **Transform Data** (Power Query Editor) for each table:
   - Verify **Use First Row as Headers** is applied.
   - Confirm data types:
     - `dim_players`: `player_id` (`Whole Number`), text columns (`Text`).
     - `dim_matches`: `match_id` (`Whole Number`), `season` (`Whole Number`), `match_date` (`Date`), text columns (`Text`).
     - `fact_player_performance`: `overs_bowled` (`Decimal Number`), all IDs/counts/runs/wickets (`Whole Number`).
   - Click **Home → Close & Apply**.

### Step 2: Configure Star Schema Relationships (`1:*`, Single Direction)
1. Switch to **Model View** (left sidebar icon).
2. Drag and verify the following relationships:
   - `dim_players[player_id]` → `fact_player_performance[player_id]`
     - **Cardinality:** One-to-Many (`1:*`)
     - **Cross-filter direction:** `Single` (filters flow from `dim_players` down to `fact_player_performance`).
   - `dim_matches[match_id]` → `fact_player_performance[match_id]`
     - **Cardinality:** One-to-Many (`1:*`)
     - **Cross-filter direction:** `Single` (filters flow from `dim_matches` down to `fact_player_performance`).
3. Ensure **Make this relationship active** is checked on both links.

### Step 3: Create and Mark a Date Table
1. Go to **Modeling → New Table** and create a dedicated `dim_date` table covering all match dates:
   ```dax
   dim_date =
   ADDCOLUMNS (
       CALENDAR ( MIN ( dim_matches[match_date] ), MAX ( dim_matches[match_date] ) ),
       "Year", YEAR ( [Date] ),
       "Month Number", MONTH ( [Date] ),
       "Month Name", FORMAT ( [Date], "MMM" ),
       "Season", YEAR ( [Date] )
   )
   ```
2. In **Model View**, connect `dim_date[Date]` (`1`) → `dim_matches[match_date]` (`*`) with **Single** cross-filter direction.
3. Select `dim_date`, go to **Table Tools → Mark as date table**, choose `Date` as the date column, and click **OK**.

---

## 2. Core DAX Measures

Create a dedicated measures table (**Home → Enter Data → Name: `_Measures` → Load**) and add each measure via **New Measure**:

```dax
Total Runs =
SUM ( fact_player_performance[runs_scored] )
```
- **Explanation:** Sums all runs scored across the active filter context (season, team, player, or venue).

```dax
Dismissals =
CALCULATE (
    COUNTROWS ( fact_player_performance ),
    fact_player_performance[is_not_out] = 0
)
```
- **Explanation:** Counts only innings where the batter was dismissed (`is_not_out = 0`), excluding undefeated innings from the batting average denominator.

```dax
Batting Average =
DIVIDE ( [Total Runs], [Dismissals], BLANK () )
```
- **Explanation:** Safely divides total runs by dismissals using `DIVIDE`, returning `BLANK()` instead of an error when a player has zero dismissals.

```dax
Strike Rate =
DIVIDE (
    [Total Runs] * 100,
    SUM ( fact_player_performance[balls_faced] ),
    0
)
```
- **Explanation:** Computes runs scored per 100 balls faced while safely returning `0` if `balls_faced` totals zero.

```dax
Total Wickets =
SUM ( fact_player_performance[wickets_taken] )
```
- **Explanation:** Aggregates total wickets credited to bowlers across the selected matches or seasons.

```dax
Total Balls Bowled =
SUMX (
    fact_player_performance,
    INT ( fact_player_performance[overs_bowled] ) * 6
        + ROUND ( ( fact_player_performance[overs_bowled] - INT ( fact_player_performance[overs_bowled] ) ) * 10, 0 )
)
```
- **Explanation:** Converts cricket `X.Y` overs notation into exact legal deliveries before computing true bowling economy.

```dax
Bowling Economy =
DIVIDE (
    SUM ( fact_player_performance[runs_conceded] ) * 6,
    [Total Balls Bowled],
    BLANK ()
)
```
- **Explanation:** Calculates runs conceded per true 6-ball over, returning `BLANK()` for players who have not bowled.

---

## 3. 3-Page Power BI Report Layout

### Page 1: Executive Overview
- **Top Slicers (Horizontal Dropdowns):** `dim_matches[season]`, `dim_players[team]`, `dim_players[role]`.
- **KPI Cards (Top Row, 5 Cards):** `Total Runs`, `Total Wickets`, `Strike Rate`, `Batting Average`, `Bowling Economy`.
- **Visual 1 (Left, Bar Chart):** *Clustered Bar Chart* — Top 10 Run Scorers (`dim_players[player_name]` vs `[Total Runs]`, tooltip: `[Batting Average]`, `[Strike Rate]`).
- **Visual 2 (Right, Bar Chart):** *Clustered Bar Chart* — Top 10 Wicket Takers (`dim_players[player_name]` vs `[Total Wickets]`, tooltip: `[Bowling Economy]`).
- **Visual 3 (Bottom, Table):** *Summary Matrix/Table* — Player leaderboard with conditional formatting bars on `Total Runs` and `Total Wickets`.

### Page 2: Season & Venue Trends
- **Top Slicers:** `dim_matches[season]`, `dim_matches[city]`, `dim_players[nationality]`.
- **Visual 1 (Top-Left, Line & Clustered Column Chart):** Season-by-Season `[Total Runs]` (columns) and `[Total Wickets]` (line) by `dim_matches[season]`.
- **Visual 2 (Top-Right, Clustered Bar Chart):** Venue Scoring Comparison (`dim_matches[venue]` vs Average Runs per Match via `DIVIDE([Total Runs], DISTINCTCOUNT(dim_matches[match_id]))`).
- **Visual 3 (Bottom, Stacked Bar Chart):** Boundary Breakdown (`SUM(fours) * 4` vs `SUM(sixes) * 6`) across venues or seasons.

### Page 3: Player Comparison & Drill-Through
- **Drill-Through Configuration:** Add `dim_players[player_name]` to the **Drill-through** field well on Page 3 so users can right-click any player on Page 1 or Page 2 to jump directly to their profile.
- **Slicers (When Viewed Standalone):** Two independent player slicers or a multi-select `dim_players[player_name]` slicer alongside `dim_matches[season]`.
- **Visual 1 (Top, Multi-Row Cards):** Player Profile card (`team`, `role`, `batting_style`, `bowling_style`, `nationality`) + Batting & Bowling KPI cards.
- **Visual 2 (Bottom-Left, Line Chart):** Season-over-Season `[Total Runs]` and `[Strike Rate]` trajectory across `dim_matches[season]`.
- **Visual 3 (Bottom-Right, Scatter Chart):** Batting Consistency Matrix (`[Batting Average]` on X-axis, `[Strike Rate]` on Y-axis, bubble size = `[Total Runs]`, legend = `dim_players[role]`).

---

## 4. Recommended Color Palette & Design Tips
- **Primary Blue (Batting / Runs):** `#2563EB`
- **Accent Orange (Wickets / Highlights):** `#EA580C`
- **Success Emerald (Economy / Tiers):** `#059669`
- **Canvas Background:** `#F8FAFC` with pure white (`#FFFFFF`) visual cards, `8px` rounded corners, and subtle `#E2E8F0` borders.
- **Formatting Rule:** Format `Total Runs` and `Total Wickets` with zero decimals (`#,0`), and `Batting Average`, `Strike Rate`, and `Bowling Economy` to two decimals (`0.00`).
