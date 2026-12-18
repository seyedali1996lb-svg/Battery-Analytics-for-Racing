"""
2026 Season-Wide 24-Circuit Energy Trap Index.

Runs all 24 circuits on the 2026 F1 calendar through the forward longitudinal
lap & electro-thermal simulator under cached OpenF1 session conditions (with
documented fallback where offline) to:
  1. Rank all 24 circuits by pure braking-regen supply (MJ/lap) and regen-to-demand
     coverage (%), identifying harvesting traps vs. regen-rich layouts.
  2. Measure where a 4.0 MJ pack hits 0.00 MJ under naive FIA Art. 5.4.8 deployment
     and how much lap time straightaway downcharging recovers.
  3. Sweep minimum braking-regen supply / deployment derating on a representative
     harvesting trap vs. balanced circuit to quantify the break-even threshold
     where the pack avoids hitting 0.00 MJ before the chequered flag.

Outputs:
  - output/season_2026_energy_index.json
  - output/season_2026_energy_trap_index.png
"""

from __future__ import annotations

import json
import os
import sys
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from physics.constants import ES_USABLE_CAPACITY_MJ
from render.editorial_style import (
    EDITORIAL_PALETTE,
    PROVENANCE_STYLES,
    add_editorial_footer,
    add_editorial_header,
    create_editorial_figure,
    plot_breakeven_curve,
    save_editorial_figure,
    style_editorial_axes,
)
from simulation.energy_strategy import StrategyMode, StrategyParameters
from simulation.lap_sim import LapSimulator
from simulation.session_data import get_session_context
from tracks.calendar import list_available_tracks, load_circuit


# Short, clean display labels for the 24 circuits
SHORT_LABELS: Dict[str, str] = {
    "bahrain": "Bahrain",
    "jeddah": "Jeddah",
    "melbourne": "Melbourne",
    "suzuka": "Suzuka",
    "shanghai": "Shanghai",
    "miami": "Miami",
    "imola": "Imola",
    "monaco": "Monaco",
    "montreal": "Montreal",
    "barcelona": "Barcelona",
    "redbullring": "Austria",
    "silverstone": "Silverstone",
    "hungaroring": "Hungary",
    "spa": "Spa",
    "zandvoort": "Zandvoort",
    "monza": "Monza",
    "baku": "Baku",
    "singapore": "Singapore",
    "cota": "Austin (COTA)",
    "mexico": "Mexico City",
    "interlagos": "Interlagos",
    "lasvegas": "Las Vegas",
    "lusail": "Qatar (Lusail)",
    "yasmarina": "Abu Dhabi",
}

ASSUMED_FUEL_KG = 50.0
ASSUMED_ENTRY_SOC_MJ = ES_USABLE_CAPACITY_MJ  # 4.00 MJ full usable window


def run_24_circuit_audit(step_m: float = 4.0) -> Dict:
    """Simulate all 24 circuits under Unconstrained, Naive Boost, and Downcharging."""
    tracks = list_available_tracks()
    rows: List[Dict] = []
    openf1_cached_count = 0

    for meta in tracks:
        key = meta["key"]
        circuit = load_circuit(key, step_m=step_m)
        ctx = get_session_context(key, "quali")
        # Override to standardized mid-race fuel assumption so all 24 tracks are comparable
        ctx.fuel_load_kg = ASSUMED_FUEL_KG
        prov = str(getattr(ctx, "provenance_source", "")).lower()
        providers = [str(p).lower() for p in getattr(ctx, "providers_used", [])]
        if "openf1" in prov or any("openf1" in p for p in providers):
            openf1_cached_count += 1

        # 1. Unconstrained demand baseline (no battery floor, Art 5.4.8 taper active)
        sim_unc = LapSimulator()
        res_unc = sim_unc.run_simulation(
            circuit,
            strategy_mode=StrategyMode.UNCONSTRAINED,
            session_context=ctx,
            initial_battery_energy_mj=ASSUMED_ENTRY_SOC_MJ,
        )

        # 2. Naive Boost (4.0 MJ limit, pure braking regen only)
        sim_naive = LapSimulator()
        res_naive = sim_naive.run_simulation(
            circuit,
            strategy_mode=StrategyMode.NAIVE_BOOST,
            session_context=ctx,
            initial_battery_energy_mj=ASSUMED_ENTRY_SOC_MJ,
        )

        # 3. Straightaway Downcharging (super-clipping)
        sim_dc = LapSimulator()
        res_dc = sim_dc.run_simulation(
            circuit,
            strategy_mode=StrategyMode.DOWNCHARGING,
            session_context=ctx,
            initial_battery_energy_mj=ASSUMED_ENTRY_SOC_MJ,
        )

        df_n = res_naive.telemetry_df
        empty_rows = df_n[df_n["battery_energy_mj"] <= 0.005]
        if len(empty_rows) > 0:
            empty_m = float(empty_rows["distance_m"].iloc[0])
            empty_pct = 100.0 * empty_m / float(circuit.total_length_m)
            hits_empty = True
        else:
            empty_m = float(circuit.total_length_m)
            empty_pct = 100.0
            hits_empty = False

        # Share of lap distance spent at 0.00 MJ (battery starved)
        starved_pct = 100.0 * float((df_n["battery_energy_mj"] <= 0.005).mean())

        e_demand = float(res_unc.total_energy_deployed_mj)
        e_regen = float(res_naive.total_energy_harvested_mj)
        coverage_pct = (100.0 * e_regen / e_demand) if e_demand > 0 else 0.0

        rows.append(
            {
                "round": int(meta["round"]),
                "key": key,
                "label": SHORT_LABELS.get(key, meta["name"]),
                "category": meta["category"],
                "length_m": round(float(circuit.total_length_m), 1),
                "air_density_kg_m3": round(float(ctx.air_density_kg_m3), 4),
                "session_source": getattr(ctx, "provenance_source", "calibrated"),
                "demand_mj": round(e_demand, 2),
                "braking_regen_mj": round(e_regen, 2),
                "coverage_pct": round(coverage_pct, 1),
                "naive_lap_s": round(float(res_naive.lap_time_s), 3),
                "unconstrained_lap_s": round(float(res_unc.lap_time_s), 3),
                "downcharging_lap_s": round(float(res_dc.lap_time_s), 3),
                "naive_penalty_s": round(float(res_naive.lap_time_s - res_unc.lap_time_s), 3),
                "downcharging_gain_vs_naive_s": round(float(res_naive.lap_time_s - res_dc.lap_time_s), 3),
                "downcharging_harvest_mj": round(float(res_dc.total_energy_harvested_mj), 2),
                "naive_end_soc_mj": round(float(res_naive.final_battery_energy_mj), 2),
                "hits_empty": hits_empty,
                "empty_at_m": round(empty_m, 0),
                "empty_at_pct": round(empty_pct, 1),
                "starved_lap_pct": round(starved_pct, 1),
                "naive_vmax_kmh": round(float(res_naive.top_speed_kmh), 1),
                "downcharging_vmax_kmh": round(float(res_dc.top_speed_kmh), 1),
            }
        )

    # Sort from worst harvesting trap (lowest braking regen coverage) to most regen-rich
    rows.sort(key=lambda r: (r["coverage_pct"], r["braking_regen_mj"]))

    # Break-even sensitivity sweep on the #1 worst harvesting trap:
    # Sweep MGU-K deployment derating factor (0.20 to 1.00 of 350 kW) to find
    # the exact break-even power cap where minimum battery SoC stays >= 0.00 MJ
    # across the full lap without straightaway downcharging.
    worst_key = rows[0]["key"]
    worst_label = rows[0]["label"]
    worst_circuit = load_circuit(worst_key, step_m=step_m)
    worst_ctx = get_session_context(worst_key, "quali")
    worst_ctx.fuel_load_kg = ASSUMED_FUEL_KG

    derate_grid = np.linspace(0.20, 1.00, 17)
    sweep_kw: List[float] = []
    sweep_min_soc_mj: List[float] = []
    sweep_lap_s: List[float] = []

    for factor in derate_grid:
        sim = LapSimulator()
        cfg = StrategyParameters(
            mode=StrategyMode.NAIVE_BOOST,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=False,
            lift_and_coast_distance_m=0.0,
            high_speed_clip_kmh=355.0,
            derating_factor=float(factor),
        )
        res = sim.run_simulation(
            worst_circuit,
            strategy_mode=StrategyMode.NAIVE_BOOST,
            custom_strategy_params=cfg,
            session_context=worst_ctx,
            initial_battery_energy_mj=ASSUMED_ENTRY_SOC_MJ,
        )
        # Signed energy margin relative to hitting empty:
        # Compute unconstrained net deficit for that derating factor so the curve crosses 0 smoothly
        sim_u = LapSimulator()
        cfg_u = StrategyParameters(
            mode=StrategyMode.UNCONSTRAINED,
            enforce_battery_limit=False,
            manual_override=False,
            enable_downcharging=False,
            lift_and_coast_distance_m=0.0,
            high_speed_clip_kmh=355.0,
            derating_factor=float(factor),
        )
        res_u = sim_u.run_simulation(
            worst_circuit,
            strategy_mode=StrategyMode.UNCONSTRAINED,
            custom_strategy_params=cfg_u,
            session_context=worst_ctx,
            initial_battery_energy_mj=ASSUMED_ENTRY_SOC_MJ,
        )
        # Battery margin = Starting 4.0 MJ + Braking Regen - Electrical Demand
        # Positive => pack survives full lap; Negative => pack empties before finish
        margin_mj = ASSUMED_ENTRY_SOC_MJ + float(res_u.total_energy_harvested_mj) - float(res_u.total_energy_deployed_mj)
        sweep_kw.append(round(350.0 * float(factor), 1))
        sweep_min_soc_mj.append(round(margin_mj, 3))
        sweep_lap_s.append(round(float(res.lap_time_s), 3))

    return {
        "assumptions": {
            "fuel_load_kg": ASSUMED_FUEL_KG,
            "entry_soc_mj": ASSUMED_ENTRY_SOC_MJ,
            "taper_curve_kmh": "290-355",
            "openf1_sessions_used": openf1_cached_count,
            "n_circuits": len(rows),
        },
        "circuits_ranked": rows,
        "breakeven_sweep": {
            "circuit_key": worst_key,
            "circuit_label": worst_label,
            "mguk_cap_kw": sweep_kw,
            "end_lap_margin_mj": sweep_min_soc_mj,
            "lap_time_s": sweep_lap_s,
        },
    }


def render_energy_trap_figure(
    audit: Dict,
    output_path: str = "output/season_2026_energy_trap_index.png",
) -> Optional[float]:
    """Render the 2-panel light-mode editorial 24-circuit Energy Trap Index figure."""
    rows = audit["circuits_ranked"]
    sweep = audit["breakeven_sweep"]

    fig, axes = create_editorial_figure(
        nrows=1,
        ncols=2,
        figsize=(14.5, 8.8),
        width_ratios=[1.35, 1.0],
        grid_axis="x",
    )

    worst = rows[0]
    best = rows[-1]
    n_empty = sum(1 for r in rows if r["hits_empty"])

    add_editorial_header(
        fig,
        kicker="2026 Season Audit  /  All 24 Circuits",
        title="The 2026 F1 Energy Trap Index: Braking Regen Supply vs. Electrical Demand",
        subtitle=(
            f"Pure braking regen covers {worst['coverage_pct']:.1f}% of demand at {worst['label']} "
            f"vs. {best['coverage_pct']:.1f}% at {best['label']}  |  "
            f"{n_empty} of 24 circuits empty the 4.0 MJ pack under naive FIA Art. 5.4.8 deployment"
        ),
        left=0.055,
        top=0.972,
    )

    # -------------------------------------------------------------------------
    # Panel 1 (Left, Lead): 24-Circuit Horizontal Ranked Bar Chart
    # -------------------------------------------------------------------------
    ax1 = axes[0]
    style_editorial_axes(ax1, grid_axis="x")

    # Display worst traps at the TOP so the reader's eye lands on the biggest deficit first
    display_rows = list(reversed(rows))
    y_pos = np.arange(len(display_rows))
    cov_vals = [r["coverage_pct"] for r in display_rows]
    labels = [f"{r['label']}" for r in display_rows]

    bar_colors = []
    for r in display_rows:
        if r["coverage_pct"] < 15.0:
            bar_colors.append(EDITORIAL_PALETTE["alert"])       # Severe harvesting trap
        elif r["coverage_pct"] < 25.0:
            bar_colors.append(EDITORIAL_PALETTE["warning"])     # Moderate deficit
        else:
            bar_colors.append(EDITORIAL_PALETTE["positive"])    # Regen-rich

    ax1.barh(y_pos, cov_vals, height=0.68, color=bar_colors, edgecolor="none", zorder=3)

    # Direct labels showing coverage % and raw braking regen (MJ/lap)
    max_cov = max(cov_vals) if cov_vals else 50.0
    for idx, r in enumerate(display_rows):
        ax1.text(
            r["coverage_pct"] + max_cov * 0.015,
            y_pos[idx],
            f"{r['coverage_pct']:.1f}%  ({r['braking_regen_mj']:.2f} / {r['demand_mj']:.1f} MJ)",
            va="center",
            ha="left",
            fontsize=8.3,
            fontweight="bold" if r["coverage_pct"] < 15.0 or idx == 0 else "normal",
            color=EDITORIAL_PALETTE["ink"],
        )

    # Reference threshold + clean unobstructed regime legend in upper-right empty space
    ax1.axvline(15.0, color=EDITORIAL_PALETTE["alert"], linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    from matplotlib.patches import Patch
    regime_handles = [
        Patch(facecolor=EDITORIAL_PALETTE["alert"], label="Severe trap (<15% coverage)"),
        Patch(facecolor=EDITORIAL_PALETTE["warning"], label="Moderate deficit (15–25%)"),
        Patch(facecolor=EDITORIAL_PALETTE["positive"], label="Regen-rich (>25% coverage)"),
    ]
    ax1.legend(
        handles=regime_handles,
        loc="upper right",
        fontsize=8.4,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor=EDITORIAL_PALETTE["border"],
        framealpha=0.96,
    )

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=8.8, color=EDITORIAL_PALETTE["ink"])
    ax1.set_xlabel("Braking Regen Coverage of Unconstrained Demand (%)", fontsize=10.0, fontweight="bold")
    ax1.set_xlim(0, max_cov * 1.48)
    ax1.set_title(
        "Pure Braking Regen / Electrical Demand (Ranked Worst Trap to Most Regen-Rich)",
        loc="left",
        fontsize=10.5,
        fontweight="bold",
        color=EDITORIAL_PALETTE["ink"],
        pad=8,
    )

    # -------------------------------------------------------------------------
    # Panel 2 (Right): Break-Even MGU-K Power Cap Sweep on #1 Harvesting Trap
    # -------------------------------------------------------------------------
    ax2 = axes[1]
    be_kw = plot_breakeven_curve(
        ax2,
        x=sweep["mguk_cap_kw"],
        y=sweep["end_lap_margin_mj"],
        threshold=0.0,
        xlabel="Max MGU-K Deployment Cap (kW)",
        ylabel="Full-Lap Net Battery Margin (MJ)",
        curve_label=f"{sweep['circuit_label']} Model Sweep (4.0 MJ start)",
        threshold_label="0.00 MJ Survival Floor (Braking Regen Only)",
        safe_above=True,
        x_unit="kW",
        callout_prefix="Break-even cap",
        highlight_points=[
            (
                350.0,
                sweep["end_lap_margin_mj"][-1],
                "350 kW Full FIA Boost (Assumed)",
                "assumed",
            )
        ],
        title=f"Break-Even Power Cap on Worst Trap ({sweep['circuit_label']})",
    )

    # Place regime annotations strictly in mathematically empty quadrants (zero curve overlap)
    y_min, y_max = ax2.get_ylim()
    ax2.text(
        max(sweep["mguk_cap_kw"]) - 4.0,
        0.16,
        "Above 0.00 MJ: braking regen alone\nsustains the full lap",
        fontsize=8.5,
        fontweight="bold",
        color=EDITORIAL_PALETTE["positive"],
        ha="right",
        va="bottom",
    )
    ax2.text(
        min(sweep["mguk_cap_kw"]) + 6.0,
        y_min + 0.16 * (y_max - y_min),
        "Below 0.00 MJ: pack empties mid-lap\n(needs super-clipping or lift-and-coast)",
        fontsize=8.5,
        fontweight="bold",
        color=EDITORIAL_PALETTE["kicker"],
        ha="left",
        va="bottom",
    )

    add_editorial_footer(
        fig,
        source_note=(
            f"Inputs: 24-circuit 2026 calendar, OpenF1 cached session air density ({audit['assumptions']['openf1_sessions_used']}/24), "
            f"assumed {ASSUMED_FUEL_KG:.0f} kg fuel & {ASSUMED_ENTRY_SOC_MJ:.1f} MJ start SoC, Art. 5.4.8 taper (290-355 km/h)"
        ),
        left=0.055,
        bottom=0.012,
    )

    save_editorial_figure(fig, output_path, dpi=220, tight_rect=(0.01, 0.04, 0.99, 0.88))
    return be_kw


def main() -> None:
    json_path = "output/season_2026_energy_index.json"
    if "--replot" in sys.argv and os.path.isfile(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            audit = json.load(f)
        # Refresh OpenF1 session provenance count cleanly from cached contexts
        openf1_count = 0
        for row in audit["circuits_ranked"]:
            ctx = get_session_context(row["key"], "quali")
            prov = str(getattr(ctx, "provenance_source", "")).lower()
            providers = [str(p).lower() for p in getattr(ctx, "providers_used", [])]
            row["session_source"] = getattr(ctx, "provenance_source", "calibrated")
            if "openf1" in prov or any("openf1" in p for p in providers):
                openf1_count += 1
        audit["assumptions"]["openf1_sessions_used"] = openf1_count
    else:
        audit = run_24_circuit_audit(step_m=4.0)

    be_kw = render_energy_trap_figure(audit, output_path="output/season_2026_energy_trap_index.png")
    audit["breakeven_sweep"]["breakeven_cap_kw"] = round(be_kw, 1) if be_kw is not None else None

    os.makedirs("output", exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    rows = audit["circuits_ranked"]
    print(f"Saved {json_path} and output/season_2026_energy_trap_index.png")
    print(f"OpenF1 sessions used: {audit['assumptions']['openf1_sessions_used']}/24")
    print(f"Circuits emptying 4.0 MJ pack (naive): {sum(1 for r in rows if r['hits_empty'])}/24")
    print(f"Break-even MGU-K cap on {audit['breakeven_sweep']['circuit_label']}: {audit['breakeven_sweep']['breakeven_cap_kw']} kW")
    print("\nTop 5 Worst Harvesting Traps:")
    for r in rows[:5]:
        print(
            f"  {r['label']:15s} | cov={r['coverage_pct']:4.1f}% | regen={r['braking_regen_mj']:4.2f} MJ | "
            f"demand={r['demand_mj']:5.2f} MJ | empty@{r['empty_at_pct']:4.1f}% | "
            f"naive_pen=+{r['naive_penalty_s']:.2f}s | dc_gain={r['downcharging_gain_vs_naive_s']:+.2f}s"
        )
    print("\nTop 5 Most Regen-Rich Circuits:")
    for r in rows[-5:][::-1]:
        print(
            f"  {r['label']:15s} | cov={r['coverage_pct']:4.1f}% | regen={r['braking_regen_mj']:4.2f} MJ | "
            f"demand={r['demand_mj']:5.2f} MJ | empty@{r['empty_at_pct']:4.1f}% | "
            f"naive_pen=+{r['naive_penalty_s']:.2f}s | dc_gain={r['downcharging_gain_vs_naive_s']:+.2f}s"
        )


if __name__ == "__main__":
    main()
