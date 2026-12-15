"""End-to-end SQL-vs-Python reconciliation tests across all IPL players."""

from __future__ import annotations

import pandas as pd
import pytest

from src.cleaning import clean_and_build_star_schema, save_processed_tables
from src.config import DATA_PROCESSED_DIR
from src.ingestion import load_raw_ipl_data
from src.metrics import (
    add_ranking_columns,
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
)
from src.sqlite_parity import build_sqlite_parity_db


@pytest.fixture(scope="module")
def processed_dir():
    if not (DATA_PROCESSED_DIR / "fact_deliveries.csv").exists():
        tables = clean_and_build_star_schema(load_raw_ipl_data())
        save_processed_tables(tables)
    return DATA_PROCESSED_DIR


def test_sql_python_batting_parity(processed_dir) -> None:
    conn = build_sqlite_parity_db(processed_dir)
    sql_bat = pd.read_sql_query("SELECT * FROM vw_batting_career_stats", conn)

    fact_del = pd.read_csv(processed_dir / "fact_deliveries.csv", low_memory=False)
    fact_mp = pd.read_csv(processed_dir / "fact_match_players.csv")
    dim_matches = pd.read_csv(processed_dir / "dim_matches.csv")

    py_bat = aggregate_batting_stats(
        compute_batting_innings(fact_del), ("player_id", "player_name"), fact_mp, dim_matches
    )
    py_bat = add_ranking_columns(py_bat, "runs", ascending=False, tie_breaker_cols=["player_name"], prefix="runs_")

    merged = py_bat.merge(sql_bat, on="player_id", suffixes=("_py", "_sql"))
    assert len(merged) == len(py_bat) == len(sql_bat)

    for col in ["matches", "innings", "not_outs", "dismissals", "runs", "balls_faced", "highest_score", "centuries", "half_centuries", "fours", "sixes", "runs_rank", "runs_dense_rank", "runs_row_number"]:
        assert (merged[f"{col}_py"] == merged[f"{col}_sql"]).all(), f"Mismatch in batting {col}"

    assert (merged["batting_average_py"].fillna(-1) - merged["batting_average_sql"].fillna(-1)).abs().max() <= 0.011
    assert (merged["strike_rate_py"].fillna(-1) - merged["strike_rate_sql"].fillna(-1)).abs().max() <= 0.011


def test_sql_python_bowling_parity(processed_dir) -> None:
    conn = build_sqlite_parity_db(processed_dir)
    sql_bowl = pd.read_sql_query("SELECT * FROM vw_bowling_career_stats", conn)

    fact_del = pd.read_csv(processed_dir / "fact_deliveries.csv", low_memory=False)
    fact_mp = pd.read_csv(processed_dir / "fact_match_players.csv")
    dim_matches = pd.read_csv(processed_dir / "dim_matches.csv")

    py_bowl = aggregate_bowling_stats(
        compute_bowling_innings(fact_del), ("player_id", "player_name"), fact_mp, dim_matches
    )
    py_bowl = add_ranking_columns(py_bowl, "wickets", ascending=False, tie_breaker_cols=["player_name"], prefix="wickets_")

    merged = py_bowl.merge(sql_bowl, on="player_id", suffixes=("_py", "_sql"))
    assert len(merged) == len(py_bowl) == len(sql_bowl)

    for col in ["matches", "innings_bowled", "legal_balls", "runs_conceded", "wickets", "maidens", "four_wicket_hauls", "five_wicket_hauls", "wickets_rank", "wickets_dense_rank", "wickets_row_number"]:
        assert (merged[f"{col}_py"] == merged[f"{col}_sql"]).all(), f"Mismatch in bowling {col}"

    assert (merged["best_bowling_figures_py"] == merged["best_bowling_figures_sql"]).all()
    assert (merged["economy_rate_py"].fillna(-1) - merged["economy_rate_sql"].fillna(-1)).abs().max() <= 0.011
