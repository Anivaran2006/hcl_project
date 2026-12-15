# Project Problem Statement, Objectives & Scope

**HCL Training Project — Project No. 21: IPL Cricket Player Performance Analytics Dashboard**

- **Name:** Anivaran Dubey
- **Roll No.:** `2500321530027`
- **Programme:** B.Tech CSE (AI & ML)
- **College:** ABES Engineering College, Ghaziabad
- **GitHub Repository:** [https://github.com/Anivaran2006/hcl_project.git](https://github.com/Anivaran2006/hcl_project.git)
- **Demo Video (Google Drive):** [https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view](https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view)

## 1. Problem Statement
Franchise analysts, coaches, selectors, and cricket enthusiasts evaluate Indian Premier League (IPL) player performance across 19 seasons (`2008–2026`, `1,243` matches, `295,732` deliveries). Raw ball-by-ball archives contain structural challenges that distort naive leaderboards:
1. **Super Over contamination (`175` deliveries):** Official IPL career/season batting and bowling totals exclude Super Over deliveries (`innings > 2`), yet raw delivery dumps include them.
2. **Franchise, venue & player-name drift:** Franchises changed names (`Delhi Daredevils -> Delhi Capitals`, `Kings XI Punjab -> Punjab Kings`, `Royal Challengers Bangalore -> Royal Challengers Bengaluru`), stadiums had punctuation/rename variants (`60 -> 41` canonical venues), and `3` players (`NA Saini`/`Navdeep Saini`, `Arshad Khan`/`Arshad Khan (2)`, `S Arora`/`Salil Arora`) appeared under split identifiers.
3. **Cricket-specific edge cases:** `non-boundary` 4s/6s (`29` deliveries), `retired hurt` (`19` non-dismissals) vs `retired out` (`6` dismissals), non-striker run-outs (`571` events), zero-ball innings, split overs (`50`), and maiden overs containing leg-byes/byes (`B Kumar` & `P Kumar` at `14` maidens).
4. **Small-sample illusions & era inflation:** Unadjusted averages inflate small-sample batters, while league run rates jumped from `8.16` RPO (`2008–2022`) to `9.52` RPO (`2023–2026`).

## 2. Project Objectives
- Build an end-to-end, reproducible cricket analytics pipeline in **Python**, **Oracle SQL**, **Machine Learning**, and **Power BI**.
- Compute verified batting and bowling metrics using official ICC/IPL scoring rules with complete SQL-to-Python numerical reconciliation.
- Segment qualified players into tactical batting/bowling archetypes (`K-Means`, `PCA`, `Cosine Similarity`) and quantify player consistency using Empirical Bayes shrinkage.
- Deliver a 4-page Power BI executive analytics specification (Overview, Batting, Bowling, Player Comparison) backed by normalized star-schema CSVs, DAX measures, and a custom cricket theme.

## 3. Scope & Verification Boundaries
- **In Scope:** All ball-by-ball recorded IPL matches in Cricsheet `ipl_csv2.zip` (`2008-04-18` to `2026-05-31`); Python modular engine (`src/`), Jupyter notebooks (`notebooks/`), Oracle DDL/Views/Queries (`sql/`), SQLite parity test suite (`tests/`), ML artifacts (`models/`), visualizations (`visualizations/`), PDF report (`reports/`), and Power BI star-schema + DAX + `.pbip` scaffold (`dashboards/powerbi/`).
- **Environment Constraints (Transparently Documented):** Live Oracle Database execution and Power BI `.pbix` binary compilation are pending external Oracle DB and Power BI Desktop environments, as neither tool is installed locally; SQL logic is verified locally via automated SQLite parity tests across all `741` batters and `576` bowlers.
- **Note on Historical Washouts:** Cricsheet archives matches with at least 1 recorded delivery (`1,243` matches). Rare matches abandoned without a ball bowled (e.g., 1 match in `SK Raina`'s `205` official IPL appearances vs `204` recorded in Cricsheet) are outside ball-by-ball archives and explicitly documented.
