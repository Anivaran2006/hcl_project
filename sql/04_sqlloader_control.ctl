-- =============================================================================
-- Project No. 21: IPL Cricket Player Performance Analytics
-- File: sql/04_sqlloader_control.ctl
-- Purpose: Sample SQL*Loader control file for bulk-loading dim_players.csv
--          (See src/oracle_loader.py for automated thin-mode loading of all tables)
-- =============================================================================
OPTIONS (SKIP=1, ERRORS=50, DIRECT=TRUE)
LOAD DATA
CHARACTERSET UTF8
INFILE '../data/processed/dim_players.csv'
TRUNCATE INTO TABLE dim_players
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    player_id     CHAR(16),
    player_name   CHAR(100),
    display_name  CHAR(100),
    aliases       CHAR(250),
    key_cricinfo  CHAR(30),
    key_cricbuzz  CHAR(30)
)
