"""
01_generate_data.py
-------------------
Generates reproducible synthetic IPL dataset (Seasons 2018-2025) across
18 real star players and 220 matches, adhering to the Star Schema in
docs/Data_Dictionary.md while intentionally injecting realistic
data-quality anomalies into data/raw/ for ETL cleaning and validation.
"""

from pathlib import Path
from datetime import date, timedelta
import numpy as np
import pandas as pd


RANDOM_SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

PLAYERS_DATA = [
    (101, "Virat Kohli", "Royal Challengers Bengaluru", "Batsman", "Right-Hand Bat", "Right-Arm Medium", "India"),
    (102, "Rohit Sharma", "Mumbai Indians", "Batsman", "Right-Hand Bat", "Right-Arm Offbreak", "India"),
    (103, "MS Dhoni", "Chennai Super Kings", "Wicketkeeper", "Right-Hand Bat", "None", "India"),
    (104, "Jasprit Bumrah", "Mumbai Indians", "Bowler", "Right-Hand Bat", "Right-Arm Fast", "India"),
    (105, "Rashid Khan", "Gujarat Titans", "Bowler", "Right-Hand Bat", "Right-Arm Legbreak", "Afghanistan"),
    (106, "Hardik Pandya", "Mumbai Indians", "All-Rounder", "Right-Hand Bat", "Right-Arm Fast-Medium", "India"),
    (107, "Suryakumar Yadav", "Mumbai Indians", "Batsman", "Right-Hand Bat", "None", "India"),
    (108, "KL Rahul", "Lucknow Super Giants", "Wicketkeeper", "Right-Hand Bat", "None", "India"),
    (109, "Ravindra Jadeja", "Chennai Super Kings", "All-Rounder", "Left-Hand Bat", "Left-Arm Orthodox", "India"),
    (110, "Yuzvendra Chahal", "Rajasthan Royals", "Bowler", "Right-Hand Bat", "Right-Arm Legbreak", "India"),
    (111, "Andre Russell", "Kolkata Knight Riders", "All-Rounder", "Right-Hand Bat", "Right-Arm Fast", "West Indies"),
    (112, "Jos Buttler", "Rajasthan Royals", "Wicketkeeper", "Right-Hand Bat", "None", "England"),
    (113, "Shubman Gill", "Gujarat Titans", "Batsman", "Right-Hand Bat", "None", "India"),
    (114, "Rishabh Pant", "Delhi Capitals", "Wicketkeeper", "Left-Hand Bat", "None", "India"),
    (115, "Mohammed Shami", "Gujarat Titans", "Bowler", "Right-Hand Bat", "Right-Arm Fast", "India"),
    (116, "Sunil Narine", "Kolkata Knight Riders", "All-Rounder", "Left-Hand Bat", "Right-Arm Offbreak", "West Indies"),
    (117, "Sanju Samson", "Rajasthan Royals", "Wicketkeeper", "Right-Hand Bat", "None", "India"),
    (118, "Trent Boult", "Rajasthan Royals", "Bowler", "Right-Hand Bat", "Left-Arm Fast", "New Zealand"),
]

TEAMS = [
    "Royal Challengers Bengaluru",
    "Mumbai Indians",
    "Chennai Super Kings",
    "Gujarat Titans",
    "Lucknow Super Giants",
    "Rajasthan Royals",
    "Kolkata Knight Riders",
    "Delhi Capitals",
]

TEAM_VENUES = {
    "Royal Challengers Bengaluru": ("M. Chinnaswamy Stadium", "Bengaluru"),
    "Mumbai Indians": ("Wankhede Stadium", "Mumbai"),
    "Chennai Super Kings": ("MA Chidambaram Stadium", "Chennai"),
    "Gujarat Titans": ("Narendra Modi Stadium", "Ahmedabad"),
    "Lucknow Super Giants": ("Ekana Cricket Stadium", "Lucknow"),
    "Rajasthan Royals": ("Sawai Mansingh Stadium", "Jaipur"),
    "Kolkata Knight Riders": ("Eden Gardens", "Kolkata"),
    "Delhi Capitals": ("Arun Jaitley Stadium", "Delhi"),
}


def build_dim_players() -> pd.DataFrame:
    """Create the clean base dim_players DataFrame."""
    cols = [
        "player_id",
        "player_name",
        "team",
        "role",
        "batting_style",
        "bowling_style",
        "nationality",
    ]
    return pd.DataFrame(PLAYERS_DATA, columns=cols)


def build_dim_matches(rng: np.random.Generator, num_matches: int = 220) -> pd.DataFrame:
    """Generate 220 matches across seasons 2018-2025 with balanced team coverage."""
    seasons = list(range(2018, 2026))
    all_pairs = [(t1, t2) for i, t1 in enumerate(TEAMS) for t2 in TEAMS[i + 1 :]]

    matches = []
    match_idx = 0
    # 220 matches = 28 matches for 4 seasons + 27 matches for 4 seasons
    season_counts = [28, 28, 27, 27, 28, 27, 28, 27]

    for season, count in zip(seasons, season_counts):
        start_dt = date(season, 3, 22)
        pair_indices = rng.integers(0, len(all_pairs), size=count)
        for j in range(count):
            match_idx += 1
            t1, t2 = all_pairs[(j + int(pair_indices[j])) % len(all_pairs)]
            if rng.random() < 0.5:
                t1, t2 = t2, t1
            venue, city = TEAM_VENUES[t1]
            m_date = (start_dt + timedelta(days=int(j * 2 + rng.integers(0, 2)))).isoformat()
            outcome_roll = rng.random()
            if outcome_roll < 0.48:
                winner = t1
            elif outcome_roll < 0.96:
                winner = t2
            elif outcome_roll < 0.985:
                winner = "Tie"
            else:
                winner = "No Result"

            matches.append(
                {
                    "match_id": season * 1000 + (j + 1),
                    "season": season,
                    "match_date": m_date,
                    "venue": venue,
                    "city": city,
                    "team1": t1,
                    "team2": t2,
                    "winner": winner,
                }
            )

    assert len(matches) == num_matches
    return pd.DataFrame(matches)


def _generate_batting_stats(
    role: str, player_id: int, season: int, rng: np.random.Generator
) -> tuple[int, int, int, int, int]:
    """Simulate realistic runs, balls_faced, fours, sixes, is_not_out."""
    # Slight upward/downward player-season form factor for YoY trends
    form_factor = 1.0 + 0.04 * ((season - 2021) if player_id % 2 == 0 else (2021 - season))
    form_factor = max(0.75, min(1.30, form_factor))

    if role in ("Batsman", "Wicketkeeper"):
        mean_runs = 34.0 * form_factor
        base_sr = rng.uniform(1.22, 1.52)
        not_out_prob = 0.24 if player_id != 103 else 0.48  # MS Dhoni finishes not-out often
    elif role == "All-Rounder":
        mean_runs = 24.0 * form_factor
        base_sr = rng.uniform(1.32, 1.70)
        not_out_prob = 0.30
    else:  # Bowler
        # Bowlers occasionally don't bat or face only a few balls
        if rng.random() < 0.55:
            return 0, 0, 0, 0, 1
        mean_runs = 7.0
        base_sr = rng.uniform(0.90, 1.35)
        not_out_prob = 0.42

    runs = int(max(0, round(rng.gamma(shape=1.7, scale=mean_runs / 1.7))))
    runs = min(runs, 128)

    if runs == 0:
        balls = int(rng.integers(1, 5))
        is_not_out = 0 if rng.random() > 0.15 else 1
        return 0, balls, 0, 0, is_not_out

    balls = int(max(1, round(runs / base_sr)))
    # Bound boundaries strictly within runs_scored
    max_boundary_runs = int(runs * rng.uniform(0.45, 0.78))
    sixes = int(rng.integers(0, max(1, max_boundary_runs // 6 + 1)))
    rem_for_fours = max(0, max_boundary_runs - sixes * 6)
    fours = int(rng.integers(0, max(1, rem_for_fours // 4 + 1)))
    # Final safety cap
    while fours * 4 + sixes * 6 > runs:
        if sixes > 0:
            sixes -= 1
        elif fours > 0:
            fours -= 1
        else:
            break

    is_not_out = 1 if rng.random() < not_out_prob else 0
    return runs, balls, fours, sixes, is_not_out


def _generate_bowling_stats(
    role: str, bowling_style: str, player_id: int, season: int, rng: np.random.Generator
) -> tuple[float, int, int, int]:
    """Simulate realistic overs_bowled, runs_conceded, wickets_taken, maidens."""
    if bowling_style == "None" or role in ("Batsman", "Wicketkeeper"):
        return 0.0, 0, 0, 0

    if role == "All-Rounder":
        if rng.random() < 0.12:
            return 0.0, 0, 0, 0
        full_overs = int(rng.choice([2, 3, 4], p=[0.25, 0.35, 0.40]))
    else:  # Specialist Bowler
        full_overs = int(rng.choice([3, 4], p=[0.20, 0.80]))

    # Occasional partial final over (e.g., 3.2 or 3.4)
    if full_overs < 4 and rng.random() < 0.25:
        balls_part = int(rng.integers(1, 6))
        overs_bowled = round(full_overs + balls_part / 10.0, 1)
        true_overs = full_overs + balls_part / 6.0
    else:
        overs_bowled = float(full_overs)
        true_overs = float(full_overs)

    # Bowler skill factor
    economy_base = 7.4 if player_id in (104, 105, 116) else 8.3
    economy_base += 0.15 * ((season - 2021) if player_id % 2 == 1 else 0)
    runs_conceded = int(max(4, round(true_overs * rng.normal(economy_base, 1.6))))

    wicket_prob = 0.36 if role == "Bowler" else 0.28
    wickets_taken = int(min(5, rng.binomial(n=4, p=wicket_prob)))
    maidens = 1 if (full_overs >= 3 and runs_conceded <= 18 and rng.random() < 0.25) else 0
    return overs_bowled, runs_conceded, wickets_taken, maidens


def build_fact_performance(
    dim_players: pd.DataFrame, dim_matches: pd.DataFrame, rng: np.random.Generator
) -> pd.DataFrame:
    """Generate match-player-innings records and engineer realistic tie/not-out cases."""
    records = []
    perf_id = 0

    for _, match in dim_matches.iterrows():
        t1, t2 = match["team1"], match["team2"]
        match_players = dim_players[dim_players["team"].isin([t1, t2])]

        for _, player in match_players.iterrows():
            perf_id += 1
            innings_no = 1 if player["team"] == t1 else 2

            runs, balls, fours, sixes, is_not_out = _generate_batting_stats(
                player["role"], int(player["player_id"]), int(match["season"]), rng
            )
            overs_bowled, runs_conceded, wickets_taken, maidens = _generate_bowling_stats(
                player["role"],
                player["bowling_style"],
                int(player["player_id"]),
                int(match["season"]),
                rng,
            )

            records.append(
                {
                    "perf_id": perf_id,
                    "match_id": int(match["match_id"]),
                    "player_id": int(player["player_id"]),
                    "innings_no": innings_no,
                    "runs_scored": runs,
                    "balls_faced": balls,
                    "fours": fours,
                    "sixes": sixes,
                    "is_not_out": is_not_out,
                    "overs_bowled": overs_bowled,
                    "runs_conceded": runs_conceded,
                    "wickets_taken": wickets_taken,
                    "maidens": maidens,
                }
            )

    fact_df = pd.DataFrame(records)

    # Guarantee an exact season runs tie in 2023 between Virat Kohli (101) and Jos Buttler (112)
    merged = fact_df.merge(dim_matches[["match_id", "season"]], on="match_id", how="left")
    s2023 = merged[merged["season"] == 2023]
    r_101 = int(s2023[s2023["player_id"] == 101]["runs_scored"].sum())
    r_112 = int(s2023[s2023["player_id"] == 112]["runs_scored"].sum())
    if r_101 != r_112:
        target_pid = 112 if r_101 > r_112 else 101
        delta = abs(r_101 - r_112)
        cand_idx = s2023[s2023["player_id"] == target_pid].index[0]
        fact_df.loc[cand_idx, "runs_scored"] += delta
        fact_df.loc[cand_idx, "balls_faced"] += max(1, round(delta / 1.35))

    # Guarantee an exact season wickets tie in 2024 between Jasprit Bumrah (104) and Rashid Khan (105)
    s2024 = merged[merged["season"] == 2024]
    w_104 = int(s2024[s2024["player_id"] == 104]["wickets_taken"].sum())
    w_105 = int(s2024[s2024["player_id"] == 105]["wickets_taken"].sum())
    if w_104 != w_105:
        target_pid = 105 if w_104 > w_105 else 104
        delta_w = abs(w_104 - w_105)
        cand_indices = s2024[s2024["player_id"] == target_pid].index
        for idx in cand_indices:
            if delta_w <= 0:
                break
            room = 5 - int(fact_df.loc[idx, "wickets_taken"])
            add_w = min(delta_w, room)
            if add_w > 0:
                fact_df.loc[idx, "wickets_taken"] += add_w
                delta_w -= add_w

    # Ensure MS Dhoni (103) has all not-out innings in Season 2020 to test 0-dismissal edge case
    dhoni_2020_idx = merged[(merged["season"] == 2020) & (merged["player_id"] == 103)].index
    if len(dhoni_2020_idx) > 0:
        fact_df.loc[dhoni_2020_idx, "is_not_out"] = 1

    return fact_df


def inject_data_quality_issues(
    dim_players: pd.DataFrame,
    dim_matches: pd.DataFrame,
    fact_df: pd.DataFrame,
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Deliberately inject realistic data-quality anomalies into raw tables."""
    p_raw = dim_players.copy()
    m_raw = dim_matches.copy()
    f_raw = fact_df.copy()

    # 1. Inconsistent casing and leading/trailing whitespace in dim_players
    p_raw.loc[p_raw["player_id"] == 101, "player_name"] = " virat kohli "
    p_raw.loc[p_raw["player_id"] == 102, "player_name"] = "ROHIT SHARMA  "
    p_raw.loc[p_raw["player_id"] == 103, "player_name"] = "  ms dhoni"
    p_raw.loc[p_raw["player_id"] == 104, "player_name"] = "jasprit bumrah "
    p_raw.loc[p_raw["player_id"] == 105, "player_name"] = "  RASHID KHAN "
    p_raw.loc[p_raw["player_id"] == 108, "player_name"] = " kl rahul  "

    p_raw.loc[p_raw["player_id"] == 102, "team"] = "MUMBAI INDIANS"
    p_raw.loc[p_raw["player_id"] == 101, "team"] = "  royal challengers bengaluru "
    p_raw.loc[p_raw["player_id"] == 109, "team"] = "chennai super kings  "
    p_raw.loc[p_raw["player_id"] == 113, "team"] = "  GUJARAT TITANS"

    # 2. Inconsistent casing and whitespace in dim_matches (venue, team1, team2, winner)
    dirty_match_idx = rng.choice(m_raw.index, size=24, replace=False)
    for i, idx in enumerate(dirty_match_idx):
        if i % 3 == 0:
            m_raw.loc[idx, "venue"] = f"  {str(m_raw.loc[idx, 'venue']).lower()} "
        elif i % 3 == 1:
            m_raw.loc[idx, "venue"] = str(m_raw.loc[idx, "venue"]).upper()
            m_raw.loc[idx, "team1"] = f" {str(m_raw.loc[idx, 'team1']).upper()}"
        else:
            m_raw.loc[idx, "team2"] = f"{str(m_raw.loc[idx, 'team2']).lower()}  "
            if m_raw.loc[idx, "winner"] not in ("Tie", "No Result"):
                m_raw.loc[idx, "winner"] = f" {str(m_raw.loc[idx, 'winner']).upper()} "

    # Select non-overlapping fact rows with runs_scored >= 12 for negative & missing-ball injections
    # Exclude 2023 tied players (101, 112) so our engineered 2023 tie remains exact after cleaning
    merged = f_raw.merge(dim_matches[["match_id", "season"]], on="match_id", how="left")
    eligible = merged[
        (merged["runs_scored"] >= 12)
        & ~((merged["season"] == 2023) & (merged["player_id"].isin([101, 112])))
    ].index.to_numpy()

    chosen = rng.choice(eligible, size=18, replace=False)
    neg_runs_idx = chosen[:4]
    neg_balls_idx = chosen[4:8]
    zero_balls_idx = chosen[8:13]
    nan_balls_idx = chosen[13:18]

    # 3. Negative values in runs_scored and balls_faced (8 rows)
    f_raw.loc[neg_runs_idx, "runs_scored"] = -f_raw.loc[neg_runs_idx, "runs_scored"]
    f_raw.loc[neg_balls_idx, "balls_faced"] = -f_raw.loc[neg_balls_idx, "balls_faced"]

    # 4. Missing balls data: runs_scored > 0 but balls_faced = 0 or NaN (10 rows)
    f_raw.loc[zero_balls_idx, "balls_faced"] = 0
    f_raw["balls_faced"] = f_raw["balls_faced"].astype("float64")
    f_raw.loc[nan_balls_idx, "balls_faced"] = np.nan

    # 5. Exact duplicate rows in fact_player_performance.csv (15 rows)
    dup_rows = f_raw.sample(n=15, random_state=RANDOM_SEED)
    f_raw = pd.concat([f_raw, dup_rows], ignore_index=True)

    return p_raw, m_raw, f_raw


def main() -> None:
    """Generate raw IPL CSV files with deterministic anomalies."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_SEED)

    dim_players = build_dim_players()
    dim_matches = build_dim_matches(rng, num_matches=220)
    fact_df = build_fact_performance(dim_players, dim_matches, rng)

    p_raw, m_raw, f_raw = inject_data_quality_issues(dim_players, dim_matches, fact_df, rng)

    p_raw.to_csv(RAW_DIR / "dim_players.csv", index=False)
    m_raw.to_csv(RAW_DIR / "dim_matches.csv", index=False)
    f_raw.to_csv(RAW_DIR / "fact_player_performance.csv", index=False)

    print(
        f"Generated raw datasets in {RAW_DIR}:\n"
        f"  dim_players.csv: {len(p_raw)} rows\n"
        f"  dim_matches.csv: {len(m_raw)} rows\n"
        f"  fact_player_performance.csv: {len(f_raw)} rows"
    )


if __name__ == "__main__":
    main()
