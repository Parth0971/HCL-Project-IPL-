"""
streamlit_app.py
----------------
Interactive IPL / Cricket Player Performance Dashboard (Project No. 21).
Reads cleaned Star Schema CSVs from data/clean/ and exported SQL query
results from reports/query_1.csv .. query_7.csv.
"""

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


st.set_page_config(
    page_title="IPL Player Performance Dashboard",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"

QUERY_LABELS = {
    "query_1.csv": "Query 1 — Top 10 Run Scorers (DENSE_RANK)",
    "query_2.csv": "Query 2 — Top 10 Wicket Takers & Economy",
    "query_3.csv": "Query 3 — Season Orange & Purple Cap Leaders",
    "query_4.csv": "Query 4 — YoY Player Growth (LAG Window Function)",
    "query_5.csv": "Query 5 — Player Performance Tier Classification",
    "query_6.csv": "Query 6 — Venue-Wise Scoring & Boundary Trends",
    "query_7.csv": "Query 7 — All-Rounder Impact Leaderboard",
}


def round_half_up(value: float, decimals: int = 2) -> float:
    """Round half-away-from-zero to match SQLite ROUND() behavior."""
    quant = Decimal("1" if decimals == 0 else "0." + "0" * decimals)
    return float(Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP))


def overs_to_balls(overs: float) -> int:
    """Convert cricket overs notation (X.Y) into total legal deliveries."""
    whole = int(overs)
    part = int(round((overs - whole) * 10))
    return whole * 6 + part


def balls_to_cricket_overs(balls: int) -> float:
    """Convert total legal deliveries back to cricket overs notation (X.Y)."""
    return round((balls // 6) + (balls % 6) * 0.1, 1)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned Star Schema CSVs and data quality log."""
    dim_players = pd.read_csv(CLEAN_DIR / "dim_players.csv", keep_default_na=False)
    dim_matches = pd.read_csv(CLEAN_DIR / "dim_matches.csv", keep_default_na=False)
    fact_df = pd.read_csv(CLEAN_DIR / "fact_player_performance.csv")

    dq_path = CLEAN_DIR / "data_quality_log.csv"
    if not dq_path.exists():
        dq_path = REPORTS_DIR / "data_quality_log.csv"
    dq_log = pd.read_csv(dq_path) if dq_path.exists() else pd.DataFrame()
    return dim_players, dim_matches, fact_df, dq_log


def build_player_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate batting and bowling KPIs per player on a pre-filtered fact DataFrame."""
    if df.empty:
        return pd.DataFrame()

    work = df.copy()
    work["batted"] = (
        (work["balls_faced"] > 0) | (work["runs_scored"] > 0) | (work["is_not_out"] == 0)
    ).astype(int)
    work["not_out_batted"] = ((work["batted"] == 1) & (work["is_not_out"] == 1)).astype(int)
    work["dismissal"] = (work["is_not_out"] == 0).astype(int)
    work["balls_bowled"] = work["overs_bowled"].apply(overs_to_balls)

    agg = (
        work.groupby(["player_id", "player_name", "team", "role"], as_index=False)
        .agg(
            matches=("match_id", "nunique"),
            innings=("batted", "sum"),
            not_outs=("not_out_batted", "sum"),
            dismissals=("dismissal", "sum"),
            total_runs=("runs_scored", "sum"),
            balls_faced=("balls_faced", "sum"),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
            balls_bowled=("balls_bowled", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets=("wickets_taken", "sum"),
            maidens=("maidens", "sum"),
        )
    )

    agg["batting_avg"] = agg.apply(
        lambda r: round_half_up(r["total_runs"] / r["dismissals"], 2)
        if r["dismissals"] > 0
        else None,
        axis=1,
    )
    agg["strike_rate"] = agg.apply(
        lambda r: round_half_up((r["total_runs"] * 100.0) / r["balls_faced"], 2)
        if r["balls_faced"] > 0
        else 0.0,
        axis=1,
    )
    agg["overs_bowled"] = agg["balls_bowled"].apply(
        lambda b: balls_to_cricket_overs(int(b))
    )
    agg["economy_rate"] = agg.apply(
        lambda r: round_half_up((r["runs_conceded"] * 6.0) / r["balls_bowled"], 2)
        if r["balls_bowled"] > 0
        else None,
        axis=1,
    )
    agg["bowling_sr"] = agg.apply(
        lambda r: round_half_up(r["balls_bowled"] / r["wickets"], 2)
        if r["wickets"] > 0
        else None,
        axis=1,
    )
    return agg


def render_player_card(col, label: str, stats: pd.Series, accent_hex: str) -> None:
    """Render a compact, formatted stat card for Head-to-Head comparison."""
    avg_str = f"{stats['batting_avg']:.2f}" if pd.notna(stats["batting_avg"]) else "N/A (Not Out)"
    econ_str = f"{stats['economy_rate']:.2f}" if pd.notna(stats["economy_rate"]) else "N/A"

    with col:
        st.markdown(
            f"""
            <div style="border-left: 5px solid {accent_hex}; padding: 12px 16px;
                        background-color: #F8FAFC; border-radius: 8px; margin-bottom: 12px;">
                <div style="font-size: 0.85rem; color: #64748B; font-weight: 600;">{label}</div>
                <div style="font-size: 1.35rem; font-weight: 700; color: #0F172A;">{stats['player_name']}</div>
                <div style="font-size: 0.9rem; color: #334155;">{stats['team']} · {stats['role']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        r1 = st.columns(3)
        r1[0].metric("Matches", int(stats["matches"]))
        r1[1].metric("Innings", int(stats["innings"]))
        r1[2].metric("Not-Outs", int(stats["not_outs"]))

        r2 = st.columns(3)
        r2[0].metric("Total Runs", f"{int(stats['total_runs']):,}")
        r2[1].metric("Batting Avg", avg_str)
        r2[2].metric("Strike Rate", f"{stats['strike_rate']:.2f}")

        r3 = st.columns(3)
        r3[0].metric("4s / 6s", f"{int(stats['fours'])} / {int(stats['sixes'])}")
        r3[1].metric("Wickets", int(stats["wickets"]))
        r3[2].metric("Economy", econ_str)


def main() -> None:
    """Render the complete Streamlit dashboard."""
    dim_players, dim_matches, fact_df, dq_log = load_data()

    merged_fact = (
        fact_df.merge(
            dim_players[["player_id", "player_name", "team", "role", "nationality"]],
            on="player_id",
            how="left",
        )
        .merge(
            dim_matches[["match_id", "season", "match_date", "venue", "city", "winner"]],
            on="match_id",
            how="left",
        )
    )

    st.title("🏏 IPL / Cricket Player Performance Dashboard")
    st.markdown(
        "End-to-end Star Schema analytics dashboard reconciled across **Python (Pandas)** and **SQLite**."
    )

    # ------------------------------------------------------------------
    # Sidebar Filters
    # ------------------------------------------------------------------
    st.sidebar.header("Dashboard Filters")

    all_seasons = sorted(dim_matches["season"].unique().tolist())
    selected_seasons = st.sidebar.multiselect(
        "Season(s)", options=all_seasons, default=all_seasons
    )

    all_teams = sorted(dim_players["team"].unique().tolist())
    selected_teams = st.sidebar.multiselect(
        "Franchise Team(s)", options=all_teams, default=all_teams
    )

    all_roles = ["Batsman", "Bowler", "All-Rounder", "Wicketkeeper"]
    selected_roles = st.sidebar.multiselect(
        "Player Role(s)", options=all_roles, default=all_roles
    )

    min_innings = st.sidebar.slider(
        "Minimum Batting Innings (Leaderboards)",
        min_value=1,
        max_value=50,
        value=5,
        step=1,
    )

    filtered_fact = merged_fact[
        merged_fact["season"].isin(selected_seasons)
        & merged_fact["team"].isin(selected_teams)
        & merged_fact["role"].isin(selected_roles)
    ].copy()

    player_agg = build_player_summary(filtered_fact)

    tab1, tab2, tab3 = st.tabs(
        [
            "📊 Tournament Overview",
            "⚔️ Head-to-Head Player Comparison",
            "🛡️ Data Quality & SQL Explorer",
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: Tournament Overview
    # ------------------------------------------------------------------
    with tab1:
        if filtered_fact.empty or player_agg.empty:
            st.warning("No match records match the selected sidebar filters. Adjust Season, Team, or Role filters.")
        else:
            total_runs = int(filtered_fact["runs_scored"].sum())
            total_balls_faced = int(filtered_fact["balls_faced"].sum())
            total_wickets = int(filtered_fact["wickets_taken"].sum())
            overall_sr = (
                round_half_up((total_runs * 100.0) / total_balls_faced, 2)
                if total_balls_faced > 0
                else 0.0
            )

            top_score_row = filtered_fact.sort_values(
                by=["runs_scored", "balls_faced"], ascending=[False, True]
            ).iloc[0]

            qualified_bowlers = player_agg[player_agg["balls_bowled"] >= 24].copy()
            if qualified_bowlers.empty:
                qualified_bowlers = player_agg[player_agg["balls_bowled"] > 0].copy()

            if not qualified_bowlers.empty:
                best_econ_row = qualified_bowlers.sort_values(
                    by=["economy_rate", "wickets"], ascending=[True, False]
                ).iloc[0]
                best_econ_val = f"{best_econ_row['economy_rate']:.2f}"
                best_econ_sub = f"{best_econ_row['player_name']}"
            else:
                best_econ_val = "N/A"
                best_econ_sub = "No bowling spells"

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("Total Runs", f"{total_runs:,}")
            k2.metric("Total Wickets", f"{total_wickets:,}")
            k3.metric("Overall Strike Rate", f"{overall_sr:.2f}")
            not_out_mark = "*" if int(top_score_row["is_not_out"]) == 1 else ""
            k4.metric(
                "Highest Individual Score",
                f"{int(top_score_row['runs_scored'])}{not_out_mark}",
                delta=f"{top_score_row['player_name']} ({int(top_score_row['season'])})",
                delta_color="off",
            )
            k5.metric(
                "Best Bowling Economy",
                best_econ_val,
                delta=best_econ_sub,
                delta_color="off",
            )

            st.divider()

            # Chart (a): Season-wise Runs & Wickets Trend
            season_trend = (
                filtered_fact.groupby("season", as_index=False)
                .agg(
                    total_runs=("runs_scored", "sum"),
                    total_wickets=("wickets_taken", "sum"),
                )
                .sort_values("season")
            )
            fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
            fig_trend.add_trace(
                go.Bar(
                    x=season_trend["season"].astype(str),
                    y=season_trend["total_runs"],
                    name="Total Runs",
                    marker_color="#2563EB",
                    opacity=0.85,
                ),
                secondary_y=False,
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=season_trend["season"].astype(str),
                    y=season_trend["total_wickets"],
                    name="Total Wickets",
                    mode="lines+markers",
                    line=dict(color="#EA580C", width=3),
                    marker=dict(size=8),
                ),
                secondary_y=True,
            )
            fig_trend.update_layout(
                title="Season-Wise Runs & Wickets Trend",
                hovermode="x unified",
                height=380,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(l=20, r=20, t=60, b=20),
            )
            fig_trend.update_xaxes(title_text="IPL Season")
            fig_trend.update_yaxes(title_text="Total Runs", secondary_y=False)
            fig_trend.update_yaxes(title_text="Total Wickets", secondary_y=True)
            st.plotly_chart(fig_trend, width="stretch")

            col_left, col_right = st.columns(2)

            # Chart (b): Top 10 Run Scorers
            with col_left:
                bat_pool = player_agg[player_agg["innings"] >= min_innings].copy()
                if bat_pool.empty:
                    st.info(f"No players meet the Minimum Batting Innings ({min_innings}) threshold.")
                else:
                    top_bat = (
                        bat_pool.sort_values(
                            by=["total_runs", "strike_rate"], ascending=[False, False]
                        )
                        .head(10)
                        .iloc[::-1]
                    )
                    top_bat["avg_display"] = top_bat["batting_avg"].apply(
                        lambda x: f"{x:.2f}" if pd.notna(x) else "N/A"
                    )
                    fig_bat = px.bar(
                        top_bat,
                        x="total_runs",
                        y="player_name",
                        orientation="h",
                        color="strike_rate",
                        color_continuous_scale="Blues",
                        text="total_runs",
                        custom_data=["team", "innings", "avg_display", "strike_rate"],
                        title=f"Top 10 Run Scorers (Min {min_innings} Innings)",
                        labels={"total_runs": "Total Runs", "player_name": "Player", "strike_rate": "Strike Rate"},
                    )
                    fig_bat.update_traces(
                        textposition="outside",
                        hovertemplate=(
                            "<b>%{y}</b><br>"
                            "Team: %{customdata[0]}<br>"
                            "Runs: %{x:,}<br>"
                            "Innings: %{customdata[1]}<br>"
                            "Batting Avg: %{customdata[2]}<br>"
                            "Strike Rate: %{customdata[3]:.2f}<extra></extra>"
                        ),
                    )
                    fig_bat.update_layout(height=430, margin=dict(l=10, r=30, t=50, b=20))
                    st.plotly_chart(fig_bat, width="stretch")

            # Chart (c): Top 10 Wicket Takers
            with col_right:
                bowl_pool = player_agg[player_agg["balls_bowled"] > 0].copy()
                if bowl_pool.empty:
                    st.info("No bowling records match the current Role / Team / Season filters.")
                else:
                    top_bowl = (
                        bowl_pool.sort_values(
                            by=["wickets", "economy_rate"], ascending=[False, True]
                        )
                        .head(10)
                        .iloc[::-1]
                    )
                    fig_bowl = px.bar(
                        top_bowl,
                        x="wickets",
                        y="player_name",
                        orientation="h",
                        color="economy_rate",
                        color_continuous_scale="Teal_r",
                        text="wickets",
                        custom_data=["team", "overs_bowled", "economy_rate", "bowling_sr"],
                        title="Top 10 Wicket Takers (with Economy Rate)",
                        labels={"wickets": "Total Wickets", "player_name": "Player", "economy_rate": "Economy"},
                    )
                    fig_bowl.update_traces(
                        textposition="outside",
                        hovertemplate=(
                            "<b>%{y}</b><br>"
                            "Team: %{customdata[0]}<br>"
                            "Wickets: %{x}<br>"
                            "Overs Bowled: %{customdata[1]}<br>"
                            "Economy Rate: %{customdata[2]:.2f}<br>"
                            "Bowling SR: %{customdata[3]:.2f}<extra></extra>"
                        ),
                    )
                    fig_bowl.update_layout(height=430, margin=dict(l=10, r=30, t=50, b=20))
                    st.plotly_chart(fig_bowl, width="stretch")

    # ------------------------------------------------------------------
    # TAB 2: Head-to-Head Player Comparison
    # ------------------------------------------------------------------
    with tab2:
        st.subheader("Head-to-Head Player Comparison")
        season_scope_fact = merged_fact[merged_fact["season"].isin(selected_seasons)]
        comp_agg = build_player_summary(season_scope_fact)

        if comp_agg.empty:
            st.warning("Select at least one Season in the sidebar to compare players.")
        else:
            player_names = sorted(comp_agg["player_name"].tolist())
            default_a = player_names.index("Virat Kohli") if "Virat Kohli" in player_names else 0
            default_b = player_names.index("Rohit Sharma") if "Rohit Sharma" in player_names else min(1, len(player_names) - 1)

            sel_c1, sel_c2 = st.columns(2)
            player_a = sel_c1.selectbox("Select Player A", options=player_names, index=default_a)
            player_b = sel_c2.selectbox("Select Player B", options=player_names, index=default_b)

            stats_a = comp_agg[comp_agg["player_name"] == player_a].iloc[0]
            stats_b = comp_agg[comp_agg["player_name"] == player_b].iloc[0]

            card_c1, card_c2 = st.columns(2)
            render_player_card(card_c1, "PLAYER A", stats_a, "#2563EB")
            render_player_card(card_c2, "PLAYER B", stats_b, "#EA580C")

            # Normalized Radar + Grouped Bar Chart
            max_runs = max(float(comp_agg["total_runs"].max()), 1.0)
            max_avg = max(float(comp_agg["batting_avg"].fillna(0).max()), 1.0)
            max_sr = max(float(comp_agg["strike_rate"].max()), 1.0)
            max_boundaries = max(float((comp_agg["fours"] + comp_agg["sixes"]).max()), 1.0)
            max_wkts = max(float(comp_agg["wickets"].max()), 1.0)

            def norm_profile(row: pd.Series) -> list[float]:
                avg_val = float(row["batting_avg"]) if pd.notna(row["batting_avg"]) else 0.0
                return [
                    round((float(row["total_runs"]) / max_runs) * 100, 1),
                    round((avg_val / max_avg) * 100, 1),
                    round((float(row["strike_rate"]) / max_sr) * 100, 1),
                    round((float(row["fours"] + row["sixes"]) / max_boundaries) * 100, 1),
                    round((float(row["wickets"]) / max_wkts) * 100, 1),
                ]

            categories = ["Total Runs", "Batting Avg", "Strike Rate", "Boundaries (4s+6s)", "Wickets"]
            vals_a = norm_profile(stats_a)
            vals_b = norm_profile(stats_b)

            viz_c1, viz_c2 = st.columns(2)
            with viz_c1:
                fig_radar = go.Figure()
                fig_radar.add_trace(
                    go.Scatterpolar(
                        r=vals_a + [vals_a[0]],
                        theta=categories + [categories[0]],
                        fill="toself",
                        name=player_a,
                        line_color="#2563EB",
                    )
                )
                fig_radar.add_trace(
                    go.Scatterpolar(
                        r=vals_b + [vals_b[0]],
                        theta=categories + [categories[0]],
                        fill="toself",
                        name=player_b,
                        line_color="#EA580C",
                    )
                )
                fig_radar.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                    title="Normalized Skill Radar (0–100 Scale)",
                    height=420,
                    margin=dict(l=40, r=40, t=60, b=30),
                )
                st.plotly_chart(fig_radar, width="stretch")

            with viz_c2:
                fig_grouped = go.Figure()
                fig_grouped.add_trace(
                    go.Bar(name=player_a, x=categories, y=vals_a, marker_color="#2563EB",
                           text=[f"{v:.1f}%" for v in vals_a], textposition="outside")
                )
                fig_grouped.add_trace(
                    go.Bar(name=player_b, x=categories, y=vals_b, marker_color="#EA580C",
                           text=[f"{v:.1f}%" for v in vals_b], textposition="outside")
                )
                fig_grouped.update_layout(
                    barmode="group",
                    title="Normalized Metric Comparison (% of Pool Max)",
                    yaxis_title="Score (% of Pool Max)",
                    yaxis=dict(range=[0, 118]),
                    height=420,
                    margin=dict(l=20, r=20, t=60, b=30),
                )
                st.plotly_chart(fig_grouped, width="stretch")

    # ------------------------------------------------------------------
    # TAB 3: Data Quality & SQL Explorer
    # ------------------------------------------------------------------
    with tab3:
        st.subheader("Data Quality Audit Log")
        if dq_log.empty:
            st.warning("data_quality_log.csv not found. Run src/02_clean_data.py first.")
        else:
            m1, m2 = st.columns(2)
            m1.metric("Cleaning Rules Executed", len(dq_log))
            m2.metric("Total Anomalous Records Fixed", int(dq_log["rows_affected"].sum()))
            st.dataframe(dq_log, width="stretch", hide_index=True)

        st.divider()
        st.subheader("SQL Analytical Query Explorer")
        selected_file = st.selectbox(
            "Select Pre-Executed SQL Query Output",
            options=list(QUERY_LABELS.keys()),
            format_func=lambda k: QUERY_LABELS[k],
        )
        q_path = REPORTS_DIR / selected_file
        if q_path.exists():
            q_df = pd.read_csv(q_path)
            st.caption(f"Showing `{selected_file}` — {len(q_df)} rows × {len(q_df.columns)} columns")
            st.dataframe(q_df, width="stretch", hide_index=True)
            st.download_button(
                label=f"Download {selected_file}",
                data=q_df.to_csv(index=False).encode("utf-8"),
                file_name=selected_file,
                mime="text/csv",
            )
        else:
            st.warning(f"{selected_file} not found in reports/. Run src/03_load_sql.py first.")

    st.divider()
    st.caption("Simulated IPL Dataset 2018–2025 | Cleaned & Verified via Python & SQLite")


if __name__ == "__main__":
    main()
