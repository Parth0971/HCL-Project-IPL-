-- ============================================================================
-- queries.sql
-- Analytical SQL Queries for IPL / Cricket Player Performance Dashboard
-- Answers all 7 Business Questions defined in docs/01_Synopsis.md
-- Compatible with SQLite 3 (Oracle SQL equivalents noted in comments)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1 (top_batsmen): Top 10 Run Scorers
-- Uses CASE for batting innings/not-outs, NULLIF to avoid zero-division in
-- Batting Average and Strike Rate, and DENSE_RANK() to preserve tied ranks.
-- Oracle note: Replace COALESCE with NVL if preferred; NULLIF and DENSE_RANK
--              are identical in Oracle SQL.
-- ----------------------------------------------------------------------------
WITH batting_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.team,
        p.role,
        SUM(CASE WHEN f.balls_faced > 0 OR f.runs_scored > 0 OR f.is_not_out = 0 THEN 1 ELSE 0 END) AS innings,
        SUM(CASE WHEN (f.balls_faced > 0 OR f.runs_scored > 0 OR f.is_not_out = 0) AND f.is_not_out = 1 THEN 1 ELSE 0 END) AS not_outs,
        SUM(CASE WHEN f.is_not_out = 0 THEN 1 ELSE 0 END) AS dismissals,
        SUM(f.runs_scored) AS total_runs,
        SUM(f.balls_faced) AS balls_faced,
        SUM(f.fours) AS total_fours,
        SUM(f.sixes) AS total_sixes
    FROM fact_player_performance f
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.team, p.role
)
SELECT
    DENSE_RANK() OVER (ORDER BY total_runs DESC) AS batting_rank,
    player_id,
    player_name,
    team,
    role,
    innings,
    not_outs,
    dismissals,
    total_runs,
    balls_faced,
    ROUND(total_runs * 1.0 / NULLIF(innings - not_outs, 0), 2) AS batting_average,
    ROUND(COALESCE(total_runs * 100.0 / NULLIF(balls_faced, 0), 0.0), 2) AS strike_rate,
    total_fours,
    total_sixes
FROM batting_agg
ORDER BY total_runs DESC, strike_rate DESC, player_name ASC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Query 2 (top_bowlers): Top 10 Wicket Takers
-- Converts cricket overs (X.Y) into legal balls bowled before computing
-- true Economy Rate and Bowling Strike Rate, ranked via DENSE_RANK().
-- Oracle note: Use TRUNC(f.overs_bowled) instead of CAST(... AS INTEGER) and
--              FETCH FIRST 10 ROWS ONLY instead of LIMIT 10.
-- ----------------------------------------------------------------------------
WITH bowling_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.team,
        p.bowling_style,
        SUM(
            CAST(f.overs_bowled AS INTEGER) * 6
            + CAST(ROUND((f.overs_bowled - CAST(f.overs_bowled AS INTEGER)) * 10, 0) AS INTEGER)
        ) AS balls_bowled,
        SUM(f.runs_conceded) AS runs_conceded,
        SUM(f.wickets_taken) AS total_wickets,
        SUM(f.maidens) AS total_maidens
    FROM fact_player_performance f
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.team, p.bowling_style
    HAVING SUM(f.overs_bowled) > 0
)
SELECT
    DENSE_RANK() OVER (ORDER BY total_wickets DESC) AS bowling_rank,
    player_id,
    player_name,
    team,
    bowling_style,
    total_wickets,
    ROUND((balls_bowled / 6) + (balls_bowled % 6) * 0.1, 1) AS overs_bowled,
    runs_conceded,
    total_maidens,
    ROUND(runs_conceded * 6.0 / NULLIF(balls_bowled, 0), 2) AS economy_rate,
    ROUND(balls_bowled * 1.0 / NULLIF(total_wickets, 0), 2) AS bowling_strike_rate
FROM bowling_agg
ORDER BY total_wickets DESC, economy_rate ASC, player_name ASC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Query 3 (season_leaders): Season Orange Cap & Purple Cap Leaders
-- Uses DENSE_RANK() OVER (PARTITION BY season ...) so tied leaders both show.
-- Oracle note: Standard ANSI CTE and DENSE_RANK() syntax runs unchanged.
-- ----------------------------------------------------------------------------
WITH season_stats AS (
    SELECT
        m.season,
        p.player_id,
        p.player_name,
        p.team,
        SUM(f.runs_scored) AS total_runs,
        ROUND(COALESCE(SUM(f.runs_scored) * 100.0 / NULLIF(SUM(f.balls_faced), 0), 0.0), 2) AS strike_rate,
        SUM(f.wickets_taken) AS total_wickets,
        SUM(
            CAST(f.overs_bowled AS INTEGER) * 6
            + CAST(ROUND((f.overs_bowled - CAST(f.overs_bowled AS INTEGER)) * 10, 0) AS INTEGER)
        ) AS balls_bowled,
        SUM(f.runs_conceded) AS runs_conceded
    FROM fact_player_performance f
    JOIN dim_matches m ON f.match_id = m.match_id
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY m.season, p.player_id, p.player_name, p.team
),
orange_cap AS (
    SELECT
        season,
        'Orange Cap' AS award,
        player_id,
        player_name,
        team,
        total_runs AS primary_value,
        strike_rate AS tiebreak_metric,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY total_runs DESC) AS season_rank
    FROM season_stats
),
purple_cap AS (
    SELECT
        season,
        'Purple Cap' AS award,
        player_id,
        player_name,
        team,
        total_wickets AS primary_value,
        ROUND(runs_conceded * 6.0 / NULLIF(balls_bowled, 0), 2) AS tiebreak_metric,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY total_wickets DESC) AS season_rank
    FROM season_stats
    WHERE balls_bowled > 0
)
SELECT season, award, season_rank, player_id, player_name, team, primary_value, tiebreak_metric
FROM orange_cap
WHERE season_rank = 1
UNION ALL
SELECT season, award, season_rank, player_id, player_name, team, primary_value, tiebreak_metric
FROM purple_cap
WHERE season_rank = 1
ORDER BY season ASC, award ASC, player_name ASC;

-- ----------------------------------------------------------------------------
-- Query 4 (yoy_player_growth): Year-over-Year Player Batting Growth
-- Uses LAG() window function partitioned by player_id ordered by season.
-- Oracle note: LAG() OVER (...) and NULLIF() are natively identical in Oracle.
-- ----------------------------------------------------------------------------
WITH player_season_runs AS (
    SELECT
        p.player_id,
        p.player_name,
        p.team,
        m.season,
        SUM(f.runs_scored) AS total_runs,
        SUM(f.wickets_taken) AS total_wickets
    FROM fact_player_performance f
    JOIN dim_matches m ON f.match_id = m.match_id
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.team, m.season
)
SELECT
    player_id,
    player_name,
    team,
    season,
    total_runs,
    LAG(total_runs) OVER (PARTITION BY player_id ORDER BY season) AS prev_season_runs,
    total_runs - LAG(total_runs) OVER (PARTITION BY player_id ORDER BY season) AS run_diff,
    ROUND(
        (total_runs - LAG(total_runs) OVER (PARTITION BY player_id ORDER BY season)) * 100.0
        / NULLIF(LAG(total_runs) OVER (PARTITION BY player_id ORDER BY season), 0),
        2
    ) AS yoy_growth_pct,
    total_wickets
FROM player_season_runs
ORDER BY player_name ASC, season ASC;

-- ----------------------------------------------------------------------------
-- Query 5 (player_tier_classification): Player Performance Tier Classification
-- Categorizes each player using CASE thresholds on career runs and wickets.
-- Oracle note: CASE ... WHEN ... END runs identically in Oracle SQL.
-- ----------------------------------------------------------------------------
WITH career_totals AS (
    SELECT
        p.player_id,
        p.player_name,
        p.team,
        p.role,
        SUM(f.runs_scored) AS total_runs,
        SUM(f.balls_faced) AS balls_faced,
        SUM(CASE WHEN f.is_not_out = 0 THEN 1 ELSE 0 END) AS dismissals,
        SUM(f.wickets_taken) AS total_wickets,
        SUM(f.runs_conceded) AS runs_conceded,
        SUM(
            CAST(f.overs_bowled AS INTEGER) * 6
            + CAST(ROUND((f.overs_bowled - CAST(f.overs_bowled AS INTEGER)) * 10, 0) AS INTEGER)
        ) AS balls_bowled
    FROM fact_player_performance f
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.team, p.role
)
SELECT
    player_id,
    player_name,
    team,
    role,
    total_runs,
    ROUND(total_runs * 1.0 / NULLIF(dismissals, 0), 2) AS batting_average,
    ROUND(COALESCE(total_runs * 100.0 / NULLIF(balls_faced, 0), 0.0), 2) AS strike_rate,
    total_wickets,
    ROUND(runs_conceded * 6.0 / NULLIF(balls_bowled, 0), 2) AS economy_rate,
    CASE
        WHEN total_runs >= 1850 OR total_wickets >= 80 OR (total_runs >= 1400 AND total_wickets >= 50)
            THEN 'Elite Performer'
        WHEN total_runs >= 1500 OR total_wickets >= 70 OR (total_runs >= 1100 AND total_wickets >= 45)
            THEN 'Consistent Contributor'
        ELSE 'Developing'
    END AS performance_tier
FROM career_totals
ORDER BY total_runs DESC, total_wickets DESC;

-- ----------------------------------------------------------------------------
-- Query 6 (venue_scoring_analysis): Venue-Wise Scoring & Boundary Trends
-- Aggregates total matches, total runs, avg runs per match, and boundaries.
-- Oracle note: COUNT(DISTINCT m.match_id) is standard across SQLite and Oracle.
-- ----------------------------------------------------------------------------
SELECT
    m.venue,
    m.city,
    COUNT(DISTINCT m.match_id) AS total_matches,
    SUM(f.runs_scored) AS total_runs,
    ROUND(SUM(f.runs_scored) * 1.0 / NULLIF(COUNT(DISTINCT m.match_id), 0), 2) AS avg_runs_per_match,
    SUM(f.fours) AS total_fours,
    SUM(f.sixes) AS total_sixes,
    SUM(f.wickets_taken) AS total_wickets
FROM fact_player_performance f
JOIN dim_matches m ON f.match_id = m.match_id
GROUP BY m.venue, m.city
ORDER BY avg_runs_per_match DESC, total_runs DESC;

-- ----------------------------------------------------------------------------
-- Query 7 (allrounder_impact): All-Rounder Impact Leaderboard
-- Combines batting runs and bowling wickets using (runs + wickets * 25).
-- Oracle note: DENSE_RANK() OVER (...) works identically in Oracle SQL.
-- ----------------------------------------------------------------------------
WITH impact_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.team,
        p.role,
        SUM(f.runs_scored) AS total_runs,
        SUM(f.wickets_taken) AS total_wickets,
        SUM(f.runs_scored) + (SUM(f.wickets_taken) * 25) AS impact_score
    FROM fact_player_performance f
    JOIN dim_players p ON f.player_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.team, p.role
)
SELECT
    DENSE_RANK() OVER (ORDER BY impact_score DESC) AS impact_rank,
    player_id,
    player_name,
    team,
    role,
    total_runs,
    total_wickets,
    impact_score
FROM impact_agg
ORDER BY impact_score DESC, total_runs DESC, player_name ASC;
