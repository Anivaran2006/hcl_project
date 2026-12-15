"""Export star-schema and pre-aggregated datasets tailored for Power BI Desktop."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.cleaning import CleanIPLTables
from src.config import DATA_POWERBI_DIR
from src.metrics import (
    add_ranking_columns,
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
    compute_season_overview,
)


def export_powerbi_tables(
    tables: CleanIPLTables,
    bat_features: pd.DataFrame,
    bowl_features: pd.DataFrame,
    cluster_res: dict,
    out_dir: Path = DATA_POWERBI_DIR,
) -> list[Path]:
    """Export clean, relationship-ready Power BI CSVs covering all 4 dashboard pages."""
    out_dir.mkdir(parents=True, exist_ok=True)
    exported: list[Path] = []

    def _save(df: pd.DataFrame, name: str) -> None:
        p = out_dir / name
        df.to_csv(p, index=False)
        exported.append(p)

    # Dimensions
    _save(tables.dim_players, "dim_players.csv")
    _save(tables.dim_teams, "dim_teams.csv")
    _save(tables.dim_venues, "dim_venues.csv")

    dim_matches_bi = tables.dim_matches[[
        "match_id", "season_year", "match_date", "venue_id", "venue", "city",
        "team_1_id", "team_1", "team_2_id", "team_2", "toss_winner", "toss_decision",
        "winner_id", "winner", "outcome", "match_stage", "player_of_match", "player_of_match_id",
        "winner_runs", "winner_wickets",
    ]].copy()
    _save(dim_matches_bi, "dim_matches.csv")

    season_ov = compute_season_overview(tables.fact_deliveries, tables.dim_matches)
    _save(season_ov, "dim_seasons.csv")

    # Match-Innings Facts (powering slicers by Season, Team, Venue, Opponent)
    bat_inn = compute_batting_innings(tables.fact_deliveries)
    bowl_inn = compute_bowling_innings(tables.fact_deliveries)

    bat_inn = bat_inn.merge(tables.dim_matches[["match_id", "match_date", "venue_id", "venue", "match_stage"]], on="match_id", how="left")
    bowl_inn = bowl_inn.merge(tables.dim_matches[["match_id", "match_date", "venue_id", "venue", "match_stage"]], on="match_id", how="left")
    _save(bat_inn, "fact_batting_innings.csv")
    _save(bowl_inn, "fact_bowling_innings.csv")

    # Season-Player Summaries (for Orange/Purple cap & season trends)
    bat_season = aggregate_batting_stats(bat_inn, ("season_year", "player_id", "player_name"), tables.fact_match_players, tables.dim_matches)
    bowl_season = aggregate_bowling_stats(bowl_inn, ("season_year", "player_id", "player_name"), tables.fact_match_players, tables.dim_matches)
    _save(bat_season, "fact_batting_season.csv")
    _save(bowl_season, "fact_bowling_season.csv")

    # Career Unified Player Summary (for Page 1 Overview & Page 4 Player Comparison)
    bat_car = add_ranking_columns(
        bat_features,
        "runs",
        ascending=False,
        tie_breaker_cols=["player_name"],
        prefix="runs_",
    )
    bowl_car = add_ranking_columns(
        bowl_features,
        "wickets",
        ascending=False,
        tie_breaker_cols=["player_name"],
        prefix="wickets_",
    )

    # Attach cluster labels from ML clustering
    bat_clusters = cluster_res["batting_clustered"][["player_id", "cluster_label", "pca_1", "pca_2"]].rename(
        columns={"cluster_label": "batting_cluster", "pca_1": "bat_pca_1", "pca_2": "bat_pca_2"}
    )
    bowl_clusters = cluster_res["bowling_clustered"][["player_id", "cluster_label", "pca_1", "pca_2"]].rename(
        columns={"cluster_label": "bowling_cluster", "pca_1": "bowl_pca_1", "pca_2": "bowl_pca_2"}
    )
    bat_car = bat_car.merge(bat_clusters, on="player_id", how="left")
    bowl_car = bowl_car.merge(bowl_clusters, on="player_id", how="left")

    _save(bat_car, "fact_batting_career.csv")
    _save(bowl_car, "fact_bowling_career.csv")
    _save(tables.fact_match_players, "fact_match_players.csv")

    return exported
