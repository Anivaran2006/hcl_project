"""Validation tests for ML clustering, similarity, era hypothesis tests, and chronological forecast."""

from __future__ import annotations

import pandas as pd
import pytest

from src.cleaning import clean_and_build_star_schema, save_processed_tables
from src.config import DATA_PROCESSED_DIR
from src.features import (
    build_batting_ml_features,
    build_bowling_ml_features,
    build_player_season_pairs_for_forecast,
)
from src.ingestion import load_raw_ipl_data
from src.ml_analysis import (
    BATTING_CLUSTER_FEATURES,
    BOWLING_CLUSTER_FEATURES,
    evaluate_next_season_sr_models,
    find_similar_players,
    fit_player_clustering_models,
)


@pytest.fixture(scope="module")
def processed_data():
    if not (DATA_PROCESSED_DIR / "fact_deliveries.csv").exists():
        tables = clean_and_build_star_schema(load_raw_ipl_data())
        save_processed_tables(tables)
    fact_del = pd.read_csv(DATA_PROCESSED_DIR / "fact_deliveries.csv", low_memory=False)
    dim_matches = pd.read_csv(DATA_PROCESSED_DIR / "dim_matches.csv")
    fact_mp = pd.read_csv(DATA_PROCESSED_DIR / "fact_match_players.csv")
    return fact_del, dim_matches, fact_mp


def test_clustering_similarity_and_chronological_split(processed_data, tmp_path) -> None:
    fact_del, dim_matches, fact_mp = processed_data
    bat_f = build_batting_ml_features(fact_del, fact_mp, dim_matches)
    bowl_f = build_bowling_ml_features(fact_del, fact_mp, dim_matches)

    res = fit_player_clustering_models(bat_f, bowl_f, models_dir=tmp_path)
    assert res["batting_sweep"].selected_k >= 3
    assert res["bowling_sweep"].selected_k >= 3
    assert 0.0 < res["batting_sweep"].selected_silhouette < 1.0
    assert 0.0 < res["bowling_sweep"].selected_silhouette < 1.0
    assert (tmp_path / "batting_clustering_pipeline.joblib").exists()
    assert (tmp_path / "bowling_clustering_pipeline.joblib").exists()

    sim_bumrah = find_similar_players(res["bowling_clustered"], "JJ Bumrah", BOWLING_CLUSTER_FEATURES, top_n=5)
    assert len(sim_bumrah) == 5
    assert "JJ Bumrah" not in sim_bumrah["player_name"].values
    assert "SL Malinga" in sim_bumrah["player_name"].values
    assert sim_bumrah["cosine_similarity"].between(-1.0, 1.0).all()

    sim_kohli = find_similar_players(res["batting_clustered"], "V Kohli", BATTING_CLUSTER_FEATURES, top_n=5)
    assert len(sim_kohli) == 5
    assert "V Kohli" not in sim_kohli["player_name"].values

    pairs = build_player_season_pairs_for_forecast(fact_del)
    fres = evaluate_next_season_sr_models(pairs)
    assert fres["split_sizes"]["train"] > 0
    assert fres["split_sizes"]["validation"] > 0
    assert fres["split_sizes"]["test"] > 0
    assert (fres["test_predictions_df"]["next_season"] >= 2025).all()
