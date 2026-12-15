-- =============================================================================
-- Project No. 21: IPL Cricket Player Performance Analytics
-- File: sql/01_schema_ddl.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Description: Normalized star-schema DDL with PK, FK, CHECK constraints,
--              and analytical query indexes. Re-runnable safely.
-- =============================================================================

BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_DELIVERIES', 'FACT_MATCH_PLAYERS', 'DIM_MATCHES',
            'DIM_PLAYERS', 'DIM_VENUES', 'DIM_TEAMS'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. Dimension: Teams (Canonicalized Franchises)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_teams (
    team_id     NUMBER(6)      PRIMARY KEY,
    team_name   VARCHAR2(100)  NOT NULL UNIQUE,
    team_short  VARCHAR2(10)   NOT NULL
);

-- -----------------------------------------------------------------------------
-- 2. Dimension: Venues (Canonicalized Stadiums)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_venues (
    venue_id    NUMBER(6)      PRIMARY KEY,
    venue_name  VARCHAR2(150)  NOT NULL UNIQUE,
    city        VARCHAR2(80)
);

-- -----------------------------------------------------------------------------
-- 3. Dimension: Players (Keyed by immutable Cricsheet registry identifier)
-- -----------------------------------------------------------------------------
CREATE TABLE dim_players (
    player_id     VARCHAR2(16)   PRIMARY KEY,
    player_name   VARCHAR2(100)  NOT NULL,
    display_name  VARCHAR2(100)  NOT NULL,
    aliases       VARCHAR2(250),
    key_cricinfo  VARCHAR2(30),
    key_cricbuzz  VARCHAR2(30)
);

-- -----------------------------------------------------------------------------
-- 4. Dimension: Matches
-- -----------------------------------------------------------------------------
CREATE TABLE dim_matches (
    match_id            NUMBER(10)     PRIMARY KEY,
    season_year         NUMBER(4)      NOT NULL CHECK (season_year >= 2008),
    season_raw          VARCHAR2(16),
    match_date          DATE,
    venue_id            NUMBER(6)      REFERENCES dim_venues(venue_id),
    team_1_id           NUMBER(6)      NOT NULL REFERENCES dim_teams(team_id),
    team_2_id           NUMBER(6)      NOT NULL REFERENCES dim_teams(team_id),
    toss_winner_id      NUMBER(6)      REFERENCES dim_teams(team_id),
    toss_decision       VARCHAR2(10)   CHECK (toss_decision IN ('bat', 'field') OR toss_decision IS NULL),
    winner_id           NUMBER(6)      REFERENCES dim_teams(team_id),
    eliminator_team     VARCHAR2(100),
    player_of_match_id  VARCHAR2(16)   REFERENCES dim_players(player_id),
    match_number_num    NUMBER(4),
    match_stage         VARCHAR2(20)   NOT NULL CHECK (match_stage IN ('League', 'Playoff/Final')),
    outcome             VARCHAR2(20)   NOT NULL,
    winner_runs         NUMBER(4),
    winner_wickets      NUMBER(2)
);

-- -----------------------------------------------------------------------------
-- 5. Bridge Fact: Playing XI & Impact Substitutes per Match
-- -----------------------------------------------------------------------------
CREATE TABLE fact_match_players (
    match_id   NUMBER(10)    NOT NULL REFERENCES dim_matches(match_id),
    player_id  VARCHAR2(16)  NOT NULL REFERENCES dim_players(player_id),
    team_id    NUMBER(6)     NOT NULL REFERENCES dim_teams(team_id),
    CONSTRAINT pk_fact_match_players PRIMARY KEY (match_id, player_id)
);

-- -----------------------------------------------------------------------------
-- 6. Fact: Ball-by-Ball Deliveries
-- -----------------------------------------------------------------------------
CREATE TABLE fact_deliveries (
    match_id             NUMBER(10)    NOT NULL REFERENCES dim_matches(match_id),
    innings              NUMBER(2)     NOT NULL CHECK (innings BETWEEN 1 AND 6),
    delivery_seq         NUMBER(5)     NOT NULL,
    season_year          NUMBER(4)     NOT NULL,
    over_number          NUMBER(2),
    ball_number          NUMBER(5,2),
    batting_team_id      NUMBER(6)     NOT NULL REFERENCES dim_teams(team_id),
    bowling_team_id      NUMBER(6)     NOT NULL REFERENCES dim_teams(team_id),
    venue_id             NUMBER(6)     REFERENCES dim_venues(venue_id),
    striker_id           VARCHAR2(16)  NOT NULL REFERENCES dim_players(player_id),
    non_striker_id       VARCHAR2(16)  REFERENCES dim_players(player_id),
    bowler_id            VARCHAR2(16)  NOT NULL REFERENCES dim_players(player_id),
    runs_off_bat         NUMBER(2)     NOT NULL CHECK (runs_off_bat >= 0),
    extras               NUMBER(2)     NOT NULL CHECK (extras >= 0),
    wides                NUMBER(2)     NOT NULL CHECK (wides >= 0),
    noballs              NUMBER(2)     NOT NULL CHECK (noballs >= 0),
    byes                 NUMBER(2)     NOT NULL CHECK (byes >= 0),
    legbyes              NUMBER(2)     NOT NULL CHECK (legbyes >= 0),
    penalty              NUMBER(2)     NOT NULL CHECK (penalty >= 0),
    is_super_over        NUMBER(1)     NOT NULL CHECK (is_super_over IN (0, 1)),
    is_legal_ball        NUMBER(1)     NOT NULL CHECK (is_legal_ball IN (0, 1)),
    is_ball_faced        NUMBER(1)     NOT NULL CHECK (is_ball_faced IN (0, 1)),
    is_four              NUMBER(1)     NOT NULL CHECK (is_four IN (0, 1)),
    is_six               NUMBER(1)     NOT NULL CHECK (is_six IN (0, 1)),
    bowler_runs_conceded NUMBER(2)     NOT NULL CHECK (bowler_runs_conceded >= 0),
    is_bowler_wicket     NUMBER(1)     NOT NULL CHECK (is_bowler_wicket IN (0, 1)),
    is_batter_dismissal  NUMBER(1)     NOT NULL CHECK (is_batter_dismissal IN (0, 1)),
    wicket_type          VARCHAR2(30),
    player_dismissed_id  VARCHAR2(16)  REFERENCES dim_players(player_id),
    CONSTRAINT pk_fact_deliveries PRIMARY KEY (match_id, innings, delivery_seq)
);

-- -----------------------------------------------------------------------------
-- Analytical Indexes
-- -----------------------------------------------------------------------------
CREATE INDEX idx_matches_season   ON dim_matches(season_year);
CREATE INDEX idx_mp_player        ON fact_match_players(player_id);
CREATE INDEX idx_del_season       ON fact_deliveries(season_year, is_super_over);
CREATE INDEX idx_del_striker      ON fact_deliveries(striker_id, season_year);
CREATE INDEX idx_del_bowler       ON fact_deliveries(bowler_id, season_year);
CREATE INDEX idx_del_dismissed    ON fact_deliveries(player_dismissed_id);
CREATE INDEX idx_del_bat_team     ON fact_deliveries(batting_team_id);
CREATE INDEX idx_del_bowl_team    ON fact_deliveries(bowling_team_id);
