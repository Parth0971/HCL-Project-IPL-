"""
test_pipeline.py
----------------
Automated data-quality, referential-integrity, edge-case, and Python-vs-SQL
reconciliation test suite for the IPL / Cricket Player Performance Dashboard.

Can be executed directly (`python tests/test_pipeline.py`) to print a formatted
PASS/FAIL summary table and generate `reports/test_results.csv`, or via `pytest`.
"""

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sqlite3
import sys
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
DB_PATH = BASE_DIR / "data" / "cricket_analytics.db"


def _round_half_up(value: float, decimals: int = 2) -> float:
    """Round half-away-from-zero to match SQLite ROUND() behavior."""
    quant = Decimal("1" if decimals == 0 else "0." + "0" * decimals)
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


def _load_clean_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned Star Schema CSV tables."""
    players = pd.read_csv(CLEAN_DIR / "dim_players.csv", keep_default_na=False)
    matches = pd.read_csv(CLEAN_DIR / "dim_matches.csv", keep_default_na=False)
    fact = pd.read_csv(CLEAN_DIR / "fact_player_performance.csv")
    return players, matches, fact


def tc01_no_duplicate_primary_keys() -> tuple[str, str, bool]:
    """TC01: Verify zero duplicate primary keys across all cleaned tables."""
    players, matches, fact = _load_clean_tables()
    dup_p = int(players["player_id"].duplicated().sum())
    dup_m = int(matches["match_id"].duplicated().sum())
    dup_f = int(fact["perf_id"].duplicated().sum())
    dup_grain = int(fact.duplicated(subset=["match_id", "player_id", "innings_no"]).sum())
    total_dups = dup_p + dup_m + dup_f + dup_grain
    return (
        "0 duplicate keys across all tables",
        f"dup_player={dup_p}, dup_match={dup_m}, dup_perf={dup_f}, dup_grain={dup_grain}",
        total_dups == 0,
    )


def tc02_no_missing_required_fields() -> tuple[str, str, bool]:
    """TC02: Verify zero nulls in critical Star Schema columns."""
    players, matches, fact = _load_clean_tables()
    p_nulls = int(players[["player_id", "player_name", "team", "role"]].isna().sum().sum())
    m_nulls = int(matches[["match_id", "season", "venue", "team1", "team2"]].isna().sum().sum())
    f_nulls = int(
        fact[
            [
                "perf_id",
                "match_id",
                "player_id",
                "runs_scored",
                "balls_faced",
                "is_not_out",
                "wickets_taken",
            ]
        ]
        .isna()
        .sum()
        .sum()
    )
    total_nulls = p_nulls + m_nulls + f_nulls
    return (
        "0 nulls in critical columns",
        f"dim_players={p_nulls}, dim_matches={m_nulls}, fact={f_nulls}",
        total_nulls == 0,
    )


def tc03_valid_value_ranges() -> tuple[str, str, bool]:
    """TC03: Verify numeric domains, boundary rules, and zero-ball strike-rate guard."""
    _, _, fact = _load_clean_tables()
    neg_runs = int((fact["runs_scored"] < 0).sum())
    neg_balls = int((fact["balls_faced"] < 0).sum())
    bad_not_out = int((~fact["is_not_out"].isin([0, 1])).sum())
    bad_wkts = int(((fact["wickets_taken"] < 0) | (fact["wickets_taken"] > 10)).sum())
    zero_balls_with_runs = int(((fact["runs_scored"] > 0) & (fact["balls_faced"] == 0)).sum())
    bad_boundaries = int(((fact["fours"] * 4 + fact["sixes"] * 6) > fact["runs_scored"]).sum())
    violations = neg_runs + neg_balls + bad_not_out + bad_wkts + zero_balls_with_runs + bad_boundaries
    return (
        "0 domain or boundary violations",
        f"neg_runs={neg_runs}, neg_balls={neg_balls}, bad_no={bad_not_out}, bad_wkts={bad_wkts}, zero_balls={zero_balls_with_runs}, bad_bnd={bad_boundaries}",
        violations == 0,
    )


def tc04_referential_integrity() -> tuple[str, str, bool]:
    """TC04: Verify 100% of fact rows map to valid dimension keys."""
    players, matches, fact = _load_clean_tables()
    orphan_players = int((~fact["player_id"].isin(players["player_id"])).sum())
    orphan_matches = int((~fact["match_id"].isin(matches["match_id"])).sum())
    return (
        "0 orphan foreign keys",
        f"orphan_player_id={orphan_players}, orphan_match_id={orphan_matches}",
        (orphan_players + orphan_matches) == 0,
    )


def tc05_python_vs_sql_reconciliation() -> tuple[str, str, bool]:
    """TC05: Reconcile total runs & wickets between Pandas and SQLite database."""
    _, _, fact = _load_clean_tables()
    py_runs = int(fact["runs_scored"].sum())
    py_wkts = int(fact["wickets_taken"].sum())

    conn = sqlite3.connect(DB_PATH)
    try:
        sql_runs, sql_wkts = conn.execute(
            "SELECT SUM(runs_scored), SUM(wickets_taken) FROM fact_player_performance"
        ).fetchone()
    finally:
        conn.close()

    sql_runs = int(sql_runs)
    sql_wkts = int(sql_wkts)
    runs_diff_pct = abs(py_runs - sql_runs) / max(py_runs, 1) * 100.0
    wkts_diff_pct = abs(py_wkts - sql_wkts) / max(py_wkts, 1) * 100.0
    passed = (py_runs == sql_runs) and (py_wkts == sql_wkts)
    return (
        f"Runs={py_runs}, Wickets={py_wkts} (0.0% diff)",
        f"SQL Runs={sql_runs}, Wickets={sql_wkts} (diff={runs_diff_pct:.2f}% / {wkts_diff_pct:.2f}%)",
        passed,
    )


def tc06_not_out_batting_average_accuracy() -> tuple[str, str, bool]:
    """TC06: Recompute Runs, Dismissals, Batting Avg, SR for 5 sample players vs query_1.csv."""
    _, _, fact = _load_clean_tables()
    q1 = pd.read_csv(REPORTS_DIR / "query_1.csv")
    sample_ids = [101, 102, 103, 106, 112]  # Kohli, Rohit, Dhoni, Hardik, Buttler

    mismatches = []
    for pid in sample_ids:
        sub = fact[fact["player_id"] == pid]
        batted = sub[(sub["balls_faced"] > 0) | (sub["runs_scored"] > 0) | (sub["is_not_out"] == 0)]
        innings = int(len(batted))
        not_outs = int((batted["is_not_out"] == 1).sum())
        dismissals = innings - not_outs
        runs = int(sub["runs_scored"].sum())
        balls = int(sub["balls_faced"].sum())
        avg = _round_half_up(runs / dismissals, 2) if dismissals > 0 else None
        sr = _round_half_up((runs * 100.0) / balls, 2) if balls > 0 else 0.0

        row = q1[q1["player_id"] == pid].iloc[0]
        if (
            int(row["total_runs"]) != runs
            or int(row["dismissals"]) != dismissals
            or float(row["batting_average"]) != avg
            or float(row["strike_rate"]) != sr
        ):
            mismatches.append(pid)

    return (
        "5/5 sample players exact match against query_1.csv",
        f"{5 - len(mismatches)}/5 matched (mismatches={mismatches})",
        len(mismatches) == 0,
    )


def tc07_rank_tie_handling() -> tuple[str, str, bool]:
    """TC07: Verify DENSE_RANK() assigns identical ranks on ties without skipping numbers."""
    q2 = pd.read_csv(REPORTS_DIR / "query_2.csv")
    q3 = pd.read_csv(REPORTS_DIR / "query_3.csv")

    # Verify tied bowlers in query_2.csv (51 wickets each -> rank 7, next rank -> 8)
    tied_51 = q2[q2["total_wickets"] == 51]
    ranks_51 = tied_51["bowling_rank"].unique().tolist()
    next_after_tie = q2[q2["total_wickets"] < 51]["bowling_rank"].min()
    dense_ok_q2 = (
        len(tied_51) >= 2
        and len(ranks_51) == 1
        and int(next_after_tie) == int(ranks_51[0]) + 1
    )

    # Verify season 2024 Purple Cap tie in query_3.csv (both rank 1 with 15 wickets)
    s2024_purple = q3[(q3["season"] == 2024) & (q3["award"] == "Purple Cap")]
    tie_ok_q3 = (
        len(s2024_purple) == 2
        and s2024_purple["primary_value"].nunique() == 1
        and s2024_purple["season_rank"].unique().tolist() == [1]
    )

    return (
        "Tied players share rank & next rank increments by +1",
        f"q2_tie_rank={ranks_51} -> next={next_after_tie}; q3_2024_purple_tied={len(s2024_purple)}",
        bool(dense_ok_q2 and tie_ok_q3),
    )


TEST_CASES = [
    ("TC01", "TC01_No_Duplicate_Primary_Keys", tc01_no_duplicate_primary_keys),
    ("TC02", "TC02_No_Missing_Required_Fields", tc02_no_missing_required_fields),
    ("TC03", "TC03_Valid_Value_Ranges", tc03_valid_value_ranges),
    ("TC04", "TC04_Referential_Integrity", tc04_referential_integrity),
    ("TC05", "TC05_Python_vs_SQL_Reconciliation", tc05_python_vs_sql_reconciliation),
    ("TC06", "TC06_Not_Out_Batting_Average_Accuracy", tc06_not_out_batting_average_accuracy),
    ("TC07", "TC07_Rank_Tie_Handling", tc07_rank_tie_handling),
]


# Pytest entrypoints
def test_TC01_no_duplicate_primary_keys() -> None:
    exp, act, ok = tc01_no_duplicate_primary_keys()
    assert ok, f"Expected {exp}, got {act}"


def test_TC02_no_missing_required_fields() -> None:
    exp, act, ok = tc02_no_missing_required_fields()
    assert ok, f"Expected {exp}, got {act}"


def test_TC03_valid_value_ranges() -> None:
    exp, act, ok = tc03_valid_value_ranges()
    assert ok, f"Expected {exp}, got {act}"


def test_TC04_referential_integrity() -> None:
    exp, act, ok = tc04_referential_integrity()
    assert ok, f"Expected {exp}, got {act}"


def test_TC05_python_vs_sql_reconciliation() -> None:
    exp, act, ok = tc05_python_vs_sql_reconciliation()
    assert ok, f"Expected {exp}, got {act}"


def test_TC06_not_out_batting_average_accuracy() -> None:
    exp, act, ok = tc06_not_out_batting_average_accuracy()
    assert ok, f"Expected {exp}, got {act}"


def test_TC07_rank_tie_handling() -> None:
    exp, act, ok = tc07_rank_tie_handling()
    assert ok, f"Expected {exp}, got {act}"


def main() -> int:
    """Execute all 7 tests, print PASS/FAIL table, and save reports/test_results.csv."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for test_id, test_name, fn in TEST_CASES:
        expected, actual, passed = fn()
        results.append(
            {
                "test_id": test_id,
                "test_name": test_name,
                "expected": expected,
                "actual": actual,
                "status": "PASS" if passed else "FAIL",
            }
        )

    res_df = pd.DataFrame(results)
    out_path = REPORTS_DIR / "test_results.csv"
    res_df.to_csv(out_path, index=False)

    print("\n=== IPL Analytics Pipeline Verification Summary ===")
    print(res_df[["test_id", "test_name", "status", "actual"]].to_string(index=False))
    passed_count = int((res_df["status"] == "PASS").sum())
    print(f"\nPassed {passed_count}/{len(res_df)} tests. Results saved to {out_path}")
    return 0 if passed_count == len(res_df) else 1


if __name__ == "__main__":
    sys.exit(main())
