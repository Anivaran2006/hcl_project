"""Feature engineering for player consistency, phase specialization, and Empirical Bayes shrinkage."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.metrics import (
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
)


def _assign_match_phase(over_series: pd.Series) -> pd.Series:
    """Map 0-indexed over_number (0..19) to T20 match phase: Powerplay, Middle, Death."""
    return pd.Series(
        np.where(
            over_series < 6,
            "powerplay",
            np.where(over_series < 15, "middle", "death"),
        ),
        index=over_series.index,
        dtype="string",
    )


def build_batting_ml_features(
    deliveries: pd.DataFrame,
    match_players: pd.DataFrame | None = None,
    dim_matches: pd.DataFrame | None = None,
    min_innings: int = 15,
    min_balls_faced: int = 300,
) -> pd.DataFrame:
    """Build batter consistency, phase-split, and Empirical Bayes career features."""
    reg = deliveries.loc[~deliveries["is_super_over"]].copy() if "is_super_over" in deliveries.columns else deliveries.loc[deliveries["innings"] <= 2].copy()
    bat_inn = compute_batting_innings(reg)
    career = aggregate_batting_stats(bat_inn, ("player_id", "player_name"), match_players, dim_matches)

    # Innings-level consistency distributions
    cons = (
        bat_inn.groupby(["player_id", "player_name"], as_index=False)
        .agg(
            mean_runs_per_inn=("runs", "mean"),
            std_runs_per_inn=("runs", "std"),
            median_runs_per_inn=("runs", "median"),
            q25_runs=("runs", lambda s: np.percentile(s, 25)),
            q75_runs=("runs", lambda s: np.percentile(s, 75)),
            thirty_plus_count=("runs", lambda s: int((s >= 30).sum())),
            failure_count=("runs", lambda s: int((s < 10).sum())),
        )
    )
    cons["std_runs_per_inn"] = cons["std_runs_per_inn"].fillna(0.0)
    cons["iqr_runs"] = cons["q75_runs"] - cons["q25_runs"]
    cons["cv_runs"] = np.where(
        cons["mean_runs_per_inn"] > 0,
        cons["std_runs_per_inn"] / cons["mean_runs_per_inn"],
        np.nan,
    )
    cons["consistency_index"] = np.where(
        cons["cv_runs"].notna(),
        np.round(1.0 / (1.0 + cons["cv_runs"]), 4),
        0.0,
    )

    # Phase batting features (Powerplay: 0-5, Middle: 6-14, Death: 15-19)
    reg_valid = reg.loc[reg["over_number"].notna()].copy()
    reg_valid["phase"] = _assign_match_phase(reg_valid["over_number"])
    phase_grp = (
        reg_valid.groupby(["striker_id", "phase"], as_index=False)
        .agg(
            phase_runs=("runs_off_bat", "sum"),
            phase_balls=("is_ball_faced", "sum"),
        )
        .rename(columns={"striker_id": "player_id"})
    )
    phase_pivot = phase_grp.pivot(index="player_id", columns="phase", values=["phase_runs", "phase_balls"]).fillna(0)
    phase_pivot.columns = [f"{metric}_{phase}" for metric, phase in phase_pivot.columns]
    phase_pivot = phase_pivot.reset_index()

    merged = career.merge(cons, on=["player_id", "player_name"], how="left")
    merged = merged.merge(phase_pivot, on="player_id", how="left")

    for col in ["phase_runs_powerplay", "phase_runs_middle", "phase_runs_death", "phase_balls_powerplay", "phase_balls_middle", "phase_balls_death"]:
        if col not in merged.columns:
            merged[col] = 0.0
        merged[col] = merged[col].fillna(0.0)

    merged["thirty_plus_rate"] = np.round((merged["thirty_plus_count"] * 100.0) / merged["innings"], 2)
    merged["failure_rate"] = np.round((merged["failure_count"] * 100.0) / merged["innings"], 2)

    tot_phase_balls = merged["phase_balls_powerplay"] + merged["phase_balls_middle"] + merged["phase_balls_death"]
    merged["pp_ball_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_powerplay"] * 100.0 / tot_phase_balls, 2), 0.0)
    merged["middle_ball_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_middle"] * 100.0 / tot_phase_balls, 2), 0.0)
    merged["death_ball_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_death"] * 100.0 / tot_phase_balls, 2), 0.0)

    # Phase strike rates (fallback cleanly to overall SR if a player faced 0 balls in that specific phase)
    for phase in ["powerplay", "middle", "death"]:
        b_col = f"phase_balls_{phase}"
        r_col = f"phase_runs_{phase}"
        sr_col = f"{phase}_sr"
        merged[sr_col] = np.where(
            merged[b_col] >= 20,
            np.round(merged[r_col] * 100.0 / merged[b_col], 2),
            merged["strike_rate"],
        )

    # Empirical Bayes Shrinkage (shrinks small-sample averages/SRs toward eligible cohort prior)
    eligible_mask = (merged["innings"] >= min_innings) & (merged["balls_faced"] >= min_balls_faced)
    cohort = merged.loc[eligible_mask].copy()

    if not cohort.empty:
        avg_prior = cohort["runs"].sum() / max(cohort["dismissals"].sum(), 1)
        sr_prior = cohort["runs"].sum() * 100.0 / max(cohort["balls_faced"].sum(), 1)
    else:
        avg_prior = 25.0
        sr_prior = 130.0

    # Handle players with 0 dismissals using prior
    eff_avg = merged["batting_average"].fillna(avg_prior)
    merged["eb_batting_average"] = np.round(
        (merged["dismissals"] * eff_avg + 20.0 * avg_prior) / (merged["dismissals"] + 20.0),
        2,
    )
    eff_sr = merged["strike_rate"].fillna(sr_prior)
    merged["eb_strike_rate"] = np.round(
        (merged["balls_faced"] * eff_sr + 150.0 * sr_prior) / (merged["balls_faced"] + 150.0),
        2,
    )
    merged["is_ml_eligible"] = eligible_mask
    return merged


def build_bowling_ml_features(
    deliveries: pd.DataFrame,
    match_players: pd.DataFrame | None = None,
    dim_matches: pd.DataFrame | None = None,
    min_innings: int = 15,
    min_legal_balls: int = 300,
) -> pd.DataFrame:
    """Build bowler consistency, phase-split, and Empirical Bayes career features."""
    reg = deliveries.loc[~deliveries["is_super_over"]].copy() if "is_super_over" in deliveries.columns else deliveries.loc[deliveries["innings"] <= 2].copy()
    bowl_inn = compute_bowling_innings(reg)
    career = aggregate_bowling_stats(bowl_inn, ("player_id", "player_name"), match_players, dim_matches)

    cons = (
        bowl_inn.groupby(["player_id", "player_name"], as_index=False)
        .agg(
            mean_econ_per_inn=("economy_rate", "mean"),
            std_econ_per_inn=("economy_rate", "std"),
            median_econ_per_inn=("economy_rate", "median"),
            wickets_per_inn=("wickets", "mean"),
            wicketless_spells=("wickets", lambda s: int((s == 0).sum())),
            two_plus_spells=("wickets", lambda s: int((s >= 2).sum())),
        )
    )
    cons["std_econ_per_inn"] = cons["std_econ_per_inn"].fillna(0.0)
    cons["cv_econ"] = np.where(
        cons["mean_econ_per_inn"] > 0,
        cons["std_econ_per_inn"] / cons["mean_econ_per_inn"],
        np.nan,
    )
    cons["economy_consistency_index"] = np.where(
        cons["cv_econ"].notna(),
        np.round(1.0 / (1.0 + cons["cv_econ"]), 4),
        0.0,
    )

    reg_valid = reg.loc[reg["over_number"].notna()].copy()
    reg_valid["phase"] = _assign_match_phase(reg_valid["over_number"])
    phase_grp = (
        reg_valid.groupby(["bowler_id", "phase"], as_index=False)
        .agg(
            phase_runs=("bowler_runs_conceded", "sum"),
            phase_balls=("is_legal_ball", "sum"),
            phase_wickets=("is_bowler_wicket", "sum"),
        )
        .rename(columns={"bowler_id": "player_id"})
    )
    phase_pivot = phase_grp.pivot(index="player_id", columns="phase", values=["phase_runs", "phase_balls", "phase_wickets"]).fillna(0)
    phase_pivot.columns = [f"{metric}_{phase}" for metric, phase in phase_pivot.columns]
    phase_pivot = phase_pivot.reset_index()

    merged = career.merge(cons, on=["player_id", "player_name"], how="left")
    merged = merged.merge(phase_pivot, on="player_id", how="left")

    for phase in ["powerplay", "middle", "death"]:
        for metric in ["phase_runs", "phase_balls", "phase_wickets"]:
            col = f"{metric}_{phase}"
            if col not in merged.columns:
                merged[col] = 0.0
            merged[col] = merged[col].fillna(0.0)

    merged["wicketless_rate"] = np.round((merged["wicketless_spells"] * 100.0) / merged["innings_bowled"], 2)
    merged["two_plus_wkt_rate"] = np.round((merged["two_plus_spells"] * 100.0) / merged["innings_bowled"], 2)

    tot_phase_balls = merged["phase_balls_powerplay"] + merged["phase_balls_middle"] + merged["phase_balls_death"]
    merged["pp_bowl_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_powerplay"] * 100.0 / tot_phase_balls, 2), 0.0)
    merged["middle_bowl_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_middle"] * 100.0 / tot_phase_balls, 2), 0.0)
    merged["death_bowl_share_pct"] = np.where(tot_phase_balls > 0, np.round(merged["phase_balls_death"] * 100.0 / tot_phase_balls, 2), 0.0)

    for phase in ["powerplay", "middle", "death"]:
        b_col = f"phase_balls_{phase}"
        r_col = f"phase_runs_{phase}"
        econ_col = f"{phase}_economy"
        merged[econ_col] = np.where(
            merged[b_col] >= 24,
            np.round(merged[r_col] / (merged[b_col] / 6.0), 2),
            merged["economy_rate"],
        )

    eligible_mask = (merged["innings_bowled"] >= min_innings) & (merged["legal_balls"] >= min_legal_balls)
    cohort = merged.loc[eligible_mask].copy()
    if not cohort.empty:
        econ_prior = cohort["runs_conceded"].sum() / max(cohort["legal_balls"].sum() / 6.0, 1.0)
        bavg_prior = cohort["runs_conceded"].sum() / max(cohort["wickets"].sum(), 1)
    else:
        econ_prior = 8.0
        bavg_prior = 28.0

    eff_econ = merged["economy_rate"].fillna(econ_prior)
    merged["eb_economy_rate"] = np.round(
        (merged["legal_balls"] * eff_econ + 180.0 * econ_prior) / (merged["legal_balls"] + 180.0),
        2,
    )
    eff_bavg = merged["bowling_average"].fillna(bavg_prior)
    merged["eb_bowling_average"] = np.round(
        (merged["wickets"] * eff_bavg + 20.0 * bavg_prior) / (merged["wickets"] + 20.0),
        2,
    )
    merged["is_ml_eligible"] = eligible_mask
    return merged


def build_player_season_pairs_for_forecast(
    deliveries: pd.DataFrame,
    min_balls_per_season: int = 100,
) -> pd.DataFrame:
    """Create strict season t -> season t+1 batting strike rate dataset for chronological ML benchmark."""
    bat_inn = compute_batting_innings(deliveries)
    season_bat = aggregate_batting_stats(bat_inn, ("season_year", "player_id", "player_name"))
    eligible = season_bat.loc[season_bat["balls_faced"] >= min_balls_per_season].copy()
    eligible = eligible.sort_values(["player_id", "season_year"]).reset_index(drop=True)

    # Pair consecutive IPL appearances within <= 2 years so lagged features come strictly from past season t
    eligible["next_season_year"] = eligible.groupby("player_id")["season_year"].shift(-1)
    eligible["target_next_sr"] = eligible.groupby("player_id")["strike_rate"].shift(-1)
    eligible["target_next_runs"] = eligible.groupby("player_id")["runs"].shift(-1)

    pairs = eligible.loc[
        eligible["next_season_year"].notna()
        & ((eligible["next_season_year"] - eligible["season_year"]) <= 2)
    ].copy()
    pairs["next_season_year"] = pairs["next_season_year"].astype("int64")
    return pairs.reset_index(drop=True)
