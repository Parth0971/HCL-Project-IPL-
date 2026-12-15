# Data Dictionary: Star Schema Specification
## IPL / Cricket Player Performance Dashboard (Project No. 21)

---

## 1. Star Schema Overview

The analytical database follows a classic **Star Schema** optimized for OLAP slicing by player, team, season, and venue:

- **Dimension Table 1 (`dim_players`):** Stores descriptive attributes of each cricket player. Primary Key: `player_id`.
- **Dimension Table 2 (`dim_matches`):** Stores match-level metadata including season, venue, participating teams, and outcome. Primary Key: `match_id`.
- **Fact Table (`fact_player_performance`):** Stores match-innings grain batting and bowling metrics linked to `dim_matches` and `dim_players`. Primary Key: `perf_id`; Foreign Keys: `match_id`, `player_id`.

```text
  dim_players (1) ────────< (M) fact_player_performance (M) >──────── (1) dim_matches
   [player_id]                 [perf_id, match_id, player_id]              [match_id]
```

---

## 2. Star Schema Data Dictionary

| Table | Column | Data Type | Description | Example / Validation Rule |
| :--- | :--- | :--- | :--- | :--- |
| `dim_players` | `player_id` | `INTEGER` / `VARCHAR(20)` | Unique identifier for each player (Primary Key). | `101` or `'PLY_101'`; `NOT NULL`, `UNIQUE` |
| `dim_players` | `player_name` | `VARCHAR(100)` | Full standardized name of the player. | `'Virat Kohli'`; `NOT NULL`, trimmed non-empty string |
| `dim_players` | `team` | `VARCHAR(60)` | Primary or current IPL franchise name for the player. | `'Royal Challengers Bengaluru'`; `NOT NULL`, standardized franchise list |
| `dim_players` | `role` | `VARCHAR(30)` | Playing role classification of the player. | `'Batsman'`; allowed: `'Batsman'`, `'Bowler'`, `'All-Rounder'`, `'Wicketkeeper'` |
| `dim_players` | `batting_style` | `VARCHAR(30)` | Player's batting hand orientation. | `'Right-Hand Bat'`; allowed: `'Right-Hand Bat'`, `'Left-Hand Bat'` |
| `dim_players` | `bowling_style` | `VARCHAR(50)` | Player's bowling arm and delivery type. | `'Right-Arm Fast'`, `'Left-Arm Orthodox'`, `'None'` if non-bowler |
| `dim_players` | `nationality` | `VARCHAR(50)` | Country represented by the player (used for Domestic vs Overseas splits). | `'India'`, `'Australia'`; `NOT NULL` |
| `dim_matches` | `match_id` | `INTEGER` / `VARCHAR(20)` | Unique identifier for each IPL match (Primary Key). | `2023001`; `NOT NULL`, `UNIQUE` |
| `dim_matches` | `season` | `INTEGER` | IPL edition year in which the match was played. | `2023`; `NOT NULL`, 4-digit year (`2008 <= season <= 2030`) |
| `dim_matches` | `match_date` | `DATE` | Calendar date on which the match took place. | `'2023-04-02'`; `NOT NULL`, ISO-8601 format `YYYY-MM-DD` |
| `dim_matches` | `venue` | `VARCHAR(120)` | Standardized stadium name hosting the match. | `'M. Chinnaswamy Stadium'`; `NOT NULL`, canonical venue mapping |
| `dim_matches` | `city` | `VARCHAR(60)` | City where the stadium is located. | `'Bengaluru'`; `NOT NULL` |
| `dim_matches` | `team1` | `VARCHAR(60)` | First participating franchise team. | `'Mumbai Indians'`; `NOT NULL`, `team1 <> team2` |
| `dim_matches` | `team2` | `VARCHAR(60)` | Second participating franchise team. | `'Chennai Super Kings'`; `NOT NULL`, `team2 <> team1` |
| `dim_matches` | `winner` | `VARCHAR(60)` | Winning team name, or `'No Result'` / `'Tie'` if undecided. | `'Chennai Super Kings'`; must be `team1`, `team2`, `'No Result'`, or `'Tie'` |
| `fact_player_performance` | `perf_id` | `INTEGER` | Surrogate unique identifier for a player-match-innings record (Primary Key). | `1`; `NOT NULL`, `UNIQUE`, `> 0` |
| `fact_player_performance` | `match_id` | `INTEGER` / `VARCHAR(20)` | Reference to the match in `dim_matches` (Foreign Key). | `2023001`; `NOT NULL`, must exist in `dim_matches(match_id)` |
| `fact_player_performance` | `player_id` | `INTEGER` / `VARCHAR(20)` | Reference to the player in `dim_players` (Foreign Key). | `101`; `NOT NULL`, must exist in `dim_players(player_id)` |
| `fact_player_performance` | `innings_no` | `INTEGER` | Innings sequence within the match (`1` = 1st innings, `2` = 2nd innings, `3/4` = Super Over). | `1`; `NOT NULL`, `innings_no IN (1, 2, 3, 4)` |
| `fact_player_performance` | `runs_scored` | `INTEGER` | Total runs scored by the batter in the innings. | `82`; `NOT NULL`, `>= 0` |
| `fact_player_performance` | `balls_faced` | `INTEGER` | Legal deliveries faced by the batter in the innings. | `49`; `>= 0` (`NULL` or `0` treated safely in strike rate calculation) |
| `fact_player_performance` | `fours` | `INTEGER` | Number of 4-run boundaries hit by the batter. | `6`; `NOT NULL`, `>= 0` and `(fours * 4 + sixes * 6) <= runs_scored` |
| `fact_player_performance` | `sixes` | `INTEGER` | Number of 6-run maximums hit by the batter. | `5`; `NOT NULL`, `>= 0` and `(fours * 4 + sixes * 6) <= runs_scored` |
| `fact_player_performance` | `is_not_out` | `BOOLEAN` / `INTEGER` | Indicator of whether the batter remained undefeated (`1` = Not Out, `0` = Out). | `1`; `NOT NULL`, `IN (0, 1)` |
| `fact_player_performance` | `overs_bowled` | `DECIMAL(4,1)` | Overs bowled in standard cricket notation (`X.0` to `X.5`). | `4.0` or `3.4`; `NOT NULL`, `>= 0.0`, fractional digit `<= 5` |
| `fact_player_performance` | `runs_conceded` | `INTEGER` | Total runs conceded by the bowler during the spell. | `28`; `NOT NULL`, `>= 0` |
| `fact_player_performance` | `wickets_taken` | `INTEGER` | Number of wickets credited to the bowler in the innings. | `3`; `NOT NULL`, `0 <= wickets_taken <= 10` |
| `fact_player_performance` | `maidens` | `INTEGER` | Number of maiden overs (0 runs conceded off the bat/bowler) bowled. | `1`; `NOT NULL`, `0 <= maidens <= FLOOR(overs_bowled)` |

---

## 3. Derived KPI Formulas & Edge-Case Rules

| Metric | Formula | Edge-Case Handling Rule |
| :--- | :--- | :--- |
| **Dismissals** | `SUM(CASE WHEN is_not_out = 0 THEN 1 ELSE 0 END)` | Only counted when the player actually batted (`balls_faced > 0` or `runs_scored > 0` or `is_not_out = 0`). |
| **Batting Average** | `SUM(runs_scored) / NULLIF(Dismissals, 0)` | If `Dismissals = 0`, return `NULL` (displayed as `N/A` or `*` in UI) to prevent division by zero. |
| **Batting Strike Rate** | `(SUM(runs_scored) * 100.0) / NULLIF(SUM(balls_faced), 0)` | If `balls_faced` is `0` or `NULL`, return `0.00` or `NULL` safely instead of `Infinity`/`NaN`. |
| **Decimal Overs** | `FLOOR(overs_bowled) + ((overs_bowled - FLOOR(overs_bowled)) * 10.0) / 6.0` | Converts cricket notation (e.g., `3.3` overs = `3.5` true overs) before calculating economy. |
| **Bowling Economy** | `SUM(runs_conceded) / NULLIF(SUM(Decimal Overs), 0)` | If `overs_bowled = 0`, return `NULL` (non-bowler or did not bowl). |
