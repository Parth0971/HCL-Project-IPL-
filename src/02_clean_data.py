"""
02_clean_data.py
----------------
Reads raw IPL CSV files from data/raw/, applies deterministic cleaning and
validation rules without silently dropping valid records, writes cleaned
Star Schema CSVs to data/clean/, and logs exact row counts per fix in
data/clean/data_quality_log.csv.
"""

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"

CANONICAL_PLAYERS = {
    "virat kohli": "Virat Kohli",
    "rohit sharma": "Rohit Sharma",
    "ms dhoni": "MS Dhoni",
    "jasprit bumrah": "Jasprit Bumrah",
    "rashid khan": "Rashid Khan",
    "hardik pandya": "Hardik Pandya",
    "suryakumar yadav": "Suryakumar Yadav",
    "kl rahul": "KL Rahul",
    "ravindra jadeja": "Ravindra Jadeja",
    "yuzvendra chahal": "Yuzvendra Chahal",
    "andre russell": "Andre Russell",
    "jos buttler": "Jos Buttler",
    "shubman gill": "Shubman Gill",
    "rishabh pant": "Rishabh Pant",
    "mohammed shami": "Mohammed Shami",
    "sunil narine": "Sunil Narine",
    "sanju samson": "Sanju Samson",
    "trent boult": "Trent Boult",
}

CANONICAL_TEAMS = {
    "royal challengers bengaluru": "Royal Challengers Bengaluru",
    "mumbai indians": "Mumbai Indians",
    "chennai super kings": "Chennai Super Kings",
    "gujarat titans": "Gujarat Titans",
    "lucknow super giants": "Lucknow Super Giants",
    "rajasthan royals": "Rajasthan Royals",
    "kolkata knight riders": "Kolkata Knight Riders",
    "delhi capitals": "Delhi Capitals",
    "tie": "Tie",
    "no result": "No Result",
}

CANONICAL_VENUES = {
    "m. chinnaswamy stadium": "M. Chinnaswamy Stadium",
    "wankhede stadium": "Wankhede Stadium",
    "ma chidambaram stadium": "MA Chidambaram Stadium",
    "narendra modi stadium": "Narendra Modi Stadium",
    "ekana cricket stadium": "Ekana Cricket Stadium",
    "sawai mansingh stadium": "Sawai Mansingh Stadium",
    "eden gardens": "Eden Gardens",
    "arun jaitley stadium": "Arun Jaitley Stadium",
}


def _standardize_series(series: pd.Series, mapping: dict[str, str]) -> tuple[pd.Series, int]:
    """Strip whitespace, normalize case via canonical mapping, and count modified rows."""
    original = series.astype(str)
    normalized = original.str.strip().str.lower()
    cleaned = normalized.map(mapping).fillna(original.str.strip().str.title())
    changed_count = int((original != cleaned).sum())
    return cleaned, changed_count


def clean_dim_players(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Clean player names and team names in dim_players."""
    cleaned = df.copy()
    logs = []

    cleaned["player_name"], name_fixes = _standardize_series(
        cleaned["player_name"], CANONICAL_PLAYERS
    )
    logs.append(
        {
            "issue": "Inconsistent casing/whitespace in dim_players.player_name",
            "rule_applied": "Strip whitespace and map to canonical player_name casing",
            "rows_affected": name_fixes,
            "explanation": "Standardizes player names so grouping and filters never split the same player.",
        }
    )

    cleaned["team"], team_fixes = _standardize_series(cleaned["team"], CANONICAL_TEAMS)
    logs.append(
        {
            "issue": "Inconsistent casing/whitespace in dim_players.team",
            "rule_applied": "Strip whitespace and map to canonical franchise name",
            "rows_affected": team_fixes,
            "explanation": "Standardizes franchise names across dimension records for accurate team slicing.",
        }
    )

    for col in ("role", "batting_style", "bowling_style", "nationality"):
        cleaned[col] = cleaned[col].fillna("None").astype(str).str.strip()

    cleaned["player_id"] = cleaned["player_id"].astype(int)
    return cleaned, logs


def clean_dim_matches(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Clean venue, city, team1, team2, and winner strings in dim_matches."""
    cleaned = df.copy()
    logs = []

    cleaned["venue"], venue_fixes = _standardize_series(cleaned["venue"], CANONICAL_VENUES)
    t1_clean, t1_fixes = _standardize_series(cleaned["team1"], CANONICAL_TEAMS)
    t2_clean, t2_fixes = _standardize_series(cleaned["team2"], CANONICAL_TEAMS)
    win_clean, win_fixes = _standardize_series(cleaned["winner"], CANONICAL_TEAMS)

    match_team_mask = (
        (cleaned["team1"].astype(str) != t1_clean)
        | (cleaned["team2"].astype(str) != t2_clean)
        | (cleaned["winner"].astype(str) != win_clean)
    )
    match_team_fixes = int(match_team_mask.sum())

    cleaned["team1"] = t1_clean
    cleaned["team2"] = t2_clean
    cleaned["winner"] = win_clean
    cleaned["city"] = cleaned["city"].astype(str).str.strip()
    cleaned["match_id"] = cleaned["match_id"].astype(int)
    cleaned["season"] = cleaned["season"].astype(int)

    logs.append(
        {
            "issue": "Inconsistent casing/whitespace in dim_matches.venue",
            "rule_applied": "Strip whitespace and map to canonical stadium name",
            "rows_affected": venue_fixes,
            "explanation": "Prevents duplicate stadium buckets when aggregating venue scoring trends.",
        }
    )
    logs.append(
        {
            "issue": "Inconsistent casing/whitespace in dim_matches team1/team2/winner",
            "rule_applied": "Strip whitespace and map team1, team2, and winner to canonical names",
            "rows_affected": match_team_fixes,
            "explanation": "Ensures match participants and winners reconcile cleanly with dim_players.",
        }
    )

    return cleaned, logs


def clean_fact_performance(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Deduplicate and fix negative values, missing balls, and boundary rules."""
    cleaned = df.copy()
    logs = []

    # 1. Remove exact duplicate perf_id / match-player-innings rows
    before_dups = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["perf_id"], keep="first")
    cleaned = cleaned.drop_duplicates(
        subset=["match_id", "player_id", "innings_no"], keep="first"
    ).reset_index(drop=True)
    dup_removed = before_dups - len(cleaned)
    logs.append(
        {
            "issue": "Exact duplicate rows in fact_player_performance",
            "rule_applied": "Drop duplicate perf_id and (match_id, player_id, innings_no) keeping first",
            "rows_affected": int(dup_removed),
            "explanation": "Prevents double-counting runs, wickets, and innings across duplicated rows.",
        }
    )

    # 2. Fix negative runs_scored and negative balls_faced
    neg_runs_mask = cleaned["runs_scored"] < 0
    neg_balls_mask = cleaned["balls_faced"].notna() & (cleaned["balls_faced"] < 0)
    neg_runs_count = int(neg_runs_mask.sum())
    neg_balls_count = int(neg_balls_mask.sum())

    if neg_runs_count > 0:
        cleaned.loc[neg_runs_mask, "runs_scored"] = cleaned.loc[neg_runs_mask, "runs_scored"].abs()
    if neg_balls_count > 0:
        cleaned.loc[neg_balls_mask, "balls_faced"] = cleaned.loc[neg_balls_mask, "balls_faced"].abs()

    logs.append(
        {
            "issue": "Negative values in runs_scored or balls_faced",
            "rule_applied": "Convert negative runs_scored and balls_faced to absolute values",
            "rows_affected": neg_runs_count + neg_balls_count,
            "explanation": "Repairs sign-entry errors while preserving actual innings magnitude.",
        }
    )

    # 3. Impute missing or zero balls_faced when runs_scored > 0
    missing_balls_mask = (cleaned["runs_scored"] > 0) & (
        cleaned["balls_faced"].isna() | (cleaned["balls_faced"] <= 0)
    )
    missing_balls_count = int(missing_balls_mask.sum())
    if missing_balls_count > 0:
        cleaned.loc[missing_balls_mask, "balls_faced"] = (
            cleaned.loc[missing_balls_mask, "runs_scored"]
            .apply(lambda r: max(1, round(float(r) / 1.35)))
        )

    # Safely fill any remaining NaN balls_faced where runs_scored == 0
    zero_run_nan_mask = cleaned["balls_faced"].isna()
    if zero_run_nan_mask.any():
        cleaned.loc[zero_run_nan_mask, "balls_faced"] = 0

    logs.append(
        {
            "issue": "Missing or zero balls_faced when runs_scored > 0",
            "rule_applied": "Impute balls_faced using max(1, round(runs_scored / 1.35))",
            "rows_affected": missing_balls_count,
            "explanation": "Prevents division-by-zero errors in Strike Rate using a 135 SR baseline.",
        }
    )

    # 4. Validate boundary rule: fours * 4 + sixes * 6 <= runs_scored
    boundary_runs = cleaned["fours"] * 4 + cleaned["sixes"] * 6
    invalid_boundary_mask = boundary_runs > cleaned["runs_scored"]
    boundary_fixes = int(invalid_boundary_mask.sum())
    if boundary_fixes > 0:
        for idx in cleaned[invalid_boundary_mask].index:
            runs = int(cleaned.loc[idx, "runs_scored"])
            fours = int(cleaned.loc[idx, "fours"])
            sixes = int(cleaned.loc[idx, "sixes"])
            while fours * 4 + sixes * 6 > runs:
                if sixes > 0:
                    sixes -= 1
                elif fours > 0:
                    fours -= 1
                else:
                    break
            cleaned.loc[idx, "fours"] = fours
            cleaned.loc[idx, "sixes"] = sixes

    logs.append(
        {
            "issue": "Boundary runs exceeding runs_scored (fours*4 + sixes*6 > runs_scored)",
            "rule_applied": "Verify boundary invariant and trim excess sixes/fours if violated",
            "rows_affected": boundary_fixes,
            "explanation": "Guarantees boundary totals never exceed total runs scored in an innings.",
        }
    )

    # Enforce strict clean types
    int_cols = [
        "perf_id",
        "match_id",
        "player_id",
        "innings_no",
        "runs_scored",
        "balls_faced",
        "fours",
        "sixes",
        "is_not_out",
        "runs_conceded",
        "wickets_taken",
        "maidens",
    ]
    for col in int_cols:
        cleaned[col] = cleaned[col].astype(int)
    cleaned["overs_bowled"] = cleaned["overs_bowled"].astype(float).round(1)

    return cleaned, logs


def main() -> None:
    """Execute end-to-end cleaning pipeline and write data_quality_log.csv."""
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    raw_players = pd.read_csv(RAW_DIR / "dim_players.csv", keep_default_na=False)
    raw_matches = pd.read_csv(RAW_DIR / "dim_matches.csv", keep_default_na=False)
    raw_fact = pd.read_csv(RAW_DIR / "fact_player_performance.csv")

    clean_players, player_logs = clean_dim_players(raw_players)
    clean_matches, match_logs = clean_dim_matches(raw_matches)
    clean_fact, fact_logs = clean_fact_performance(raw_fact)

    clean_players.to_csv(CLEAN_DIR / "dim_players.csv", index=False)
    clean_matches.to_csv(CLEAN_DIR / "dim_matches.csv", index=False)
    clean_fact.to_csv(CLEAN_DIR / "fact_player_performance.csv", index=False)

    dq_log = pd.DataFrame(player_logs + match_logs + fact_logs)
    dq_log.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    print(f"Cleaning complete. Outputs saved to {CLEAN_DIR}.")


if __name__ == "__main__":
    main()
