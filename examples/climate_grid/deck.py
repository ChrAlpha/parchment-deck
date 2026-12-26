"""Cross-domain showcase #2: Grid-Scale Energy Storage Economics (English, 9 slides).

Exercises the remaining archetypes (`quadrant_matrix`, `funnel_flow`, `timeline_track`),
native charts (`waffle_ratio`, `horizontal_bars`, `line_chart`, `cluster_network`,
`proportional_venn`, `heatmap_matrix`), procedural art (`contour`, `voronoi`, `weave`),
and live raster figure harmonization + evidence framing (`harmonize_raster` + `evidence_frame`).
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from parchment_deck import Deck, Section, Slide, assets, charts, glyphs, layouts
from parchment_deck.theme import (
    BLUE,
    INK,
    INK2,
    ORANGE,
    PALE_BLUE,
    PALE_GREEN,
    PALE_ORANGE,
    PALE_YELLOW,
    Rect,
)

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data" / "grid_data.json").read_text(encoding="utf-8"))


def _synthetic_raw_dispatch_plot() -> Image.Image:
    """Create a synthetic bright-RGB white-background lab chart to demonstrate live raster harmonization."""
    w, h = 760, 420
    img = Image.new("RGB", (w, h), "#ffffff")
    draw = ImageDraw.Draw(img)
    # Axes in pure black
    draw.line([(60, 360), (720, 360)], fill="#000000", width=4)
    draw.line([(60, 40), (60, 360)], fill="#000000", width=4)
    # Harsh neon-cyan solar curve and harsh purple battery discharge curve
    solar = [(60 + i * 26, int(340 - 240 * max(0.0, 1 - ((i - 12) / 7.5) ** 2))) for i in range(26)]
    dispatch = [(60 + i * 26, int(230 - 110 * (1 if i in range(17, 23) else -0.6 if i in range(9, 15) else 0.0))) for i in range(26)]
    draw.line(solar, fill="#1ba4e6", width=7)
    draw.line(dispatch, fill="#874ba0", width=7)
    for x, y in dispatch[::3]:
        draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill="#f9c43f", outline="#000000", width=2)
    return img


def s01_cover(s: Slide) -> None:
    plate = assets.generate_plate("contour", seed="grid-cover", size=720)
    layouts.cover_split(
        s,
        name="GRID-SCALE\nSTORAGE",
        subtitle="Cost curves, interconnection bottlenecks, and dispatch value",
        occasion="Energy Policy Briefing · 2026",
        art=plate,
        catalog=("REPORT II", "ENERGY SYSTEMS", "STORAGE ECONOMICS"),
        credit="Cover plate: procedural contour artwork",
    )
    s.set_speech(
        "Welcome to this briefing on grid-scale energy storage economics. We examine where battery cost curves stand, why interconnection filters out most proposed capacity, and how multi-day storage changes portfolio value."
    )


def s02_opening(s: Slide) -> None:
    plate = assets.generate_plate("voronoi", seed="grid-open", size=720)

    def m_era(sl: Slide, r: Rect) -> None:
        for i in range(4):
            glyphs.battery(sl, r.x + 0.55 + i * 1.35, r.cy, 0.44, 0.72, level=0.25 + 0.22 * i, fill=PALE_ORANGE if i >= 2 else PALE_BLUE)

    def m_quad(sl: Slide, r: Rect) -> None:
        glyphs.scale_balance(sl, r.x + 1.0, r.cy, 1.35, 0.85, tilt=0.18)
        sl.arrow(r.x + 1.95, r.cy, r.x + 2.65, r.cy)
        glyphs.trend_up(sl, r.x + 3.45, r.cy, 1.15, 0.72)

    def m_funnel(sl: Slide, r: Rect) -> None:
        glyphs.funnel(sl, r.x + 1.0, r.y + 0.05, 1.25, r.h - 0.10, 18)
        sl.arrow(r.x + 1.95, r.cy, r.x + 2.65, r.cy)
        glyphs.state_mark(sl, r.x + 3.20, r.cy, 0.42, "verified")

    def m_data(sl: Slide, r: Rect) -> None:
        glyphs.node_graph(sl, r.x + 1.2, r.cy, 1.65, 0.85)
        glyphs.waveform(sl, r.x + 3.6, r.cy, 1.60, 0.78, peak=True)

    layouts.section_opening(
        s,
        part_label="BRIEFING MAP",
        title="Key Questions",
        topic="Economics & Grid Integration",
        art=plate,
        items=[
            ("Four eras of grid storage", m_era),
            ("Duration vs. capital cost matrix", m_quad),
            ("Interconnection screening funnel", m_funnel),
            ("Dispatch value & regional overlap", m_data),
        ],
        credit="Section medallion: procedural voronoi artwork",
    )
    s.set_speech(
        "Our analysis follows four threads: how storage evolved from pumped hydro to modular batteries, how duration maps onto capital structure, how queue screening filters capacity, and what dispatch data shows."
    )


def s03_timeline(s: Slide) -> None:
    plate = assets.generate_plate("weave", seed="storage-era", size=600)

    def left_panel(sl: Slide, r: Rect) -> None:
        bot = sl.picture(plate, r.x, r.y, r.w, label="era_plate")
        sl.text(r.x, bot + 0.18, r.w, "Modular Grid Assets", 19.0, INK, face="serif", align="center", lead=1.2)
        sl.text(r.x, bot + 0.54, r.w, "Utility storage shifted from bespoke civil dams to containerized packs.", 16.0, INK2, align="center", lead=1.3)

    layouts.timeline_track(
        s,
        left_render=left_panel,
        milestones=[
            ("1970s", "Pumped Hydro", "Site-limited\ncivil megaprojects", lambda sl, r: glyphs.database(sl, r.cx, r.cy, 0.72, 0.84, PALE_BLUE)),
            ("2014", "Grid Li-Ion", "Sub-second\nfrequency response", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.56, 0.84, 0.55, PALE_BLUE)),
            ("2022", "4-Hr LFP", "Daily solar\npeak shifting", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.56, 0.84, 0.82, PALE_ORANGE)),
            ("2026+", "Multi-Day", "Iron-air & thermal\nweather buffering", lambda sl, r: glyphs.globe(sl, r.cx, r.cy, 0.82, PALE_GREEN)),
        ],
        bottom_head="Duration tiers track distinct grid reliability roles",
        bottom_tiers=(
            ("Duration", ["< 1 hr", "2–4 hr", "8–12 hr", "100+ hr"]),
            ("Maturity", ["Mature", "Scale", "Pilot", "Early"]),
        ),
        bottom_notes=["4-hr LFP leads new additions", "Multi-day chemistries remain\nin early commercial rollout"],
        title="Utility storage evolved from civil projects to modular packs",
        lede="Each generation extended discharge duration while decoupling siting from geography.",
        crumbs=("Context", "Evolution"),
    )
    s.set_speech(
        "Over five decades, grid storage moved from geography-bound pumped hydro to containerized 4-hour LFP systems, and is now pushing into multi-day weather buffering."
    )


def s04_quadrant(s: Slide) -> None:
    layouts.quadrant_matrix(
        s,
        axes={"top": "Longer Duration", "bottom": "Shorter Duration", "left": "Lower\nCapEx", "right": "Higher\nCapEx"},
        quads=[
            (
                "Multi-Day / Low Cost",
                [
                    ("Iron-Air", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.50, 0.82, 0.90, PALE_ORANGE), False),
                    ("Thermal Brick", lambda sl, r: glyphs.chip(sl, r.cx, r.cy, 0.74, PALE_YELLOW), False),
                ],
            ),
            (
                "Seasonal / Civil Scale",
                [
                    ("Pumped Hydro", lambda sl, r: glyphs.database(sl, r.cx, r.cy, 0.68, 0.80, PALE_BLUE), True),
                    ("Green H2", lambda sl, r: glyphs.globe(sl, r.cx, r.cy, 0.76, PALE_BLUE), False),
                ],
            ),
            (
                "Daily Shifting Sweet Spot",
                [
                    ("4-Hr LFP", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.50, 0.82, 0.78, PALE_GREEN), True),
                    ("Sodium-Ion", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.50, 0.82, 0.68, PALE_ORANGE), False),
                ],
            ),
            (
                "Power-Dense Ancillary",
                [
                    ("Flywheel", lambda sl, r: glyphs.gear(sl, r.cx, r.cy, 0.76, PALE_BLUE), True),
                    ("Flow Battery", lambda sl, r: glyphs.server(sl, r.cx, r.cy, 0.72, 0.76, accent=BLUE), True),
                ],
            ),
        ],
        title="No single chemistry covers both daily peaks and multi-day lulls",
        lede="Checkmarks indicate technologies already operating at gigawatt commercial scale.",
        crumbs=("Landscape", "Duration Matrix"),
    )
    s.set_speech(
        "Mapping duration against capital intensity clarifies why portfolios diversify: 4-hour LFP owns daily solar shifting, while multi-day weather lulls require radically cheaper energy-capacity chemistries."
    )


def s05_funnel(s: Slide) -> None:
    layouts.funnel_flow(
        s,
        sources=[
            ("Solar + Storage", lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.42, 0.68, 0.75, PALE_YELLOW)),
            ("Standalone BESS", lambda sl, r: glyphs.server(sl, r.cx, r.cy, 0.66, 0.68, accent=ORANGE)),
            ("Wind Hybrids", lambda sl, r: glyphs.globe(sl, r.cx, r.cy, 0.68, PALE_BLUE)),
        ],
        stages=[
            ("1,040 GW", "Queue filings", lambda sl, r: glyphs.docs(sl, r.cx - 0.34, r.cy - 0.36, 0.58, 0.72, PALE_BLUE, 3), False),
            ("380 GW", "Feasibility pass", lambda sl, r: glyphs.funnel(sl, r.cx, r.y + 0.14, 1.05, r.h - 0.28, 22), False),
            ("145 GW", "Signed IA", lambda sl, r: glyphs.gate(sl, r.cx, r.cy + 0.04, PALE_ORANGE, 0.46), False),
            ("68 GW", "Financed", lambda sl, r: glyphs.team(sl, r.cx, r.cy, 0.80), True),
        ],
        output=("42 GW", "Commissioned", lambda sl, r: glyphs.state_mark(sl, r.cx, r.cy, 0.88, "verified")),
        group_spans=[(0, 3, "Grid Operator Screening"), (3, 4, "Capital Commit")],
        bottom_cards=[
            (
                "Cluster Studies",
                "Batching regional queue upgrades replaces serial study bottlenecks.",
                lambda sl, r: glyphs.node_graph(sl, r.cx, r.cy, 1.45, 0.96),
            ),
            (
                "Dynamic Ratings",
                "Grid-enhancing lines unlock headroom without waiting for new towers.",
                lambda sl, r: glyphs.waveform(sl, r.cx, r.cy, 1.55, 0.92, peak=True),
            ),
        ],
        title="Interconnection attrition shrinks 1,040 GW of filings to 42 GW built",
        lede="Queue engineering and upgrade cost allocation — not cell factories — now gate deployment speed.",
        crumbs=("Deployment", "Queue Funnel"),
    )
    s.set_speech(
        "Even with cheap battery cells, less than five percent of queued storage capacity reaches commercial operation. Cluster studies and dynamic line ratings target the widest bottleneck in the funnel."
    )


def s06_evidence_cost(s: Slide) -> None:
    harmonized = assets.harmonize_raster(_synthetic_raw_dispatch_plot(), remove_bg=True)
    layouts.split_compare(
        s,
        title="Harmonized dispatch profile and levelized storage cost",
        lede="Left: external white-background dispatch figure auto-harmonized to the parchment palette.",
        left_head="Net-Load Dispatch Curve (Harmonized)",
        right_head="Levelized Cost of Storage (USD / MWh)",
        left=lambda sl, r: assets.evidence_frame(
            sl,
            harmonized,
            r,
            border=False,
            top_labels=[("Midday Solar Charge", 0.48), ("Evening Peak", 0.82)],
            left_marks=[("Peak MW", 0.18), ("Zero", 0.82)],
            caption_text="Synthetic source figure recolored via `harmonize_raster`",
        ),
        right=lambda sl, r: charts.horizontal_bars(
            sl,
            r,
            DATA["lcos_usd_per_mwh"],
            max_value=260,
            value_fmt="${:.0f}",
        ),
        ratio=0.52,
        takeaway="4-hour LFP approaches pumped hydro on levelized cost without geographic constraints.",
        crumbs=("Economics", "Cost & Dispatch"),
        credit="Dispatch illustration: auto-harmonized from synthetic source chart",
    )
    s.set_speech(
        "On the left, a white-background dispatch curve was automatically recolored into our warm-parchment palette with transparent margins. On the right, 4-hour LFP now sits within twelve percent of pumped hydro."
    )


def s07_curves_network(s: Slide) -> None:
    layouts.split_compare(
        s,
        title="Pack costs keep falling while regional storage hubs interconnect",
        lede="Left: utility pack trajectory (USD/kWh). Right: inter-regional transmission clusters.",
        left=lambda sl, r: charts.line_chart(
            sl,
            r,
            DATA["pack_cost_years"],
            DATA["pack_cost_curves"],
            y_max=250,
            unit="",
            y_title="Utility Pack CapEx (USD / kWh)",
            annotate_series="LFP Utility Pack",
        ),
        right=lambda sl, r: charts.cluster_network(
            sl,
            r,
            [
                ("ERCOT", 18, ORANGE),
                ("CAISO", 20, BLUE),
                ("SPP", 14, PALE_ORANGE),
                ("MISO", 16, PALE_BLUE),
                ("PJM", 15, BLUE),
            ],
            [(0, 1, 5), (0, 2, 6), (2, 3, 5), (3, 4, 6), (1, 4, 3)],
        ),
        ratio=0.56,
        takeaway="Cheaper packs lower local peak cost, while inter-regional ties cut reserve requirements.",
        crumbs=("Economics", "Cost & Topology"),
    )
    s.set_speech(
        "Utility LFP pack prices continue sliding toward sixty dollars per kilowatt-hour by 2030. Pairing local battery clusters with cross-regional transmission links reduces how much backup each region must build alone."
    )


def s08_overlap_matrix(s: Slide) -> None:
    layouts.split_compare(
        s,
        title="Arbitrage and capacity value overlap across 63% of peak hours",
        lede="Right: pairwise correlation of surplus solar curtailment across five regional grids.",
        left=lambda sl, r: (
            charts.proportional_venn(
                sl,
                Rect(r.x, r.y, r.w, r.h * 0.62),
                DATA["curtailment_overlap_pct"],
                "Energy Arbitrage",
                "Peak Capacity",
                "Stacked Value",
                title="Revenue Stream Co-occurrence",
            ),
            charts.waffle_ratio(
                sl,
                Rect(r.x, r.y + r.h * 0.65, r.w, r.h * 0.35),
                DATA["curtailment_waffle"]["curtailed_hours"],
                DATA["curtailment_waffle"]["total_sample"],
                cols=25,
                highlight_label="37 / 200 high-solar intervals curtailed",
            ),
        ),
        right=lambda sl, r: charts.heatmap_matrix(
            sl,
            r,
            DATA["regional_corr_labels"],
            DATA["regional_corr_values"],
            title="Inter-Regional Curtailment Correlation",
            note="Values show rank correlation across hourly surplus events (1.00 = identical timing).",
        ),
        ratio=0.49,
        takeaway="Revenue stacking works best when local arbitrage and regional capacity auctions align.",
        crumbs=("Markets", "Value Stacking"),
    )
    s.set_speech(
        "In nearly two-thirds of peak intervals, arbitrage and capacity dispatch coincide. Meanwhile, regional curtailment correlations below 0.80 confirm that inter-regional transmission still provides real diversity value."
    )


def s09_summary(s: Slide) -> None:
    p1 = assets.generate_plate("contour", seed="grid-s1", size=400)
    p2 = assets.generate_plate("voronoi", seed="grid-s2", size=400)
    p3 = assets.generate_plate("bauhaus", seed="grid-s3", size=400)
    layouts.closing_summary(
        s,
        parts=[
            (
                "PART I",
                "Which chemistry wins?",
                "Portfolio by duration",
                "LFP for daily peaks; low-CapEx for multi-day",
                p1,
                lambda sl, r: glyphs.battery(sl, r.cx, r.cy, 0.72, 1.15, 0.82, PALE_GREEN),
            ),
            (
                "PART II",
                "What slows rollout?",
                "Queue & transmission",
                "Cluster studies unlock faster deployment",
                p2,
                lambda sl, r: glyphs.funnel(sl, r.cx, r.y + 0.14, 1.35, r.h - 0.28, 22),
            ),
            (
                "PART III",
                "Where is the return?",
                "Stacked grid services",
                "Pair arbitrage with firm peak capacity",
                p3,
                lambda sl, r: glyphs.trend_up(sl, r.cx, r.cy, 1.45, 1.05),
            ),
        ],
        title="Three takeaways for grid storage strategy",
        lede="Hardware cost is no longer the binding constraint — integration design is.",
        crumbs=("Summary",),
    )
    s.set_speech(
        "To summarize: match chemistry to duration, solve interconnection queues through cluster studies, and design projects for stacked energy and capacity value. Thank you."
    )


def build_deck() -> Deck:
    return Deck(
        [
            Section("Context & Landscape", [s01_cover, s02_opening, s03_timeline, s04_quadrant]),
            Section("Deployment & Economics", [s05_funnel, s06_evidence_cost, s07_curves_network]),
            Section("Markets & Summary", [s08_overlap_matrix, s09_summary]),
        ],
        stem="climate-grid.en",
        title="Grid-Scale Energy Storage Economics",
        brand="ENERGY BRIEF",
        lang="en",
    )
