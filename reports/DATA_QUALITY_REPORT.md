# Data Quality & Integrity Audit Report

Generated directly from [`data/processed/data_quality_summary.json`](../data/processed/data_quality_summary.json) by [`src/cleaning.py`](../src/cleaning.py).

## 1. Source Volume & Schema Summary
| Metric | Audited Count |
| :--- | ---: |
| Raw deliveries ingested (`all_matches.csv`) | `295,732` |
| Raw match metadata files (`*_info.csv`) | `1,243` |
| Raw match-player Playing XI / Impact Sub rows | `27,909` |
| Clean deliveries retained | `295,732` |
| Clean matches retained | `1,243` |
| Canonical players (`dim_players`) | `809` |
| Canonical franchises (`dim_teams`) | `15` |
| Canonical stadiums (`dim_venues`) | `41` |

## 2. Anomalies Detected & Remediation Actions
| Anomaly / Edge Case | Observed Count | Remediation Applied (Zero Fabrication) |
| :--- | ---: | :--- |
| **Exact duplicate deliveries** | `0` | Checked and enforced exact deduplication + composite key `(match_id, innings, delivery_seq)` (raw `actual_delivery` repeats `11,075` times on wides/no-balls). |
| **Invalid / negative runs or missing keys** | `0` | Explicit validation filters reject negative runs or missing required match/player keys. |
| **Missing ball numbers** | `0` | Pipeline flags `is_missing_ball_num` and excludes missing balls from `balls_faced` / `legal_balls` denominators without inventing deliveries (unit-tested). |
| **Super Over deliveries (`innings > 2`)** | `175` | Retained in `fact_deliveries` with `is_super_over = 1` and excluded from official career/season batting & bowling views. |
| **Non-boundary 4s and 6s** | `29` | Flagged `is_non_boundary = True` (`21` fours + `8` sixes from overthrows/running) and excluded from `fours`/`sixes` boundary counts. |
| **Retired hurt vs Retired out** | `19` / `6` | `retired hurt` (`19`) treated as Not Out (`is_batter_dismissal = 0`); `retired out` (`6`) treated as batter dismissal (`is_batter_dismissal = 1`), neither credited to bowler. |
| **Non-striker dismissals** | `571` | Credited to `player_dismissed` (`565` run outs, `4` retired out, `2` retired hurt), including zero-ball diamond ducks. |
| **Split player aliases** | `3` | Unified `12314277` (`Arshad Khan` / `Arshad Khan (2)`), `21d4e29b` (`NA Saini` / `Navdeep Saini`), and `d7423da1` (`S Arora` / `Salil Arora`) under immutable `player_id`. |
| **Franchise rename canonicalization** | `142,398` delivery tags | Consolidated `Delhi Daredevils -> Delhi Capitals`, `Kings XI Punjab -> Punjab Kings`, `Royal Challengers Bangalore -> Royal Challengers Bengaluru`, `Rising Pune Supergiants -> Rising Pune Supergiant` (`19 -> 15` franchises). |
| **Stadium name canonicalization** | `215,679` delivery tags | Consolidated punctuation and rename variants such as `Feroz Shah Kotla -> Arun Jaitley Stadium, Delhi` and `Sardar Patel Stadium, Motera -> Narendra Modi Stadium, Ahmedabad` (`60 -> 41` venues). |
| **Missing `match_number` (Playoffs/Finals)** | `74` matches | Preserved as `NULL` `match_number_num` and categorized as `match_stage = 'Playoff/Final'` rather than inventing match numbers. |
| **Ties (Super Over) & No-Result matches** | `16` ties / `9` NR | `outcome` explicitly preserved; Super Over tie winners captured in `eliminator_team`; No-Result matches excluded from franchise win-rate denominators. |
| **Historical >6 legal-ball overs** | `4` overs | Documented (`match_id` 335994, 392198, 419155, 1136564); maiden rule `legal_balls >= 6 AND runs_conceded = 0` handles cleanly. |
