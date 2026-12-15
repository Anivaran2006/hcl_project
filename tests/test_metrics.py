"""Unit tests for cricket-specific formulas and edge cases (not-out, zero-ball, ties, maidens)."""

import numpy as np
import pandas as pd

from src.cleaning import clean_deliveries_dataframe
from src.metrics import (
    add_ranking_columns,
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
)


def _edge_case_deliveries() -> pd.DataFrame:
    rows = []
    # Match 1, Innings 1:
    # - Batter A: scores 4 + 6(non_boundary=True) + 0(retired hurt) -> 10 runs, 3 balls, 0 outs -> Avg=NaN (all not out!)
    # - Batter B: non-striker only, faces 0 balls, stays 0* -> zero-ball innings, SR=NaN, not out!
    # - Batter C: comes in as non-striker, gets run out without facing a ball -> 0(0) out (Diamond Duck!)
    # - Bowler X bowls a full 6-ball over conceding 0 bowler runs (with 1 legbye) -> 1 maiden over!
    base = {
        "match_id": 1001,
        "season": "2024",
        "start_date": "2024-04-01",
        "venue": "Wankhede Stadium, Mumbai",
        "innings": 1,
        "batting_team": "Mumbai Indians",
        "bowling_team": "Chennai Super Kings",
        "extras": 0,
        "wides": np.nan,
        "noballs": np.nan,
        "byes": np.nan,
        "legbyes": np.nan,
        "penalty": np.nan,
        "non_boundary": np.nan,
        "wicket_type": np.nan,
        "player_dismissed": np.nan,
    }
    rows.append({**base, "ball": 0.1, "striker": "Batter A", "non_striker": "Batter B", "bowler": "Bowler X", "runs_off_bat": 4})
    rows.append({**base, "ball": 0.2, "striker": "Batter A", "non_striker": "Batter B", "bowler": "Bowler X", "runs_off_bat": 6, "non_boundary": True})
    rows.append({**base, "ball": 0.3, "striker": "Batter A", "non_striker": "Batter B", "bowler": "Bowler X", "runs_off_bat": 0, "wicket_type": "retired hurt", "player_dismissed": "Batter A"})
    # Ball 0.4: Batter D joins, faces wide -> Batter D BF shouldn't count wide, Bowler X concedes 1 run
    rows.append({**base, "ball": 0.4, "striker": "Batter D", "non_striker": "Batter C", "bowler": "Bowler X", "runs_off_bat": 0, "extras": 1, "wides": 1.0})
    # Ball 0.5: Batter D hits 0, Batter C run out at non-striker end (zero balls faced!)
    rows.append({**base, "ball": 0.5, "striker": "Batter D", "non_striker": "Batter C", "bowler": "Bowler X", "runs_off_bat": 0, "wicket_type": "run out", "player_dismissed": "Batter C"})

    # Over 1 (balls 1.1..1.6): Bowler Y bowls 6 legal balls with 1 legbye and 0 bowler runs -> 1 maiden!
    for b_idx in range(1, 7):
        ext = 1 if b_idx == 2 else 0
        lb = 1.0 if b_idx == 2 else np.nan
        rows.append({**base, "ball": float(f"1.{b_idx}"), "striker": "Batter D", "non_striker": "Batter E", "bowler": "Bowler Y", "runs_off_bat": 0, "extras": ext, "legbyes": lb})

    # Over 2 (ball 2.1): Bowler Y gets Batter D bowled
    rows.append({**base, "ball": 2.1, "striker": "Batter D", "non_striker": "Batter E", "bowler": "Bowler Y", "runs_off_bat": 0, "wicket_type": "bowled", "player_dismissed": "Batter D"})
    # Missing ball delivery for Batter E (2 runs off bat, missing ball number)
    rows.append({**base, "ball": np.nan, "striker": "Batter E", "non_striker": "Batter F", "bowler": "Bowler Y", "runs_off_bat": 2})

    df_raw = pd.DataFrame(rows)
    df_clean, _ = clean_deliveries_dataframe(df_raw)
    return df_clean


def test_not_out_retired_hurt_and_zero_ball_innings() -> None:
    df = _edge_case_deliveries()
    bat_inn = compute_batting_innings(df)
    bat_car = aggregate_batting_stats(bat_inn, group_cols=("player_name",))
    by_name = bat_car.set_index("player_name")

    # Batter A: 10 runs, 3 balls, 1 non-boundary 6 excluded, retired hurt -> Not Out (0 dismissals, NaN avg)
    assert by_name.loc["Batter A", "runs"] == 10
    assert by_name.loc["Batter A", "balls_faced"] == 3
    assert by_name.loc["Batter A", "fours"] == 1
    assert by_name.loc["Batter A", "sixes"] == 0
    assert by_name.loc["Batter A", "not_outs"] == 1
    assert by_name.loc["Batter A", "dismissals"] == 0
    assert pd.isna(by_name.loc["Batter A", "batting_average"])

    # Batter B: non-striker only, 0 balls faced, not out -> innings=1, SR=NaN
    assert by_name.loc["Batter B", "innings"] == 1
    assert by_name.loc["Batter B", "balls_faced"] == 0
    assert by_name.loc["Batter B", "not_outs"] == 1
    assert by_name.loc["Batter B", "zero_ball_innings"] == 1
    assert pd.isna(by_name.loc["Batter B", "strike_rate"])

    # Batter C: non-striker run out without facing a ball -> innings=1, out=1, balls_faced=0, SR=NaN
    assert by_name.loc["Batter C", "innings"] == 1
    assert by_name.loc["Batter C", "dismissals"] == 1
    assert by_name.loc["Batter C", "not_outs"] == 0
    assert by_name.loc["Batter C", "balls_faced"] == 0
    assert pd.isna(by_name.loc["Batter C", "strike_rate"])

    # Batter E: missing ball row keeps 2 runs but balls_faced=0 -> SR=NaN (never fabricated)
    assert by_name.loc["Batter E", "runs"] == 2
    assert by_name.loc["Batter E", "balls_faced"] == 0
    assert by_name.loc["Batter E", "missing_ball_rows"] == 1
    assert pd.isna(by_name.loc["Batter E", "strike_rate"])


def test_bowling_maidens_byes_and_non_bowler_wickets() -> None:
    df = _edge_case_deliveries()
    bowl_inn = compute_bowling_innings(df)
    bowl_car = aggregate_bowling_stats(bowl_inn, group_cols=("player_name",))
    by_name = bowl_car.set_index("player_name")

    # Bowler X: run out & retired hurt do NOT count as bowler wickets; wide counts as 1 run conceded
    assert by_name.loc["Bowler X", "wickets"] == 0
    assert by_name.loc["Bowler X", "runs_conceded"] == 11  # 4 + 6 + 1 wide
    assert by_name.loc["Bowler X", "legal_balls"] == 4
    assert by_name.loc["Bowler X", "maidens"] == 0
    assert pd.isna(by_name.loc["Bowler X", "bowling_average"])

    # Bowler Y: 1 maiden despite 1 legbye; 1 bowled wicket; 7 legal balls = 1.1 overs; 2 runs on missing ball row
    assert by_name.loc["Bowler Y", "maidens"] == 1
    assert by_name.loc["Bowler Y", "wickets"] == 1
    assert by_name.loc["Bowler Y", "runs_conceded"] == 2
    assert by_name.loc["Bowler Y", "legal_balls"] == 7
    assert by_name.loc["Bowler Y", "missing_ball_rows"] == 1
    assert by_name.loc["Bowler Y", "overs_display"] == "1.1"
    assert by_name.loc["Bowler Y", "best_bowling_figures"] == "1/2"


def test_tied_player_rankings() -> None:
    df = pd.DataFrame(
        [
            {"player_name": "Alpha", "runs": 500},
            {"player_name": "Beta", "runs": 500},
            {"player_name": "Gamma", "runs": 450},
            {"player_name": "Delta", "runs": np.nan},
        ]
    )
    ranked = add_ranking_columns(df, metric_col="runs", ascending=False, tie_breaker_cols=["player_name"])
    by_name = ranked.set_index("player_name")

    assert list(by_name.loc[["Alpha", "Beta", "Gamma"], "rank"]) == [1, 1, 3]
    assert list(by_name.loc[["Alpha", "Beta", "Gamma"], "dense_rank"]) == [1, 1, 2]
    assert list(by_name.loc[["Alpha", "Beta", "Gamma"], "row_number"]) == [1, 2, 3]
    assert pd.isna(by_name.loc["Delta", "rank"])
