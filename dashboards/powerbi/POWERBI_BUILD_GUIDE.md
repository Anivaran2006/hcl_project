# Power BI Dashboard Blueprint & Build Guide

> [!IMPORTANT]
> **Environment Verification Note:** Power BI Desktop is **not** installed in this development environment, and compiled `.pbix` binaries require Power BI Desktop's proprietary VertiPaq engine. Accordingly, this repository delivers:
> 1. **12 Star-Schema CSVs** in [`data/powerbi/`](../../data/powerbi/)
> 2. **Power BI Custom Theme** in [`ipl_cricket_theme.json`](./ipl_cricket_theme.json)
> 3. **Complete DAX Measure Library** in [`dax_measures.dax`](./dax_measures.dax)
> 4. **Unverified `.pbip` Semantic Model Scaffold** in [`IPL_Player_Performance.pbip`](./IPL_Player_Performance.pbip)
>
> A compiled `.pbix` binary should be saved after opening and verifying the model in Power BI Desktop on Windows.

---

## 1. Data Model & Relationships (Star Schema)

Import the following files from `data/powerbi/`:
- **Dimensions:** `dim_players.csv`, `dim_teams.csv`, `dim_venues.csv`, `dim_matches.csv`, `dim_seasons.csv`
- **Facts:** `fact_batting_innings.csv`, `fact_bowling_innings.csv`, `fact_match_players.csv`, `fact_batting_career.csv`, `fact_bowling_career.csv`

### Recommended Single-Direction Relationships (`1 -> *`)
| From (1-Side) | Column | To (*-Side) | Column | Cross-Filter |
| :--- | :--- | :--- | :--- | :--- |
| `dim_players` | `player_id` | `fact_batting_innings` | `player_id` | Single |
| `dim_players` | `player_id` | `fact_bowling_innings` | `player_id` | Single |
| `dim_players` | `player_id` | `fact_match_players` | `player_id` | Single |
| `dim_players` | `player_id` | `fact_batting_career` | `player_id` | Single |
| `dim_players` | `player_id` | `fact_bowling_career` | `player_id` | Single |
| `dim_matches` | `match_id` | `fact_batting_innings` | `match_id` | Single |
| `dim_matches` | `match_id` | `fact_bowling_innings` | `match_id` | Single |
| `dim_matches` | `match_id` | `fact_match_players` | `match_id` | Single |
| `dim_seasons` | `season_year` | `dim_matches` | `season_year` | Single |
| `dim_teams` | `team_name` | `fact_batting_innings` | `batting_team` | Single |
| `dim_teams` | `team_name` | `fact_bowling_innings` | `bowling_team` | Single |
| `dim_venues` | `venue_id` | `dim_matches` | `venue_id` | Single |

*(Note: Mark `bowling_team` -> `dim_teams` on `fact_batting_innings` as inactive if tracking opponent splits via `USERELATIONSHIP`.)*

---

## 2. Four-Page Dashboard Layout

### Page 1 — IPL Overview
- **Top Slicers:** `dim_seasons[season_year]` (Between/Dropdown), `dim_matches[match_stage]` (League / Playoff), `dim_venues[venue_name]`
- **KPI Cards (4):** `Total Matches` (`1,243`), `Total Runs Scored` (`401,423`), `Total Wickets Fallen` (`13,460`), `Total Seasons` (`19`) + `League Run Rate`
- **Visuals:**
  1. **Line & Clustered Column Chart:** Season-wise `Total Runs` (bars) & `League Run Rate` (line) across `2008–2026`.
  2. **Horizontal Bar Chart:** Top 10 Run Scorers (`[Bat Runs]`) with Tooltip showing Avg & SR.
  3. **Horizontal Bar Chart:** Top 10 Wicket Takers (`[Bowl Wickets]`) with Tooltip showing Economy & BBI.
  4. **Stacked Area / Ribbon Visual:** `Total Sixes Hit` & `Total Fours Hit` trend by season.

### Page 2 — Batting Analysis
- **Slicers:** `dim_seasons[season_year]`, `dim_teams[team_name]`, `fact_batting_career[batting_cluster]` (ML Archetype)
- **KPI Cards:** `Bat Runs`, `Bat Average`, `Bat Strike Rate`, `Bat Centuries`, `Bat Half Centuries`, `Bat Boundary %`
- **Visuals:**
  1. **Bar Chart (Top 15):** Top Run Scorers with Data Labels (`[Bat Runs]`).
  2. **Scatter Plot:** X = `[Bat Average]`, Y = `[Bat Strike Rate]`, Size = `[Bat Runs]`, Legend = `fact_batting_career[batting_cluster]` (filter `Bat Runs >= 500` via visual-level filter).
  3. **Clustered Bar Chart:** `Bat Fours` vs `Bat Sixes` by Player (Top 15).
  4. **Interactive Matrix / Drill-Down Table:** Player -> Season -> Match breakdown (`Matches`, `Innings`, `Not Outs`, `Runs`, `HS`, `Avg`, `SR`, `100s`, `50s`, `4s`, `6s`).

### Page 3 — Bowling Analysis
- **Slicers:** `dim_seasons[season_year]`, `dim_teams[team_name]`, `fact_bowling_career[bowling_cluster]` (ML Archetype)
- **KPI Cards:** `Bowl Wickets`, `Bowl Average`, `Bowl Economy`, `Bowl Strike Rate`, `Bowl Maidens`, `Bowl Best Figures`
- **Visuals:**
  1. **Bar Chart (Top 15):** Top Wicket Takers (`[Bowl Wickets]`).
  2. **Scatter Plot:** X = `[Bowl Economy]`, Y = `[Bowl Strike Rate]`, Size = `[Bowl Wickets]`, Legend = `fact_bowling_career[bowling_cluster]` (`Bowl Legal Balls >= 300`).
  3. **Table / Card Matrix:** Best Bowling Performances (`fact_bowling_innings` sorted by `wickets DESC, runs_conceded ASC` — top 20 spells with Opponent & Venue).
  4. **Clustered Column Chart:** `Bowl 4W Hauls` & `Bowl 5W Hauls` for top wicket-takers.

### Page 4 — Player Comparison
- **Setup:** Create two disconnected single-column calculated tables in Power BI Modeling -> New Table:
  ```dax
  Player_A = DISTINCT(dim_players[player_name])
  Player_B = DISTINCT(dim_players[player_name])
  ```
- **Slicers:** `Player_A[player_name]` (Single Select, default `"V Kohli"`), `Player_B[player_name]` (Single Select, default `"RG Sharma"`), and `dim_seasons[season_year]`
- **Visuals:**
  1. **Left Player A Card Panel:** `Selected Player A`, `Player A Runs`, `Player A Bat Avg`, `Player A Bat SR`, `Player A Wickets`, `Player A Economy`.
  2. **Right Player B Card Panel:** `Selected Player B`, `Player B Runs`, `Player B Bat Avg`, `Player B Bat SR`, `Player B Wickets`, `Player B Economy`.
  3. **Side-by-Side Line Chart:** Season-wise Runs / Strike Rate trajectory comparing Player A vs Player B across shared IPL seasons.
  4. **Clustered Bar Comparison:** Boundary Profile (`Fours`, `Sixes`, `50s`, `100s` or `Wickets`, `Maidens`) side by side.

---

## 3. Compiling `.pbix` in Power BI Desktop
1. Open Power BI Desktop (Windows) -> **File -> Open report -> Browse** and select `dashboards/powerbi/IPL_Player_Performance.pbip` (or create a blank `.pbix`, import the CSVs from `data/powerbi/`, apply `ipl_cricket_theme.json` via **View -> Themes -> Browse for themes**, and paste `dax_measures.dax`).
2. Verify relationships under **Model View** match Section 1.
3. Build the 4 pages using Section 2 specifications.
4. **File -> Save as -> `dashboards/powerbi/IPL_Player_Performance.pbix`**.
