"""Automated PDF analytical report generator using ReportLab."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.cleaning import DataQualityReport
from src.config import REPORTS_DIR, VISUALIZATIONS_DIR


def generate_pdf_report(
    quality: DataQualityReport,
    season_overview: pd.DataFrame,
    bat_career: pd.DataFrame,
    bowl_career: pd.DataFrame,
    ml_summary_path: Path,
    viz_dir: Path = VISUALIZATIONS_DIR,
    out_path: Path = REPORTS_DIR / "IPL_Player_Performance_Report.pdf",
) -> Path:
    """Compile executive summary, data quality metrics, top leaders, and charts into a clean PDF."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(ml_summary_path, "r", encoding="utf-8") as f:
        ml_meta = json.load(f)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontSize=22, textColor=colors.HexColor("#0E5A3E"), spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        "ReportSub", parent=styles["Normal"], fontSize=10.5, textColor=colors.HexColor("#486581"), spaceAfter=4
    )
    meta_style = ParagraphStyle(
        "ReportMeta", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1E293B"), spaceAfter=12
    )
    h2_style = ParagraphStyle(
        "SectionH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#1B365D"), spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=9.8, leading=13.5, textColor=colors.HexColor("#1E293B")
    )

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    story = []

    story.append(Paragraph("IPL CRICKET PLAYER PERFORMANCE ANALYTICS REPORT", title_style))
    story.append(Paragraph("HCL Training Project | Project No. 21: End-to-End Sports Analytics, SQL Parity & ML Segmentation (2008-2026)", subtitle_style))
    story.append(
        Paragraph(
            "<b>Name:</b> Anivaran Dubey &nbsp;|&nbsp; <b>Roll No:</b> 2500321530027 &nbsp;|&nbsp; "
            "<b>Program:</b> HCL Training Project<br/>"
            "<b>GitHub Repository:</b> <a href='https://github.com/Anivaran2006/hcl_project.git' color='#0E5A3E'>"
            "https://github.com/Anivaran2006/hcl_project.git</a>",
            meta_style,
        )
    )

    total_runs = int(season_overview["total_runs"].sum())
    total_wkts = int(season_overview["total_wickets"].sum())
    total_sixes = int(season_overview["sixes"].sum())
    seasons_cnt = len(season_overview)

    overview_rows = [
        ["Dataset Metric", "Verified Value"],
        ["IPL Seasons Covered", f"{seasons_cnt} editions (2008 - 2026)"],
        ["Matches Analyzed", f"{quality.clean_matches_rows:,} ball-by-ball matches"],
        ["Regular Innings Deliveries", f"{quality.clean_deliveries_rows - quality.super_over_deliveries_flagged:,} (plus {quality.super_over_deliveries_flagged} Super Over balls flagged)"],
        ["Canonical Players / Teams / Venues", f"{quality.clean_players_count} players | {quality.clean_teams_count} franchises | {quality.clean_venues_count} venues"],
        ["Total Runs & Wickets (Regular Innings)", f"{total_runs:,} runs | {total_wkts:,} bowler wickets | {total_sixes:,} sixes"],
        ["Aliases & Canonicalizations Fixed", f"{quality.player_name_aliases_consolidated} player aliases | {quality.team_names_canonicalized:,} team tags | {quality.venue_names_canonicalized:,} venue tags"],
    ]
    tbl = Table(overview_rows, colWidths=[2.8 * inch, 4.2 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0E5A3E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Cricket Metric Methodology & Data Integrity", h2_style))
    story.append(
        Paragraph(
            "All batting and bowling figures follow ICC/IPL scoring conventions: Super Over deliveries (innings &gt; 2) are flagged and "
            "excluded from career/season totals; batting balls faced exclude wides but include no-balls; retired hurt is treated as Not Out "
            "while retired out counts as a dismissal; bowler wickets exclude run-outs and retirements; bowler runs conceded equal "
            "runs off bat plus wides and no-balls (excluding byes/legbyes/penalties); maiden overs require &gt;=6 legal balls with 0 bowler-conceded runs. "
            "No missing values were fabricated.",
            body_style,
        )
    )

    # Top 5 Batters & Bowlers snapshot table
    story.append(Paragraph("2. All-Time Leaders Snapshot", h2_style))
    bat_rows = [["Rank", "Batter", "Mat", "Inn", "Runs", "HS", "Avg", "SR", "100s/50s"]]
    for i, r in bat_career.head(5).iterrows():
        bat_rows.append([str(i + 1), r["player_name"], str(r["matches"]), str(r["innings"]), f"{int(r['runs']):,}", r["highest_score_str"], f"{r['batting_average']:.2f}", f"{r['strike_rate']:.2f}", f"{int(r['centuries'])}/{int(r['half_centuries'])}"])
    t_bat = Table(bat_rows, colWidths=[0.45 * inch, 1.45 * inch, 0.55 * inch, 0.55 * inch, 0.75 * inch, 0.6 * inch, 0.65 * inch, 0.7 * inch, 0.8 * inch])
    t_bat.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("PADDING", (0, 0), (-1, -1), 4)]))
    story.append(t_bat)
    story.append(Spacer(1, 8))

    bowl_rows = [["Rank", "Bowler", "Mat", "Overs", "Wkts", "Mdn", "Avg", "Econ", "BBI"]]
    for i, r in bowl_career.head(5).iterrows():
        bowl_rows.append([str(i + 1), r["player_name"], str(r["matches"]), str(r["overs_display"]), str(int(r["wickets"])), str(int(r["maidens"])), f"{r['bowling_average']:.2f}", f"{r['economy_rate']:.2f}", r["best_bowling_figures"]])
    t_bowl = Table(bowl_rows, colWidths=[0.45 * inch, 1.45 * inch, 0.55 * inch, 0.75 * inch, 0.6 * inch, 0.55 * inch, 0.65 * inch, 0.7 * inch, 0.8 * inch])
    t_bowl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("PADDING", (0, 0), (-1, -1), 4)]))
    story.append(t_bowl)

    era = ml_meta["era_and_season_trends"]
    bc_meta = ml_meta["batting_clustering"]
    wc_meta = ml_meta["bowling_clustering"]
    story.append(Paragraph("3. Statistical & ML Findings", h2_style))
    story.append(
        Paragraph(
            f"- <b>Scoring Era Shift:</b> League run rate grew by +{era['run_rate_slope_per_year']:.4f} RPO/year (R^2={era['run_rate_r_squared']:.2f}, p={era['run_rate_p_value']:.2e}). "
            f"Average run rate jumped from {era['pre_impact_era_mean_rr']:.2f} (2008-2022) to {era['impact_era_mean_rr']:.2f} (Impact Player Era 2023-2026; Welch p={era['welch_p_value']:.4f}).<br/>"
            f"- <b>Unsupervised Segmentation:</b> K-Means (k={bc_meta['selected_k']} batting, Silhouette={bc_meta['selected_silhouette']:.3f}; "
            f"k={wc_meta['selected_k']} bowling, Silhouette={wc_meta['selected_silhouette']:.3f}, GMM ARI={wc_meta['gmm_ari_at_k']:.3f}) cleanly separates Openers, Middle/Death Finishers, and Elite Anchors, plus Pacers, Economical Spinners, and Part-Time Bowlers.",
            body_style,
        )
    )
    story.append(PageBreak())

    chart_captions = [
        ("01_season_scoring_and_boundaries_trend.png", "Figure 1: IPL Scoring Rate & Six-Hitting Intensity (2008-2026)"),
        ("02_top15_career_run_scorers.png", "Figure 2: Top 15 IPL Career Run Scorers"),
        ("03_top15_career_wicket_takers.png", "Figure 3: Top 15 IPL Career Wicket Takers"),
        ("04_batting_avg_vs_strike_rate.png", "Figure 4: Batting Average vs Strike Rate Quadrant (>= 1,000 Runs)"),
        ("05_bowling_econ_vs_strike_rate.png", "Figure 5: Bowling Economy vs Strike Rate Quadrant (>= 50 Wickets)"),
        ("06_franchise_win_rate_and_run_rate.png", "Figure 6: Franchise Win Percentage Across Canonical Teams"),
        ("07_phase_scoring_and_economy_heatmap.png", "Figure 7: Match-Phase Specialization Heatmap (Powerplay, Middle, Death)"),
        ("08_batting_consistency_vs_eb_average.png", "Figure 8: Consistency Index vs Empirical Bayes Batting Average"),
        ("09_kmeans_silhouette_and_elbow.png", "Figure 9: K-Means Elbow & Silhouette Diagnostics (k=2..7)"),
        ("10_batting_clusters_pca_2d.png", "Figure 10: Batting Archetype Clusters in PCA 2D Space"),
        ("11_bowling_clusters_pca_2d.png", "Figure 11: Bowling Archetype Clusters in PCA 2D Space"),
        ("12_next_season_sr_forecast_benchmark.png", "Figure 12: Chronological Next-Season Strike Rate Forecast Benchmark"),
    ]

    for idx, (fname, caption) in enumerate(chart_captions):
        img_path = viz_dir / fname
        if not img_path.exists():
            continue
        story.append(Paragraph(caption, h2_style))
        story.append(Image(str(img_path), width=6.9 * inch, height=3.85 * inch, kind="proportional"))
        story.append(Spacer(1, 6))
        if (idx + 1) % 2 == 0 and idx + 1 < len(chart_captions):
            story.append(PageBreak())

    doc.build(story)
    return out_path
