"""Data ingestion utilities for Cricsheet IPL ball-by-ball and match metadata archives."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.config import RAW_PEOPLE_PATH, RAW_ZIP_PATH


@dataclass(frozen=True)
class RawIPLDataset:
    """Container holding raw ingested DataFrames before cleaning."""

    deliveries: pd.DataFrame
    matches: pd.DataFrame
    match_players: pd.DataFrame
    player_registry: pd.DataFrame
    people: pd.DataFrame


def _parse_info_file(raw_text: str, fallback_match_id: int) -> tuple[dict, list[tuple[int, str, str]], list[tuple[str, str]]]:
    """Parse one Cricsheet *_info.csv file into match metadata, playing XI, and registry pairs."""
    info: dict[str, object] = {"match_id": fallback_match_id}
    teams: list[str] = []
    dates: list[str] = []
    xi_players: list[tuple[int, str, str]] = []
    registry_pairs: list[tuple[str, str]] = []
    xi_names: set[str] = set()

    for row in csv.reader(io.StringIO(raw_text)):
        if len(row) < 3 or row[0] != "info":
            continue
        key = row[1].strip()
        if key == "team":
            teams.append(row[2].strip())
        elif key == "date":
            dates.append(row[2].strip())
        elif key == "player" and len(row) >= 4:
            team_name = row[2].strip()
            player_name = row[3].strip()
            xi_players.append((fallback_match_id, team_name, player_name))
            xi_names.add(player_name)
        elif key == "registry" and len(row) >= 5 and row[2].strip() == "people":
            player_name = row[3].strip()
            identifier = row[4].strip()
            registry_pairs.append((player_name, identifier))
        elif key in {
            "season",
            "venue",
            "city",
            "toss_winner",
            "toss_decision",
            "player_of_match",
            "winner",
            "winner_runs",
            "winner_wickets",
            "outcome",
            "eliminator",
            "method",
            "match_number",
            "overs",
            "balls_per_over",
            "event",
        }:
            info[key] = row[2].strip()
        elif key in {"target_runs", "target_overs"} and len(row) >= 4:
            info[key] = row[3].strip()

    info["team_1"] = teams[0] if len(teams) > 0 else None
    info["team_2"] = teams[1] if len(teams) > 1 else None
    info["match_date"] = dates[0] if dates else None

    filtered_registry = [(name, pid) for name, pid in registry_pairs if name in xi_names]
    return info, xi_players, filtered_registry


def load_raw_ipl_data(
    zip_path: Path = RAW_ZIP_PATH,
    people_path: Path = RAW_PEOPLE_PATH,
) -> RawIPLDataset:
    """Load raw deliveries, match info files, playing XI lists, and Cricsheet people registry."""
    if not zip_path.exists():
        raise FileNotFoundError(f"IPL archive not found at {zip_path}")

    match_rows: list[dict] = []
    match_player_rows: list[tuple[int, str, str]] = []
    registry_set: set[tuple[str, str]] = set()

    with zipfile.ZipFile(zip_path) as zf:
        with zf.open("all_matches.csv") as handle:
            deliveries = pd.read_csv(handle, low_memory=False)

        info_names = sorted(n for n in zf.namelist() if n.endswith("_info.csv"))
        for info_name in info_names:
            match_id = int(info_name.replace("_info.csv", ""))
            raw_text = zf.read(info_name).decode("utf-8", errors="replace")
            info_dict, xi_rows, reg_rows = _parse_info_file(raw_text, match_id)
            match_rows.append(info_dict)
            match_player_rows.extend(xi_rows)
            registry_set.update(reg_rows)

    matches = pd.DataFrame(match_rows)
    match_players = pd.DataFrame(match_player_rows, columns=["match_id", "team_raw", "player_name_raw"])
    player_registry = pd.DataFrame(sorted(registry_set), columns=["player_name_raw", "player_id"])

    if people_path.exists():
        people = pd.read_csv(people_path, low_memory=False)
    else:
        people = pd.DataFrame(columns=["identifier", "name", "unique_name", "key_cricinfo", "key_cricbuzz"])

    return RawIPLDataset(
        deliveries=deliveries,
        matches=matches,
        match_players=match_players,
        player_registry=player_registry,
        people=people,
    )
