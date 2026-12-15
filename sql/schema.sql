-- ============================================================================
-- schema.sql
-- IPL / Cricket Player Performance Dashboard (Project No. 21)
-- Target Engine: SQLite 3 (with Oracle SQL compatibility notes below)
-- ============================================================================
--
-- ER / STAR-SCHEMA DIAGRAM (for draw.io reference)
--
--   +-------------------------+
--   |       dim_players       |
--   +-------------------------+
--   | PK player_id (INT)      |
--   |    player_name (TEXT)   |
--   |    team (TEXT)          |
--   |    role (TEXT)          |
--   |    batting_style (TEXT) |
--   |    bowling_style (TEXT) |
--   |    nationality (TEXT)   |
--   +------------+------------+
--                |
--                | 1
--                |
--                | N
--   +------------+--------------------+          N +-------------------------+
--   |    fact_player_performance      +------------+       dim_matches       |
--   +---------------------------------+          1 +-------------------------+
--   | PK perf_id (INT)                |            | PK match_id (INT)       |
--   | FK match_id (INT)               |            |    season (INT)         |
--   | FK player_id (INT)              |            |    match_date (TEXT)    |
--   |    innings_no (INT)             |            |    venue (TEXT)         |
--   |    runs_scored (INT)            |            |    city (TEXT)          |
--   |    balls_faced (INT)            |            |    team1 (TEXT)         |
--   |    fours (INT)                  |            |    team2 (TEXT)         |
--   |    sixes (INT)                  |            |    winner (TEXT)        |
--   |    is_not_out (INT)             |            +-------------------------+
--   |    overs_bowled (REAL)          |
--   |    runs_conceded (INT)          |
--   |    wickets_taken (INT)          |
--   |    maidens (INT)                |
--   +---------------------------------+
--
-- Cardinalities:
--   dim_players (1) ----< (N) fact_player_performance
--   dim_matches (1) ----< (N) fact_player_performance
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_player_performance;
DROP TABLE IF EXISTS dim_matches;
DROP TABLE IF EXISTS dim_players;

CREATE TABLE dim_players (
    player_id      INTEGER PRIMARY KEY,
    player_name    TEXT    NOT NULL,
    team           TEXT    NOT NULL,
    role           TEXT    NOT NULL CHECK (role IN ('Batsman', 'Bowler', 'All-Rounder', 'Wicketkeeper')),
    batting_style  TEXT    NOT NULL,
    bowling_style  TEXT    NOT NULL,
    nationality    TEXT    NOT NULL
);

CREATE TABLE dim_matches (
    match_id       INTEGER PRIMARY KEY,
    season         INTEGER NOT NULL CHECK (season BETWEEN 2008 AND 2030),
    match_date     TEXT    NOT NULL,
    venue          TEXT    NOT NULL,
    city           TEXT    NOT NULL,
    team1          TEXT    NOT NULL,
    team2          TEXT    NOT NULL,
    winner         TEXT    NOT NULL,
    CHECK (team1 <> team2)
);

CREATE TABLE fact_player_performance (
    perf_id        INTEGER PRIMARY KEY,
    match_id       INTEGER NOT NULL,
    player_id      INTEGER NOT NULL,
    innings_no     INTEGER NOT NULL CHECK (innings_no IN (1, 2, 3, 4)),
    runs_scored    INTEGER NOT NULL CHECK (runs_scored >= 0),
    balls_faced    INTEGER NOT NULL CHECK (balls_faced >= 0),
    fours          INTEGER NOT NULL CHECK (fours >= 0),
    sixes          INTEGER NOT NULL CHECK (sixes >= 0),
    is_not_out     INTEGER NOT NULL CHECK (is_not_out IN (0, 1)),
    overs_bowled   REAL    NOT NULL CHECK (overs_bowled >= 0.0),
    runs_conceded  INTEGER NOT NULL CHECK (runs_conceded >= 0),
    wickets_taken  INTEGER NOT NULL CHECK (wickets_taken BETWEEN 0 AND 10),
    maidens        INTEGER NOT NULL CHECK (maidens >= 0),
    CHECK (fours * 4 + sixes * 6 <= runs_scored),
    FOREIGN KEY (match_id)  REFERENCES dim_matches (match_id),
    FOREIGN KEY (player_id) REFERENCES dim_players (player_id),
    UNIQUE (match_id, player_id, innings_no)
);

CREATE INDEX idx_fact_match_id  ON fact_player_performance (match_id);
CREATE INDEX idx_fact_player_id ON fact_player_performance (player_id);
CREATE INDEX idx_matches_season ON dim_matches (season);

-- ============================================================================
-- ORACLE SQL COMPATIBILITY NOTES
-- ============================================================================
-- To port this Star Schema from SQLite 3 to Oracle SQL (19c / 21c):
-- 1. Data Types:
--      - Replace TEXT with VARCHAR2(100) (or VARCHAR2(120) for venue).
--      - Replace INTEGER with NUMBER(10) and REAL with NUMBER(5,1) for overs_bowled.
--      - Store match_date as DATE using TO_DATE('YYYY-MM-DD', 'YYYY-MM-DD').
-- 2. Auto-Increment Primary Keys:
--      - If surrogate keys are database-generated, replace INTEGER PRIMARY KEY
--        with: perf_id NUMBER(10) GENERATED ALWAYS AS IDENTITY PRIMARY KEY.
-- 3. Drop & Pragmas:
--      - Remove PRAGMA foreign_keys = ON (Oracle enforces FKs natively).
--      - Replace DROP TABLE IF EXISTS ... with:
--          BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_player_performance CASCADE CONSTRAINTS';
--          EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
-- 4. Null-Safe Functions & Division Guards:
--      - Replace SQLite IFNULL(x, 0) / COALESCE(x, 0) with NVL(x, 0) or COALESCE(x, 0).
--      - NULLIF(expr, 0) works identically in both SQLite and Oracle SQL.
--      - Replace SQLite CAST(... AS INTEGER) with TRUNC(...) or FLOOR(...).
-- ============================================================================
