# Data Dictionary & Cricket Scoring Assumptions

## 1. Core Cricket Scoring Rules & Assumptions
| Metric | Formula / Rule | Edge-Case Handling |
| :--- | :--- | :--- |
| **Regular Innings Scope** | `innings IN (1, 2)` (`is_super_over = 0`) | Excludes `175` Super Over deliveries (`innings >= 3`) from official career/season batting & bowling totals. |
| **Matches (`Mat`)** | Distinct `match_id` in `fact_match_players` | Captures full Playing XI + Impact Substitutes even if a player neither batted nor bowled. |
| **Innings Batted (`Inn`)** | Distinct `(match_id, innings)` as `striker`, `non_striker`, or `player_dismissed` | Captures zero-ball innings (e.g., `0*` at non-striker's end or `0 (0)` run out). |
| **Dismissals (`Out`)** | `wicket_type IN {'caught','bowled','lbw','caught and bowled','stumped','hit wicket','run out','obstructing the field','retired out'}` | `retired hurt` (`19` events) is **Not Out** (`is_batter_dismissal = 0`); `retired out` (`6` events) **is** a dismissal (`is_batter_dismissal = 1`). |
| **Not Outs (`NO`)** | `innings - dismissals` | Exact subtraction over valid batting innings. |
| **Balls Faced (`BF`)** | Count of striker deliveries where `wides = 0` AND `ball` is non-null | Includes no-balls; excludes wides; missing `ball` rows are never fabricated. |
| **Batting Average (`Avg`)** | `runs / dismissals` | Returns `NULL`/`NaN` when `dismissals = 0` (never `0` or `inf`). |
| **Batting Strike Rate (`SR`)** | `(runs * 100.0) / balls_faced` | Returns `NULL`/`NaN` for zero-ball innings (`balls_faced = 0`). |
| **Highest Score (`HS`)** | `MAX(runs)` per innings; ties broken by `is_out ASC` | `100*` (`not out`) ranks above `100` (`out`). |
| **Boundaries (`4s`, `6s`)** | `runs_off_bat = 4/6` AND `is_non_boundary = 0` | Excludes `29` non-boundary 4s/6s (overthrows / all-run boundaries). |
| **100s / 50s** | `runs >= 100` / `50 <= runs < 100` | Centuries are not double-counted as half-centuries. |
| **Bowler Wickets (`Wkts`)** | `wicket_type IN {'caught','bowled','lbw','caught and bowled','stumped','hit wicket'}` | Excludes `run out` (`1,194`), `retired hurt` (`19`), `retired out` (`6`), `obstructing the field` (`4`). |
| **Legal Balls & Overs** | `wides = 0 AND noballs = 0 AND ball IS NOT NULL` | `overs_bowled` uses cricket base-6 notation (`62` balls -> `10.2`); `economy_rate` uses `legal_balls / 6.0`. |
| **Runs Conceded (`RC`)** | `SUM(runs_off_bat + wides + noballs)` | Excludes `byes`, `legbyes`, and `penalty` extras. |
| **Maiden Overs (`Mdn`)** | Per `(match_id, innings, over_number, bowler)`: `legal_balls >= 6 AND runs_conceded = 0` | Byes and leg-byes do not spoil a maiden over; split partial overs `< 6` balls cannot count as maidens. |
| **Best Bowling (`BBI`)** | Top innings sorted by `wickets DESC, runs_conceded ASC` | E.g., `5/10` ranks ahead of `5/19` and `4/9`. |

---

## 2. Star-Schema Tables (`data/processed/` & `sql/01_schema_ddl.sql`)

### `dim_players` (`809` rows)
- `player_id` (`VARCHAR2(16)`, PK): Immutable Cricsheet 8-char hex registry identifier.
- `player_name` (`VARCHAR2(100)`): Canonical player short name (unifying aliases across seasons).
- `display_name` (`VARCHAR2(100)`): Full display name from Cricsheet People register.
- `aliases` (`VARCHAR2(250)`): Semicolon-separated raw names observed in match info files.
- `key_cricinfo`, `key_cricbuzz` (`VARCHAR2(30)`): External cricket registry cross-reference IDs.

### `dim_teams` (`15` rows)
- `team_id` (`NUMBER(6)`, PK): Surrogate franchise key.
- `team_name` (`VARCHAR2(100)`, UNIQUE): Canonical franchise name (`Delhi Capitals`, `Punjab Kings`, `Royal Challengers Bengaluru`, `Rising Pune Supergiant`, etc.).
- `team_short` (`VARCHAR2(10)`): 2–4 letter franchise abbreviation (`CSK`, `MI`, `RCB`, `KKR`, etc.).

### `dim_venues` (`41` rows)
- `venue_id` (`NUMBER(6)`, PK): Surrogate stadium key.
- `venue_name` (`VARCHAR2(150)`, UNIQUE): Canonical stadium name consolidating historical renames/punctuation.
- `city` (`VARCHAR2(80)`): Host city.

### `dim_matches` (`1,243` rows)
- `match_id` (`NUMBER(10)`, PK): Cricsheet match ID.
- `season_year` (`NUMBER(4)`): Integer IPL edition year (`2008..2026`).
- `season_raw` (`VARCHAR2(16)`): Original Cricsheet season string (e.g., `2007/08`, `2020/21`).
- `match_date` (`DATE`), `venue_id` (FK), `team_1_id` (FK), `team_2_id` (FK), `toss_winner_id` (FK), `toss_decision` (`bat`/`field`), `winner_id` (FK), `eliminator_team`, `player_of_match_id` (FK), `match_number_num` (nullable for Playoffs), `match_stage` (`League`/`Playoff/Final`), `outcome` (`normal`/`tie`/`no result`), `winner_runs`, `winner_wickets`.

### `fact_match_players` (`27,909` rows)
- `(match_id, player_id)` (Composite PK, FKs to `dim_matches` & `dim_players`), `team_id` (FK to `dim_teams`).

### `fact_deliveries` (`295,732` rows)
- `(match_id, innings, delivery_seq)` (Composite PK), `season_year`, `over_number`, `ball_number`, `batting_team_id` (FK), `bowling_team_id` (FK), `venue_id` (FK), `striker_id` (FK), `non_striker_id` (FK), `bowler_id` (FK), `runs_off_bat`, `extras`, `wides`, `noballs`, `byes`, `legbyes`, `penalty`, `is_super_over`, `is_legal_ball`, `is_ball_faced`, `is_four`, `is_six`, `bowler_runs_conceded`, `is_bowler_wicket`, `is_batter_dismissal`, `wicket_type`, `player_dismissed_id` (FK).
