"""
04_analysis_charts.py
---------------------
Computes overall KPIs, leader stats, and 5 verification player summaries
in Pandas (saving to reports/kpis.json) and generates 4 high-resolution PNG
analytical charts in reports/.
"""

from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"

VERIFICATION_PLAYER_IDS = [101, 103, 104, 106, 112]


def round_half_up(value: float, decimals: int = 2) -> float:
    """Match SQL ROUND() half-away-from-zero behavior for exact reconciliation."""
    quant = Decimal("1" if decimals == 0 else "0." + "0" * decimals)
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


def overs_to_balls(overs: float) -> int:
    """Convert cricket overs notation (X.Y) into integer legal deliveries."""
    whole = int(overs)
    part = int(round((overs - whole) * 10))
    return whole * 6 + part


def balls_to_cricket_overs(balls: int) -> float:
    """Convert integer legal deliveries back to cricket overs notation (X.Y)."""
    return round((balls // 6) + (balls % 6) * 0.1, 1)


def compute_player_metrics(
    dim_players: pd.DataFrame, fact_df: pd.DataFrame
) -> pd.DataFrame:
    """Aggregate batting and bowling KPIs per player using SRS edge-case rules."""
    df = fact_df.copy()
    df["batted"] = (
        (df["balls_faced"] > 0) | (df["runs_scored"] > 0) | (df["is_not_out"] == 0)
    ).astype(int)
    df["not_out_batted"] = ((df["batted"] == 1) & (df["is_not_out"] == 1)).astype(int)
    df["dismissal"] = (df["is_not_out"] == 0).astype(int)
    df["balls_bowled"] = df["overs_bowled"].apply(overs_to_balls)

    agg = (
        df.groupby("player_id", as_index=False)
        .agg(
            innings=("batted", "sum"),
            not_outs=("not_out_batted", "sum"),
            dismissals=("dismissal", "sum"),
            total_runs=("runs_scored", "sum"),
            balls_faced=("balls_faced", "sum"),
            total_fours=("fours", "sum"),
            total_sixes=("sixes", "sum"),
            balls_bowled=("balls_bowled", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets_taken=("wickets_taken", "sum"),
            maidens=("maidens", "sum"),
        )
    )

    merged = dim_players.merge(agg, on="player_id", how="left")
    merged["batting_average"] = merged.apply(
        lambda r: round_half_up(r["total_runs"] / r["dismissals"], 2)
        if r["dismissals"] > 0
        else None,
        axis=1,
    )
    merged["strike_rate"] = merged.apply(
        lambda r: round_half_up((r["total_runs"] * 100.0) / r["balls_faced"], 2)
        if r["balls_faced"] > 0
        else 0.0,
        axis=1,
    )
    merged["overs_bowled"] = merged["balls_bowled"].apply(
        lambda b: balls_to_cricket_overs(int(b))
    )
    merged["economy_rate"] = merged.apply(
        lambda r: round_half_up((r["runs_conceded"] * 6.0) / r["balls_bowled"], 2)
        if r["balls_bowled"] > 0
        else None,
        axis=1,
    )
    merged["bowling_strike_rate"] = merged.apply(
        lambda r: round_half_up(r["balls_bowled"] / r["wickets_taken"], 2)
        if r["wickets_taken"] > 0
        else None,
        axis=1,
    )
    return merged


def build_kpis_payload(
    dim_matches: pd.DataFrame, fact_df: pd.DataFrame, player_stats: pd.DataFrame
) -> dict:
    """Build structured KPI dictionary for JSON serialization."""
    total_balls_bowled = int(fact_df["overs_bowled"].apply(overs_to_balls).sum())
    total_runs = int(fact_df["runs_scored"].sum())
    total_balls_faced = int(fact_df["balls_faced"].sum())
    total_runs_conceded = int(fact_df["runs_conceded"].sum())
    total_wickets = int(fact_df["wickets_taken"].sum())

    top_bat = player_stats.sort_values(
        by=["total_runs", "strike_rate", "player_name"], ascending=[False, False, True]
    ).iloc[0]
    top_bowl = player_stats[player_stats["balls_bowled"] > 0].sort_values(
        by=["wickets_taken", "economy_rate", "player_name"],
        ascending=[False, True, True],
    ).iloc[0]

    ver_df = player_stats[player_stats["player_id"].isin(VERIFICATION_PLAYER_IDS)].sort_values(
        "player_id"
    )
    verification_list = []
    for _, row in ver_df.iterrows():
        verification_list.append(
            {
                "player_id": int(row["player_id"]),
                "player_name": row["player_name"],
                "team": row["team"],
                "role": row["role"],
                "innings": int(row["innings"]),
                "not_outs": int(row["not_outs"]),
                "dismissals": int(row["dismissals"]),
                "total_runs": int(row["total_runs"]),
                "balls_faced": int(row["balls_faced"]),
                "batting_average": None
                if pd.isna(row["batting_average"])
                else float(row["batting_average"]),
                "strike_rate": float(row["strike_rate"]),
                "wickets_taken": int(row["wickets_taken"]),
                "overs_bowled": float(row["overs_bowled"]),
                "runs_conceded": int(row["runs_conceded"]),
                "economy_rate": None
                if pd.isna(row["economy_rate"])
                else float(row["economy_rate"]),
            }
        )

    return {
        "overall": {
            "total_matches": int(len(dim_matches)),
            "total_players": int(len(player_stats)),
            "total_innings_records": int(len(fact_df)),
            "total_runs": total_runs,
            "total_wickets": total_wickets,
            "total_fours": int(fact_df["fours"].sum()),
            "total_sixes": int(fact_df["sixes"].sum()),
            "overall_batting_strike_rate": round_half_up(
                (total_runs * 100.0) / total_balls_faced, 2
            )
            if total_balls_faced > 0
            else 0.0,
            "overall_bowling_economy": round_half_up(
                (total_runs_conceded * 6.0) / total_balls_bowled, 2
            )
            if total_balls_bowled > 0
            else 0.0,
        },
        "top_run_scorer": {
            "player_id": int(top_bat["player_id"]),
            "player_name": top_bat["player_name"],
            "team": top_bat["team"],
            "innings": int(top_bat["innings"]),
            "not_outs": int(top_bat["not_outs"]),
            "dismissals": int(top_bat["dismissals"]),
            "total_runs": int(top_bat["total_runs"]),
            "batting_average": float(top_bat["batting_average"]),
            "strike_rate": float(top_bat["strike_rate"]),
        },
        "top_wicket_taker": {
            "player_id": int(top_bowl["player_id"]),
            "player_name": top_bowl["player_name"],
            "team": top_bowl["team"],
            "wickets_taken": int(top_bowl["wickets_taken"]),
            "overs_bowled": float(top_bowl["overs_bowled"]),
            "runs_conceded": int(top_bowl["runs_conceded"]),
            "economy_rate": float(top_bowl["economy_rate"]),
            "bowling_strike_rate": float(top_bowl["bowling_strike_rate"]),
        },
        "verification_players": verification_list,
    }


def generate_charts(
    dim_matches: pd.DataFrame, fact_df: pd.DataFrame, player_stats: pd.DataFrame
) -> None:
    """Create and save 4 publication-quality analytical PNG charts in reports/."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "#F8FAFC",
            "axes.edgecolor": "#CBD5E1",
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.alpha": 0.8,
            "font.size": 10,
        }
    )

    joined = fact_df.merge(
        dim_matches[["match_id", "season", "venue", "city"]], on="match_id", how="left"
    )

    # Chart 1: Season Runs & Boundary Trend
    season_df = (
        joined.groupby("season", as_index=False)
        .agg(
            total_runs=("runs_scored", "sum"),
            fours_runs=("fours", lambda s: int(s.sum()) * 4),
            sixes_runs=("sixes", lambda s: int(s.sum()) * 6),
        )
        .sort_values("season")
    )
    season_df["boundary_runs"] = season_df["fours_runs"] + season_df["sixes_runs"]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.plot(
        season_df["season"],
        season_df["total_runs"],
        marker="o",
        linewidth=2.6,
        color="#1D4ED8",
        label="Total Runs Scored",
    )
    ax.plot(
        season_df["season"],
        season_df["boundary_runs"],
        marker="s",
        linewidth=2.2,
        linestyle="--",
        color="#F59E0B",
        label="Boundary Runs (4s + 6s)",
    )
    ax.fill_between(
        season_df["season"], season_df["boundary_runs"], season_df["total_runs"],
        color="#DBEAFE", alpha=0.35
    )
    for _, row in season_df.iterrows():
        ax.annotate(
            f"{int(row['total_runs']):,}",
            (row["season"], row["total_runs"]),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=9,
            fontweight="bold",
            color="#1E3A8A",
        )
        ax.annotate(
            f"{int(row['boundary_runs']):,}",
            (row["season"], row["boundary_runs"]),
            textcoords="offset points",
            xytext=(0, -14),
            ha="center",
            fontsize=8.5,
            color="#B45309",
        )
    ax.set_title("Season-by-Season Total Runs & Boundary Scoring Trend (2018-2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("IPL Season", fontweight="bold")
    ax.set_ylabel("Runs", fontweight="bold")
    ax.set_xticks(season_df["season"])
    ax.set_ylim(0, season_df["total_runs"].max() * 1.18)
    ax.legend(frameon=True, facecolor="white")
    fig.savefig(REPORTS_DIR / "chart_1_season_runs_trend.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Top 10 Run Scorers Horizontal Bar Chart
    top10_bat = (
        player_stats.sort_values(
            by=["total_runs", "strike_rate", "player_name"],
            ascending=[False, False, True],
        )
        .head(10)
        .iloc[::-1]
    )
    fig, ax = plt.subplots(figsize=(10.5, 6))
    bars = ax.barh(top10_bat["player_name"], top10_bat["total_runs"], color="#2563EB", height=0.65)
    for bar, (_, row) in zip(bars, top10_bat.iterrows()):
        w = bar.get_width()
        ax.text(
            w + 25,
            bar.get_y() + bar.get_height() / 2,
            f"{int(w):,} runs (SR: {row['strike_rate']:.1f})",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )
    ax.set_title("Top 10 IPL Run Scorers with Career Strike Rate (2018-2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Total Runs Scored", fontweight="bold")
    ax.set_ylabel("Player", fontweight="bold")
    ax.set_xlim(0, top10_bat["total_runs"].max() * 1.28)
    ax.grid(axis="y", visible=False)
    fig.savefig(REPORTS_DIR / "chart_2_top_batsmen.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Chart 3: Top 10 Wicket Takers & Economy Comparison (Side-by-Side Subplots)
    top10_bowl = (
        player_stats[player_stats["balls_bowled"] > 0]
        .sort_values(
            by=["wickets_taken", "economy_rate", "player_name"],
            ascending=[False, True, True],
        )
        .head(10)
        .iloc[::-1]
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 6), sharey=True)
    bars1 = ax1.barh(top10_bowl["player_name"], top10_bowl["wickets_taken"], color="#059669", height=0.65)
    for bar in bars1:
        w = bar.get_width()
        ax1.text(
            w + 1.2,
            bar.get_y() + bar.get_height() / 2,
            f"{int(w)} wkts",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#064E3B",
        )
    ax1.set_title("Total Wickets Taken", fontsize=11.5, fontweight="bold")
    ax1.set_xlabel("Wickets", fontweight="bold")
    ax1.set_xlim(0, top10_bowl["wickets_taken"].max() * 1.25)
    ax1.grid(axis="y", visible=False)

    bars2 = ax2.barh(top10_bowl["player_name"], top10_bowl["economy_rate"], color="#EA580C", height=0.65)
    for bar in bars2:
        w = bar.get_width()
        ax2.text(
            w + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.2f}",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#7C2D12",
        )
    ax2.set_title("Bowling Economy Rate (Runs / Over)", fontsize=11.5, fontweight="bold")
    ax2.set_xlabel("Economy Rate", fontweight="bold")
    ax2.set_xlim(0, top10_bowl["economy_rate"].max() * 1.22)
    ax2.grid(axis="y", visible=False)

    fig.suptitle("Top 10 Wicket Takers & Bowling Economy Comparison (2018-2025)", fontsize=13.5, fontweight="bold", y=0.98)
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "chart_3_top_bowlers.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Chart 4: Venue-wise Average Runs & High-Scoring Grounds
    venue_df = (
        joined.groupby(["venue", "city"], as_index=False)
        .agg(
            total_matches=("match_id", "nunique"),
            total_runs=("runs_scored", "sum"),
        )
    )
    venue_df["avg_runs_per_match"] = (venue_df["total_runs"] / venue_df["total_matches"]).round(2)
    venue_df = venue_df.sort_values("avg_runs_per_match", ascending=True)

    fig, ax = plt.subplots(figsize=(10.5, 6))
    colors = ["#0EA5E9" if i < len(venue_df) - 3 else "#4F46E5" for i in range(len(venue_df))]
    bars = ax.barh(venue_df["venue"], venue_df["avg_runs_per_match"], color=colors, height=0.65)
    for bar, (_, row) in zip(bars, venue_df.iterrows()):
        w = bar.get_width()
        ax.text(
            w + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.2f} avg ({int(row['total_matches'])} matches)",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#0F172A",
        )
    ax.set_title("Venue-Wise Average Runs per Match (Star-Player Aggregates)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Average Runs per Match", fontweight="bold")
    ax.set_ylabel("Stadium / Venue", fontweight="bold")
    ax.set_xlim(0, venue_df["avg_runs_per_match"].max() * 1.28)
    ax.grid(axis="y", visible=False)
    fig.savefig(REPORTS_DIR / "chart_4_venue_performance.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Compute KPIs, save reports/kpis.json, and generate all 4 PNG charts."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    dim_players = pd.read_csv(CLEAN_DIR / "dim_players.csv", keep_default_na=False)
    dim_matches = pd.read_csv(CLEAN_DIR / "dim_matches.csv", keep_default_na=False)
    fact_df = pd.read_csv(CLEAN_DIR / "fact_player_performance.csv")

    player_stats = compute_player_metrics(dim_players, fact_df)
    kpis = build_kpis_payload(dim_matches, fact_df, player_stats)

    kpis_path = REPORTS_DIR / "kpis.json"
    kpis_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    generate_charts(dim_matches, fact_df, player_stats)
    print(f"Saved {kpis_path} and 4 PNG charts in {REPORTS_DIR}.")


if __name__ == "__main__":
    main()
