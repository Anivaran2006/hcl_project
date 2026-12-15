# Database Entity-Relationship (ER) Diagram

The relational database follows a **normalized star schema** (`sql/01_schema_ddl.sql`) supporting Oracle SQL views (`sql/02_views.sql`) and Power BI Desktop (`data/powerbi/`).

```mermaid
erDiagram
    DIM_TEAMS {
        NUMBER team_id PK
        VARCHAR2 team_name UK
        VARCHAR2 team_short
    }

    DIM_VENUES {
        NUMBER venue_id PK
        VARCHAR2 venue_name UK
        VARCHAR2 city
    }

    DIM_PLAYERS {
        VARCHAR2 player_id PK
        VARCHAR2 player_name
        VARCHAR2 display_name
        VARCHAR2 aliases
        VARCHAR2 key_cricinfo
        VARCHAR2 key_cricbuzz
    }

    DIM_MATCHES {
        NUMBER match_id PK
        NUMBER season_year
        VARCHAR2 season_raw
        DATE match_date
        NUMBER venue_id FK
        NUMBER team_1_id FK
        NUMBER team_2_id FK
        NUMBER toss_winner_id FK
        VARCHAR2 toss_decision
        NUMBER winner_id FK
        VARCHAR2 eliminator_team
        VARCHAR2 player_of_match_id FK
        NUMBER match_number_num
        VARCHAR2 match_stage
        VARCHAR2 outcome
        NUMBER winner_runs
        NUMBER winner_wickets
    }

    FACT_MATCH_PLAYERS {
        NUMBER match_id PK,FK
        VARCHAR2 player_id PK,FK
        NUMBER team_id FK
    }

    FACT_DELIVERIES {
        NUMBER match_id PK,FK
        NUMBER innings PK
        NUMBER delivery_seq PK
        NUMBER season_year
        NUMBER over_number
        NUMBER ball_number
        NUMBER batting_team_id FK
        NUMBER bowling_team_id FK
        NUMBER venue_id FK
        VARCHAR2 striker_id FK
        VARCHAR2 non_striker_id FK
        VARCHAR2 bowler_id FK
        NUMBER runs_off_bat
        NUMBER extras
        NUMBER wides
        NUMBER noballs
        NUMBER byes
        NUMBER legbyes
        NUMBER penalty
        NUMBER is_super_over
        NUMBER is_legal_ball
        NUMBER is_ball_faced
        NUMBER is_four
        NUMBER is_six
        NUMBER bowler_runs_conceded
        NUMBER is_bowler_wicket
        NUMBER is_batter_dismissal
        VARCHAR2 wicket_type
        VARCHAR2 player_dismissed_id FK
    }

    DIM_VENUES ||--o{ DIM_MATCHES : "hosts"
    DIM_TEAMS ||--o{ DIM_MATCHES : "team_1 / team_2 / winner"
    DIM_PLAYERS ||--o{ DIM_MATCHES : "player_of_match"
    DIM_MATCHES ||--o{ FACT_MATCH_PLAYERS : "rosters"
    DIM_PLAYERS ||--o{ FACT_MATCH_PLAYERS : "plays_in"
    DIM_TEAMS ||--o{ FACT_MATCH_PLAYERS : "represents"
    DIM_MATCHES ||--o{ FACT_DELIVERIES : "contains"
    DIM_TEAMS ||--o{ FACT_DELIVERIES : "bats / bowls"
    DIM_VENUES ||--o{ FACT_DELIVERIES : "venue"
    DIM_PLAYERS ||--o{ FACT_DELIVERIES : "striker / non_striker / bowler / dismissed"
```

## Key Design Rationale
1. **Immutable Player Primary Key (`player_id`):** Using Cricsheet's 8-character registry hex prevents name collisions and merges player name changes (`NA Saini` / `Navdeep Saini`) cleanly.
2. **Composite Delivery Primary Key (`match_id, innings, delivery_seq`):** `actual_delivery` duplicates on wides/no-balls (`11,075` occurrences in raw data); adding deterministic `delivery_seq` guarantees a unique primary key across all `295,732` deliveries.
3. **Bridge Roster Table (`fact_match_players`):** Separates match participation (`Matches`) from batting/bowling participation (`Innings`), allowing exact calculation of matches played when a player neither bats nor bowls.
