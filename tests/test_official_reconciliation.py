"""Official IPL player statistics reconciliation tests across >= 5 verified players."""

from __future__ import annotations

import pandas as pd
import pytest

from src.cleaning import clean_and_build_star_schema, save_processed_tables
from src.config import DATA_PROCESSED_DIR
from src.ingestion import load_raw_ipl_data
from src.metrics import (
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
)


@pytest.fixture(scope="module")
def career_tables():
    if not (DATA_PROCESSED_DIR / "fact_deliveries.csv").exists():
        tables = clean_and_build_star_schema(load_raw_ipl_data())
        save_processed_tables(tables)
    fact_del = pd.read_csv(DATA_PROCESSED_DIR / "fact_deliveries.csv", low_memory=False)
    fact_mp = pd.read_csv(DATA_PROCESSED_DIR / "fact_match_players.csv")
    dim_matches = pd.read_csv(DATA_PROCESSED_DIR / "dim_matches.csv")

    bat = aggregate_batting_stats(
        compute_batting_innings(fact_del), ("player_id", "player_name"), fact_mp, dim_matches
    ).set_index("player_name")
    bowl = aggregate_bowling_stats(
        compute_bowling_innings(fact_del), ("player_id", "player_name"), fact_mp, dim_matches
    ).set_index("player_name")
    return bat, bowl


def test_reconcile_retired_and_completed_ipl_legends(career_tables) -> None:
    """Verify exact match against official IPL career stats for retired legends (up to 2024)."""
    bat, bowl = career_tables

    # 1. David Warner (Final IPL season 2024)
    dw = bat.loc["DA Warner"]
    assert int(dw["matches"]) == 184
    assert int(dw["innings"]) == 184
    assert int(dw["runs"]) == 6565
    assert int(dw["centuries"]) == 4
    assert int(dw["half_centuries"]) == 62
    assert int(dw["fours"]) == 663
    assert int(dw["sixes"]) == 236
    assert dw["highest_score_str"] == "126"

    # 2. Shikhar Dhawan (Retired 2024)
    sd = bat.loc["S Dhawan"]
    assert int(sd["matches"]) == 222
    assert int(sd["innings"]) == 221
    assert int(sd["runs"]) == 6769
    assert int(sd["centuries"]) == 2
    assert int(sd["half_centuries"]) == 51
    assert int(sd["fours"]) == 768
    assert int(sd["sixes"]) == 152
    assert sd["highest_score_str"] == "106*"

    # 3. Suresh Raina (Retired 2021)
    sr = bat.loc["SK Raina"]
    assert int(sr["innings"]) == 200
    assert int(sr["runs"]) == 5528
    assert int(sr["centuries"]) == 1
    assert int(sr["half_centuries"]) == 39
    assert int(sr["fours"]) == 506
    assert int(sr["sixes"]) == 203
    assert sr["highest_score_str"] == "100*"

    # 4. AB de Villiers (Retired 2021)
    ab = bat.loc["AB de Villiers"]
    assert int(ab["innings"]) == 170
    assert int(ab["runs"]) == 5162
    assert int(ab["centuries"]) == 3
    assert int(ab["half_centuries"]) == 40
    assert int(ab["fours"]) == 413
    assert int(ab["sixes"]) == 251
    assert ab["highest_score_str"] == "133*"

    # 5. Lasith Malinga (Retired 2019)
    lm = bowl.loc["SL Malinga"]
    assert int(lm["matches"]) == 122
    assert int(lm["innings_bowled"]) == 122
    assert int(lm["wickets"]) == 170
    assert lm["best_bowling_figures"] == "5/13"

    # 6. Praveen Kumar (IPL Maiden Record)
    pk = bowl.loc["P Kumar"]
    assert int(pk["maidens"]) == 14


def test_reconcile_active_ipl_stars_and_milestones(career_tables) -> None:
    """Verify career milestones for active IPL record-holders across 2008-2026."""
    bat, bowl = career_tables

    # 7. Virat Kohli (All-time leading IPL run scorer)
    vk = bat.loc["V Kohli"]
    assert int(vk["runs"]) >= 8000
    assert int(vk["centuries"]) >= 8
    assert bat["runs"].idxmax() == "V Kohli"

    # 8. Bhuvneshwar Kumar & Yuzvendra Chahal
    bk = bowl.loc["B Kumar"]
    assert int(bk["maidens"]) >= 14
    yc = bowl.loc["YS Chahal"]
    assert int(yc["wickets"]) >= 200
    assert bowl["wickets"].idxmax() == "YS Chahal"
