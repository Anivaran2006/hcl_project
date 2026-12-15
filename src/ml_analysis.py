"""Machine learning & advanced statistical analytics for IPL player performance.

Includes:
1. Unsupervised K-Means clustering (+ GMM validation) with Silhouette / Davies-Bouldin /
   Calinski-Harabasz sweeps and PCA 2D projection for batting and bowling archetypes.
2. Cosine-similarity player scouting engine on standardized multi-dimensional profiles.
3. Statistical era trend & Impact Player era hypothesis tests (OLS + Welch t-test / Mann-Whitney U).
4. Chronological next-season batting strike rate benchmark comparing persistence baseline vs
   Ridge Regression vs regularized Random Forest with strict train-only scaling.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    silhouette_score,
)
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.mixture import GaussianMixture
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.config import MODELS_DIR


BATTING_CLUSTER_FEATURES = [
    "batting_average",
    "strike_rate",
    "boundary_pct",
    "dot_ball_pct",
    "consistency_index",
    "pp_ball_share_pct",
    "death_ball_share_pct",
]

BOWLING_CLUSTER_FEATURES = [
    "bowling_average",
    "economy_rate",
    "bowling_strike_rate",
    "dot_ball_pct",
    "economy_consistency_index",
    "pp_bowl_share_pct",
    "death_bowl_share_pct",
]


@dataclass
class ClusteringSweepResult:
    """Metrics collected across k=2..k_max for model selection."""

    k_values: list[int]
    inertias: list[float]
    silhouette_scores: list[float]
    davies_bouldin_scores: list[float]
    calinski_harabasz_scores: list[float]
    selected_k: int
    selected_silhouette: float
    gmm_ari_at_k: float
    pca_explained_variance_ratio: list[float]


def _evaluate_kmeans_sweep(
    X_scaled: np.ndarray,
    k_range: range = range(2, 8),
    random_state: int = 42,
) -> tuple[ClusteringSweepResult, KMeans, PCA]:
    """Evaluate K-Means across k_range and fit final KMeans + 2D PCA at best silhouette k."""
    ks, inertias, sils, dbs, chs = [], [], [], [], []
    models: dict[int, KMeans] = {}

    for k in k_range:
        km = KMeans(n_clusters=k, n_init=25, random_state=random_state)
        labels = km.fit_predict(X_scaled)
        ks.append(k)
        inertias.append(float(km.inertia_))
        sils.append(float(silhouette_score(X_scaled, labels)))
        dbs.append(float(davies_bouldin_score(X_scaled, labels)))
        chs.append(float(calinski_harabasz_score(X_scaled, labels)))
        models[k] = km

    # Choose optimal k maximizing silhouette among >=3 archetypes (avoid overly coarse k=2 unless dominant)
    candidate_indices = [i for i, k in enumerate(ks) if k >= 3]
    best_idx = max(candidate_indices, key=lambda i: sils[i]) if candidate_indices else int(np.argmax(sils))
    # If k=2 dramatically outperforms all k>=3 by >0.10 silhouette, honor silhouette rule; otherwise prefer k>=3
    overall_best_idx = int(np.argmax(sils))
    if sils[overall_best_idx] - sils[best_idx] > 0.10:
        best_idx = overall_best_idx

    best_k = ks[best_idx]
    best_model = models[best_k]

    gmm = GaussianMixture(n_components=best_k, covariance_type="full", n_init=10, random_state=random_state)
    gmm_labels = gmm.fit_predict(X_scaled)
    ari = float(adjusted_rand_score(best_model.labels_, gmm_labels))

    pca = PCA(n_components=2, random_state=random_state)
    pca.fit(X_scaled)

    sweep = ClusteringSweepResult(
        k_values=ks,
        inertias=inertias,
        silhouette_scores=sils,
        davies_bouldin_scores=dbs,
        calinski_harabasz_scores=chs,
        selected_k=best_k,
        selected_silhouette=sils[best_idx],
        gmm_ari_at_k=ari,
        pca_explained_variance_ratio=[float(v) for v in pca.explained_variance_ratio_],
    )
    return sweep, best_model, pca


def _label_batting_clusters(df_clustered: pd.DataFrame) -> dict[int, str]:
    """Assign interpretable cricket archetype labels from cluster centroid characteristics."""
    centroids = df_clustered.groupby("cluster_id")[BATTING_CLUSTER_FEATURES].mean()
    labels: dict[int, str] = {}
    used: set[str] = set()

    # Order clusters cleanly by scoring aggression & phase role
    for cid, row in centroids.iterrows():
        if row["batting_average"] >= centroids["batting_average"].quantile(0.65) and row["consistency_index"] >= centroids["consistency_index"].median():
            name = "Elite Run-Machines & High-Consistency Anchors"
        elif row["pp_ball_share_pct"] >= centroids["pp_ball_share_pct"].quantile(0.65) and row["strike_rate"] >= centroids["strike_rate"].median():
            name = "Aggressive Powerplay Openers"
        elif row["death_ball_share_pct"] >= centroids["death_ball_share_pct"].median():
            name = "Middle & Death Finishers / All-Rounders"
        else:
            name = "Balanced Middle-Order Strikers"

        if name in used:
            name = f"{name} (Tier {cid + 1})"
        used.add(name)
        labels[int(cid)] = name
    return labels


def _label_bowling_clusters(df_clustered: pd.DataFrame) -> dict[int, str]:
    """Assign interpretable bowling archetype labels from cluster centroid characteristics."""
    centroids = df_clustered.groupby("cluster_id")[BOWLING_CLUSTER_FEATURES].mean()
    labels: dict[int, str] = {}
    used: set[str] = set()

    for cid, row in centroids.iterrows():
        if row["bowling_strike_rate"] <= centroids["bowling_strike_rate"].median() and row["death_bowl_share_pct"] >= centroids["death_bowl_share_pct"].median():
            name = "Strike Death & Impact Bowlers"
        elif row["economy_rate"] <= centroids["economy_rate"].median() and row["dot_ball_pct"] >= centroids["dot_ball_pct"].median():
            name = "Economical Restrictors & Spinners"
        elif row["pp_bowl_share_pct"] >= centroids["pp_bowl_share_pct"].quantile(0.65):
            name = "Powerplay New-Ball Specialists"
        else:
            name = "High-Variance / Part-Time Options"

        if name in used:
            name = f"{name} (Tier {cid + 1})"
        used.add(name)
        labels[int(cid)] = name
    return labels


def fit_player_clustering_models(
    bat_features: pd.DataFrame,
    bowl_features: pd.DataFrame,
    models_dir: Path = MODELS_DIR,
) -> dict:
    """Fit batting & bowling K-Means clustering pipelines, PCA 2D projections, and save artifacts."""
    models_dir.mkdir(parents=True, exist_ok=True)

    # Batting Cohort
    bat_elig = bat_features.loc[bat_features["is_ml_eligible"]].copy()
    bat_elig = bat_elig.dropna(subset=BATTING_CLUSTER_FEATURES).reset_index(drop=True)
    bat_scaler = StandardScaler()
    X_bat = bat_scaler.fit_transform(bat_elig[BATTING_CLUSTER_FEATURES])
    bat_sweep, bat_km, bat_pca = _evaluate_kmeans_sweep(X_bat)
    bat_pca_coords = bat_pca.transform(X_bat)

    bat_elig["cluster_id"] = bat_km.labels_
    bat_elig["pca_1"] = np.round(bat_pca_coords[:, 0], 4)
    bat_elig["pca_2"] = np.round(bat_pca_coords[:, 1], 4)
    bat_label_map = _label_batting_clusters(bat_elig)
    bat_elig["cluster_label"] = bat_elig["cluster_id"].map(bat_label_map)

    # Bowling Cohort (require wickets > 0 so bowling average & strike rate are defined without imputation)
    bowl_elig = bowl_features.loc[bowl_features["is_ml_eligible"] & (bowl_features["wickets"] > 0)].copy()
    bowl_elig = bowl_elig.dropna(subset=BOWLING_CLUSTER_FEATURES).reset_index(drop=True)
    bowl_scaler = StandardScaler()
    X_bowl = bowl_scaler.fit_transform(bowl_elig[BOWLING_CLUSTER_FEATURES])
    bowl_sweep, bowl_km, bowl_pca = _evaluate_kmeans_sweep(X_bowl)
    bowl_pca_coords = bowl_pca.transform(X_bowl)

    bowl_elig["cluster_id"] = bowl_km.labels_
    bowl_elig["pca_1"] = np.round(bowl_pca_coords[:, 0], 4)
    bowl_elig["pca_2"] = np.round(bowl_pca_coords[:, 1], 4)
    bowl_label_map = _label_bowling_clusters(bowl_elig)
    bowl_elig["cluster_label"] = bowl_elig["cluster_id"].map(bowl_label_map)

    # Persist artifacts cleanly
    joblib.dump({"scaler": bat_scaler, "kmeans": bat_km, "pca": bat_pca, "features": BATTING_CLUSTER_FEATURES, "label_map": bat_label_map}, models_dir / "batting_clustering_pipeline.joblib")
    joblib.dump({"scaler": bowl_scaler, "kmeans": bowl_km, "pca": bowl_pca, "features": BOWLING_CLUSTER_FEATURES, "label_map": bowl_label_map}, models_dir / "bowling_clustering_pipeline.joblib")

    bat_summary = bat_elig.groupby(["cluster_id", "cluster_label"], as_index=False)[BATTING_CLUSTER_FEATURES + ["runs", "innings"]].agg(
        {**{c: "mean" for c in BATTING_CLUSTER_FEATURES}, "runs": "mean", "innings": "count"}
    ).rename(columns={"innings": "player_count"})
    bowl_summary = bowl_elig.groupby(["cluster_id", "cluster_label"], as_index=False)[BOWLING_CLUSTER_FEATURES + ["wickets", "innings_bowled"]].agg(
        {**{c: "mean" for c in BOWLING_CLUSTER_FEATURES}, "wickets": "mean", "innings_bowled": "count"}
    ).rename(columns={"innings_bowled": "player_count"})

    return {
        "batting_clustered": bat_elig,
        "bowling_clustered": bowl_elig,
        "batting_sweep": bat_sweep,
        "bowling_sweep": bowl_sweep,
        "batting_summary": bat_summary.round(2),
        "bowling_summary": bowl_summary.round(2),
        "batting_scaler": bat_scaler,
        "bowling_scaler": bowl_scaler,
    }


def find_similar_players(
    df_clustered: pd.DataFrame,
    player_name: str,
    feature_cols: Sequence[str],
    top_n: int = 5,
) -> pd.DataFrame:
    """Compute top-N cosine-similarity statistical peers for a given player."""
    matches = df_clustered.index[df_clustered["player_name"] == player_name].tolist()
    if not matches:
        raise ValueError(f"Player '{player_name}' not found in eligible clustering cohort.")
    idx = matches[0]

    scaler = StandardScaler()
    X = scaler.fit_transform(df_clustered[list(feature_cols)])
    sims = cosine_similarity(X[idx : idx + 1], X).ravel()

    out = df_clustered[["player_id", "player_name", "cluster_label"] + list(feature_cols)].copy()
    out["cosine_similarity"] = np.round(sims, 4)
    out = out.loc[out["player_name"] != player_name].sort_values("cosine_similarity", ascending=False).head(top_n)
    return out.reset_index(drop=True)


def analyze_era_and_season_trends(season_overview: pd.DataFrame) -> dict:
    """Perform statistical trend regression (2008-2026) and Impact Player era test (2023+)."""
    s = season_overview.sort_values("season_year").reset_index(drop=True)
    rr_reg = stats.linregress(s["season_year"], s["run_rate"])
    six_reg = stats.linregress(s["season_year"], s["sixes_per_match"])

    pre_ip = s.loc[s["season_year"] <= 2022, "run_rate"]
    post_ip = s.loc[s["season_year"] >= 2023, "run_rate"]
    t_stat, p_val_t = stats.ttest_ind(post_ip, pre_ip, equal_var=False)
    u_stat, p_val_u = stats.mannwhitneyu(post_ip, pre_ip, alternative="greater")

    return {
        "run_rate_slope_per_year": round(float(rr_reg.slope), 4),
        "run_rate_r_squared": round(float(rr_reg.rvalue ** 2), 4),
        "run_rate_p_value": float(rr_reg.pvalue),
        "sixes_per_match_slope": round(float(six_reg.slope), 4),
        "sixes_per_match_r_squared": round(float(six_reg.rvalue ** 2), 4),
        "pre_impact_era_mean_rr": round(float(pre_ip.mean()), 3),
        "impact_era_mean_rr": round(float(post_ip.mean()), 3),
        "welch_t_stat": round(float(t_stat), 4),
        "welch_p_value": float(p_val_t),
        "mann_whitney_p_value": float(p_val_u),
    }


def evaluate_next_season_sr_models(
    pairs_df: pd.DataFrame,
    random_state: int = 42,
) -> dict:
    """Chronological ML benchmark predicting next-season batting strike rate.

    Strict featurization ordering:
    - Train: next_season_year <= 2022
    - Val:   2023 <= next_season_year <= 2024
    - Test:  next_season_year >= 2025
    StandardScaler is fit strictly on Train only.
    """
    feature_cols = [
        "runs",
        "balls_faced",
        "batting_average",
        "strike_rate",
        "boundary_pct",
        "dot_ball_pct",
        "innings",
    ]
    df = pairs_df.dropna(subset=feature_cols + ["target_next_sr"]).copy()
    train = df.loc[df["next_season_year"] <= 2022].copy()
    val = df.loc[(df["next_season_year"] >= 2023) & (df["next_season_year"] <= 2024)].copy()
    test = df.loc[df["next_season_year"] >= 2025].copy()

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train[feature_cols])
    X_val = scaler.transform(val[feature_cols])
    X_test = scaler.transform(test[feature_cols])

    y_train = train["target_next_sr"].to_numpy()
    y_val = val["target_next_sr"].to_numpy()
    y_test = test["target_next_sr"].to_numpy()

    def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
        return {
            "mae": round(float(mean_absolute_error(y_true, y_pred)), 3),
            "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 3),
            "r2": round(float(r2_score(y_true, y_pred)), 4),
        }

    # Model 1: Persistence Baseline (next_sr = current_sr)
    base_val_pred = val["strike_rate"].to_numpy()
    base_test_pred = test["strike_rate"].to_numpy()

    # Model 2: Ridge Regression (tune alpha on validation split)
    best_alpha = 10.0
    best_val_mae = float("inf")
    for alpha in [1.0, 10.0, 50.0, 100.0, 200.0]:
        ridge_cand = Ridge(alpha=alpha, random_state=random_state).fit(X_train, y_train)
        v_mae = mean_absolute_error(y_val, ridge_cand.predict(X_val))
        if v_mae < best_val_mae:
            best_val_mae = v_mae
            best_alpha = alpha

    ridge = Ridge(alpha=best_alpha, random_state=random_state).fit(X_train, y_train)
    ridge_val_pred = ridge.predict(X_val)
    ridge_test_pred = ridge.predict(X_test)

    # Model 3: Regularized Random Forest
    rf = RandomForestRegressor(n_estimators=200, max_depth=4, min_samples_leaf=8, random_state=random_state)
    rf.fit(X_train, y_train)
    rf_val_pred = rf.predict(X_val)
    rf_test_pred = rf.predict(X_test)

    # 95% Bootstrap CI for Ridge vs Persistence Test MAE
    rng = np.random.default_rng(random_state)
    boot_ridge_mae, boot_base_mae = [], []
    n_test = len(y_test)
    for _ in range(500):
        idx = rng.integers(0, n_test, size=n_test)
        boot_ridge_mae.append(mean_absolute_error(y_test[idx], ridge_test_pred[idx]))
        boot_base_mae.append(mean_absolute_error(y_test[idx], base_test_pred[idx]))

    return {
        "split_sizes": {"train": len(train), "validation": len(val), "test": len(test)},
        "selected_ridge_alpha": best_alpha,
        "validation_metrics": {
            "persistence_baseline": _metrics(y_val, base_val_pred),
            "ridge_regression": _metrics(y_val, ridge_val_pred),
            "random_forest": _metrics(y_val, rf_val_pred),
        },
        "test_metrics": {
            "persistence_baseline": _metrics(y_test, base_test_pred),
            "ridge_regression": _metrics(y_test, ridge_test_pred),
            "random_forest": _metrics(y_test, rf_test_pred),
        },
        "test_mae_95_ci": {
            "persistence_baseline": [round(float(np.percentile(boot_base_mae, 2.5)), 3), round(float(np.percentile(boot_base_mae, 97.5)), 3)],
            "ridge_regression": [round(float(np.percentile(boot_ridge_mae, 2.5)), 3), round(float(np.percentile(boot_ridge_mae, 97.5)), 3)],
        },
        "test_predictions_df": pd.DataFrame(
            {
                "player_name": test["player_name"].values,
                "season_t": test["season_year"].values,
                "next_season": test["next_season_year"].values,
                "actual_next_sr": y_test,
                "pred_persistence": np.round(base_test_pred, 2),
                "pred_ridge": np.round(ridge_test_pred, 2),
                "pred_rf": np.round(rf_test_pred, 2),
            }
        ),
    }


def save_ml_evaluation_summary(
    cluster_res: dict,
    era_trends: dict,
    forecast_res: dict,
    sim_kohli: pd.DataFrame,
    sim_bumrah: pd.DataFrame,
    output_path: Path = MODELS_DIR / "ml_evaluation_summary.json",
) -> None:
    """Persist structured ML metrics, cluster summaries, and statistical tests as JSON."""
    payload = {
        "batting_clustering": asdict(cluster_res["batting_sweep"]),
        "bowling_clustering": asdict(cluster_res["bowling_sweep"]),
        "batting_cluster_centroids": cluster_res["batting_summary"].to_dict(orient="records"),
        "bowling_cluster_centroids": cluster_res["bowling_summary"].to_dict(orient="records"),
        "era_and_season_trends": era_trends,
        "next_season_sr_forecast": {
            k: v for k, v in forecast_res.items() if k != "test_predictions_df"
        },
        "similarity_examples": {
            "V_Kohli_top5": sim_kohli[["player_name", "cluster_label", "cosine_similarity", "batting_average", "strike_rate"]].to_dict(orient="records"),
            "JJ_Bumrah_top5": sim_bumrah[["player_name", "cluster_label", "cosine_similarity", "bowling_average", "economy_rate"]].to_dict(orient="records"),
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
