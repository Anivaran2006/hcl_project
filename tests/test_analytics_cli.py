"""Integration tests for the interactive Python/SQL analytics CLI."""

from __future__ import annotations

import pytest

from src.analytics_cli import (
    compare_players,
    load_context,
    run_sql_demo,
    show_player_profile,
    show_season_summary,
)


@pytest.fixture(scope="module")
def cli_ctx():
    ctx = load_context()
    yield ctx
    ctx.conn.close()


def test_player_profile_comparison_season_and_sql_demo(cli_ctx) -> None:
    kohli = show_player_profile(cli_ctx, "V Kohli")
    assert "V Kohli" in kohli
    assert "Runs=9,336" in kohli
    assert "Similar Batters" in kohli

    bumrah = show_player_profile(cli_ctx, "Bumrah")
    assert "JJ Bumrah" in bumrah
    assert "SL Malinga" in bumrah

    cmp_out = compare_players(cli_ctx, "V Kohli", "RG Sharma")
    assert "V Kohli" in cmp_out
    assert "RG Sharma" in cmp_out
    assert "Batting Cluster" in cmp_out

    s2025 = show_season_summary(cli_ctx, 2025)
    assert "IPL 2025 SEASON SUMMARY" in s2025
    assert "Orange Cap Top 5" in s2025
    assert "Purple Cap Top 5" in s2025

    sql_out = run_sql_demo(cli_ctx)
    assert "Top 10 Career Run Scorers" in sql_out
    assert "Orange Cap & Purple Cap" in sql_out
