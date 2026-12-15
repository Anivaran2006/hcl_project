"""Official cricket-specific batting, bowling, and ranking metrics engine.

Assumptions documented in reports/DATA_DICTIONARY.md and README.md:
1. Official IPL career/season batting & bowling stats exclude Super Over deliveries (innings > 2)
   by default (`include_super_overs=False`).
2. Balls faced (BF) includes legal balls and no-balls, excluding wides (`wides == 0`).
3. Dismissals include caught, bowled, lbw, caught and bowled, stumped, hit wicket, run out,
   obstructing the field, and retired out; `retired hurt` is treated as Not Out.
4. Bowler wickets exclude run out, retired hurt, retired out, and obstructing the field.
5. Runs conceded by a bowler equal `runs_off_bat + wides + noballs` (byes/legbyes/penalty excluded).
6. Maiden over: a single bowler completes >= 6 legal balls in an over with 0 bowler-conceded runs.
7. Boundaries exclude deliveries flagged `non_boundary == True`.
8. Undefined ratios (e.g. batting average with 0 dismissals, bowling average with 0 wickets,
   strike rate with 0 balls faced) return NaN rather than fabricated zeros or infinities.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd


def format_overs_notation(legal_balls: int) -> float:
    """Convert integer legal balls into cricket overs notation (e.g., 62 balls -> 10.2)."""
    completed = int(legal_balls) // 6
    rem = int(legal_balls) % 6
    return float(f"{completed}.{rem}")


def format_overs_display(legal_balls: int) -> str:
    """Convert integer legal balls into canonical cricket overs string (e.g., '10.2')."""
    completed = int(legal_balls) // 6
    rem = int(legal_balls) % 6
    return f"{completed}.{rem}"


def _filter_regular_innings(deliveries: pd.DataFrame, include_super_overs: bool) -> pd.DataFrame:
    if include_super_overs:
        return deliveries.copy()
    if "is_super_over" in deliveries.columns:
        return deliveries.loc[~deliveries["is_super_over"]].copy()
    return deliveries.loc[deliveries["innings"] <= 2].copy()


def _attach_player_season_matches(
    agg_df: pd.DataFrame,
    group_cols: list[str],
    match_players: pd.DataFrame | None,
    dim_matches: pd.DataFrame | None,
    fallback_innings_df: pd.DataFrame,
    team_col_in_agg: str | None = None,
) -> pd.Series:
    """Compute exact matches played using Playing XI when available, else deliveries fallback."""
    id_key = "player_id" if "player_id" in group_cols else "player_name"

    if match_players is not None and not match_players.empty:
        mp = match_players.copy()
        if "season_year" in group_cols and "season_year" not in mp.columns and dim_matches is not None:
            mp = mp.merge(dim_matches[["match_id", "season_year"]], on="match_id", how="left")
        mp_group_cols = [c for c in group_cols if c in mp.columns]
        if team_col_in_agg and team_col_in_agg in group_cols and "team_name" in mp.columns:
            mp = mp.rename(columns={"team_name": team_col_in_agg})
            mp_group_cols = [c for c in group_cols if c in mp.columns]

        if set(group_cols).issubset(mp.columns):
            match_counts = (
                mp.groupby(group_cols, dropna=False)["match_id"]
                .nunique()
                .rename("matches")
                .reset_index()
            )
            merged = agg_df[group_cols].merge(match_counts, on=group_cols, how="left")
            # Fallback to innings distinct matches if an edge test omitted a player from XI
            fb = (
                fallback_innings_df.groupby(group_cols, dropna=False)["match_id"]
                .nunique()
                .rename("matches_fb")
                .reset_index()
            )
            merged = merged.merge(fb, on=group_cols, how="left")
            return merged["matches"].fillna(merged["matches_fb"]).fillna(0).astype("int64")

    fb = (
        fallback_innings_df.groupby(group_cols, dropna=False)["match_id"]
        .nunique()
        .rename("matches")
        .reset_index()
    )
    merged = agg_df[group_cols].merge(fb, on=group_cols, how="left")
    return merged["matches"].fillna(0).astype("int64")


def compute_batting_innings(
    deliveries: pd.DataFrame,
    include_super_overs: bool = False,
) -> pd.DataFrame:
    """Compute batting scorecard rows at (match_id, innings, player) grain.

    Correctly captures:
    - Zero-ball innings (non-striker who faced 0 balls, out or not out).
    - Non-striker dismissals (run out / retired out at non-striker's end).
    - Retired hurt treated as Not Out (is_out = 0).
    - Missing ball numbers excluded from balls_faced without fabricating balls.
    """
    df = _filter_regular_innings(deliveries, include_super_overs)
    if df.empty:
        return pd.DataFrame()

    has_ids = "striker_id" in df.columns and "non_striker_id" in df.columns
    inn_key = ["match_id", "season_year", "batting_team", "bowling_team", "innings"]

    # Build complete set of batting appearances (striker, non_striker, player_dismissed)
    parts = [df[inn_key + ["striker"] + (["striker_id"] if has_ids else [])].rename(
        columns={"striker": "player_name", **({"striker_id": "player_id"} if has_ids else {})}
    )]
    if "non_striker" in df.columns:
        ns_df = df.loc[df["non_striker"].notna(), inn_key + ["non_striker"] + (["non_striker_id"] if has_ids else [])].rename(
            columns={"non_striker": "player_name", **({"non_striker_id": "player_id"} if has_ids else {})}
        )
        parts.append(ns_df)
    if "player_dismissed" in df.columns:
        pd_cols = inn_key + ["player_dismissed"] + (["player_dismissed_id"] if "player_dismissed_id" in df.columns and has_ids else [])
        dis_df = df.loc[df["player_dismissed"].notna(), pd_cols].rename(
            columns={"player_dismissed": "player_name", **({"player_dismissed_id": "player_id"} if has_ids else {})}
        )
        parts.append(dis_df)

    appearances = pd.concat(parts, ignore_index=True).drop_duplicates(
        subset=["match_id", "innings", "player_name"]
    )

    # Striker ball-by-ball batting aggregates
    df["bat_dot"] = df["is_ball_faced"] & (df["runs_off_bat"] == 0)
    df["bat_single"] = df["is_ball_faced"] & (df["runs_off_bat"] == 1)
    df["bat_two_three"] = df["is_ball_faced"] & df["runs_off_bat"].isin([2, 3])

    striker_agg = (
        df.groupby(["match_id", "innings", "striker"], as_index=False)
        .agg(
            runs=("runs_off_bat", "sum"),
            balls_faced=("is_ball_faced", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
            dot_balls=("bat_dot", "sum"),
            missing_ball_rows=("is_missing_ball_num", "sum"),
        )
        .rename(columns={"striker": "player_name"})
    )

    # Dismissal aggregates (separating striker vs non-striker dismissals cleanly)
    dis_rows = df.loc[df["player_dismissed"].notna()].copy()
    if not dis_rows.empty:
        dis_agg = (
            dis_rows.groupby(["match_id", "innings", "player_dismissed"], as_index=False)
            .agg(
                is_out=("is_batter_dismissal", "max"),
                dismissal_kind=("wicket_type", "first"),
            )
            .rename(columns={"player_dismissed": "player_name"})
        )
    else:
        dis_agg = pd.DataFrame(columns=["match_id", "innings", "player_name", "is_out", "dismissal_kind"])

    # Combine appearances + striker stats + dismissal status
    bat_inn = appearances.merge(striker_agg, on=["match_id", "innings", "player_name"], how="left")
    bat_inn = bat_inn.merge(dis_agg, on=["match_id", "innings", "player_name"], how="left")

    for col in ["runs", "balls_faced", "fours", "sixes", "dot_balls", "missing_ball_rows", "is_out"]:
        bat_inn[col] = bat_inn[col].fillna(0).astype("int64")

    bat_inn["dismissal_kind"] = bat_inn["dismissal_kind"].fillna("not out").astype("string")
    bat_inn["is_zero_ball_inning"] = bat_inn["balls_faced"] == 0
    bat_inn["strike_rate"] = np.where(
        bat_inn["balls_faced"] > 0,
        (bat_inn["runs"] * 100.0) / bat_inn["balls_faced"],
        np.nan,
    )
    bat_inn["boundary_runs"] = bat_inn["fours"] * 4 + bat_inn["sixes"] * 6
    return bat_inn.sort_values(["season_year", "match_id", "innings", "runs"], ascending=[True, True, True, False]).reset_index(drop=True)


def aggregate_batting_stats(
    batting_innings: pd.DataFrame,
    group_cols: Sequence[str] = ("player_id", "player_name"),
    match_players: pd.DataFrame | None = None,
    dim_matches: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Aggregate batting innings into career, season, or team-season statistics."""
    gcols = [c for c in group_cols if c in batting_innings.columns]
    if batting_innings.empty:
        return pd.DataFrame()

    work = batting_innings.copy()
    work["is_100"] = (work["runs"] >= 100).astype("int64")
    work["is_50"] = ((work["runs"] >= 50) & (work["runs"] < 100)).astype("int64")
    work["is_30"] = ((work["runs"] >= 30) & (work["runs"] < 50)).astype("int64")
    work["is_duck"] = ((work["runs"] == 0) & (work["is_out"] == 1)).astype("int64")

    # Best score per group: sort so not-out beats out on ties (e.g. 100* > 100)
    hs_sorted = work.sort_values(
        gcols + ["runs", "is_out"],
        ascending=[True] * len(gcols) + [False, True],
    )
    hs_df = (
        hs_sorted.drop_duplicates(subset=gcols, keep="first")[gcols + ["runs", "is_out"]]
        .rename(columns={"runs": "highest_score", "is_out": "hs_is_out"})
    )
    hs_df["highest_score_not_out"] = hs_df["hs_is_out"] == 0
    hs_df["highest_score_str"] = hs_df.apply(
        lambda r: f"{int(r['highest_score'])}{'*' if r['highest_score_not_out'] else ''}",
        axis=1,
    )
    hs_df = hs_df.drop(columns=["hs_is_out"])

    agg = (
        work.groupby(gcols, as_index=False, dropna=False)
        .agg(
            innings=("match_id", "count"),
            dismissals=("is_out", "sum"),
            runs=("runs", "sum"),
            balls_faced=("balls_faced", "sum"),
            centuries=("is_100", "sum"),
            half_centuries=("is_50", "sum"),
            thirties=("is_30", "sum"),
            ducks=("is_duck", "sum"),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
            dot_balls=("dot_balls", "sum"),
            zero_ball_innings=("is_zero_ball_inning", "sum"),
            missing_ball_rows=("missing_ball_rows", "sum"),
            seasons_played=("season_year", "nunique"),
        )
    )
    agg = agg.merge(hs_df, on=gcols, how="left")
    agg["not_outs"] = agg["innings"] - agg["dismissals"]

    team_col = "batting_team" if "batting_team" in gcols else None
    agg["matches"] = _attach_player_season_matches(
        agg, gcols, match_players, dim_matches, work, team_col_in_agg=team_col
    )

    agg["batting_average"] = np.where(
        agg["dismissals"] > 0,
        np.round(agg["runs"] / agg["dismissals"], 2),
        np.nan,
    )
    agg["strike_rate"] = np.where(
        agg["balls_faced"] > 0,
        np.round((agg["runs"] * 100.0) / agg["balls_faced"], 2),
        np.nan,
    )
    agg["boundary_runs"] = agg["fours"] * 4 + agg["sixes"] * 6
    agg["boundary_pct"] = np.where(
        agg["runs"] > 0,
        np.round((agg["boundary_runs"] * 100.0) / agg["runs"], 2),
        np.nan,
    )
    agg["dot_ball_pct"] = np.where(
        agg["balls_faced"] > 0,
        np.round((agg["dot_balls"] * 100.0) / agg["balls_faced"], 2),
        np.nan,
    )

    # Reorder columns cleanly
    metric_order = [
        "matches",
        "innings",
        "not_outs",
        "dismissals",
        "runs",
        "balls_faced",
        "highest_score",
        "highest_score_not_out",
        "highest_score_str",
        "batting_average",
        "strike_rate",
        "centuries",
        "half_centuries",
        "thirties",
        "ducks",
        "fours",
        "sixes",
        "boundary_runs",
        "boundary_pct",
        "dot_balls",
        "dot_ball_pct",
        "zero_ball_innings",
        "missing_ball_rows",
        "seasons_played",
    ]
    ordered = gcols + [c for c in metric_order if c in agg.columns]
    return agg[ordered].sort_values(["runs", "strike_rate"], ascending=[False, False]).reset_index(drop=True)


def compute_bowling_innings(
    deliveries: pd.DataFrame,
    include_super_overs: bool = False,
) -> pd.DataFrame:
    """Compute bowling figures at (match_id, innings, bowler) grain."""
    df = _filter_regular_innings(deliveries, include_super_overs)
    if df.empty:
        return pd.DataFrame()

    has_id = "bowler_id" in df.columns
    group_cols = ["match_id", "season_year", "bowling_team", "batting_team", "innings", "bowler"] + (
        ["bowler_id"] if has_id else []
    )

    df["bowl_dot"] = df["is_legal_ball"] & (df["bowler_runs_conceded"] == 0)
    df["four_conceded"] = df["is_four"].astype("int64")
    df["six_conceded"] = df["is_six"].astype("int64")

    # Over-level maiden detection: >= 6 legal balls by same bowler in same over & 0 bowler runs conceded
    over_valid = df.loc[df["over_number"].notna()].copy()
    if not over_valid.empty:
        over_agg = (
            over_valid.groupby(["match_id", "innings", "over_number", "bowler"], as_index=False)
            .agg(
                ov_legal=("is_legal_ball", "sum"),
                ov_runs=("bowler_runs_conceded", "sum"),
            )
        )
        over_agg["is_maiden"] = ((over_agg["ov_legal"] >= 6) & (over_agg["ov_runs"] == 0)).astype("int64")
        maidens_df = (
            over_agg.groupby(["match_id", "innings", "bowler"], as_index=False)["is_maiden"]
            .sum()
            .rename(columns={"is_maiden": "maidens"})
        )
    else:
        maidens_df = pd.DataFrame(columns=["match_id", "innings", "bowler", "maidens"])

    bowl_inn = (
        df.groupby(group_cols, as_index=False, dropna=False)
        .agg(
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets=("is_bowler_wicket", "sum"),
            dot_balls=("bowl_dot", "sum"),
            fours_conceded=("four_conceded", "sum"),
            sixes_conceded=("six_conceded", "sum"),
            wides=("wides", "sum"),
            noballs=("noballs", "sum"),
            missing_ball_rows=("is_missing_ball_num", "sum"),
        )
    )
    bowl_inn = bowl_inn.merge(maidens_df, on=["match_id", "innings", "bowler"], how="left")
    bowl_inn["maidens"] = bowl_inn["maidens"].fillna(0).astype("int64")
    bowl_inn = bowl_inn.rename(columns={"bowler": "player_name", **({"bowler_id": "player_id"} if has_id else {})})

    bowl_inn["overs_decimal"] = bowl_inn["legal_balls"] / 6.0
    bowl_inn["overs_bowled"] = bowl_inn["legal_balls"].map(format_overs_notation)
    bowl_inn["overs_display"] = bowl_inn["legal_balls"].map(format_overs_display)
    bowl_inn["economy_rate"] = np.where(
        bowl_inn["legal_balls"] > 0,
        np.round(bowl_inn["runs_conceded"] / (bowl_inn["legal_balls"] / 6.0), 2),
        np.nan,
    )
    bowl_inn["figures_str"] = bowl_inn.apply(
        lambda r: f"{int(r['wickets'])}/{int(r['runs_conceded'])}", axis=1
    )
    return bowl_inn.sort_values(
        ["season_year", "match_id", "innings", "wickets", "runs_conceded"],
        ascending=[True, True, True, False, True],
    ).reset_index(drop=True)


def aggregate_bowling_stats(
    bowling_innings: pd.DataFrame,
    group_cols: Sequence[str] = ("player_id", "player_name"),
    match_players: pd.DataFrame | None = None,
    dim_matches: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Aggregate bowling innings into career, season, or team-season statistics."""
    gcols = [c for c in group_cols if c in bowling_innings.columns]
    if bowling_innings.empty:
        return pd.DataFrame()

    work = bowling_innings.copy()
    work["is_4w"] = (work["wickets"] == 4).astype("int64")
    work["is_5w"] = (work["wickets"] >= 5).astype("int64")
    work["is_4plus"] = (work["wickets"] >= 4).astype("int64")

    # Best Bowling Innings (BBI): max wickets, then min runs_conceded
    bbi_sorted = work.sort_values(
        gcols + ["wickets", "runs_conceded"],
        ascending=[True] * len(gcols) + [False, True],
    )
    bbi_df = (
        bbi_sorted.drop_duplicates(subset=gcols, keep="first")[gcols + ["wickets", "runs_conceded"]]
        .rename(columns={"wickets": "best_bowling_wickets", "runs_conceded": "best_bowling_runs"})
    )
    bbi_df["best_bowling_figures"] = bbi_df.apply(
        lambda r: f"{int(r['best_bowling_wickets'])}/{int(r['best_bowling_runs'])}", axis=1
    )

    agg = (
        work.groupby(gcols, as_index=False, dropna=False)
        .agg(
            innings_bowled=("match_id", "count"),
            legal_balls=("legal_balls", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets=("wickets", "sum"),
            maidens=("maidens", "sum"),
            dot_balls=("dot_balls", "sum"),
            fours_conceded=("fours_conceded", "sum"),
            sixes_conceded=("sixes_conceded", "sum"),
            wides=("wides", "sum"),
            noballs=("noballs", "sum"),
            four_wicket_hauls=("is_4w", "sum"),
            five_wicket_hauls=("is_5w", "sum"),
            four_plus_hauls=("is_4plus", "sum"),
            missing_ball_rows=("missing_ball_rows", "sum"),
            seasons_played=("season_year", "nunique"),
        )
    )
    agg = agg.merge(bbi_df, on=gcols, how="left")

    team_col = "bowling_team" if "bowling_team" in gcols else None
    agg["matches"] = _attach_player_season_matches(
        agg, gcols, match_players, dim_matches, work, team_col_in_agg=team_col
    )

    agg["overs_decimal"] = np.round(agg["legal_balls"] / 6.0, 2)
    agg["overs_bowled"] = agg["legal_balls"].map(format_overs_notation)
    agg["overs_display"] = agg["legal_balls"].map(format_overs_display)

    agg["bowling_average"] = np.where(
        agg["wickets"] > 0,
        np.round(agg["runs_conceded"] / agg["wickets"], 2),
        np.nan,
    )
    agg["economy_rate"] = np.where(
        agg["legal_balls"] > 0,
        np.round(agg["runs_conceded"] / (agg["legal_balls"] / 6.0), 2),
        np.nan,
    )
    agg["bowling_strike_rate"] = np.where(
        agg["wickets"] > 0,
        np.round(agg["legal_balls"] / agg["wickets"], 2),
        np.nan,
    )
    agg["dot_ball_pct"] = np.where(
        agg["legal_balls"] > 0,
        np.round((agg["dot_balls"] * 100.0) / agg["legal_balls"], 2),
        np.nan,
    )
    agg["boundary_conceded_pct"] = np.where(
        agg["legal_balls"] > 0,
        np.round(((agg["fours_conceded"] + agg["sixes_conceded"]) * 100.0) / agg["legal_balls"], 2),
        np.nan,
    )

    metric_order = [
        "matches",
        "innings_bowled",
        "legal_balls",
        "overs_decimal",
        "overs_bowled",
        "overs_display",
        "runs_conceded",
        "wickets",
        "maidens",
        "bowling_average",
        "economy_rate",
        "bowling_strike_rate",
        "best_bowling_wickets",
        "best_bowling_runs",
        "best_bowling_figures",
        "four_wicket_hauls",
        "five_wicket_hauls",
        "four_plus_hauls",
        "dot_balls",
        "dot_ball_pct",
        "fours_conceded",
        "sixes_conceded",
        "boundary_conceded_pct",
        "wides",
        "noballs",
        "missing_ball_rows",
        "seasons_played",
    ]
    ordered = gcols + [c for c in metric_order if c in agg.columns]
    return agg[ordered].sort_values(["wickets", "economy_rate"], ascending=[False, True]).reset_index(drop=True)


def add_ranking_columns(
    df: pd.DataFrame,
    metric_col: str,
    ascending: bool = False,
    tie_breaker_cols: Sequence[str] | None = None,
    tie_breaker_ascending: Sequence[bool] | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Compute SQL-equivalent RANK(), DENSE_RANK(), and ROW_NUMBER() with deterministic ties.

    Rows where `metric_col` is NaN receive NaN rankings (mirroring SQL NULL filtering/ordering).
    """
    out = df.copy()
    valid = out.loc[out[metric_col].notna()].copy()
    if valid.empty:
        out[f"{prefix}rank"] = pd.Series(pd.NA, index=out.index, dtype="Int64")
        out[f"{prefix}dense_rank"] = pd.Series(pd.NA, index=out.index, dtype="Int64")
        out[f"{prefix}row_number"] = pd.Series(pd.NA, index=out.index, dtype="Int64")
        return out

    tb_cols = list(tie_breaker_cols) if tie_breaker_cols else ["player_name"]
    tb_asc = list(tie_breaker_ascending) if tie_breaker_ascending else [True] * len(tb_cols)
    valid = valid.sort_values([metric_col] + tb_cols, ascending=[ascending] + tb_asc)

    valid[f"{prefix}rank"] = valid[metric_col].rank(method="min", ascending=ascending).astype("Int64")
    valid[f"{prefix}dense_rank"] = valid[metric_col].rank(method="dense", ascending=ascending).astype("Int64")
    valid[f"{prefix}row_number"] = pd.Series(range(1, len(valid) + 1), index=valid.index, dtype="Int64")

    rank_cols = [f"{prefix}rank", f"{prefix}dense_rank", f"{prefix}row_number"]
    for col in rank_cols:
        out[col] = pd.Series(pd.NA, index=out.index, dtype="Int64")
        out.loc[valid.index, col] = valid[col]
    return out


def compute_season_overview(
    deliveries: pd.DataFrame,
    dim_matches: pd.DataFrame,
    include_super_overs: bool = False,
) -> pd.DataFrame:
    """Compute season-by-season IPL KPIs (matches, runs, wickets, run rate, boundaries)."""
    df = _filter_regular_innings(deliveries, include_super_overs)
    teams_long = pd.concat(
        [
            dim_matches[["season_year", "team_1"]].rename(columns={"team_1": "team"}),
            dim_matches[["season_year", "team_2"]].rename(columns={"team_2": "team"}),
        ],
        ignore_index=True,
    )
    teams_per_season = teams_long.groupby("season_year")["team"].nunique().rename("teams").reset_index()

    matches_per_season = (
        dim_matches.groupby("season_year", as_index=False)
        .agg(
            matches=("match_id", "nunique"),
            venues=("venue", "nunique"),
        )
        .merge(teams_per_season, on="season_year", how="left")
    )
    del_agg = (
        df.groupby("season_year", as_index=False)
        .agg(
            total_runs=("total_runs", "sum"),
            runs_off_bat=("runs_off_bat", "sum"),
            legal_balls=("is_legal_ball", "sum"),
            total_wickets=("is_bowler_wicket", "sum"),
            all_dismissals=("is_batter_dismissal", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        )
    )
    season = matches_per_season.merge(del_agg, on="season_year", how="left")
    season["run_rate"] = np.round(season["total_runs"] / (season["legal_balls"] / 6.0), 2)
    season["avg_runs_per_match"] = np.round(season["total_runs"] / season["matches"], 2)
    season["avg_wickets_per_match"] = np.round(season["total_wickets"] / season["matches"], 2)
    season["sixes_per_match"] = np.round(season["sixes"] / season["matches"], 2)
    season["boundary_pct"] = np.round(
        ((season["fours"] * 4 + season["sixes"] * 6) * 100.0) / season["total_runs"], 2
    )
    return season.sort_values("season_year").reset_index(drop=True)
