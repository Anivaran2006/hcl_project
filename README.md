# IPL Cricket Player Performance Analytics System

**HCL Training Project — Project No. 21 | End-to-End Sports Analytics, Oracle SQL, Machine Learning & Power BI**

- **Name:** Anivaran Dubey
- **Roll No.:** `2500321530027`
- **Programme:** B.Tech CSE (AI & ML)
- **College:** ABES Engineering College, Ghaziabad
- **Project:** HCL Training Project (Project No. 21 – IPL Cricket Player Performance Dashboard)
- **GitHub Repository:** [https://github.com/Anivaran2006/hcl_project.git](https://github.com/Anivaran2006/hcl_project.git)
- **Demo Video (Google Drive):** [https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view](https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view)

An industry-grade data engineering, statistical analytics, machine learning, Oracle SQL, and Business Intelligence platform analyzing **19 IPL seasons (`2008–2026`)**, **`1,243` ball-by-ball matches**, **`295,732` deliveries**, and **`809` canonical players** sourced from the official [Cricsheet](https://cricsheet.org/) IPL archive.

---

## Key Analytical Highlights
- **Official Cricket Scoring Fidelity:** Separates `175` Super Over deliveries (`innings > 2`), handles zero-ball innings, `retired hurt` vs `retired out`, `non-boundary` hits (`29`), non-striker run-outs (`571`), maiden overs with leg-byes/byes (`B Kumar` & `P Kumar`: `14` maidens each), and split player aliases (`3` Cricsheet identifiers unified).
- **100% SQL-to-Python Reconciliation:** Automated test suite verifies exact numerical parity across all `741` batters and `576` bowlers (`0` run/wicket/maiden/BBI discrepancy) between Python (`src/metrics.py`) and relational SQL views (`sql/02_views.sql`).
- **Actionable ML & Statistical Insights:**
  - **Era Shift Hypothesis Test:** IPL run rates jumped from `8.16` RPO (`2008–2022`) to `9.52` RPO (`2023–2026` Impact Player era; Welch $t = 6.53$, $p = 0.0020$), with sixes/match climbing from `10.72` (`2008`) to `19.27` (`2026`).
  - **K-Means Player Archetypes + PCA:** Segments `185` qualified batters ($k=3$, Silhouette `0.235`, 2D PCA `68.6%` variance) and `209` qualified bowlers ($k=3$, Silhouette `0.247`, GMM ARI `0.713`, 2D PCA `58.4%` variance) into tactical roles.
  - **Cosine-Similarity Scouting:** Identifies statistical twins on standardized phase/consistency profiles (e.g., `SL Malinga` matches `JJ Bumrah` at `0.9774` similarity; `SS Iyer` / `KL Rahul` match `V Kohli` at `0.96+`).
  - **Honest Supervised Benchmark:** Chronological forecasting (`train <= 2022`, `val 2023–2024`, `test 2025–2026`) demonstrates why single-season strike-rate regression (`Ridge MAE = 21.04`) underperforms persistence (`MAE = 17.73`) under scoring regime shifts.

---

## Repository Structure

```text
hcl_project/
├── data/
│   ├── raw/                  # Cricsheet IPL ball-by-ball archive (ipl_csv2.zip) & people register
│   ├── processed/            # Normalized star-schema dimensions, rosters & audit summary JSON
│   └── powerbi/              # 12 relationship-ready star-schema CSVs for Power BI Desktop
├── notebooks/
│   ├── 01_ipl_eda_and_cleaning.ipynb
│   ├── 02_cricket_metrics_and_trends.ipynb
│   └── 03_player_clustering_and_ml.ipynb
├── src/
│   ├── config.py             # Paths, canonical team/venue maps, cricket rules & palette
│   ├── ingestion.py          # Cricsheet zip, match info & people registry parser
│   ├── cleaning.py           # Auditable cleaning & star-schema builder (zero fabrication)
│   ├── metrics.py            # Official batting, bowling, maiden & ranking calculations
│   ├── features.py           # Consistency index, match-phase splits & Empirical Bayes shrinkage
│   ├── ml_analysis.py        # K-Means + GMM + PCA, cosine similarity & chronological benchmark
│   ├── visualizations.py     # 12 publication-grade Matplotlib/Seaborn analytical charts
│   ├── screenshots.py        # Execution, SQL parity, ML & Power BI blueprint screenshots
│   ├── powerbi_export.py     # Star-schema CSV exporter for Power BI
│   ├── report_generator.py   # ReportLab executive PDF compiler
│   ├── demo_video_generator.py # 60s HD MP4 demonstration video renderer (Pillow + FFmpeg)
│   ├── oracle_loader.py      # python-oracledb thin-mode bulk loader
│   ├── sqlite_parity.py      # Local SQLite parity engine mirroring Oracle SQL views
│   ├── analytics_cli.py      # Interactive player query, comparison & SQL CLI
│   └── pipeline.py           # End-to-end reproducible runner
├── sql/
│   ├── 01_schema_ddl.sql     # Oracle 19c/21c/23ai DDL (PK, FK, CHECK, indexes)
│   ├── 02_views.sql          # Batting/bowling innings, career, season & overview views
│   ├── 03_analytical_queries.sql  # RANK/DENSE_RANK/ROW_NUMBER, Orange/Purple Cap, team & phase SQL
│   ├── 04_sqlloader_control.ctl
│   └── README_ORACLE.md
├── dashboards/powerbi/
│   ├── IPL_Player_Performance.pbip        # Power BI Project scaffold (unverified locally)
│   ├── ipl_cricket_theme.json             # Emerald/Indigo/Gold custom Power BI theme
│   ├── dax_measures.dax                   # Complete DAX library for Pages 1-4
│   └── POWERBI_BUILD_GUIDE.md             # 4-page layout & relationship blueprint
├── models/                   # Saved joblib K-Means/PCA pipelines & ml_evaluation_summary.json
├── visualizations/           # 12 high-DPI charts, ER diagram & 4 verification screenshots
├── reports/
│   ├── IPL_Player_Performance_Report.pdf  # Compiled 7-page executive PDF report
│   ├── IPL_Project_Demo_60s.mp4           # 60-second HD demonstration video (1280x720@30fps)
│   ├── PROBLEM_STATEMENT_AND_SCOPE.md
│   ├── DATA_DICTIONARY.md
│   ├── ER_DIAGRAM.md
│   ├── DATA_QUALITY_REPORT.md
│   └── STATISTICAL_AND_ML_INSIGHTS.md
├── tests/                    # Automated pytest unit, SQL parity, ML & official reconciliation tests
├── DEMO_INSTRUCTIONS.md
└── requirements.txt
```

---

## Quick Start

```powershell
# 1. Create virtual environment and install dependencies
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Run the end-to-end pipeline (regenerates processed tables, ML models, Power BI CSVs, charts & PDF)
python -m src.pipeline

# 3. Validate Oracle SQL loader payloads (dry-run)
python -m src.oracle_loader --dry-run

# 4. Explore players, head-to-head comparisons, seasons, or SQL views interactively
python -m src.analytics_cli --player "V Kohli"
python -m src.analytics_cli --compare "V Kohli" "RG Sharma"
python -m src.analytics_cli --season 2025
python -m src.analytics_cli --sql-demo
python -m src.analytics_cli            # Interactive menu

# 5. Run full automated validation & reconciliation suite
pytest -v
```

---

## Deliverables Status & Environment Disclosure
| Deliverable | Status | Location / Notes |
| :--- | :--- | :--- |
| Python Cleaning, Metrics & ML Pipeline | **Implemented & Verified** | [`src/`](src/), [`models/`](models/), [`visualizations/`](visualizations/) |
| Jupyter Analytical Notebooks (Executed) | **Implemented & Verified** | [`notebooks/`](notebooks/) |
| Automated Validation & Reconciliation Tests | **Implemented & Verified** | [`tests/`](tests/) (`pytest -v`) |
| Documentation & Executive PDF Report | **Implemented & Verified** | [`reports/`](reports/), [`DEMO_INSTRUCTIONS.md`](DEMO_INSTRUCTIONS.md) |
| Oracle SQL Scripts & `oracledb` Loader | **SQL Authored; Live Oracle DB Pending** | [`sql/`](sql/), [`src/oracle_loader.py`](src/oracle_loader.py). Oracle Database is not installed locally; SQL logic & rankings are verified via [`tests/test_sql_parity.py`](tests/test_sql_parity.py). |
| Power BI Dashboard Deliverables | **Star Schema, DAX, Theme & `.pbip` Ready; `.pbix` Pending Power BI Desktop** | [`data/powerbi/`](data/powerbi/), [`dashboards/powerbi/`](dashboards/powerbi/). Power BI Desktop is not installed locally to compile `.pbix`. |

*(Note: Previous Retail Sales Visualization files from the initial repo state remain preserved in git commit history.)*
