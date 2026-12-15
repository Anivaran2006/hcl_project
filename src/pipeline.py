"""Master end-to-end reproducible IPL analytics pipeline."""

from __future__ import annotations

import argparse

from src.cleaning import clean_and_build_star_schema, save_processed_tables
from src.config import MODELS_DIR, REPORTS_DIR, VISUALIZATIONS_DIR
from src.features import (
    build_batting_ml_features,
    build_bowling_ml_features,
    build_player_season_pairs_for_forecast,
)
from src.ingestion import load_raw_ipl_data
from src.metrics import (
    aggregate_batting_stats,
    aggregate_bowling_stats,
    compute_batting_innings,
    compute_bowling_innings,
    compute_season_overview,
)
from src.ml_analysis import (
    BATTING_CLUSTER_FEATURES,
    BOWLING_CLUSTER_FEATURES,
    analyze_era_and_season_trends,
    evaluate_next_season_sr_models,
    find_similar_players,
    fit_player_clustering_models,
    save_ml_evaluation_summary,
)
from src.powerbi_export import export_powerbi_tables
from src.report_generator import generate_pdf_report
from src.screenshots import generate_all_screenshots
from src.visualizations import generate_all_visualizations


def run_full_pipeline(with_live_tests: bool = False, with_video: bool = False) -> dict:
    """Execute ingestion, cleaning, metrics, ML models, Power BI CSV export, charts, and PDF report."""
    raw = load_raw_ipl_data()
    tables = clean_and_build_star_schema(raw)
    save_processed_tables(tables)

    bat_inn = compute_batting_innings(tables.fact_deliveries)
    bowl_inn = compute_bowling_innings(tables.fact_deliveries)
    bat_career = aggregate_batting_stats(bat_inn, ("player_id", "player_name"), tables.fact_match_players, tables.dim_matches)
    bowl_career = aggregate_bowling_stats(bowl_inn, ("player_id", "player_name"), tables.fact_match_players, tables.dim_matches)
    season_overview = compute_season_overview(tables.fact_deliveries, tables.dim_matches)

    bat_features = build_batting_ml_features(tables.fact_deliveries, tables.fact_match_players, tables.dim_matches)
    bowl_features = build_bowling_ml_features(tables.fact_deliveries, tables.fact_match_players, tables.dim_matches)

    cluster_res = fit_player_clustering_models(bat_features, bowl_features, models_dir=MODELS_DIR)
    sim_kohli = find_similar_players(cluster_res["batting_clustered"], "V Kohli", BATTING_CLUSTER_FEATURES)
    sim_bumrah = find_similar_players(cluster_res["bowling_clustered"], "JJ Bumrah", BOWLING_CLUSTER_FEATURES)
    era_trends = analyze_era_and_season_trends(season_overview)

    pairs_df = build_player_season_pairs_for_forecast(tables.fact_deliveries)
    forecast_res = evaluate_next_season_sr_models(pairs_df)

    ml_summary_path = MODELS_DIR / "ml_evaluation_summary.json"
    save_ml_evaluation_summary(cluster_res, era_trends, forecast_res, sim_kohli, sim_bumrah, output_path=ml_summary_path)

    pbi_files = export_powerbi_tables(tables, bat_features, bowl_features, cluster_res)
    charts = generate_all_visualizations(
        season_overview=season_overview,
        bat_career=bat_career,
        bowl_career=bowl_career,
        dim_matches=tables.dim_matches,
        fact_deliveries=tables.fact_deliveries,
        bat_features=bat_features,
        bowl_features=bowl_features,
        cluster_res=cluster_res,
        forecast_res=forecast_res,
        out_dir=VISUALIZATIONS_DIR,
    )
    generate_all_screenshots(run_live_tests=with_live_tests)
    pdf_path = generate_pdf_report(
        quality=tables.quality_report,
        season_overview=season_overview,
        bat_career=bat_career,
        bowl_career=bowl_career,
        ml_summary_path=ml_summary_path,
        viz_dir=VISUALIZATIONS_DIR,
        out_path=REPORTS_DIR / "IPL_Player_Performance_Report.pdf",
    )

    video_path = None
    if with_video:
        from src.demo_video_generator import generate_demo_video

        video_path = str(generate_demo_video())

    return {
        "quality_report": tables.quality_report,
        "pbi_files": len(pbi_files),
        "charts": len(charts),
        "pdf_path": str(pdf_path),
        "video_path": video_path,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run full IPL Player Performance Analytics pipeline.")
    parser.add_argument("--with-live-tests", action="store_true", help="Also run pytest to refresh terminal verification screenshot.")
    parser.add_argument("--with-video", action="store_true", help="Also re-render the 60s MP4 demo video.")
    args = parser.parse_args()
    summary = run_full_pipeline(with_live_tests=args.with_live_tests, with_video=args.with_video)
    print("Pipeline complete:", summary)
