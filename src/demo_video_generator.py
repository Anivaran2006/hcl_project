"""60-second HD MP4 demonstration video generator using Pillow and FFmpeg."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.config import DATA_PROCESSED_DIR, MODELS_DIR, REPORTS_DIR, VISUALIZATIONS_DIR


WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION_SEC = 60
TOTAL_FRAMES = FPS * DURATION_SEC  # 1,800 frames = exact 60.00 seconds

FONT_DIR = Path(r"C:\Windows\Fonts")
FONT_BOLD = str(FONT_DIR / "segoeuib.ttf")
FONT_SEMI = str(FONT_DIR / "segoeuisl.ttf")
FONT_REG = str(FONT_DIR / "segoeui.ttf")
FONT_MONO = str(FONT_DIR / "consola.ttf")
FONT_MONO_B = str(FONT_DIR / "consolab.ttf")

EMERALD = (14, 90, 62)
INDIGO = (27, 54, 93)
GOLD = (217, 164, 65)
CRIMSON = (184, 58, 58)
TEAL = (31, 122, 140)
BG = (248, 250, 252)
WHITE = (255, 255, 255)
INK = (15, 23, 42)
MUTED = (71, 85, 105)
BORDER = (203, 213, 225)
DARK_TERM = (15, 23, 42)


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _draw_rounded_card(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], fill=WHITE, outline=BORDER, radius: int = 14, width: int = 2) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


_CHART_CACHE: dict[tuple[str, int, int], Image.Image] = {}


def _paste_chart(canvas: Image.Image, chart_path: Path, box: tuple[int, int, int, int], title: str | None = None) -> None:
    """Place a PNG visualization cleanly inside a framed white card preserving aspect ratio."""
    draw = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = box
    _draw_rounded_card(draw, box, fill=WHITE, outline=BORDER, radius=12, width=2)
    top_pad = 10
    if title:
        draw.text((x0 + 16, y0 + 10), title, font=_font(FONT_SEMI, 17), fill=INDIGO)
        top_pad = 38

    avail_w = (x1 - x0) - 20
    avail_h = (y1 - y0) - top_pad - 10
    cache_key = (str(chart_path), avail_w, avail_h)
    resized = _CHART_CACHE.get(cache_key)
    if resized is None:
        with Image.open(chart_path) as raw_img:
            img = raw_img.convert("RGB")
            scale = min(avail_w / img.width, avail_h / img.height)
            nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
            resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
        _CHART_CACHE[cache_key] = resized
    nw, nh = resized.size
    px = x0 + 10 + (avail_w - nw) // 2
    py = y0 + top_pad + (avail_h - nh) // 2
    canvas.paste(resized, (px, py))


def _apply_chrome(img: Image.Image, scene_tag: str, global_t: float) -> Image.Image:
    """Add persistent top header, bottom attribution bar, and timeline progress indicator."""
    draw = ImageDraw.Draw(img)
    # Top Bar
    draw.rectangle((0, 0, WIDTH, 54), fill=INDIGO)
    draw.rectangle((0, 50, WIDTH, 54), fill=GOLD)
    draw.text((28, 13), "HCL TRAINING PROJECT  |  PROJECT NO. 21: IPL PLAYER PERFORMANCE ANALYTICS", font=_font(FONT_BOLD, 17), fill=WHITE)
    tag_w = draw.textlength(scene_tag, font=_font(FONT_SEMI, 14))
    draw.rounded_rectangle((WIDTH - tag_w - 48, 12, WIDTH - 24, 40), radius=12, fill=EMERALD)
    draw.text((WIDTH - tag_w - 36, 16), scene_tag, font=_font(FONT_SEMI, 14), fill=WHITE)

    # Bottom Footer + Progress Bar
    draw.rectangle((0, HEIGHT - 44, WIDTH, HEIGHT), fill=(241, 245, 249))
    draw.line((0, HEIGHT - 44, WIDTH, HEIGHT - 44), fill=BORDER, width=1)
    draw.text(
        (28, HEIGHT - 33),
        "Anivaran Dubey | 2500321530027 | B.Tech CSE (AI & ML) | ABES Engineering College, Ghaziabad",
        font=_font(FONT_SEMI, 13.5),
        fill=MUTED,
    )
    elapsed_sec = int(min(60, math.floor(global_t * DURATION_SEC)))
    time_txt = f"0:{elapsed_sec:02d} / 1:00"
    tw = draw.textlength(time_txt, font=_font(FONT_MONO_B, 14))
    draw.text((WIDTH - tw - 28, HEIGHT - 33), time_txt, font=_font(FONT_MONO_B, 14), fill=INDIGO)

    # Progress bar along very bottom edge
    prog_w = int(WIDTH * max(0.0, min(1.0, global_t)))
    draw.rectangle((0, HEIGHT - 5, WIDTH, HEIGHT), fill=(226, 232, 240))
    if prog_w > 0:
        draw.rectangle((0, HEIGHT - 5, prog_w, HEIGHT), fill=EMERALD)
    return img


def _render_scene_1(local_t: float, quality: dict) -> Image.Image:
    """0:00 - 0:08: Hero Intro, Author Attribution & Animated Scale KPIs."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    # Hero Banner
    _draw_rounded_card(draw, (48, 80, WIDTH - 48, 370), fill=EMERALD, outline=EMERALD, radius=18, width=0)
    draw.rounded_rectangle((74, 102, 418, 134), radius=14, fill=GOLD)
    draw.text((90, 108), "HCL TRAINING PROJECT  |  PROJECT NO. 21", font=_font(FONT_BOLD, 14), fill=INK)

    draw.text((74, 152), "IPL Cricket Player Performance", font=_font(FONT_BOLD, 44), fill=WHITE)
    draw.text((74, 206), "Analytics & Machine Learning System", font=_font(FONT_BOLD, 44), fill=(209, 250, 229))

    draw.line((74, 266, WIDTH - 74, 266), fill=(52, 211, 153), width=2)
    draw.text((74, 280), "Anivaran Dubey  |  Roll No: 2500321530027  |  B.Tech CSE (AI & ML)", font=_font(FONT_BOLD, 19), fill=WHITE)
    draw.text((74, 308), "ABES Engineering College, Ghaziabad  |  HCL Training Project", font=_font(FONT_SEMI, 17), fill=(209, 250, 229))
    draw.text((74, 336), "GitHub: https://github.com/Anivaran2006/hcl_project.git", font=_font(FONT_MONO, 15.5), fill=(254, 243, 199))

    # Animated KPI Count-up Cards
    p = _ease_out(min(1.0, local_t * 1.45))
    kpis = [
        ("IPL SEASONS", f"{int(round(19 * p))}", "2008 - 2026 Editions", INDIGO),
        ("MATCHES", f"{int(round(quality['clean_matches_rows'] * p)):,}", "Ball-by-Ball Cricsheet", EMERALD),
        ("DELIVERIES", f"{int(round(quality['clean_deliveries_rows'] * p)):,}", "175 Super Overs Flagged", TEAL),
        ("PLAYERS", f"{int(round(quality['clean_players_count'] * p)):,}", "Canonical Registry IDs", CRIMSON),
    ]
    card_w = 278
    gap = 24
    start_x = 48
    for idx, (lbl, val, sub, accent) in enumerate(kpis):
        cx0 = start_x + idx * (card_w + gap)
        cx1 = cx0 + card_w
        _draw_rounded_card(draw, (cx0, 410, cx1, 610), fill=WHITE, outline=BORDER, radius=14, width=2)
        draw.rounded_rectangle((cx0, 410, cx1, 422), radius=4, fill=accent)
        draw.text((cx0 + 24, 442), lbl, font=_font(FONT_BOLD, 15), fill=MUTED)
        draw.text((cx0 + 24, 476), val, font=_font(FONT_BOLD, 48), fill=accent)
        draw.text((cx0 + 24, 558), sub, font=_font(FONT_REG, 16), fill=INK)
    return img


def _render_scene_2(local_t: float, quality: dict) -> Image.Image:
    """0:08 - 0:18: Star-Schema Architecture & Data Integrity Audit."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    draw.text((48, 72), "1. Star-Schema Architecture & Cricket Data Integrity", font=_font(FONT_BOLD, 28), fill=INDIGO)
    draw.text((48, 108), "Normalized relational model (Python + Oracle SQL) with zero fabricated values", font=_font(FONT_REG, 17), fill=MUTED)

    # Left Card: Star Schema Diagram
    _draw_rounded_card(draw, (48, 150, 620, 645), fill=WHITE, outline=BORDER, radius=14, width=2)
    draw.text((72, 168), "Normalized Relational Star Schema", font=_font(FONT_BOLD, 20), fill=EMERALD)

    dims = [
        ("DIM_PLAYERS (809)", "PK: player_id (8-char hex)", (76, 214, 326, 294), INDIGO),
        ("DIM_TEAMS (15)", "Canonical Franchises", (346, 214, 594, 294), INDIGO),
        ("DIM_VENUES (41)", "Canonical Stadiums", (76, 314, 326, 394), TEAL),
        ("DIM_MATCHES (1,243)", "Season, Toss, Winner, Stage", (346, 314, 594, 394), TEAL),
    ]
    for title, sub, box, col in dims:
        _draw_rounded_card(draw, box, fill=(248, 250, 252), outline=col, radius=10, width=2)
        draw.text((box[0] + 14, box[1] + 14), title, font=_font(FONT_BOLD, 15), fill=col)
        draw.text((box[0] + 14, box[1] + 42), sub, font=_font(FONT_REG, 13), fill=MUTED)

    facts = [
        ("FACT_MATCH_PLAYERS (27,909 rows)", "Playing XI + Impact Subs -> Exact Matches Played", (76, 428, 594, 514), EMERALD),
        ("FACT_DELIVERIES (295,732 rows)", "Ball-by-Ball Grain | FK to Players, Teams, Venues, Matches", (76, 534, 594, 620), CRIMSON),
    ]
    for title, sub, box, col in facts:
        _draw_rounded_card(draw, box, fill=col, outline=col, radius=10, width=0)
        draw.text((box[0] + 16, box[1] + 14), title, font=_font(FONT_BOLD, 16), fill=WHITE)
        draw.text((box[0] + 16, box[1] + 44), sub, font=_font(FONT_REG, 14), fill=(241, 245, 249))

    # Right Card: Staggered Audit Checklist
    _draw_rounded_card(draw, (648, 150, WIDTH - 48, 645), fill=WHITE, outline=BORDER, radius=14, width=2)
    draw.text((674, 168), "Automated Data Quality & Edge-Case Audit", font=_font(FONT_BOLD, 20), fill=INDIGO)

    items = [
        ("Super Overs Flagged", f"{quality['super_over_deliveries_flagged']} deliveries (innings > 2) excluded from career stats"),
        ("Non-Boundary Hits", f"{quality['non_boundary_deliveries']} all-run/overthrow 4s & 6s excluded from boundaries"),
        ("Retired Hurt vs Out", f"{quality['retired_hurt_events']} retired hurt (Not Out) vs {quality['retired_out_events']} retired out"),
        ("Non-Striker Dismissals", f"{quality['non_striker_dismissals']} events incl. 0-ball diamond ducks handled"),
        ("Player Alias Merge", f"{quality['player_name_aliases_consolidated']} split IDs unified (e.g. NA Saini / Navdeep Saini)"),
        ("Team Canonicalization", f"{quality['team_names_canonicalized']:,} tags mapped (19 raw -> 15 canonical teams)"),
        ("Venue Canonicalization", f"{quality['venue_names_canonicalized']:,} tags mapped (60 raw -> 41 canonical venues)"),
    ]
    for idx, (head, desc) in enumerate(items):
        threshold = idx * 0.11
        if local_t < threshold:
            continue
        iy = 216 + idx * 60
        draw.rounded_rectangle((674, iy, 698, iy + 24), radius=6, fill=EMERALD)
        draw.text((681, iy + 2), "OK", font=_font(FONT_BOLD, 11), fill=WHITE)
        draw.text((712, iy - 2), head, font=_font(FONT_BOLD, 15), fill=INK)
        draw.text((712, iy + 20), desc, font=_font(FONT_REG, 13.5), fill=MUTED)
    return img


def _render_scene_3(local_t: float) -> Image.Image:
    """0:18 - 0:28: Macro IPL Trends & Top Career Batters/Bowlers."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    if local_t < 0.48:
        draw.text((48, 70), "2. IPL Scoring Evolution Across 19 Seasons (2008-2026)", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "Impact Player era (2023+) accelerated run rate from 8.16 to 9.52 RPO (Welch p = 0.0020)", font=_font(FONT_REG, 17), fill=MUTED)
        _paste_chart(img, VISUALIZATIONS_DIR / "01_season_scoring_and_boundaries_trend.png", (48, 146, WIDTH - 48, 650))
    else:
        draw.text((48, 70), "3. All-Time Batting & Bowling Career Leaders", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "V Kohli leads runs (9,336); YS Chahal leads wickets (233); B Kumar & P Kumar lead maidens (14)", font=_font(FONT_REG, 17), fill=MUTED)
        _paste_chart(img, VISUALIZATIONS_DIR / "02_top15_career_run_scorers.png", (48, 146, 630, 650), "Top 15 Run Scorers")
        _paste_chart(img, VISUALIZATIONS_DIR / "03_top15_career_wicket_takers.png", (650, 146, WIDTH - 48, 650), "Top 15 Wicket Takers")
    return img


def _render_scene_4(local_t: float) -> Image.Image:
    """0:28 - 0:38: Performance Quadrants, Phase Heatmaps & Consistency."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    if local_t < 0.50:
        draw.text((48, 70), "4. Batting & Bowling Performance Quadrants", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "Balancing volume with efficiency: KL Rahul (Avg 46.15), AB de Villiers (SR 151.69), JJ Bumrah (5/10)", font=_font(FONT_REG, 17), fill=MUTED)
        _paste_chart(img, VISUALIZATIONS_DIR / "04_batting_avg_vs_strike_rate.png", (48, 146, 630, 650), "Batting Average vs Strike Rate (>= 1,000 Runs)")
        _paste_chart(img, VISUALIZATIONS_DIR / "05_bowling_econ_vs_strike_rate.png", (650, 146, WIDTH - 48, 650), "Bowling Economy vs Strike Rate (>= 50 Wickets)")
    else:
        draw.text((48, 70), "5. Match-Phase Specialization & Empirical Bayes Consistency", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "Powerplay / Middle / Death tactical splits and shrinkage-adjusted consistency rankings", font=_font(FONT_REG, 17), fill=MUTED)
        _paste_chart(img, VISUALIZATIONS_DIR / "07_phase_scoring_and_economy_heatmap.png", (48, 146, 650, 650), "Powerplay / Middle / Death Heatmaps")
        _paste_chart(img, VISUALIZATIONS_DIR / "08_batting_consistency_vs_eb_average.png", (670, 146, WIDTH - 48, 650), "Consistency vs Empirical Bayes Avg")
    return img


def _render_scene_5(local_t: float, ml_meta: dict) -> Image.Image:
    """0:38 - 0:49: ML Clustering, PCA 2D, Similarity & Honest Forecast."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    bc = ml_meta["batting_clustering"]
    wc = ml_meta["bowling_clustering"]

    if local_t < 0.52:
        draw.text((48, 70), "6. Machine Learning: K-Means Player Archetypes & PCA 2D Projection", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text(
            (48, 105),
            f"Batting k={bc['selected_k']} (Sil={bc['selected_silhouette']:.3f}) | Bowling k={wc['selected_k']} (Sil={wc['selected_silhouette']:.3f}, GMM ARI={wc['gmm_ari_at_k']:.3f}) | Bumrah<->Malinga Sim=0.9774",
            font=_font(FONT_REG, 16),
            fill=MUTED,
        )
        _paste_chart(img, VISUALIZATIONS_DIR / "10_batting_clusters_pca_2d.png", (48, 146, 630, 650), "Batting Archetypes (185 Qualified Batters)")
        _paste_chart(img, VISUALIZATIONS_DIR / "11_bowling_clusters_pca_2d.png", (650, 146, WIDTH - 48, 650), "Bowling Archetypes (209 Qualified Bowlers)")
    else:
        draw.text((48, 70), "7. Model Diagnostics & Honest Chronological Forecast Benchmark", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "Silhouette selection sweep (k=2..7) + 2025-2026 forecast revealing Impact Player regime shift", font=_font(FONT_REG, 16.5), fill=MUTED)
        _paste_chart(img, VISUALIZATIONS_DIR / "09_kmeans_silhouette_and_elbow.png", (48, 146, 630, 650), "Elbow & Silhouette Diagnostics")
        _paste_chart(img, VISUALIZATIONS_DIR / "12_next_season_sr_forecast_benchmark.png", (650, 146, WIDTH - 48, 650), "Chronological Test Benchmark (2025-2026)")
    return img


def _render_scene_6(local_t: float) -> Image.Image:
    """0:49 - 1:00: Oracle SQL Parity, Power BI 4-Page Blueprint, Pytest & Closing."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    if local_t < 0.68:
        draw.text((48, 70), "8. Oracle SQL Parity, Power BI Architecture & Automated Validation", font=_font(FONT_BOLD, 27), fill=INDIGO)
        draw.text((48, 105), "100% SQL-to-Python reconciliation across 741 batters & 576 bowlers; 9/9 pytest suite passing", font=_font(FONT_REG, 16.5), fill=MUTED)

        # Left: Simulated Terminal Window
        _draw_rounded_card(draw, (48, 148, 690, 645), fill=DARK_TERM, outline=(51, 65, 85), radius=14, width=2)
        draw.ellipse((68, 164, 80, 176), fill=(239, 68, 68))
        draw.ellipse((88, 164, 100, 176), fill=(245, 158, 11))
        draw.ellipse((108, 164, 120, 176), fill=(34, 197, 94))
        draw.text((136, 160), "Local Pipeline & Pytest Verification", font=_font(FONT_MONO_B, 13), fill=(148, 163, 184))

        lines = [
            ("$ python -m src.oracle_loader --dry-run", (56, 189, 248)),
            ("[DRY-RUN] dim_players: 809 | dim_matches: 1,243", (226, 232, 240)),
            ("[DRY-RUN] fact_deliveries: 295,732 rows ready", (226, 232, 240)),
            ("$ pytest -v", (56, 189, 248)),
            ("tests/test_cleaning.py ................... PASSED", (74, 222, 128)),
            ("tests/test_metrics.py (3 edge tests) ..... PASSED", (74, 222, 128)),
            ("tests/test_ml.py ......................... PASSED", (74, 222, 128)),
            ("tests/test_official_reconciliation.py .... PASSED", (74, 222, 128)),
            ("tests/test_sql_parity.py (741 bat/576 bwl) PASSED", (74, 222, 128)),
            ("================ 9 passed in 38.02s ==============", (250, 204, 21)),
        ]
        visible_count = max(1, int(len(lines) * min(1.0, local_t / 0.55)))
        for idx, (txt, col) in enumerate(lines[:visible_count]):
            draw.text((68, 206 + idx * 38), txt, font=_font(FONT_MONO, 14.5), fill=col)

        # Right: Power BI & Oracle Deliverables
        _draw_rounded_card(draw, (714, 148, WIDTH - 48, 386), fill=WHITE, outline=BORDER, radius=14, width=2)
        draw.text((738, 166), "Power BI 4-Page Blueprint", font=_font(FONT_BOLD, 19), fill=EMERALD)
        pbi_pages = [
            "Page 1: IPL Overview (KPIs, Season Trends, Leaders)",
            "Page 2: Batting Analysis (Avg vs SR, 4s/6s, Clusters)",
            "Page 3: Bowling Analysis (Econ, BBI, 4W/5W Hauls)",
            "Page 4: Player Comparison (Player A vs B Slicers)",
            "12 Star-Schema CSVs + DAX + Theme JSON + .pbip",
        ]
        for i, line in enumerate(pbi_pages):
            draw.text((738, 206 + i * 33), f"- {line}", font=_font(FONT_REG, 14.5), fill=INK)

        _draw_rounded_card(draw, (714, 408, WIDTH - 48, 645), fill=WHITE, outline=BORDER, radius=14, width=2)
        draw.text((738, 426), "Oracle SQL Implementation", font=_font(FONT_BOLD, 19), fill=INDIGO)
        sql_pts = [
            "01_schema_ddl.sql: 6 tables, PK/FK/CHECK & indexes",
            "02_views.sql: Batting/Bowling innings, career, season",
            "03_analytical_queries.sql: RANK, DENSE_RANK, Caps",
            "src/oracle_loader.py: Thin-mode oracledb bulk ETL",
            "Verified locally via SQLite parity (0 discrepancies)",
        ]
        for i, line in enumerate(sql_pts):
            draw.text((738, 466 + i * 33), f"- {line}", font=_font(FONT_REG, 14.5), fill=INK)
    else:
        # Final 3.5s Closing Attribution Card
        _draw_rounded_card(draw, (110, 96, WIDTH - 110, 626), fill=INDIGO, outline=INDIGO, radius=22, width=0)
        draw.rounded_rectangle((160, 128, 520, 164), radius=14, fill=GOLD)
        draw.text((176, 135), "HCL TRAINING PROJECT  |  PROJECT NO. 21", font=_font(FONT_BOLD, 15), fill=INK)
        draw.text((160, 186), "Thank You for Watching", font=_font(FONT_BOLD, 44), fill=WHITE)
        draw.text((160, 244), "IPL Cricket Player Performance Analytics System", font=_font(FONT_SEMI, 23), fill=(167, 243, 208))
        draw.line((160, 294, WIDTH - 160, 294), fill=(100, 116, 139), width=2)
        draw.text((160, 316), "Name: Anivaran Dubey   |   Roll No.: 2500321530027", font=_font(FONT_BOLD, 21), fill=WHITE)
        draw.text((160, 354), "Programme: B.Tech CSE (AI & ML)", font=_font(FONT_SEMI, 20), fill=(226, 232, 240))
        draw.text((160, 390), "College: ABES Engineering College, Ghaziabad", font=_font(FONT_SEMI, 20), fill=(226, 232, 240))
        draw.text((160, 438), "GitHub: https://github.com/Anivaran2006/hcl_project.git", font=_font(FONT_MONO_B, 17), fill=(254, 243, 199))
        draw.text((160, 474), "Drive Video: https://drive.google.com/file/d/1JFg9BUNl3x-l2KDhJb5DO06L4NjIPfNm/view", font=_font(FONT_MONO, 14.5), fill=(191, 219, 254))
        draw.text((160, 524), "Reproducible locally via:  python -m src.pipeline  |  pytest -v", font=_font(FONT_MONO, 15.5), fill=(203, 213, 225))
    return img


def generate_demo_video(output_path: Path = REPORTS_DIR / "IPL_Project_Demo_60s.mp4") -> Path:
    """Render an exact 60-second 1280x720@30fps MP4 demonstration video via Pillow + FFmpeg."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PROCESSED_DIR / "data_quality_summary.json", "r", encoding="utf-8") as f:
        quality = json.load(f)
    with open(MODELS_DIR / "ml_evaluation_summary.json", "r", encoding="utf-8") as f:
        ml_meta = json.load(f)

    # Scene segments in frames (sum = 1,800 frames = 60.0s)
    segments = [
        ("01 | OVERVIEW", 0, 240, lambda lt: _render_scene_1(lt, quality)),
        ("02 | DATA & SCHEMA", 240, 540, lambda lt: _render_scene_2(lt, quality)),
        ("03 | TRENDS & LEADERS", 540, 840, lambda lt: _render_scene_3(lt)),
        ("04 | METRICS & PHASES", 840, 1140, lambda lt: _render_scene_4(lt)),
        ("05 | ML & SIMILARITY", 1140, 1470, lambda lt: _render_scene_5(lt, ml_meta)),
        ("06 | SQL, BI & TESTS", 1470, 1800, lambda lt: _render_scene_6(lt)),
    ]

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-an",
        "-vcodec", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path),
    ]

    fade_frames = 10
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for frame_idx in range(TOTAL_FRAMES):
            global_t = frame_idx / (TOTAL_FRAMES - 1)
            seg_idx = next(i for i, (_, s, e, _) in enumerate(segments) if s <= frame_idx < e)
            tag, s_f, e_f, fn = segments[seg_idx]
            local_t = (frame_idx - s_f) / max(1, (e_f - s_f - 1))
            frame_img = fn(local_t)

            # Smooth crossfade across scene boundaries
            if seg_idx > 0 and (frame_idx - s_f) < fade_frames:
                alpha = (frame_idx - s_f) / fade_frames
                prev_img = segments[seg_idx - 1][3](1.0)
                frame_img = Image.blend(prev_img, frame_img, alpha)

            frame_img = _apply_chrome(frame_img, tag, global_t)
            proc.stdin.write(frame_img.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {rc}:\n{stderr}")
    finally:
        if proc.poll() is None:
            proc.kill()

    return output_path


if __name__ == "__main__":
    out = generate_demo_video()
    print(f"Demo video generated: {out}")
