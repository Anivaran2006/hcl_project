"""Local SQLite SQL parity runner mirroring Oracle SQL views and analytical queries.

Used for automated verification that Python metrics (`src/metrics.py`) and the SQL
schema/views (`sql/02_views.sql`) produce identical batting, bowling, and ranking numbers.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.cleaning import ensure_processed_tables
from src.config import DATA_PROCESSED_DIR


SQLITE_VIEWS_SQL = """
CREATE VIEW vw_batting_innings AS
WITH batting_appearances AS (
    SELECT DISTINCT match_id, season_year, innings, batting_team_id, bowling_team_id, striker_id AS player_id
    FROM fact_deliveries WHERE is_super_over = 0
    UNION
    SELECT DISTINCT match_id, season_year, innings, batting_team_id, bowling_team_id, non_striker_id AS player_id
    FROM fact_deliveries WHERE is_super_over = 0 AND non_striker_id IS NOT NULL
    UNION
    SELECT DISTINCT match_id, season_year, innings, batting_team_id, bowling_team_id, player_dismissed_id AS player_id
    FROM fact_deliveries WHERE is_super_over = 0 AND player_dismissed_id IS NOT NULL
),
striker_totals AS (
    SELECT
        match_id, innings, striker_id AS player_id,
        SUM(runs_off_bat) AS runs,
        SUM(is_ball_faced) AS balls_faced,
        SUM(is_four) AS fours,
        SUM(is_six) AS sixes
    FROM fact_deliveries
    WHERE is_super_over = 0
    GROUP BY match_id, innings, striker_id
),
dismissals AS (
    SELECT
        match_id, innings, player_dismissed_id AS player_id,
        MAX(is_batter_dismissal) AS is_out
    FROM fact_deliveries
    WHERE is_super_over = 0 AND player_dismissed_id IS NOT NULL
    GROUP BY match_id, innings, player_dismissed_id
)
SELECT
    a.match_id, a.season_year, a.innings, a.player_id,
    COALESCE(s.runs, 0) AS runs,
    COALESCE(s.balls_faced, 0) AS balls_faced,
    COALESCE(s.fours, 0) AS fours,
    COALESCE(s.sixes, 0) AS sixes,
    COALESCE(d.is_out, 0) AS is_out
FROM batting_appearances a
LEFT JOIN striker_totals s ON a.match_id = s.match_id AND a.innings = s.innings AND a.player_id = s.player_id
LEFT JOIN dismissals d ON a.match_id = d.match_id AND a.innings = d.innings AND a.player_id = d.player_id;

CREATE VIEW vw_bowling_innings AS
WITH over_summary AS (
    SELECT
        match_id, innings, over_number, bowler_id,
        SUM(is_legal_ball) AS ov_legal_balls,
        SUM(bowler_runs_conceded) AS ov_runs_conceded
    FROM fact_deliveries
    WHERE is_super_over = 0 AND over_number IS NOT NULL
    GROUP BY match_id, innings, over_number, bowler_id
),
maidens_by_innings AS (
    SELECT
        match_id, innings, bowler_id,
        SUM(CASE WHEN ov_legal_balls >= 6 AND ov_runs_conceded = 0 THEN 1 ELSE 0 END) AS maidens
    FROM over_summary
    GROUP BY match_id, innings, bowler_id
),
spell_totals AS (
    SELECT
        match_id, season_year, innings, bowler_id AS player_id,
        SUM(is_legal_ball) AS legal_balls,
        SUM(bowler_runs_conceded) AS runs_conceded,
        SUM(is_bowler_wicket) AS wickets
    FROM fact_deliveries
    WHERE is_super_over = 0
    GROUP BY match_id, season_year, innings, bowler_id
)
SELECT
    sp.match_id, sp.season_year, sp.innings, sp.player_id,
    sp.legal_balls, sp.runs_conceded, sp.wickets,
    COALESCE(m.maidens, 0) AS maidens
FROM spell_totals sp
LEFT JOIN maidens_by_innings m
    ON sp.match_id = m.match_id AND sp.innings = m.innings AND sp.player_id = m.bowler_id;

CREATE VIEW vw_batting_career_stats AS
WITH match_counts AS (
    SELECT player_id, COUNT(DISTINCT match_id) AS matches
    FROM fact_match_players GROUP BY player_id
),
ranked_hs AS (
    SELECT
        player_id, runs AS highest_score,
        CASE WHEN is_out = 0 THEN 1 ELSE 0 END AS highest_score_not_out,
        ROW_NUMBER() OVER (PARTITION BY player_id ORDER BY runs DESC, is_out ASC) AS rn
    FROM vw_batting_innings
),
bat_agg AS (
    SELECT
        player_id,
        COUNT(*) AS innings,
        SUM(CASE WHEN is_out = 0 THEN 1 ELSE 0 END) AS not_outs,
        SUM(is_out) AS dismissals,
        SUM(runs) AS runs,
        SUM(balls_faced) AS balls_faced,
        SUM(CASE WHEN runs >= 100 THEN 1 ELSE 0 END) AS centuries,
        SUM(CASE WHEN runs >= 50 AND runs < 100 THEN 1 ELSE 0 END) AS half_centuries,
        SUM(fours) AS fours,
        SUM(sixes) AS sixes
    FROM vw_batting_innings
    GROUP BY player_id
)
SELECT
    p.player_id,
    p.player_name,
    COALESCE(mc.matches, ba.innings) AS matches,
    ba.innings,
    ba.not_outs,
    ba.dismissals,
    ba.runs,
    ba.balls_faced,
    hs.highest_score,
    hs.highest_score_not_out,
    CASE WHEN ba.dismissals > 0 THEN ROUND(CAST(ba.runs AS REAL) / ba.dismissals, 2) ELSE NULL END AS batting_average,
    CASE WHEN ba.balls_faced > 0 THEN ROUND(ba.runs * 100.0 / ba.balls_faced, 2) ELSE NULL END AS strike_rate,
    ba.centuries,
    ba.half_centuries,
    ba.fours,
    ba.sixes,
    RANK() OVER (ORDER BY ba.runs DESC) AS runs_rank,
    DENSE_RANK() OVER (ORDER BY ba.runs DESC) AS runs_dense_rank,
    ROW_NUMBER() OVER (ORDER BY ba.runs DESC, p.player_name ASC) AS runs_row_number
FROM bat_agg ba
JOIN dim_players p ON ba.player_id = p.player_id
LEFT JOIN match_counts mc ON ba.player_id = mc.player_id
LEFT JOIN ranked_hs hs ON ba.player_id = hs.player_id AND hs.rn = 1;

CREATE VIEW vw_bowling_career_stats AS
WITH match_counts AS (
    SELECT player_id, COUNT(DISTINCT match_id) AS matches
    FROM fact_match_players GROUP BY player_id
),
ranked_bbi AS (
    SELECT
        player_id, wickets AS best_bowling_wickets, runs_conceded AS best_bowling_runs,
        ROW_NUMBER() OVER (PARTITION BY player_id ORDER BY wickets DESC, runs_conceded ASC) AS rn
    FROM vw_bowling_innings
),
bowl_agg AS (
    SELECT
        player_id,
        COUNT(*) AS innings_bowled,
        SUM(legal_balls) AS legal_balls,
        SUM(runs_conceded) AS runs_conceded,
        SUM(wickets) AS wickets,
        SUM(maidens) AS maidens,
        SUM(CASE WHEN wickets = 4 THEN 1 ELSE 0 END) AS four_wicket_hauls,
        SUM(CASE WHEN wickets >= 5 THEN 1 ELSE 0 END) AS five_wicket_hauls
    FROM vw_bowling_innings
    GROUP BY player_id
)
SELECT
    p.player_id,
    p.player_name,
    COALESCE(mc.matches, ba.innings_bowled) AS matches,
    ba.innings_bowled,
    ba.legal_balls,
    ba.runs_conceded,
    ba.wickets,
    ba.maidens,
    CASE WHEN ba.wickets > 0 THEN ROUND(CAST(ba.runs_conceded AS REAL) / ba.wickets, 2) ELSE NULL END AS bowling_average,
    CASE WHEN ba.legal_balls > 0 THEN ROUND(ba.runs_conceded / (ba.legal_balls / 6.0), 2) ELSE NULL END AS economy_rate,
    CASE WHEN ba.wickets > 0 THEN ROUND(CAST(ba.legal_balls AS REAL) / ba.wickets, 2) ELSE NULL END AS bowling_strike_rate,
    bbi.best_bowling_wickets,
    bbi.best_bowling_runs,
    CAST(bbi.best_bowling_wickets AS TEXT) || '/' || CAST(bbi.best_bowling_runs AS TEXT) AS best_bowling_figures,
    ba.four_wicket_hauls,
    ba.five_wicket_hauls,
    RANK() OVER (ORDER BY ba.wickets DESC) AS wickets_rank,
    DENSE_RANK() OVER (ORDER BY ba.wickets DESC) AS wickets_dense_rank,
    ROW_NUMBER() OVER (ORDER BY ba.wickets DESC, p.player_name ASC) AS wickets_row_number
FROM bowl_agg ba
JOIN dim_players p ON ba.player_id = p.player_id
LEFT JOIN match_counts mc ON ba.player_id = mc.player_id
LEFT JOIN ranked_bbi bbi ON ba.player_id = bbi.player_id AND bbi.rn = 1;

CREATE VIEW vw_batting_season_stats AS
WITH season_matches AS (
    SELECT m.season_year, mp.player_id, COUNT(DISTINCT mp.match_id) AS matches
    FROM fact_match_players mp
    JOIN dim_matches m ON mp.match_id = m.match_id
    GROUP BY m.season_year, mp.player_id
),
season_agg AS (
    SELECT
        season_year, player_id,
        COUNT(*) AS innings,
        SUM(CASE WHEN is_out = 0 THEN 1 ELSE 0 END) AS not_outs,
        SUM(is_out) AS dismissals,
        SUM(runs) AS runs,
        SUM(balls_faced) AS balls_faced,
        MAX(runs) AS highest_score,
        SUM(CASE WHEN runs >= 100 THEN 1 ELSE 0 END) AS centuries,
        SUM(CASE WHEN runs >= 50 AND runs < 100 THEN 1 ELSE 0 END) AS half_centuries,
        SUM(fours) AS fours,
        SUM(sixes) AS sixes
    FROM vw_batting_innings
    GROUP BY season_year, player_id
)
SELECT
    sa.season_year, p.player_id, p.player_name,
    COALESCE(sm.matches, sa.innings) AS matches,
    sa.innings, sa.not_outs, sa.dismissals, sa.runs, sa.balls_faced, sa.highest_score,
    CASE WHEN sa.dismissals > 0 THEN ROUND(CAST(sa.runs AS REAL) / sa.dismissals, 2) ELSE NULL END AS batting_average,
    CASE WHEN sa.balls_faced > 0 THEN ROUND(sa.runs * 100.0 / sa.balls_faced, 2) ELSE NULL END AS strike_rate,
    sa.centuries, sa.half_centuries, sa.fours, sa.sixes,
    RANK() OVER (PARTITION BY sa.season_year ORDER BY sa.runs DESC) AS season_runs_rank
FROM season_agg sa
JOIN dim_players p ON sa.player_id = p.player_id
LEFT JOIN season_matches sm ON sa.season_year = sm.season_year AND sa.player_id = sm.player_id;

CREATE VIEW vw_bowling_season_stats AS
WITH season_matches AS (
    SELECT m.season_year, mp.player_id, COUNT(DISTINCT mp.match_id) AS matches
    FROM fact_match_players mp
    JOIN dim_matches m ON mp.match_id = m.match_id
    GROUP BY m.season_year, mp.player_id
),
season_agg AS (
    SELECT
        season_year, player_id,
        COUNT(*) AS innings_bowled,
        SUM(legal_balls) AS legal_balls,
        SUM(runs_conceded) AS runs_conceded,
        SUM(wickets) AS wickets,
        SUM(maidens) AS maidens,
        SUM(CASE WHEN wickets = 4 THEN 1 ELSE 0 END) AS four_wicket_hauls,
        SUM(CASE WHEN wickets >= 5 THEN 1 ELSE 0 END) AS five_wicket_hauls
    FROM vw_bowling_innings
    GROUP BY season_year, player_id
)
SELECT
    sa.season_year, p.player_id, p.player_name,
    COALESCE(sm.matches, sa.innings_bowled) AS matches,
    sa.innings_bowled, sa.legal_balls, sa.runs_conceded, sa.wickets, sa.maidens,
    CASE WHEN sa.wickets > 0 THEN ROUND(CAST(sa.runs_conceded AS REAL) / sa.wickets, 2) ELSE NULL END AS bowling_average,
    CASE WHEN sa.legal_balls > 0 THEN ROUND(sa.runs_conceded / (sa.legal_balls / 6.0), 2) ELSE NULL END AS economy_rate,
    CASE WHEN sa.wickets > 0 THEN ROUND(CAST(sa.legal_balls AS REAL) / sa.wickets, 2) ELSE NULL END AS bowling_strike_rate,
    sa.four_wicket_hauls, sa.five_wicket_hauls,
    RANK() OVER (PARTITION BY sa.season_year ORDER BY sa.wickets DESC) AS season_wickets_rank
FROM season_agg sa
JOIN dim_players p ON sa.player_id = p.player_id
LEFT JOIN season_matches sm ON sa.season_year = sm.season_year AND sa.player_id = sm.player_id;

CREATE VIEW vw_season_overview AS
SELECT
    m.season_year,
    COUNT(DISTINCT m.match_id) AS matches,
    SUM(d.runs_off_bat + d.extras) AS total_runs,
    SUM(d.is_legal_ball) AS legal_balls,
    SUM(d.is_bowler_wicket) AS total_wickets,
    SUM(d.is_four) AS fours,
    SUM(d.is_six) AS sixes,
    ROUND(SUM(d.runs_off_bat + d.extras) / (SUM(d.is_legal_ball) / 6.0), 2) AS run_rate
FROM dim_matches m
JOIN fact_deliveries d ON m.match_id = d.match_id
WHERE d.is_super_over = 0
GROUP BY m.season_year
ORDER BY m.season_year;
"""


def build_sqlite_parity_db(processed_dir: Path = DATA_PROCESSED_DIR) -> sqlite3.Connection:
    """Create an in-memory SQLite database populated from processed tables with Oracle-equivalent views."""
    ensure_processed_tables(processed_dir)
    conn = sqlite3.connect(":memory:")

    pd.read_csv(processed_dir / "dim_teams.csv").to_sql("dim_teams", conn, index=False, if_exists="replace")
    pd.read_csv(processed_dir / "dim_venues.csv").to_sql("dim_venues", conn, index=False, if_exists="replace")
    pd.read_csv(processed_dir / "dim_players.csv", dtype=str).to_sql("dim_players", conn, index=False, if_exists="replace")
    pd.read_csv(processed_dir / "dim_matches.csv").to_sql("dim_matches", conn, index=False, if_exists="replace")
    pd.read_csv(processed_dir / "fact_match_players.csv").to_sql("fact_match_players", conn, index=False, if_exists="replace")

    deliveries = pd.read_csv(processed_dir / "fact_deliveries.csv", low_memory=False)
    for bcol in ["is_super_over", "is_legal_ball", "is_ball_faced", "is_four", "is_six", "is_bowler_wicket", "is_batter_dismissal"]:
        deliveries[bcol] = deliveries[bcol].astype(int)
    deliveries.to_sql("fact_deliveries", conn, index=False, if_exists="replace")

    conn.executescript(SQLITE_VIEWS_SQL)
    return conn
