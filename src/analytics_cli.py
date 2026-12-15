"""Interactive IPL Player Analytics, Comparison & SQL Exploration CLI.

Provides live local exploration of:
- Individual player career & season-by-season batting/bowling stats, consistency & ML cluster
- Head-to-head player comparisons (e.g., V Kohli vs RG Sharma)
- Season-wise Orange Cap, Purple Cap & team standings
- Live SQL execution of all 6 relational views & analytical queries via SQLite parity engine
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

import pandas as pd

from src.cleaning import ensure_processed_tables
from src.config import DATA_POWERBI_DIR, DATA_PROCESSED_DIR
from src.ml_analysis import (
    BATTING_CLUSTER_FEATURES,
    BOWLING_CLUSTER_FEATURES,
    find_similar_players,
)
from src.sqlite_parity import build_sqlite_parity_db


@dataclass
class AnalyticsContext:
    """Loaded star-schema tables and SQLite parity connection for interactive queries."""

    bat_career: pd.DataFrame
    bowl_career: pd.DataFrame
    bat_season: pd.DataFrame
    bowl_season: pd.DataFrame
    dim_seasons: pd.DataFrame
    conn: object


def load_context() -> AnalyticsContext:
    """Ensure processed & Power BI summary tables exist and open SQLite parity connection."""
    ensure_processed_tables(DATA_PROCESSED_DIR)
    if not (DATA_POWERBI_DIR / "fact_batting_career.csv").exists():
        from src.pipeline import run_full_pipeline

        run_full_pipeline()

    bat_career = pd.read_csv(DATA_POWERBI_DIR / "fact_batting_career.csv")
    bowl_career = pd.read_csv(DATA_POWERBI_DIR / "fact_bowling_career.csv")
    bat_season = pd.read_csv(DATA_POWERBI_DIR / "fact_batting_season.csv")
    bowl_season = pd.read_csv(DATA_POWERBI_DIR / "fact_bowling_season.csv")
    dim_seasons = pd.read_csv(DATA_POWERBI_DIR / "dim_seasons.csv")
    conn = build_sqlite_parity_db(DATA_PROCESSED_DIR)
    return AnalyticsContext(
        bat_career=bat_career,
        bowl_career=bowl_career,
        bat_season=bat_season,
        bowl_season=bowl_season,
        dim_seasons=dim_seasons,
        conn=conn,
    )


def resolve_player_name(ctx: AnalyticsContext, query: str) -> str:
    """Match exact or case-insensitive substring player name cleanly."""
    all_names = sorted(set(ctx.bat_career["player_name"].dropna()) | set(ctx.bowl_career["player_name"].dropna()))
    for n in all_names:
        if n.lower() == query.strip().lower():
            return n
    partial = [n for n in all_names if query.strip().lower() in n.lower()]
    if len(partial) == 1:
        return partial[0]
    if len(partial) > 1:
        raise ValueError(f"Ambiguous player '{query}'. Matches: {', '.join(partial[:10])}")
    raise ValueError(f"Player '{query}' not found in IPL dataset.")


def show_player_profile(ctx: AnalyticsContext, query: str) -> str:
    """Format a comprehensive career, season, ML cluster, and similarity profile for one player."""
    name = resolve_player_name(ctx, query)
    lines: list[str] = [f"=== PLAYER PROFILE: {name} ==="]

    bat_row = ctx.bat_career.loc[ctx.bat_career["player_name"] == name]
    if not bat_row.empty:
        r = bat_row.iloc[0]
        lines.append(
            f"[Batting] Mat={int(r['matches'])} | Inn={int(r['innings'])} | NO={int(r['not_outs'])} | "
            f"Runs={int(r['runs']):,} | HS={r['highest_score_str']} | Avg={r['batting_average']} | "
            f"SR={r['strike_rate']} | 100s/50s={int(r['centuries'])}/{int(r['half_centuries'])} | "
            f"4s/6s={int(r['fours'])}/{int(r['sixes'])}"
        )
        lines.append(
            f"[Batting ML] Consistency={r['consistency_index']} | EB Avg={r['eb_batting_average']} | "
            f"Archetype={r['batting_cluster'] if pd.notna(r['batting_cluster']) else 'Below min sample (<15 inn / 300 balls)'}"
        )
        if pd.notna(r["batting_cluster"]):
            elig = ctx.bat_career.loc[ctx.bat_career["batting_cluster"].notna()].rename(
                columns={"batting_cluster": "cluster_label"}
            )
            peers = find_similar_players(elig, name, BATTING_CLUSTER_FEATURES, top_n=5)
            peer_str = ", ".join(f"{p['player_name']} ({p['cosine_similarity']:.3f})" for _, p in peers.iterrows())
            lines.append(f"[Similar Batters] {peer_str}")

    bowl_row = ctx.bowl_career.loc[ctx.bowl_career["player_name"] == name]
    if not bowl_row.empty:
        r = bowl_row.iloc[0]
        lines.append(
            f"[Bowling] Mat={int(r['matches'])} | Inn={int(r['innings_bowled'])} | Overs={r['overs_display']} | "
            f"Wkts={int(r['wickets'])} | Mdn={int(r['maidens'])} | Avg={r['bowling_average']} | "
            f"Econ={r['economy_rate']} | SR={r['bowling_strike_rate']} | BBI={r['best_bowling_figures']}"
        )
        lines.append(
            f"[Bowling ML] Econ Consistency={r['economy_consistency_index']} | EB Econ={r['eb_economy_rate']} | "
            f"Archetype={r['bowling_cluster'] if pd.notna(r['bowling_cluster']) else 'Below min sample (<15 inn / 300 balls)'}"
        )
        if pd.notna(r["bowling_cluster"]):
            elig_b = ctx.bowl_career.loc[ctx.bowl_career["bowling_cluster"].notna()].rename(
                columns={"bowling_cluster": "cluster_label"}
            )
            peers_b = find_similar_players(elig_b, name, BOWLING_CLUSTER_FEATURES, top_n=5)
            peer_b_str = ", ".join(f"{p['player_name']} ({p['cosine_similarity']:.3f})" for _, p in peers_b.iterrows())
            lines.append(f"[Similar Bowlers] {peer_b_str}")

    bat_s = ctx.bat_season.loc[ctx.bat_season["player_name"] == name].sort_values("season_year")
    if not bat_s.empty:
        lines.append("\n-- Season-by-Season Batting --")
        lines.append(bat_s[["season_year", "matches", "innings", "runs", "highest_score_str", "batting_average", "strike_rate", "fours", "sixes"]].to_string(index=False))

    bowl_s = ctx.bowl_season.loc[ctx.bowl_season["player_name"] == name].sort_values("season_year")
    if not bowl_s.empty:
        lines.append("\n-- Season-by-Season Bowling --")
        lines.append(bowl_s[["season_year", "matches", "innings_bowled", "overs_display", "wickets", "maidens", "economy_rate", "best_bowling_figures"]].to_string(index=False))

    return "\n".join(lines)


def compare_players(ctx: AnalyticsContext, query_a: str, query_b: str) -> str:
    """Compare two IPL players side-by-side across batting, bowling, consistency, and ML clusters."""
    p_a = resolve_player_name(ctx, query_a)
    p_b = resolve_player_name(ctx, query_b)

    def _get_dict(df: pd.DataFrame, name: str) -> dict:
        sub = df.loc[df["player_name"] == name]
        return sub.iloc[0].to_dict() if not sub.empty else {}

    def _fmt(d: dict, key: str, default="-"):
        val = d.get(key, default)
        return default if pd.isna(val) else val

    ba, bb = _get_dict(ctx.bat_career, p_a), _get_dict(ctx.bat_career, p_b)
    wa, wb = _get_dict(ctx.bowl_career, p_a), _get_dict(ctx.bowl_career, p_b)

    rows = [
        ("Batting Matches", _fmt(ba, "matches", 0), _fmt(bb, "matches", 0)),
        ("Batting Innings", _fmt(ba, "innings", 0), _fmt(bb, "innings", 0)),
        ("Total Runs", _fmt(ba, "runs", 0), _fmt(bb, "runs", 0)),
        ("Highest Score", _fmt(ba, "highest_score_str"), _fmt(bb, "highest_score_str")),
        ("Batting Average", _fmt(ba, "batting_average"), _fmt(bb, "batting_average")),
        ("Batting Strike Rate", _fmt(ba, "strike_rate"), _fmt(bb, "strike_rate")),
        ("100s / 50s", f"{_fmt(ba, 'centuries', 0)} / {_fmt(ba, 'half_centuries', 0)}", f"{_fmt(bb, 'centuries', 0)} / {_fmt(bb, 'half_centuries', 0)}"),
        ("Fours / Sixes", f"{_fmt(ba, 'fours', 0)} / {_fmt(ba, 'sixes', 0)}", f"{_fmt(bb, 'fours', 0)} / {_fmt(bb, 'sixes', 0)}"),
        ("Consistency Index", _fmt(ba, "consistency_index"), _fmt(bb, "consistency_index")),
        ("Batting Cluster", _fmt(ba, "batting_cluster"), _fmt(bb, "batting_cluster")),
        ("Bowling Wickets", _fmt(wa, "wickets", 0), _fmt(wb, "wickets", 0)),
        ("Bowling Economy", _fmt(wa, "economy_rate"), _fmt(wb, "economy_rate")),
        ("Bowling Average", _fmt(wa, "bowling_average"), _fmt(wb, "bowling_average")),
        ("Best Bowling", _fmt(wa, "best_bowling_figures"), _fmt(wb, "best_bowling_figures")),
        ("Bowling Cluster", _fmt(wa, "bowling_cluster"), _fmt(wb, "bowling_cluster")),
    ]
    comp_df = pd.DataFrame(rows, columns=["Metric", p_a, p_b])
    return f"=== HEAD-TO-HEAD PLAYER COMPARISON: {p_a} vs {p_b} ===\n" + comp_df.to_string(index=False)


def show_season_summary(ctx: AnalyticsContext, season_year: int) -> str:
    """Show season overview KPIs, top 5 Orange Cap contenders, and top 5 Purple Cap contenders."""
    ov = ctx.dim_seasons.loc[ctx.dim_seasons["season_year"] == season_year]
    if ov.empty:
        raise ValueError(f"Season {season_year} not found (available: 2008-2026).")
    r = ov.iloc[0]
    lines = [
        f"=== IPL {season_year} SEASON SUMMARY ===",
        f"Matches={int(r['matches'])} | Teams={int(r['teams'])} | Venues={int(r['venues'])} | "
        f"Total Runs={int(r['total_runs']):,} | Wickets={int(r['total_wickets']):,} | "
        f"Run Rate={r['run_rate']} | 4s={int(r['fours']):,} | 6s={int(r['sixes']):,}",
        "\n-- Orange Cap Top 5 --",
    ]
    top_bat = ctx.bat_season.loc[ctx.bat_season["season_year"] == season_year].sort_values("runs", ascending=False).head(5)
    lines.append(top_bat[["player_name", "matches", "innings", "runs", "highest_score_str", "batting_average", "strike_rate", "fours", "sixes"]].to_string(index=False))

    lines.append("\n-- Purple Cap Top 5 --")
    top_bowl = ctx.bowl_season.loc[ctx.bowl_season["season_year"] == season_year].sort_values(["wickets", "economy_rate"], ascending=[False, True]).head(5)
    lines.append(top_bowl[["player_name", "matches", "overs_display", "wickets", "maidens", "bowling_average", "economy_rate", "best_bowling_figures"]].to_string(index=False))
    return "\n".join(lines)


def run_sql_demo(ctx: AnalyticsContext) -> str:
    """Execute analytical SQL queries against the local SQLite parity database."""
    q_top_bat = """
    SELECT runs_rank, runs_dense_rank, runs_row_number, player_name, matches, runs, batting_average, strike_rate
    FROM vw_batting_career_stats WHERE runs_row_number <= 10 ORDER BY runs_row_number
    """
    q_top_bowl = """
    SELECT wickets_rank, wickets_dense_rank, wickets_row_number, player_name, matches, wickets, maidens, economy_rate, best_bowling_figures
    FROM vw_bowling_career_stats WHERE wickets_row_number <= 10 ORDER BY wickets_row_number
    """
    q_caps = """
    WITH oc AS (
        SELECT season_year, player_name AS orange_cap, runs,
               ROW_NUMBER() OVER (PARTITION BY season_year ORDER BY runs DESC, strike_rate DESC) AS rn
        FROM vw_batting_season_stats
    ),
    pc AS (
        SELECT season_year, player_name AS purple_cap, wickets,
               ROW_NUMBER() OVER (PARTITION BY season_year ORDER BY wickets DESC, economy_rate ASC) AS rn
        FROM vw_bowling_season_stats
    )
    SELECT oc.season_year, oc.orange_cap, oc.runs, pc.purple_cap, pc.wickets
    FROM oc JOIN pc ON oc.season_year = pc.season_year
    WHERE oc.rn = 1 AND pc.rn = 1
    ORDER BY oc.season_year DESC LIMIT 8
    """
    blocks = [
        "=== SQL PARITY ANALYTICAL OUTPUTS ===",
        "-- Top 10 Career Run Scorers --\n" + pd.read_sql_query(q_top_bat, ctx.conn).to_string(index=False),
        "\n-- Top 10 Career Wicket Takers (showing RANK vs DENSE_RANK ties) --\n" + pd.read_sql_query(q_top_bowl, ctx.conn).to_string(index=False),
        "\n-- Recent 8 Seasons: Orange Cap & Purple Cap --\n" + pd.read_sql_query(q_caps, ctx.conn).to_string(index=False),
    ]
    return "\n".join(blocks)


def _interactive_loop(ctx: AnalyticsContext) -> None:
    print("IPL Cricket Player Performance Analytics CLI (Type choice 1-5)")
    while True:
        print("\n[1] Player Profile & ML Twins  [2] Compare Two Players  [3] Season Summary  [4] SQL Demo  [5] Exit")
        choice = input("Select option: ").strip()
        try:
            if choice == "1":
                p = input("Enter player name (e.g., V Kohli, JJ Bumrah): ")
                print("\n" + show_player_profile(ctx, p))
            elif choice == "2":
                pa = input("Player A (e.g., V Kohli): ")
                pb = input("Player B (e.g., RG Sharma): ")
                print("\n" + compare_players(ctx, pa, pb))
            elif choice == "3":
                yr = int(input("Enter IPL season year (2008-2026): "))
                print("\n" + show_season_summary(ctx, yr))
            elif choice == "4":
                print("\n" + run_sql_demo(ctx))
            elif choice == "5":
                print("Goodbye!")
                break
            else:
                print("Invalid option. Choose 1-5.")
        except Exception as exc:
            print(f"Error: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive IPL Cricket Player Analytics CLI")
    parser.add_argument("--player", type=str, help="Display profile, season trajectory & ML similarity for a player")
    parser.add_argument("--compare", nargs=2, metavar=("PLAYER_A", "PLAYER_B"), help="Compare two players side-by-side")
    parser.add_argument("--season", type=int, help="Show season summary, Orange Cap & Purple Cap leaders")
    parser.add_argument("--sql-demo", action="store_true", help="Run analytical SQL view queries locally")
    args = parser.parse_args()

    ctx = load_context()
    try:
        if args.player:
            print(show_player_profile(ctx, args.player))
        elif args.compare:
            print(compare_players(ctx, args.compare[0], args.compare[1]))
        elif args.season:
            print(show_season_summary(ctx, args.season))
        elif args.sql_demo:
            print(run_sql_demo(ctx))
        else:
            _interactive_loop(ctx)
    finally:
        ctx.conn.close()


if __name__ == "__main__":
    main()
