"""Data cleaning, canonicalization, validation, and star-schema construction."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    BATTER_DISMISSAL_TYPES,
    BOWLER_WICKET_TYPES,
    DATA_PROCESSED_DIR,
    NON_DISMISSAL_WICKET_TYPES,
    SEASON_YEAR_MAP,
    TEAM_NAME_MAP,
    TEAM_SHORT_CODES,
    VENUE_NAME_MAP,
)
from src.ingestion import RawIPLDataset


@dataclass
class DataQualityReport:
    """Structured audit log of anomalies, canonicalizations, and cleaning actions."""

    raw_deliveries_rows: int
    raw_matches_rows: int
    raw_match_players_rows: int
    exact_duplicate_deliveries_removed: int
    invalid_delivery_rows_removed: int
    missing_balls_rows_flagged: int
    negative_runs_rows_removed: int
    super_over_deliveries_flagged: int
    non_boundary_deliveries: int
    retired_hurt_events: int
    retired_out_events: int
    non_striker_dismissals: int
    player_name_aliases_consolidated: int
    team_names_canonicalized: int
    venue_names_canonicalized: int
    matches_missing_match_number: int
    matches_no_result: int
    matches_tied_super_over: int
    overs_with_gt_6_legal_balls: int
    clean_deliveries_rows: int
    clean_matches_rows: int
    clean_players_count: int
    clean_teams_count: int
    clean_venues_count: int


@dataclass
class CleanIPLTables:
    """Normalized relational star-schema DataFrames ready for analysis, SQL, and BI."""

    dim_players: pd.DataFrame
    dim_teams: pd.DataFrame
    dim_venues: pd.DataFrame
    dim_matches: pd.DataFrame
    fact_match_players: pd.DataFrame
    fact_deliveries: pd.DataFrame
    quality_report: DataQualityReport


def _canonicalize_team(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.strip()
    return cleaned.map(lambda x: TEAM_NAME_MAP.get(str(x), str(x)) if pd.notna(x) else pd.NA)


def _canonicalize_venue(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.strip()
    return cleaned.map(lambda x: VENUE_NAME_MAP.get(str(x), str(x)) if pd.notna(x) else pd.NA)


def _build_player_dimension(
    player_registry: pd.DataFrame,
    people: pd.DataFrame,
    match_players: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, str], dict[str, str], int]:
    """Create canonical dim_players keyed by immutable Cricsheet player_id."""
    raw_to_id = dict(zip(player_registry["player_name_raw"], player_registry["player_id"]))

    # Resolve canonical name per player_id using people.csv unique_name when available
    ppl_lookup = {}
    if not people.empty and "identifier" in people.columns:
        ppl_dedup = people.drop_duplicates(subset=["identifier"], keep="first")
        for row in ppl_dedup.itertuples(index=False):
            ppl_lookup[str(row.identifier)] = {
                "canonical_short": str(row.unique_name) if pd.notna(row.unique_name) else None,
                "display_name": str(row.name) if pd.notna(row.name) else None,
                "key_cricinfo": str(int(row.key_cricinfo)) if pd.notna(row.key_cricinfo) else None,
                "key_cricbuzz": str(int(row.key_cricbuzz)) if pd.notna(row.key_cricbuzz) else None,
            }

    # Group raw names by player_id to detect consolidated aliases
    id_to_raws: dict[str, list[str]] = {}
    for raw_name, pid in raw_to_id.items():
        id_to_raws.setdefault(pid, []).append(raw_name)

    alias_count = sum(1 for raws in id_to_raws.values() if len(raws) > 1)

    player_rows: list[dict] = []
    raw_to_canonical: dict[str, str] = {}
    seen_ids: set[str] = set()

    # Ensure every player appearing in XI is included
    all_raw_players = sorted(set(raw_to_id.keys()) | set(match_players["player_name_raw"].dropna().unique()))
    for raw_name in all_raw_players:
        pid = raw_to_id.get(raw_name, f"synth_{abs(hash(raw_name)) % 10**8:08d}")
        meta = ppl_lookup.get(pid, {})
        canonical = meta.get("canonical_short") or sorted(id_to_raws.get(pid, [raw_name]))[0]
        raw_to_canonical[raw_name] = canonical

        if pid not in seen_ids:
            seen_ids.add(pid)
            aliases = sorted(set(id_to_raws.get(pid, [raw_name])))
            display_name = meta.get("display_name") or canonical
            player_rows.append(
                {
                    "player_id": pid,
                    "player_name": canonical,
                    "display_name": display_name,
                    "aliases": "; ".join(aliases),
                    "key_cricinfo": meta.get("key_cricinfo"),
                    "key_cricbuzz": meta.get("key_cricbuzz"),
                }
            )

    dim_players = pd.DataFrame(player_rows).sort_values("player_name").reset_index(drop=True)
    canonical_to_id = dict(zip(dim_players["player_name"], dim_players["player_id"]))
    return dim_players, raw_to_canonical, canonical_to_id, alias_count


def clean_deliveries_dataframe(
    df_raw: pd.DataFrame,
    raw_to_canonical_player: dict[str, str] | None = None,
    canonical_to_player_id: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean a ball-by-ball DataFrame (works on both full Cricsheet data and unit test fixtures).

    Never fabricates missing runs or missing ball numbers. Flags/removes structurally invalid
    records and tracks every data-quality anomaly transparently.
    """
    df = df_raw.copy()
    stats: dict[str, int] = {}
    stats["raw_deliveries_rows"] = len(df)

    # 1. Exact duplicate removal
    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    stats["exact_duplicate_deliveries_removed"] = before_dup - len(df)

    # 2. Standardize string columns
    str_cols = [
        "season",
        "venue",
        "batting_team",
        "bowling_team",
        "striker",
        "non_striker",
        "bowler",
        "wicket_type",
        "player_dismissed",
        "other_wicket_type",
        "other_player_dismissed",
    ]
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()

    # 3. Validate numeric runs and ball metadata without inventing missing values
    df["runs_off_bat"] = pd.to_numeric(df["runs_off_bat"], errors="coerce")
    df["extras"] = pd.to_numeric(df.get("extras", 0), errors="coerce").fillna(0)
    df["ball"] = pd.to_numeric(df["ball"], errors="coerce")
    df["innings"] = pd.to_numeric(df["innings"], errors="coerce")

    missing_ball_mask = df["ball"].isna()
    stats["missing_balls_rows_flagged"] = int(missing_ball_mask.sum())

    negative_runs_mask = (df["runs_off_bat"] < 0) | (df["extras"] < 0)
    stats["negative_runs_rows_removed"] = int(negative_runs_mask.sum())

    invalid_key_mask = (
        df["match_id"].isna()
        | df["innings"].isna()
        | (df["innings"] <= 0)
        | df["striker"].isna()
        | df["bowler"].isna()
        | df["runs_off_bat"].isna()
    )
    remove_mask = invalid_key_mask | negative_runs_mask
    stats["invalid_delivery_rows_removed"] = int(remove_mask.sum())
    if remove_mask.any():
        df = df.loc[~remove_mask].copy().reset_index(drop=True)

    df["match_id"] = df["match_id"].astype("int64")
    df["innings"] = df["innings"].astype("int64")
    df["runs_off_bat"] = df["runs_off_bat"].astype("int64")
    df["extras"] = df["extras"].astype("int64")

    # 4. Fill structural extra-component NaNs with 0 (NaN in Cricsheet denotes 0 of that extra type)
    for ext_col in ["wides", "noballs", "byes", "legbyes", "penalty"]:
        if ext_col not in df.columns:
            df[ext_col] = 0
        df[ext_col] = pd.to_numeric(df[ext_col], errors="coerce").fillna(0).astype("int64")

    # 5. Season year & date parsing
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    df["season_raw"] = df["season"].astype("string")
    df["season_year"] = df["season_raw"].map(
        lambda s: SEASON_YEAR_MAP.get(str(s), pd.to_datetime(str(s), errors="coerce").year if pd.notna(s) else pd.NA)
    )
    # Fallback to start_date year for unmapped numeric seasons
    df["season_year"] = pd.to_numeric(df["season_year"], errors="coerce").fillna(df["start_date"].dt.year).astype("int64")

    # 6. Canonicalize team & venue names
    raw_bat_teams = df["batting_team"].copy()
    raw_bowl_teams = df["bowling_team"].copy()
    df["batting_team"] = _canonicalize_team(df["batting_team"])
    df["bowling_team"] = _canonicalize_team(df["bowling_team"])
    stats["team_names_canonicalized"] = int(
        (raw_bat_teams != df["batting_team"]).sum() + (raw_bowl_teams != df["bowling_team"]).sum()
    )

    if "venue" in df.columns:
        raw_venues = df["venue"].copy()
        df["venue_raw"] = raw_venues
        df["venue"] = _canonicalize_venue(df["venue"])
        stats["venue_names_canonicalized"] = int((raw_venues != df["venue"]).sum())
    else:
        stats["venue_names_canonicalized"] = 0

    # 7. Canonicalize player names across aliases if registry mapping provided
    if raw_to_canonical_player:
        for pcol in ["striker", "non_striker", "bowler", "player_dismissed"]:
            if pcol in df.columns:
                df[pcol] = df[pcol].map(lambda x: raw_to_canonical_player.get(str(x), str(x)) if pd.notna(x) else pd.NA)

    if canonical_to_player_id:
        df["striker_id"] = df["striker"].map(canonical_to_player_id)
        df["non_striker_id"] = df["non_striker"].map(canonical_to_player_id)
        df["bowler_id"] = df["bowler"].map(canonical_to_player_id)
        df["player_dismissed_id"] = df["player_dismissed"].map(canonical_to_player_id)

    # 8. Cricket delivery-level derived flags
    df["is_super_over"] = df["innings"] > 2
    df["is_missing_ball_num"] = df["ball"].isna()
    df["over_number"] = np.where(df["ball"].notna(), np.floor(df["ball"]).astype("Int64"), pd.Series(pd.NA, index=df.index, dtype="Int64"))
    df["is_wide"] = df["wides"] > 0
    df["is_noball"] = df["noballs"] > 0
    # Missing ball numbers cannot be validated as legal deliveries
    df["is_legal_ball"] = (~df["is_wide"]) & (~df["is_noball"]) & (~df["is_missing_ball_num"])
    df["is_ball_faced"] = (~df["is_wide"]) & (~df["is_missing_ball_num"])

    non_boundary_col = df["non_boundary"] if "non_boundary" in df.columns else pd.Series(False, index=df.index)
    df["is_non_boundary"] = non_boundary_col.astype("boolean").fillna(False).astype(bool)
    df["is_four"] = (df["runs_off_bat"] == 4) & (~df["is_non_boundary"])
    df["is_six"] = (df["runs_off_bat"] == 6) & (~df["is_non_boundary"])
    df["bowler_runs_conceded"] = df["runs_off_bat"] + df["wides"] + df["noballs"]
    df["total_runs"] = df["runs_off_bat"] + df["extras"]

    wtype = df["wicket_type"].fillna("").astype(str).str.lower()
    df["is_bowler_wicket"] = wtype.isin(BOWLER_WICKET_TYPES)
    df["is_batter_dismissal"] = wtype.isin(BATTER_DISMISSAL_TYPES) & df["player_dismissed"].notna()

    # Deterministic per-(match_id, innings) delivery sequence key
    df["delivery_seq"] = df.groupby(["match_id", "innings"]).cumcount() + 1

    # Audit counts
    stats["super_over_deliveries_flagged"] = int(df["is_super_over"].sum())
    stats["non_boundary_deliveries"] = int(df["is_non_boundary"].sum())
    stats["retired_hurt_events"] = int((wtype == "retired hurt").sum())
    stats["retired_out_events"] = int((wtype == "retired out").sum())
    stats["non_striker_dismissals"] = int(
        (df["player_dismissed"].notna() & (df["player_dismissed"] != df["striker"])).sum()
    )

    reg_legal = df.loc[(~df["is_super_over"]) & df["over_number"].notna()].groupby(
        ["match_id", "innings", "over_number"]
    )["is_legal_ball"].sum()
    stats["overs_with_gt_6_legal_balls"] = int((reg_legal > 6).sum())

    return df, stats


def clean_and_build_star_schema(raw: RawIPLDataset) -> CleanIPLTables:
    """Clean all raw IPL tables and build normalized star-schema dimensions and facts."""
    dim_players, raw_to_canonical, canonical_to_id, alias_count = _build_player_dimension(
        raw.player_registry, raw.people, raw.match_players
    )

    fact_deliveries, del_stats = clean_deliveries_dataframe(
        raw.deliveries,
        raw_to_canonical_player=raw_to_canonical,
        canonical_to_player_id=canonical_to_id,
    )

    # Clean match metadata
    matches = raw.matches.copy()
    matches["match_id"] = matches["match_id"].astype("int64")
    matches["match_date"] = pd.to_datetime(matches["match_date"], errors="coerce")
    matches["season_raw"] = matches["season"].astype("string").str.strip()
    matches["season_year"] = matches["season_raw"].map(SEASON_YEAR_MAP).fillna(matches["match_date"].dt.year).astype("int64")

    for tcol in ["team_1", "team_2", "toss_winner", "winner", "eliminator"]:
        if tcol in matches.columns:
            matches[tcol] = _canonicalize_team(matches[tcol])

    matches["venue_raw"] = matches["venue"].astype("string").str.strip()
    matches["venue"] = _canonicalize_venue(matches["venue"])
    matches["city"] = matches["city"].astype("string").str.strip()
    matches["player_of_match"] = matches["player_of_match"].map(
        lambda x: raw_to_canonical.get(str(x).strip(), str(x).strip()) if pd.notna(x) else pd.NA
    )
    matches["player_of_match_id"] = matches["player_of_match"].map(canonical_to_id)
    matches["match_number_num"] = pd.to_numeric(matches.get("match_number"), errors="coerce").astype("Int64")
    matches["match_stage"] = np.where(matches["match_number_num"].notna(), "League", "Playoff/Final")
    matches["outcome"] = matches.get("outcome", pd.Series(pd.NA, index=matches.index)).fillna("normal").astype("string")
    matches["winner_runs"] = pd.to_numeric(matches.get("winner_runs"), errors="coerce").astype("Int64")
    matches["winner_wickets"] = pd.to_numeric(matches.get("winner_wickets"), errors="coerce").astype("Int64")

    # Build dim_teams
    all_teams = sorted(
        set(matches["team_1"].dropna().unique())
        | set(matches["team_2"].dropna().unique())
        | set(fact_deliveries["batting_team"].dropna().unique())
    )
    dim_teams = pd.DataFrame(
        [
            {
                "team_id": idx + 1,
                "team_name": name,
                "team_short": TEAM_SHORT_CODES.get(name, name[:4].upper()),
            }
            for idx, name in enumerate(all_teams)
        ]
    )
    team_name_to_id = dict(zip(dim_teams["team_name"], dim_teams["team_id"]))

    # Build dim_venues
    venue_cities = (
        matches.groupby("venue")["city"]
        .agg(lambda s: s.dropna().mode().iloc[0] if not s.dropna().empty else pd.NA)
        .reset_index()
    )
    venue_cities = venue_cities.sort_values("venue").reset_index(drop=True)
    venue_cities.insert(0, "venue_id", range(1, len(venue_cities) + 1))
    dim_venues = venue_cities.rename(columns={"venue": "venue_name"})
    venue_name_to_id = dict(zip(dim_venues["venue_name"], dim_venues["venue_id"]))

    matches["team_1_id"] = matches["team_1"].map(team_name_to_id).astype("Int64")
    matches["team_2_id"] = matches["team_2"].map(team_name_to_id).astype("Int64")
    matches["toss_winner_id"] = matches["toss_winner"].map(team_name_to_id).astype("Int64")
    matches["winner_id"] = matches["winner"].map(team_name_to_id).astype("Int64")
    matches["venue_id"] = matches["venue"].map(venue_name_to_id).astype("Int64")

    # Clean match_players (Playing XI + Impact Sub)
    mp = raw.match_players.copy()
    mp["match_id"] = mp["match_id"].astype("int64")
    mp["team_name"] = _canonicalize_team(mp["team_raw"])
    mp["team_id"] = mp["team_name"].map(team_name_to_id).astype("Int64")
    mp["player_name"] = mp["player_name_raw"].map(lambda x: raw_to_canonical.get(str(x).strip(), str(x).strip()))
    mp["player_id"] = mp["player_name"].map(canonical_to_id)
    mp = mp.drop_duplicates(subset=["match_id", "player_id"]).reset_index(drop=True)

    # Attach team_id & venue_id FKs to fact_deliveries
    fact_deliveries["batting_team_id"] = fact_deliveries["batting_team"].map(team_name_to_id).astype("Int64")
    fact_deliveries["bowling_team_id"] = fact_deliveries["bowling_team"].map(team_name_to_id).astype("Int64")
    fact_deliveries["venue_id"] = fact_deliveries["venue"].map(venue_name_to_id).astype("Int64")

    dim_matches = matches.sort_values(["match_date", "match_id"]).reset_index(drop=True)

    quality_report = DataQualityReport(
        raw_deliveries_rows=del_stats["raw_deliveries_rows"],
        raw_matches_rows=len(raw.matches),
        raw_match_players_rows=len(raw.match_players),
        exact_duplicate_deliveries_removed=del_stats["exact_duplicate_deliveries_removed"],
        invalid_delivery_rows_removed=del_stats["invalid_delivery_rows_removed"],
        missing_balls_rows_flagged=del_stats["missing_balls_rows_flagged"],
        negative_runs_rows_removed=del_stats["negative_runs_rows_removed"],
        super_over_deliveries_flagged=del_stats["super_over_deliveries_flagged"],
        non_boundary_deliveries=del_stats["non_boundary_deliveries"],
        retired_hurt_events=del_stats["retired_hurt_events"],
        retired_out_events=del_stats["retired_out_events"],
        non_striker_dismissals=del_stats["non_striker_dismissals"],
        player_name_aliases_consolidated=alias_count,
        team_names_canonicalized=del_stats["team_names_canonicalized"],
        venue_names_canonicalized=del_stats["venue_names_canonicalized"],
        matches_missing_match_number=int(dim_matches["match_number_num"].isna().sum()),
        matches_no_result=int((dim_matches["outcome"] == "no result").sum()),
        matches_tied_super_over=int((dim_matches["outcome"] == "tie").sum()),
        overs_with_gt_6_legal_balls=del_stats["overs_with_gt_6_legal_balls"],
        clean_deliveries_rows=len(fact_deliveries),
        clean_matches_rows=len(dim_matches),
        clean_players_count=len(dim_players),
        clean_teams_count=len(dim_teams),
        clean_venues_count=len(dim_venues),
    )

    return CleanIPLTables(
        dim_players=dim_players,
        dim_teams=dim_teams,
        dim_venues=dim_venues,
        dim_matches=dim_matches,
        fact_match_players=mp,
        fact_deliveries=fact_deliveries,
        quality_report=quality_report,
    )


def save_processed_tables(tables: CleanIPLTables, output_dir: Path = DATA_PROCESSED_DIR) -> None:
    """Persist cleaned star-schema tables and data quality JSON summary."""
    output_dir.mkdir(parents=True, exist_ok=True)
    tables.dim_players.to_csv(output_dir / "dim_players.csv", index=False)
    tables.dim_teams.to_csv(output_dir / "dim_teams.csv", index=False)
    tables.dim_venues.to_csv(output_dir / "dim_venues.csv", index=False)
    tables.dim_matches.to_csv(output_dir / "dim_matches.csv", index=False)
    tables.fact_match_players.to_csv(output_dir / "fact_match_players.csv", index=False)
    tables.fact_deliveries.to_csv(output_dir / "fact_deliveries.csv", index=False)

    with open(output_dir / "data_quality_summary.json", "w", encoding="utf-8") as handle:
        json.dump(asdict(tables.quality_report), handle, indent=2)


def ensure_processed_tables(output_dir: Path = DATA_PROCESSED_DIR) -> Path:
    """Build processed star-schema tables automatically if fact_deliveries.csv is absent."""
    required = [
        "dim_players.csv",
        "dim_teams.csv",
        "dim_venues.csv",
        "dim_matches.csv",
        "fact_match_players.csv",
        "fact_deliveries.csv",
    ]
    if not all((output_dir / name).exists() for name in required):
        from src.ingestion import load_raw_ipl_data

        raw = load_raw_ipl_data()
        tables = clean_and_build_star_schema(raw)
        save_processed_tables(tables, output_dir=output_dir)
    return output_dir
