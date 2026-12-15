"""Oracle Database thin-mode bulk loader using python-oracledb."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import oracledb
import pandas as pd

from src.cleaning import ensure_processed_tables
from src.config import DATA_PROCESSED_DIR


TABLE_LOAD_ORDER = [
    ("dim_teams", "dim_teams.csv"),
    ("dim_venues", "dim_venues.csv"),
    ("dim_players", "dim_players.csv"),
    ("dim_matches", "dim_matches.csv"),
    ("fact_match_players", "fact_match_players.csv"),
    ("fact_deliveries", "fact_deliveries.csv"),
]


def _clean_row_values(df: pd.DataFrame, cols: list[str]) -> list[tuple]:
    """Convert DataFrame columns to Oracle-safe Python tuples (NaN/NA -> None)."""
    sub = df[cols].copy()
    sub = sub.astype(object).where(pd.notna(sub), None)
    return [tuple(row) for row in sub.itertuples(index=False, name=None)]


def prepare_table_payloads(processed_dir: Path = DATA_PROCESSED_DIR) -> dict[str, tuple[list[str], list[tuple]]]:
    """Prepare column lists and bind-safe row tuples for all 6 Oracle tables."""
    ensure_processed_tables(processed_dir)
    payloads: dict[str, tuple[list[str], list[tuple]]] = {}

    teams = pd.read_csv(processed_dir / "dim_teams.csv")
    payloads["dim_teams"] = (["team_id", "team_name", "team_short"], _clean_row_values(teams, ["team_id", "team_name", "team_short"]))

    venues = pd.read_csv(processed_dir / "dim_venues.csv")
    payloads["dim_venues"] = (["venue_id", "venue_name", "city"], _clean_row_values(venues, ["venue_id", "venue_name", "city"]))

    players = pd.read_csv(processed_dir / "dim_players.csv", dtype={"key_cricinfo": str, "key_cricbuzz": str})
    payloads["dim_players"] = (
        ["player_id", "player_name", "display_name", "aliases", "key_cricinfo", "key_cricbuzz"],
        _clean_row_values(players, ["player_id", "player_name", "display_name", "aliases", "key_cricinfo", "key_cricbuzz"]),
    )

    matches = pd.read_csv(processed_dir / "dim_matches.csv")
    matches["match_date"] = pd.to_datetime(matches["match_date"], errors="coerce").dt.date
    m_cols = [
        "match_id", "season_year", "season_raw", "match_date", "venue_id",
        "team_1_id", "team_2_id", "toss_winner_id", "toss_decision", "winner_id",
        "eliminator", "player_of_match_id", "match_number_num", "match_stage",
        "outcome", "winner_runs", "winner_wickets",
    ]
    m_sql_cols = [
        "match_id", "season_year", "season_raw", "match_date", "venue_id",
        "team_1_id", "team_2_id", "toss_winner_id", "toss_decision", "winner_id",
        "eliminator_team", "player_of_match_id", "match_number_num", "match_stage",
        "outcome", "winner_runs", "winner_wickets",
    ]
    payloads["dim_matches"] = (m_sql_cols, _clean_row_values(matches, m_cols))

    mp = pd.read_csv(processed_dir / "fact_match_players.csv")
    payloads["fact_match_players"] = (
        ["match_id", "player_id", "team_id"],
        _clean_row_values(mp, ["match_id", "player_id", "team_id"]),
    )

    deliveries = pd.read_csv(processed_dir / "fact_deliveries.csv", low_memory=False)
    for bcol in ["is_super_over", "is_legal_ball", "is_ball_faced", "is_four", "is_six", "is_bowler_wicket", "is_batter_dismissal"]:
        deliveries[bcol] = deliveries[bcol].astype(int)
    d_cols = [
        "match_id", "innings", "delivery_seq", "season_year", "over_number", "ball",
        "batting_team_id", "bowling_team_id", "venue_id", "striker_id", "non_striker_id",
        "bowler_id", "runs_off_bat", "extras", "wides", "noballs", "byes", "legbyes",
        "penalty", "is_super_over", "is_legal_ball", "is_ball_faced", "is_four", "is_six",
        "bowler_runs_conceded", "is_bowler_wicket", "is_batter_dismissal", "wicket_type",
        "player_dismissed_id",
    ]
    d_sql_cols = [c if c != "ball" else "ball_number" for c in d_cols]
    payloads["fact_deliveries"] = (d_sql_cols, _clean_row_values(deliveries, d_cols))

    return payloads


def load_to_oracle(
    user: str,
    password: str,
    dsn: str,
    processed_dir: Path = DATA_PROCESSED_DIR,
    batch_size: int = 10000,
) -> dict[str, int]:
    """Truncate/delete existing rows in reverse FK order and bulk load all tables into Oracle."""
    payloads = prepare_table_payloads(processed_dir)
    loaded_counts: dict[str, int] = {}

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        with conn.cursor() as cur:
            for table_name, _ in reversed(TABLE_LOAD_ORDER):
                cur.execute(f"DELETE FROM {table_name}")

            for table_name, _ in TABLE_LOAD_ORDER:
                cols, rows = payloads[table_name]
                placeholders = ", ".join(f":{i + 1}" for i in range(len(cols)))
                sql = f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({placeholders})"
                for start in range(0, len(rows), batch_size):
                    cur.executemany(sql, rows[start : start + batch_size])
                loaded_counts[table_name] = len(rows)
        conn.commit()
    return loaded_counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Load cleaned IPL star schema into Oracle Database.")
    parser.add_argument("--dry-run", action="store_true", help="Validate CSV payloads without connecting to Oracle.")
    parser.add_argument("--processed-dir", type=Path, default=DATA_PROCESSED_DIR)
    args = parser.parse_args()

    if args.dry_run:
        payloads = prepare_table_payloads(args.processed_dir)
        for tbl, (cols, rows) in payloads.items():
            print(f"[DRY-RUN] {tbl}: {len(rows):,} rows ready ({len(cols)} columns)")
        return

    user = os.environ.get("ORACLE_USER")
    password = os.environ.get("ORACLE_PASSWORD")
    dsn = os.environ.get("ORACLE_DSN")
    if not all([user, password, dsn]):
        raise RuntimeError("Set ORACLE_USER, ORACLE_PASSWORD, and ORACLE_DSN environment variables or use --dry-run.")

    counts = load_to_oracle(user=user, password=password, dsn=dsn, processed_dir=args.processed_dir)
    for tbl, cnt in counts.items():
        print(f"Loaded {tbl}: {cnt:,} rows")


if __name__ == "__main__":
    main()
