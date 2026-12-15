-- =============================================================================
-- Project No. 21: IPL Cricket Player Performance Analytics
-- File: sql/03_analytical_queries.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Description: Business & sports-analytics SQL queries covering rankings,
--              tied ranks, Orange/Purple Caps, team performance, and phases.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Q1. Top 15 Career Run Scorers (Demonstrating RANK, DENSE_RANK, ROW_NUMBER)
-- -----------------------------------------------------------------------------
SELECT
    runs_rank,
    runs_dense_rank,
    runs_row_number,
    player_name,
    matches,
    innings,
    not_outs,
    runs,
    highest_score_str,
    batting_average,
    strike_rate,
    centuries,
    half_centuries,
    fours,
    sixes
FROM vw_batting_career_stats
WHERE runs_row_number <= 15
ORDER BY runs_row_number;

-- -----------------------------------------------------------------------------
-- Q2. Top 15 Career Wicket Takers (Demonstrating RANK, DENSE_RANK, ROW_NUMBER)
-- -----------------------------------------------------------------------------
SELECT
    wickets_rank,
    wickets_dense_rank,
    wickets_row_number,
    player_name,
    matches,
    innings_bowled,
    overs_display,
    runs_conceded,
    wickets,
    maidens,
    bowling_average,
    economy_rate,
    bowling_strike_rate,
    best_bowling_figures,
    four_wicket_hauls,
    five_wicket_hauls
FROM vw_bowling_career_stats
WHERE wickets_row_number <= 15
ORDER BY wickets_row_number;

-- -----------------------------------------------------------------------------
-- Q3. Season-by-Season Orange Cap (Top Run Scorer) & Purple Cap (Top Wickets)
-- -----------------------------------------------------------------------------
WITH orange_cap AS (
    SELECT
        season_year,
        player_name AS orange_cap_player,
        runs AS orange_cap_runs,
        strike_rate AS orange_cap_sr,
        ROW_NUMBER() OVER (PARTITION BY season_year ORDER BY runs DESC, strike_rate DESC) AS rn
    FROM vw_batting_season_stats
),
purple_cap AS (
    SELECT
        season_year,
        player_name AS purple_cap_player,
        wickets AS purple_cap_wickets,
        economy_rate AS purple_cap_econ,
        ROW_NUMBER() OVER (PARTITION BY season_year ORDER BY wickets DESC, economy_rate ASC) AS rn
    FROM vw_bowling_season_stats
)
SELECT
    o.season_year,
    o.orange_cap_player,
    o.orange_cap_runs,
    o.orange_cap_sr,
    p.purple_cap_player,
    p.purple_cap_wickets,
    p.purple_cap_econ
FROM orange_cap o
JOIN purple_cap p ON o.season_year = p.season_year
WHERE o.rn = 1 AND p.rn = 1
ORDER BY o.season_year;

-- -----------------------------------------------------------------------------
-- Q4. Franchise Win-Loss Record & Scoring Efficiency Across IPL History
-- -----------------------------------------------------------------------------
WITH team_matches AS (
    SELECT team_1_id AS team_id, match_id, winner_id, eliminator_team, outcome FROM dim_matches
    UNION ALL
    SELECT team_2_id AS team_id, match_id, winner_id, eliminator_team, outcome FROM dim_matches
),
team_batting AS (
    SELECT
        batting_team_id AS team_id,
        SUM(runs_off_bat + extras) AS total_runs,
        SUM(is_legal_ball) AS legal_balls,
        SUM(is_six) AS sixes
    FROM fact_deliveries
    WHERE is_super_over = 0
    GROUP BY batting_team_id
)
SELECT
    t.team_short,
    t.team_name,
    COUNT(tm.match_id) AS matches_played,
    SUM(CASE WHEN tm.winner_id = t.team_id OR tm.eliminator_team = t.team_name THEN 1 ELSE 0 END) AS wins,
    ROUND(
        SUM(CASE WHEN tm.winner_id = t.team_id OR tm.eliminator_team = t.team_name THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN tm.outcome <> 'no result' THEN 1 ELSE 0 END), 0),
        2
    ) AS win_pct,
    tb.total_runs,
    ROUND(tb.total_runs / (tb.legal_balls / 6.0), 2) AS team_run_rate,
    tb.sixes
FROM dim_teams t
JOIN team_matches tm ON t.team_id = tm.team_id
JOIN team_batting tb ON t.team_id = tb.team_id
GROUP BY t.team_short, t.team_name, tb.total_runs, tb.legal_balls, tb.sixes
ORDER BY win_pct DESC, wins DESC;

-- -----------------------------------------------------------------------------
-- Q5. Tied Rankings Audit Query (Explicitly highlights tied wicket/run leaders)
-- -----------------------------------------------------------------------------
SELECT
    wickets_rank,
    wickets_dense_rank,
    wickets_row_number,
    player_name,
    wickets,
    economy_rate
FROM vw_bowling_career_stats
WHERE wickets IN (
    SELECT wickets
    FROM vw_bowling_career_stats
    WHERE wickets >= 50
    GROUP BY wickets
    HAVING COUNT(*) > 1
)
ORDER BY wickets DESC, economy_rate ASC;

-- -----------------------------------------------------------------------------
-- Q6. Phase-Wise Batting Performance (Powerplay vs Middle vs Death, Min 500 Runs)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    CASE
        WHEN d.over_number < 6 THEN '1. Powerplay (1-6)'
        WHEN d.over_number < 15 THEN '2. Middle (7-15)'
        ELSE '3. Death (16-20)'
    END AS match_phase,
    SUM(d.runs_off_bat) AS phase_runs,
    SUM(d.is_ball_faced) AS phase_balls,
    ROUND(SUM(d.runs_off_bat) * 100.0 / NULLIF(SUM(d.is_ball_faced), 0), 2) AS phase_sr,
    SUM(d.is_six) AS phase_sixes
FROM fact_deliveries d
JOIN dim_players p ON d.striker_id = p.player_id
WHERE d.is_super_over = 0 AND d.over_number IS NOT NULL
GROUP BY
    p.player_name,
    CASE
        WHEN d.over_number < 6 THEN '1. Powerplay (1-6)'
        WHEN d.over_number < 15 THEN '2. Middle (7-15)'
        ELSE '3. Death (16-20)'
    END
HAVING SUM(d.runs_off_bat) >= 500
ORDER BY phase_sr DESC;

-- -----------------------------------------------------------------------------
-- Q7. Player Consistency Rolling / Multi-Season Qualified Batting Leaders
--     (Minimum 2,000 Runs, ranked by Batting Average & Strike Rate)
-- -----------------------------------------------------------------------------
SELECT
    player_name,
    seasons_played,
    matches,
    innings,
    runs,
    batting_average,
    strike_rate,
    boundary_pct,
    RANK() OVER (ORDER BY batting_average DESC) AS avg_rank,
    RANK() OVER (ORDER BY strike_rate DESC) AS sr_rank
FROM vw_batting_career_stats
WHERE runs >= 2000
ORDER BY batting_average DESC;
