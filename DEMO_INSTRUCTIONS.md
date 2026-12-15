# Project Demonstration & Technical Interview Guide

**HCL Training Project — Project No. 21: IPL Cricket Player Performance Analytics System**  
**Name:** Anivaran Dubey | **Roll No.:** `2500321530027` | **Programme:** B.Tech CSE (AI & ML) | **College:** ABES Engineering College, Ghaziabad  
**Repository:** [https://github.com/Anivaran2006/hcl_project.git](https://github.com/Anivaran2006/hcl_project.git)  
**Demonstration Video (Google Drive):** [https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view](https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view)

## 1. Environment Setup (Fresh Clone)
```powershell
git clone https://github.com/Anivaran2006/hcl_project.git
cd hcl_project
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Live Pipeline Execution Demo (2 minutes)
Run the reproducible Python pipeline (`ingestion -> cleaning -> metrics -> ML -> Power BI export -> visualizations -> PDF report`):
```powershell
python -m src.pipeline
```
Highlight generated outputs:
- Processed star schema & audit summary: [`data/processed/data_quality_summary.json`](data/processed/data_quality_summary.json)
- Power BI star-schema exports (12 tables): `data/powerbi/`
- Saved scikit-learn clustering models & metrics: `models/batting_clustering_pipeline.joblib`, `models/bowling_clustering_pipeline.joblib`, `models/ml_evaluation_summary.json`
- Visual analytics suite (12 high-DPI charts): `visualizations/`
- Compiled executive report: [`reports/IPL_Player_Performance_Report.pdf`](reports/IPL_Player_Performance_Report.pdf)
- 60-second HD demonstration video (regenerate via `python -m src.demo_video_generator`): [`reports/IPL_Project_Demo_60s.mp4`](reports/IPL_Project_Demo_60s.mp4)

## 3. Interactive Analytics & Comparison CLI (1 minute)
Explore individual players, compare any two players side-by-side, inspect season caps, or run SQL queries live:
```powershell
python -m src.analytics_cli --player "V Kohli"
python -m src.analytics_cli --compare "V Kohli" "RG Sharma"
python -m src.analytics_cli --season 2025
python -m src.analytics_cli --sql-demo
python -m src.analytics_cli
```

## 4. Automated Validation & SQL Reconciliation Demo (30 seconds)
```powershell
pytest -v
```
Explain what is proved during the test run:
- Cricket edge cases (`not-out`, `retired hurt` vs `retired out`, zero-ball innings, missing `ball` values without fabrication, duplicate row removal, tied `RANK()` vs `DENSE_RANK()` vs `ROW_NUMBER()`).
- Full SQLite SQL-vs-Python numerical parity across all `741` batters and `576` bowlers (`0` run/wicket/maiden/BBI discrepancy).
- Official career reconciliation against verified IPL legends (`DA Warner`, `S Dhawan`, `SK Raina`, `AB de Villiers`, `B Kumar`, `P Kumar`, `SL Malinga`).

## 5. Oracle SQL & Power BI Walkthrough
1. **Oracle SQL:** Open [`sql/01_schema_ddl.sql`](sql/01_schema_ddl.sql), [`sql/02_views.sql`](sql/02_views.sql), and [`sql/03_analytical_queries.sql`](sql/03_analytical_queries.sql) to walk through PK/FK constraints, zero-ball `UNION` CTEs, maiden over subqueries, and `RANK()`/`DENSE_RANK()`/`ROW_NUMBER()` window functions. Show [`src/oracle_loader.py`](src/oracle_loader.py) (`python -m src.oracle_loader --dry-run`).
2. **Power BI:** Walk through [`dashboards/powerbi/POWERBI_BUILD_GUIDE.md`](dashboards/powerbi/POWERBI_BUILD_GUIDE.md) and [`dashboards/powerbi/dax_measures.dax`](dashboards/powerbi/dax_measures.dax) covering all 4 pages (Overview, Batting Analysis, Bowling Analysis, Player Comparison). Note honestly that `.pbix` compilation happens in Power BI Desktop on Windows using the exported `data/powerbi/*.csv` tables and `ipl_cricket_theme.json`.

## 6. Key Interview Talking Points
- *"Why did you exclude Super Overs (`175` balls)?"* — Official IPL career/season stats exclude Super Overs; failing to separate `innings > 2` silently corrupts career figures.
- *"How did you handle player name drift and missing data?"* — Merged 3 split identifiers (`NA Saini`/`Navdeep Saini`, etc.) via Cricsheet's immutable 8-char registry ID and canonicalized 19 -> 15 teams and 60 -> 41 stadiums without inventing missing balls/runs.
- *"Why did Ridge Regression lose to Persistence on 2025–2026 strike rate?"* — Real regime shift from the Impact Player rule (`8.16 -> 9.52` RPO, Welch $p = 0.0020$), demonstrating honest chronological validation rather than data leakage.
