"""Publication-grade Matplotlib/Seaborn visual analytics suite for IPL player performance."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import CLUSTER_PALETTE, PALETTE, VISUALIZATIONS_DIR


def _configure_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "font.family": "DejaVu Sans",
        }
    )


def _save_fig(out_dir: Path, filename: str) -> Path:
    path = out_dir / filename
    plt.tight_layout()
    plt.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    return path


def generate_all_visualizations(
    season_overview: pd.DataFrame,
    bat_career: pd.DataFrame,
    bowl_career: pd.DataFrame,
    dim_matches: pd.DataFrame,
    fact_deliveries: pd.DataFrame,
    bat_features: pd.DataFrame,
    bowl_features: pd.DataFrame,
    cluster_res: dict,
    forecast_res: dict,
    out_dir: Path = VISUALIZATIONS_DIR,
) -> list[Path]:
    """Generate and save all 12 IPL analytics and ML diagnostic charts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _configure_style()
    saved: list[Path] = []

    # -------------------------------------------------------------------------
    # 1. Season Run Rate & Sixes Per Match Trend (2008-2026)
    # -------------------------------------------------------------------------
    s = season_overview.sort_values("season_year")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2))
    ax1.axvspan(2022.5, s["season_year"].max() + 0.5, color=PALETTE["accent"], alpha=0.14, label="Impact Player Era (2023+)")
    ax1.plot(s["season_year"], s["run_rate"], marker="o", linewidth=2.4, color=PALETTE["primary"], label="Season Run Rate")
    z = np.polyfit(s["season_year"], s["run_rate"], 1)
    ax1.plot(s["season_year"], np.polyval(z, s["season_year"]), linestyle="--", color=PALETTE["highlight"], linewidth=1.6, label=f"OLS Trend (+{z[0]:.3f}/yr)")
    ax1.set_title("IPL Scoring Rate Across Seasons (2008-2026)")
    ax1.set_xlabel("IPL Season")
    ax1.set_ylabel("Runs per Over")
    ax1.set_xticks(s["season_year"][::2])
    ax1.legend(loc="upper left", fontsize=8.5)

    ax2.bar(s["season_year"], s["sixes_per_match"], color=PALETTE["secondary"], alpha=0.88)
    ax2.axvspan(2022.5, s["season_year"].max() + 0.5, color=PALETTE["accent"], alpha=0.14)
    for _, row in s.iterrows():
        if row["season_year"] in {2008, 2018, 2024, 2026}:
            ax2.text(row["season_year"], row["sixes_per_match"] + 0.35, f"{row['sixes_per_match']:.1f}", ha="center", fontsize=8.5, fontweight="bold")
    ax2.set_title("Six-Hitting Intensity (Sixes per Match)")
    ax2.set_xlabel("IPL Season")
    ax2.set_ylabel("Average Sixes per Match")
    ax2.set_xticks(s["season_year"][::2])
    saved.append(_save_fig(out_dir, "01_season_scoring_and_boundaries_trend.png"))

    # -------------------------------------------------------------------------
    # 2. Top 15 Career Run Scorers
    # -------------------------------------------------------------------------
    top_bat = bat_career.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.8))
    bars = ax.barh(top_bat["player_name"], top_bat["runs"], color=PALETTE["primary"], alpha=0.9)
    for bar, (_, r) in zip(bars, top_bat.iterrows()):
        ax.text(
            bar.get_width() + 90,
            bar.get_y() + bar.get_height() / 2,
            f"{int(r['runs']):,}  (Avg {r['batting_average']:.1f} | SR {r['strike_rate']:.1f})",
            va="center",
            fontsize=8.5,
            color="#1E293B",
        )
    ax.set_xlim(0, top_bat["runs"].max() * 1.28)
    ax.set_title("Top 15 Career Run Scorers in IPL History (Regular Innings)")
    ax.set_xlabel("Total Runs")
    ax.set_ylabel("Batter")
    saved.append(_save_fig(out_dir, "02_top15_career_run_scorers.png"))

    # -------------------------------------------------------------------------
    # 3. Top 15 Career Wicket Takers
    # -------------------------------------------------------------------------
    top_bowl = bowl_career.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.8))
    bars = ax.barh(top_bowl["player_name"], top_bowl["wickets"], color=PALETTE["secondary"], alpha=0.9)
    for bar, (_, r) in zip(bars, top_bowl.iterrows()):
        ax.text(
            bar.get_width() + 2.5,
            bar.get_y() + bar.get_height() / 2,
            f"{int(r['wickets'])} wkts  (Econ {r['economy_rate']:.2f} | BBI {r['best_bowling_figures']})",
            va="center",
            fontsize=8.5,
            color="#1E293B",
        )
    ax.set_xlim(0, top_bowl["wickets"].max() * 1.32)
    ax.set_title("Top 15 Career Wicket Takers in IPL History (Regular Innings)")
    ax.set_xlabel("Total Wickets")
    ax.set_ylabel("Bowler")
    saved.append(_save_fig(out_dir, "03_top15_career_wicket_takers.png"))

    # -------------------------------------------------------------------------
    # 4. Batting Average vs Strike Rate Quadrant (Min 1,000 Runs)
    # -------------------------------------------------------------------------
    q_bat = bat_career.loc[(bat_career["runs"] >= 1000) & bat_career["batting_average"].notna()].copy()
    fig, ax = plt.subplots(figsize=(11.5, 7))
    sc = ax.scatter(
        q_bat["batting_average"],
        q_bat["strike_rate"],
        s=q_bat["runs"] / 18.0,
        c=q_bat["boundary_pct"],
        cmap="YlGn",
        alpha=0.82,
        edgecolors="#1E293B",
        linewidth=0.7,
    )
    plt.colorbar(sc, ax=ax, label="Boundary Run Share (%)")
    ax.axvline(q_bat["batting_average"].median(), linestyle="--", color=PALETTE["muted"], linewidth=1.2)
    ax.axhline(q_bat["strike_rate"].median(), linestyle="--", color=PALETTE["muted"], linewidth=1.2)

    annotate_bat = {
        "V Kohli": (10, -14),
        "AB de Villiers": (10, 8),
        "CH Gayle": (-58, 10),
        "DA Warner": (12, 5),
        "KL Rahul": (8, 4),
        "SA Yadav": (-55, -8),
        "AD Russell": (8, 5),
        "MS Dhoni": (-52, -10),
        "H Klaasen": (8, 5),
        "JC Buttler": (-60, -12),
        "YBK Jaiswal": (-18, 12),
        "N Pooran": (8, 5),
    }
    for _, r in q_bat.iterrows():
        if r["player_name"] in annotate_bat:
            dx, dy = annotate_bat[r["player_name"]]
            ax.annotate(
                r["player_name"],
                (r["batting_average"], r["strike_rate"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=8.2,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.6),
            )
    ax.set_title("Batting Average vs Strike Rate Quadrant (Qualified Batters >= 1,000 Runs)")
    ax.set_xlabel("Batting Average (Runs per Dismissal)")
    ax.set_ylabel("Strike Rate (Runs per 100 Balls)")
    saved.append(_save_fig(out_dir, "04_batting_avg_vs_strike_rate.png"))

    # -------------------------------------------------------------------------
    # 5. Bowling Economy Rate vs Strike Rate Quadrant (Min 50 Wickets)
    # -------------------------------------------------------------------------
    q_bowl = bowl_career.loc[(bowl_career["wickets"] >= 50) & bowl_career["bowling_strike_rate"].notna()].copy()
    fig, ax = plt.subplots(figsize=(11.5, 7))
    sc = ax.scatter(
        q_bowl["economy_rate"],
        q_bowl["bowling_strike_rate"],
        s=q_bowl["wickets"] * 1.8,
        c=q_bowl["bowling_average"],
        cmap="RdYlGn_r",
        alpha=0.85,
        edgecolors="#1E293B",
        linewidth=0.7,
    )
    plt.colorbar(sc, ax=ax, label="Bowling Average (Lower is Better)")
    ax.axvline(q_bowl["economy_rate"].median(), linestyle="--", color=PALETTE["muted"], linewidth=1.2)
    ax.axhline(q_bowl["bowling_strike_rate"].median(), linestyle="--", color=PALETTE["muted"], linewidth=1.2)

    annotate_bowl = {"JJ Bumrah", "SL Malinga", "SP Narine", "Rashid Khan", "YS Chahal", "B Kumar", "R Ashwin", "K Rabada", "TA Boult", "CV Varun", "Arshdeep Singh", "DJ Bravo"}
    for _, r in q_bowl.iterrows():
        if r["player_name"] in annotate_bowl:
            ax.annotate(
                r["player_name"],
                (r["economy_rate"], r["bowling_strike_rate"]),
                xytext=(5, 4),
                textcoords="offset points",
                fontsize=8.3,
                fontweight="bold",
            )
    ax.set_title("Bowling Economy vs Strike Rate Quadrant (Qualified Bowlers >= 50 Wickets)")
    ax.set_xlabel("Economy Rate (Runs Conceded per Over)")
    ax.set_ylabel("Bowling Strike Rate (Balls per Wicket)")
    saved.append(_save_fig(out_dir, "05_bowling_econ_vs_strike_rate.png"))

    # -------------------------------------------------------------------------
    # 6. Franchise Win Percentage & Run Rate
    # -------------------------------------------------------------------------
    tm1 = dim_matches[["match_id", "team_1", "winner", "eliminator", "outcome"]].rename(columns={"team_1": "team"})
    tm2 = dim_matches[["match_id", "team_2", "winner", "eliminator", "outcome"]].rename(columns={"team_2": "team"})
    tm = pd.concat([tm1, tm2], ignore_index=True)
    effective_winner = tm["winner"].fillna(tm["eliminator"])
    tm["is_win"] = (effective_winner == tm["team"]).fillna(False).astype(int)
    tm["is_valid"] = (tm["outcome"] != "no result").fillna(True).astype(int)
    t_agg = tm.groupby("team", as_index=False).agg(matches=("match_id", "count"), wins=("is_win", "sum"), valid=("is_valid", "sum"))
    t_agg["win_pct"] = np.round(t_agg["wins"] * 100.0 / t_agg["valid"], 2)
    t_agg = t_agg.loc[t_agg["matches"] >= 30].sort_values("win_pct", ascending=True)

    fig, ax = plt.subplots(figsize=(10.5, 6))
    bars = ax.barh(t_agg["team"], t_agg["win_pct"], color=PALETTE["teal"], alpha=0.9)
    for bar, (_, r) in zip(bars, t_agg.iterrows()):
        ax.text(bar.get_width() + 0.6, bar.get_y() + bar.get_height() / 2, f"{r['win_pct']:.1f}% ({int(r['wins'])}/{int(r['valid'])})", va="center", fontsize=8.8)
    ax.set_xlim(0, 72)
    ax.set_title("IPL Franchise Win Percentage (Canonicalized Franchises, >= 30 Matches)")
    ax.set_xlabel("Win Percentage (%)")
    ax.set_ylabel("Franchise")
    saved.append(_save_fig(out_dir, "06_franchise_win_rate_and_run_rate.png"))

    # -------------------------------------------------------------------------
    # 7. Phase Scoring & Economy Heatmaps (Powerplay / Middle / Death)
    # -------------------------------------------------------------------------
    top12_bat_phases = bat_features.sort_values("runs", ascending=False).head(12).set_index("player_name")[["powerplay_sr", "middle_sr", "death_sr"]]
    top12_bat_phases.columns = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]

    top12_bowl_phases = bowl_features.sort_values("wickets", ascending=False).head(12).set_index("player_name")[["powerplay_economy", "middle_economy", "death_economy"]]
    top12_bowl_phases.columns = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 6.2))
    sns.heatmap(top12_bat_phases, annot=True, fmt=".1f", cmap="YlGn", ax=ax1, cbar_kws={"label": "Strike Rate"})
    ax1.set_title("Top 12 Run Scorers: Phase Strike Rates")
    ax1.set_ylabel("")
    sns.heatmap(top12_bowl_phases, annot=True, fmt=".2f", cmap="RdYlGn_r", ax=ax2, cbar_kws={"label": "Economy Rate"})
    ax2.set_title("Top 12 Wicket Takers: Phase Economy Rates")
    ax2.set_ylabel("")
    saved.append(_save_fig(out_dir, "07_phase_scoring_and_economy_heatmap.png"))

    # -------------------------------------------------------------------------
    # 8. Batting Consistency Index vs Empirical Bayes Average
    # -------------------------------------------------------------------------
    cons_bat = bat_features.loc[bat_features["innings"] >= 30].copy()
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.scatter(
        cons_bat["consistency_index"],
        cons_bat["eb_batting_average"],
        s=cons_bat["runs"] / 20.0,
        color=PALETTE["primary"],
        alpha=0.72,
        edgecolors="#0F172A",
        linewidth=0.6,
    )
    cons_player_offsets = {
        "B Sai Sudharsan": (-40, 12),
        "KL Rahul": (10, 8),
        "Shubman Gill": (-72, 12),
        "V Kohli": (14, -12),
        "DA Warner": (-22, 14),
        "AB de Villiers": (10, -14),
        "H Klaasen": (-64, 6),
        "CH Gayle": (-60, -14),
    }
    top_cons = cons_bat.sort_values("eb_batting_average", ascending=False).head(8)
    for _, r in top_cons.iterrows():
        dx, dy = cons_player_offsets.get(r["player_name"], (10, 6))
        ax.annotate(
            r["player_name"],
            (r["consistency_index"], r["eb_batting_average"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.3,
            fontweight="bold",
            arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.6),
        )
    ax.set_title("Batting Consistency Index vs Empirical Bayes Batting Average (>= 30 Innings)")
    ax.set_xlabel("Consistency Index  [ 1 / (1 + CV of Innings Runs) ]")
    ax.set_ylabel("Empirical Bayes Shrunk Batting Average")
    saved.append(_save_fig(out_dir, "08_batting_consistency_vs_eb_average.png"))

    # -------------------------------------------------------------------------
    # 9. K-Means Cluster Selection Diagnostics (Elbow & Silhouette)
    # -------------------------------------------------------------------------
    bs = cluster_res["batting_sweep"]
    ws = cluster_res["bowling_sweep"]
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(13, 8.5))
    ax1.plot(bs.k_values, bs.inertias, marker="o", color=PALETTE["primary"], linewidth=2)
    ax1.set_title("Batting K-Means: Elbow Curve (Inertia)")
    ax1.set_xlabel("Number of Clusters (k)")
    ax1.set_ylabel("Inertia")

    ax2.plot(bs.k_values, bs.silhouette_scores, marker="s", color=PALETTE["accent"], linewidth=2)
    ax2.axvline(bs.selected_k, linestyle="--", color=PALETTE["highlight"], label=f"Selected k={bs.selected_k} (Sil={bs.selected_silhouette:.3f})")
    ax2.set_title("Batting K-Means: Silhouette Score Sweep")
    ax2.set_xlabel("Number of Clusters (k)")
    ax2.set_ylabel("Silhouette Score")
    ax2.legend()

    ax3.plot(ws.k_values, ws.inertias, marker="o", color=PALETTE["secondary"], linewidth=2)
    ax3.set_title("Bowling K-Means: Elbow Curve (Inertia)")
    ax3.set_xlabel("Number of Clusters (k)")
    ax3.set_ylabel("Inertia")

    ax4.plot(ws.k_values, ws.silhouette_scores, marker="s", color=PALETTE["teal"], linewidth=2)
    ax4.axvline(ws.selected_k, linestyle="--", color=PALETTE["highlight"], label=f"Selected k={ws.selected_k} (Sil={ws.selected_silhouette:.3f})")
    ax4.set_title("Bowling K-Means: Silhouette Score Sweep")
    ax4.set_xlabel("Number of Clusters (k)")
    ax4.set_ylabel("Silhouette Score")
    ax4.legend()
    saved.append(_save_fig(out_dir, "09_kmeans_silhouette_and_elbow.png"))

    # -------------------------------------------------------------------------
    # 10. Batting Clusters in 2D PCA Space
    # -------------------------------------------------------------------------
    bc = cluster_res["batting_clustered"]
    evr_b = bs.pca_explained_variance_ratio
    fig, ax = plt.subplots(figsize=(11.5, 7))
    for i, (lbl, grp) in enumerate(bc.groupby("cluster_label")):
        ax.scatter(grp["pca_1"], grp["pca_2"], s=grp["runs"] / 20.0 + 35, color=CLUSTER_PALETTE[i % len(CLUSTER_PALETTE)], label=f"{lbl} (n={len(grp)})", alpha=0.82, edgecolors="#1E293B", linewidth=0.6)
    bat_pca_offsets = {
        "V Kohli": (12, -12),
        "RG Sharma": (-62, 12),
        "S Dhawan": (14, 10),
        "DA Warner": (12, 4),
        "KL Rahul": (12, -8),
        "SK Raina": (-58, -10),
        "MS Dhoni": (10, -10),
        "AB de Villiers": (10, -14),
        "CH Gayle": (10, 6),
        "KD Karthik": (-65, -8),
        "RA Jadeja": (-60, 12),
        "KA Pollard": (-55, -14),
    }
    for _, r in bc.iterrows():
        if r["player_name"] in bat_pca_offsets:
            dx, dy = bat_pca_offsets[r["player_name"]]
            ax.annotate(
                r["player_name"],
                (r["pca_1"], r["pca_2"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=8.2,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.6),
            )
    ax.set_title("IPL Batting Archetype Clusters (PCA 2D Projection)")
    ax.set_xlabel(f"PCA Component 1 ({evr_b[0] * 100:.1f}% Variance)")
    ax.set_ylabel(f"PCA Component 2 ({evr_b[1] * 100:.1f}% Variance)")
    ax.legend(loc="best", fontsize=8.8)
    saved.append(_save_fig(out_dir, "10_batting_clusters_pca_2d.png"))

    # -------------------------------------------------------------------------
    # 11. Bowling Clusters in 2D PCA Space
    # -------------------------------------------------------------------------
    wc = cluster_res["bowling_clustered"]
    evr_w = ws.pca_explained_variance_ratio
    fig, ax = plt.subplots(figsize=(11.5, 7))
    for i, (lbl, grp) in enumerate(wc.groupby("cluster_label")):
        ax.scatter(grp["pca_1"], grp["pca_2"], s=grp["wickets"] * 1.7 + 35, color=CLUSTER_PALETTE[i % len(CLUSTER_PALETTE)], label=f"{lbl} (n={len(grp)})", alpha=0.82, edgecolors="#1E293B", linewidth=0.6)
    bowl_pca_offsets = {
        "YS Chahal": (-62, 10),
        "B Kumar": (-55, 8),
        "SP Narine": (-58, -12),
        "PP Chawla": (14, 8),
        "R Ashwin": (14, -6),
        "JJ Bumrah": (-58, -6),
        "DJ Bravo": (-50, 10),
        "RA Jadeja": (12, 4),
        "Rashid Khan": (12, -10),
        "SL Malinga": (-62, -10),
        "Sandeep Sharma": (10, 10),
        "HV Patel": (12, 12),
    }
    for _, r in wc.iterrows():
        if r["player_name"] in bowl_pca_offsets:
            dx, dy = bowl_pca_offsets[r["player_name"]]
            ax.annotate(
                r["player_name"],
                (r["pca_1"], r["pca_2"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=8.2,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.6),
            )
    ax.set_title("IPL Bowling Archetype Clusters (PCA 2D Projection)")
    ax.set_xlabel(f"PCA Component 1 ({evr_w[0] * 100:.1f}% Variance)")
    ax.set_ylabel(f"PCA Component 2 ({evr_w[1] * 100:.1f}% Variance)")
    ax.legend(loc="best", fontsize=8.8)
    saved.append(_save_fig(out_dir, "11_bowling_clusters_pca_2d.png"))

    # -------------------------------------------------------------------------
    # 12. Chronological Next-Season Strike Rate Forecast Benchmark (2025-2026 Test)
    # -------------------------------------------------------------------------
    tm_df = forecast_res["test_predictions_df"]
    t_metrics = forecast_res["test_metrics"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.5))
    ax1.scatter(tm_df["actual_next_sr"], tm_df["pred_persistence"], alpha=0.65, color=PALETTE["primary"], label=f"Persistence (MAE={t_metrics['persistence_baseline']['mae']:.2f})")
    ax1.scatter(tm_df["actual_next_sr"], tm_df["pred_ridge"], alpha=0.65, color=PALETTE["highlight"], marker="^", label=f"Ridge (MAE={t_metrics['ridge_regression']['mae']:.2f})")
    lims = [min(tm_df["actual_next_sr"].min(), 85), max(tm_df["actual_next_sr"].max(), 210)]
    ax1.plot(lims, lims, "--", color="#475569", linewidth=1.3, label="Ideal y = x")
    ax1.set_title("2025-2026 Test Split: Actual vs Predicted Strike Rate")
    ax1.set_xlabel("Actual Season t+1 Strike Rate")
    ax1.set_ylabel("Predicted Strike Rate")
    ax1.legend(fontsize=8.5)

    models_list = ["Persistence\nBaseline", "Ridge\nRegression", "Random Forest\nRegressor"]
    maes = [
        t_metrics["persistence_baseline"]["mae"],
        t_metrics["ridge_regression"]["mae"],
        t_metrics["random_forest"]["mae"],
    ]
    bars = ax2.bar(models_list, maes, color=[PALETTE["primary"], PALETTE["secondary"], PALETTE["slate"]], width=0.52)
    for b, m in zip(bars, maes):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.4, f"MAE: {m:.2f}", ha="center", fontweight="bold", fontsize=9.5)
    ax2.set_ylim(0, max(maes) * 1.2)
    ax2.set_title("Chronological Test MAE (Regime Shift & Variance Benchmark)")
    ax2.set_ylabel("Mean Absolute Error (Strike Rate Points)")
    saved.append(_save_fig(out_dir, "12_next_season_sr_forecast_benchmark.png"))

    return saved
