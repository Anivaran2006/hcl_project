"""Unit tests for data cleaning, deduplication, missing balls, and canonicalization."""

import numpy as np
import pandas as pd

from src.cleaning import clean_deliveries_dataframe


def _sample_deliveries() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "match_id": 999001,
                "season": "2007/08",
                "start_date": "2008-04-18",
                "venue": "Feroz Shah Kotla",
                "innings": 1,
                "ball": 0.1,
                "actual_delivery": 0.1,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Kings XI Punjab",
                "striker": "V Sehwag",
                "non_striker": "G Gambhir",
                "bowler": "B Lee",
                "runs_off_bat": 4,
                "extras": 0,
                "wides": np.nan,
                "noballs": np.nan,
                "byes": np.nan,
                "legbyes": np.nan,
                "penalty": np.nan,
                "non_boundary": np.nan,
                "wicket_type": np.nan,
                "player_dismissed": np.nan,
            },
            # Exact duplicate of row 0
            {
                "match_id": 999001,
                "season": "2007/08",
                "start_date": "2008-04-18",
                "venue": "Feroz Shah Kotla",
                "innings": 1,
                "ball": 0.1,
                "actual_delivery": 0.1,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Kings XI Punjab",
                "striker": "V Sehwag",
                "non_striker": "G Gambhir",
                "bowler": "B Lee",
                "runs_off_bat": 4,
                "extras": 0,
                "wides": np.nan,
                "noballs": np.nan,
                "byes": np.nan,
                "legbyes": np.nan,
                "penalty": np.nan,
                "non_boundary": np.nan,
                "wicket_type": np.nan,
                "player_dismissed": np.nan,
            },
            # Missing ball number row (must be flagged, not fabricated)
            {
                "match_id": 999001,
                "season": "2007/08",
                "start_date": "2008-04-18",
                "venue": "Feroz Shah Kotla",
                "innings": 1,
                "ball": np.nan,
                "actual_delivery": np.nan,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Kings XI Punjab",
                "striker": "V Sehwag",
                "non_striker": "G Gambhir",
                "bowler": "B Lee",
                "runs_off_bat": 1,
                "extras": 0,
                "wides": np.nan,
                "noballs": np.nan,
                "byes": np.nan,
                "legbyes": np.nan,
                "penalty": np.nan,
                "non_boundary": np.nan,
                "wicket_type": np.nan,
                "player_dismissed": np.nan,
            },
            # Invalid negative runs row (must be removed)
            {
                "match_id": 999001,
                "season": "2007/08",
                "start_date": "2008-04-18",
                "venue": "Feroz Shah Kotla",
                "innings": 1,
                "ball": 0.2,
                "actual_delivery": 0.2,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Kings XI Punjab",
                "striker": "V Sehwag",
                "non_striker": "G Gambhir",
                "bowler": "B Lee",
                "runs_off_bat": -2,
                "extras": 0,
                "wides": np.nan,
                "noballs": np.nan,
                "byes": np.nan,
                "legbyes": np.nan,
                "penalty": np.nan,
                "non_boundary": np.nan,
                "wicket_type": np.nan,
                "player_dismissed": np.nan,
            },
            # Super Over delivery
            {
                "match_id": 999001,
                "season": "2007/08",
                "start_date": "2008-04-18",
                "venue": "Feroz Shah Kotla",
                "innings": 3,
                "ball": 0.1,
                "actual_delivery": 0.1,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Kings XI Punjab",
                "striker": "V Sehwag",
                "non_striker": "G Gambhir",
                "bowler": "B Lee",
                "runs_off_bat": 6,
                "extras": 0,
                "wides": np.nan,
                "noballs": np.nan,
                "byes": np.nan,
                "legbyes": np.nan,
                "penalty": np.nan,
                "non_boundary": np.nan,
                "wicket_type": np.nan,
                "player_dismissed": np.nan,
            },
        ]
    )


def test_duplicate_invalid_missing_ball_and_canonicalization() -> None:
    cleaned, stats = clean_deliveries_dataframe(_sample_deliveries())

    assert stats["exact_duplicate_deliveries_removed"] == 1
    assert stats["negative_runs_rows_removed"] == 1
    assert stats["invalid_delivery_rows_removed"] == 1
    assert stats["missing_balls_rows_flagged"] == 1
    assert stats["super_over_deliveries_flagged"] == 1
    assert len(cleaned) == 3

    # Canonicalization check
    assert (cleaned["batting_team"] == "Delhi Capitals").all()
    assert (cleaned["bowling_team"] == "Punjab Kings").all()
    assert (cleaned["venue"] == "Arun Jaitley Stadium, Delhi").all()
    assert (cleaned["season_year"] == 2008).all()

    # Missing ball row is flagged & excluded from legal_ball / ball_faced without fabricating ball number
    missing_row = cleaned.loc[cleaned["is_missing_ball_num"]].iloc[0]
    assert pd.isna(missing_row["ball"])
    assert not bool(missing_row["is_legal_ball"])
    assert not bool(missing_row["is_ball_faced"])
