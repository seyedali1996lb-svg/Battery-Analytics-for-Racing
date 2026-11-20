"""
Publication-Grade Dark-Mode Telemetry Plotter for Formula 1 2026 Simulations.
Produces high-impact, publication-ready multi-panel comparison telemetry graphs
tailored for technical motorsport reports, LinkedIn engineering carousels, and whitepapers.
"""

import os
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from typing import Optional
from simulation.lap_sim import SimulationResult


def plot_telemetry_comparison(
    res_base: SimulationResult,
    res_naive: SimulationResult,
    res_tactical: Optional[SimulationResult] = None,
    output_path: str = "telemetry_comparison.png",
    dpi: int = 300,
):
    """
    Generates a 5-panel broadcast-grade dark telemetry dashboard:
    1. Speed Comparison (km/h) with starvation annotations
    2. Delta Speed Deficit (km/h vs Baseline)
    3. MGU-K Output (kW) with FIA Speed Taper boundary
    4. Battery State of Charge (MJ & %)
    5. C-Rate & Internal Joule Heating Loss (kW)
    """
    df_b = res_base.telemetry_df
    df_n = res_naive.telemetry_df
    df_t = res_tactical.telemetry_df if res_tactical is not None else None

    # Dark Theme Palette
    BG_DARK = "#090c12"
    PANEL_BG = "#0f1420"
    GRID_COLOR = "#1c2638"
    SPINE_COLOR = "#2a374d"
    TEXT_MUTED = "#8295b0"
    COLOR_BASE = "#00f2fe"      # Neon Cyan
    COLOR_NAIVE = "#ff0055"     # Hot Crimson
    COLOR_TACT = "#ffcc00"      # Electric Yellow
    COLOR_STARVE = "#ff1744"    # Deep Warning Red

    plt.style.use("dark_background")
    fig, axes = plt.subplots(
        5, 1, figsize=(16, 13), sharex=True,
        gridspec_kw={"height_ratios": [2.4, 1.2, 1.6, 1.4, 1.4]}
    )
    fig.patch.set_facecolor(BG_DARK)

    for ax in axes:
        ax.set_facecolor(PANEL_BG)
        ax.grid(True, color=GRID_COLOR, linestyle="--", linewidth=0.7, alpha=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color(SPINE_COLOR)
        ax.spines["left"].set_color(SPINE_COLOR)
        ax.tick_params(colors=TEXT_MUTED, labelsize=9)

    dist = df_n["distance_m"]

    # -------------------------------------------------------------------------
    # Panel 1: Speed Traces (km/h)
    # -------------------------------------------------------------------------
    ax1 = axes[0]
    ax1.plot(df_b["distance_m"], df_b["speed_kmh"], color=COLOR_BASE, linewidth=2.0, label="Unconstrained Baseline (Infinite Buffer)", alpha=0.9)
    ax1.plot(df_n["distance_m"], df_n["speed_kmh"], color=COLOR_NAIVE, linewidth=2.2, label="2026 Naive Deployment (4.0 MJ Buffer)", alpha=0.95)
    if df_t is not None:
        ax1.plot(df_t["distance_m"], df_t["speed_kmh"], color=COLOR_TACT, linewidth=1.8, linestyle="--", label="2026 Tactical Management (Smart Boost)", alpha=0.9)

    # Shaded starvation zones
    starved_mask = df_n["is_starved"]
    if starved_mask.any():
        ax1.fill_between(df_n["distance_m"], 0, df_n["speed_kmh"], where=starved_mask, color=COLOR_STARVE, alpha=0.12, label="Electrical Starvation Zone (0 kW Boost)")

    delta_naive_time = res_naive.lap_time_s - res_base.lap_time_s
    delta_tact_time = (res_tactical.lap_time_s - res_base.lap_time_s) if res_tactical else 0.0

    ax1.set_ylabel("Speed (km/h)", color="#ffffff", fontsize=11, fontweight="bold")
    ax1.set_title(
        f"FIA 2026 POWER UNIT ENERGY CRISIS · {res_naive.circuit_name.upper()}\n"
        f"Baseline: {res_base.lap_time_s:.2f}s  |  2026 Naive: {res_naive.lap_time_s:.2f}s (+{delta_naive_time:.2f}s)  |  "
        f"2026 Tactical: {res_tactical.lap_time_s:.2f}s (+{delta_tact_time:.2f}s)",
        color="#ffffff", fontsize=13, fontweight="bold", pad=12
    )
    ax1.set_ylim(40, max(380.0, df_b["speed_kmh"].max() + 10))
    ax1.legend(loc="lower right", framealpha=0.4, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=9)

    # -------------------------------------------------------------------------
    # Panel 2: Speed Deficit vs Baseline (km/h)
    # -------------------------------------------------------------------------
    ax2 = axes[1]
    speed_delta_naive = df_n["speed_kmh"] - df_b["speed_kmh"]
    ax2.plot(df_n["distance_m"], speed_delta_naive, color=COLOR_NAIVE, linewidth=1.8, label="Naive Speed Deficit (km/h)")
    if df_t is not None:
        speed_delta_tact = df_t["speed_kmh"] - df_b["speed_kmh"]
        ax2.plot(df_t["distance_m"], speed_delta_tact, color=COLOR_TACT, linewidth=1.5, linestyle="--", label="Tactical Deficit (km/h)")

    ax2.axhline(0.0, color="#485c7b", linestyle="-", linewidth=0.8)
    ax2.fill_between(df_n["distance_m"], 0, speed_delta_naive, where=(speed_delta_naive < 0), color=COLOR_NAIVE, alpha=0.15)
    ax2.set_ylabel("Speed Delta\n(km/h)", color="#ffffff", fontsize=9, fontweight="bold")
    ax2.legend(loc="lower left", framealpha=0.4, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 3: MGU-K Power & FIA Speed Taper Deployment
    # -------------------------------------------------------------------------
    ax3 = axes[2]
    ax3.plot(df_b["distance_m"], df_b["mguk_power_kw"], color=COLOR_BASE, linewidth=1.4, alpha=0.5, label="Baseline MGU-K (kW)")
    ax3.plot(df_n["distance_m"], df_n["mguk_power_kw"], color=COLOR_NAIVE, linewidth=2.0, label="2026 Naive MGU-K Output (kW)")
    ax3.axhline(0.0, color="#485c7b", linestyle="-", linewidth=0.8)
    ax3.axhline(350.0, color="#ff9900", linestyle=":", linewidth=1.0, label="FIA 350 kW Ceiling")
    ax3.axhline(-350.0, color="#00ff66", linestyle=":", linewidth=1.0, label="Max Regen (-350 kW)")
    ax3.set_ylabel("MGU-K Power\n(kW)", color="#ffffff", fontsize=10, fontweight="bold")
    ax3.set_ylim(-380, 390)
    ax3.legend(loc="upper right", framealpha=0.4, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 4: Battery Energy Store (MJ)
    # -------------------------------------------------------------------------
    ax4 = axes[3]
    ax4.plot(df_n["distance_m"], df_n["battery_energy_mj"], color=COLOR_NAIVE, linewidth=2.2, label="Naive Energy Store (MJ)")
    if df_t is not None:
        ax4.plot(df_t["distance_m"], df_t["battery_energy_mj"], color=COLOR_TACT, linewidth=1.8, linestyle="--", label="Tactical Managed (MJ)")
    ax4.axhline(4.0, color="#00ff66", linestyle=":", linewidth=1.0, label="4.0 MJ Usable Limit")
    ax4.axhline(0.0, color=COLOR_STARVE, linestyle="-", linewidth=1.2)
    ax4.fill_between(df_n["distance_m"], 0, df_n["battery_energy_mj"], color=COLOR_NAIVE, alpha=0.1)
    ax4.set_ylabel("Battery Energy\n(MJ)", color="#ffffff", fontsize=10, fontweight="bold")
    ax4.set_ylim(-0.2, 4.3)
    ax4.legend(loc="upper right", framealpha=0.4, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 5: C-Rate & Thermal Joule Heating
    # -------------------------------------------------------------------------
    ax5 = axes[4]
    ax5.plot(df_n["distance_m"], df_n["c_rate"], color="#ff7700", linewidth=1.8, label="Cell Discharge C-Rate (C)")
    ax5.plot(df_n["distance_m"], df_n["joule_heat_kw"], color="#ff00aa", linewidth=1.4, linestyle=":", label="Joule I²R Loss (kW)")
    ax5.set_ylabel("C-Rate / Loss (kW)", color="#ffffff", fontsize=10, fontweight="bold")
    ax5.set_xlabel("Track Distance (meters)", color="#ffffff", fontsize=11, fontweight="bold")
    ax5.legend(loc="upper right", framealpha=0.4, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # Clean annotation without unrendered unicode glyphs
    starvation_events = [e for e in res_naive.events if e.event_type == "ELECTRICAL_STARVATION"]
    if starvation_events:
        ev = starvation_events[0]
        ax1.annotate(
            f"STARVATION POINT:\n0 kW Boost @ {ev.speed_kmh:.0f} km/h\nDeficit: {ev.delta_speed_kmh:.1f} km/h",
            xy=(ev.meter, ev.speed_kmh),
            xytext=(min(df_n['distance_m'].max() - 800, ev.meter + 180), min(340, ev.speed_kmh + 20)),
            arrowprops=dict(facecolor=COLOR_STARVE, edgecolor="#ffffff", shrink=0.08, width=1.5, headwidth=6),
            bbox=dict(boxstyle="round,pad=0.5", fc=COLOR_STARVE, ec="#ffffff", lw=1.2, alpha=0.9),
            fontsize=8, fontweight="bold", color="#ffffff"
        )

    plt.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=dpi, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
