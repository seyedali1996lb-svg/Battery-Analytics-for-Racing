"""
Plotting and Visualization Utilities for F1 2026 Simulation Platform.
Generates publication-grade, multi-panel telemetry comparison plots.
Supports both light and dark themes (defaults to crisp executive light theme).
"""

import os
import matplotlib.pyplot as plt
import numpy as np
from typing import Optional
from simulation.lap_sim import SimulationResult


def plot_telemetry_comparison(
    res_base: SimulationResult,
    res_naive: SimulationResult,
    res_tactical: Optional[SimulationResult] = None,
    output_path: str = "telemetry_comparison.png",
    dpi: int = 180,
    theme: str = "light",
):
    """
    Generates a 5-panel broadcast-grade telemetry dashboard:
    1. Speed Comparison (km/h) with starvation annotations
    2. Delta Speed Deficit (km/h vs Baseline)
    3. MGU-K Output (kW) with FIA Speed Taper boundary
    4. Battery State of Charge (MJ & %)
    5. C-Rate & Internal Joule Heating Loss (kW)
    """
    df_b = res_base.telemetry_df
    df_n = res_naive.telemetry_df
    df_t = res_tactical.telemetry_df if res_tactical is not None else None

    if theme == "light":
        BG_COLOR = "#ffffff"
        PANEL_BG = "#f8fafc"
        GRID_COLOR = "#e2e8f0"
        SPINE_COLOR = "#cbd5e1"
        TEXT_COLOR = "#0f172a"
        TEXT_MUTED = "#64748b"
        COLOR_BASE = "#0284c7"      # Deep Precision Blue
        COLOR_NAIVE = "#e11d48"     # Vivid Crimson
        COLOR_TACT = "#d97706"      # Tactical Amber
        COLOR_STARVE = "#dc2626"    # Alert Red
        COLOR_REGEN = "#16a34a"     # Green
        plt.style.use("default")
    else:
        BG_COLOR = "#090c12"
        PANEL_BG = "#0f1420"
        GRID_COLOR = "#1c2638"
        SPINE_COLOR = "#2a374d"
        TEXT_COLOR = "#ffffff"
        TEXT_MUTED = "#8295b0"
        COLOR_BASE = "#00f2fe"      # Neon Cyan
        COLOR_NAIVE = "#ff0055"     # Hot Crimson
        COLOR_TACT = "#ffcc00"      # Electric Yellow
        COLOR_STARVE = "#ff1744"    # Deep Warning Red
        COLOR_REGEN = "#00ff66"     # Neon Green
        plt.style.use("dark_background")

    fig, axes = plt.subplots(
        5, 1, figsize=(16, 13), sharex=True,
        gridspec_kw={"height_ratios": [2.4, 1.2, 1.6, 1.4, 1.4]}
    )
    fig.patch.set_facecolor(BG_COLOR)

    for ax in axes:
        ax.set_facecolor(PANEL_BG)
        ax.grid(True, color=GRID_COLOR, linestyle="--", linewidth=0.7, alpha=0.8)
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
    ax1.plot(df_n["distance_m"], df_n["speed_kmh"], color=COLOR_NAIVE, linewidth=2.2, label="2026 Naive Deployment (4.0 MJ Limit)")
    if df_t is not None:
        ax1.plot(df_t["distance_m"], df_t["speed_kmh"], color=COLOR_TACT, linewidth=2.0, linestyle="--", label="2026 Tactical Managed (Smart Clipping)")

    # Shaded starvation zones
    starved_mask = df_n["is_starved"]
    if starved_mask.any():
        ax1.fill_between(
            df_n["distance_m"], 0, 400,
            where=starved_mask, color=COLOR_STARVE, alpha=0.10, label="Electrical Starvation Zone (MGU-K = 0 kW)"
        )

    delta_naive_time = res_naive.lap_time_s - res_base.lap_time_s
    delta_tact_time = res_tactical.lap_time_s - res_base.lap_time_s if res_tactical else 0.0

    ax1.set_ylabel("Speed (km/h)", color=TEXT_COLOR, fontsize=11, fontweight="bold")
    tact_str = (
        f"Tactical: {res_tactical.lap_time_s:.2f}s (+{delta_tact_time:.2f}s)"
        if res_tactical is not None
        else "Tactical: N/A"
    )
    ax1.set_title(
        f"FIA POWER UNIT ENERGY DEFICIT DYNAMICS · {res_naive.circuit_name.upper()}\n"
        f"Forward Dynamics Simulation Output · Model Calibration (Not Constructor Telemetry)\n"
        f"Baseline: {res_base.lap_time_s:.2f}s  |  Naive: {res_naive.lap_time_s:.2f}s (+{delta_naive_time:.2f}s)  |  {tact_str}",
        color=TEXT_COLOR, fontsize=12, fontweight="bold", pad=12
    )
    ax1.set_ylim(40, max(380.0, df_b["speed_kmh"].max() + 10))
    ax1.legend(loc="lower right", framealpha=0.85, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=9)

    # -------------------------------------------------------------------------
    # Panel 2: Speed Deficit vs Baseline (km/h)
    # -------------------------------------------------------------------------
    ax2 = axes[1]
    speed_delta_naive = df_n["speed_kmh"] - df_b["speed_kmh"]
    ax2.plot(df_n["distance_m"], speed_delta_naive, color=COLOR_NAIVE, linewidth=1.8, label="Naive Speed Deficit (km/h)")
    if df_t is not None:
        speed_delta_tact = df_t["speed_kmh"] - df_b["speed_kmh"]
        ax2.plot(df_t["distance_m"], speed_delta_tact, color=COLOR_TACT, linewidth=1.5, linestyle="--", label="Tactical Deficit (km/h)")

    ax2.axhline(0.0, color=TEXT_MUTED, linestyle="-", linewidth=0.8)
    ax2.fill_between(df_n["distance_m"], 0, speed_delta_naive, where=(speed_delta_naive < 0), color=COLOR_NAIVE, alpha=0.15)
    ax2.set_ylabel("Speed Delta\n(km/h)", color=TEXT_COLOR, fontsize=9, fontweight="bold")
    ax2.set_ylim(-75.0, 15.0)
    ax2.legend(loc="lower left", framealpha=0.85, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 3: MGU-K Power & FIA Speed Taper Deployment
    # -------------------------------------------------------------------------
    ax3 = axes[2]
    ax3.plot(df_b["distance_m"], df_b["mguk_power_kw"], color=COLOR_BASE, linewidth=1.4, alpha=0.5, label="Baseline MGU-K (kW)")
    ax3.plot(df_n["distance_m"], df_n["mguk_power_kw"], color=COLOR_NAIVE, linewidth=2.0, label="2026 Naive MGU-K Output (kW)")
    ax3.axhline(0.0, color=TEXT_MUTED, linestyle="-", linewidth=0.8)
    max_deploy_kw = max(350.0, float(df_b["mguk_power_kw"].max()))
    max_regen_kw = max(350.0, float(-df_n["mguk_power_kw"].min()))
    ax3.axhline(max_deploy_kw, color="#d97706", linestyle=":", linewidth=1.0, label=f"FIA {max_deploy_kw:.0f} kW Ceiling")
    ax3.axhline(-max_regen_kw, color=COLOR_REGEN, linestyle=":", linewidth=1.0, label=f"Max Regen (-{max_regen_kw:.0f} kW)")
    ax3.set_ylabel("MGU-K Power\n(kW)", color=TEXT_COLOR, fontsize=10, fontweight="bold")
    ax3.set_ylim(-max_regen_kw - 35.0, max_deploy_kw + 40.0)
    ax3.legend(loc="upper right", framealpha=0.85, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 4: Battery Energy Store (MJ)
    # -------------------------------------------------------------------------
    ax4 = axes[3]
    pack_cap_mj = max(4.0, float(res_naive.initial_battery_energy_mj), float(df_n["battery_energy_mj"].max()))
    ax4.plot(df_n["distance_m"], df_n["battery_energy_mj"], color=COLOR_NAIVE, linewidth=2.2, label="Naive Energy Store (MJ)")
    if df_t is not None:
        ax4.plot(df_t["distance_m"], df_t["battery_energy_mj"], color=COLOR_TACT, linewidth=1.8, linestyle="--", label="Tactical Managed (MJ)")
    ax4.axhline(pack_cap_mj, color=COLOR_REGEN, linestyle=":", linewidth=1.0, label=f"{pack_cap_mj:.1f} MJ Usable Limit")
    ax4.axhline(0.0, color=COLOR_STARVE, linestyle="-", linewidth=1.2)
    ax4.fill_between(df_n["distance_m"], 0, df_n["battery_energy_mj"], color=COLOR_NAIVE, alpha=0.1)
    ax4.set_ylabel("Battery Energy\n(MJ)", color=TEXT_COLOR, fontsize=10, fontweight="bold")
    ax4.set_ylim(-0.2, pack_cap_mj + 0.35)
    ax4.legend(loc="upper right", framealpha=0.85, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # -------------------------------------------------------------------------
    # Panel 5: C-Rate & Thermal Joule Heating (dual y-axis for readable scales)
    # -------------------------------------------------------------------------
    ax5 = axes[4]
    l1 = ax5.plot(df_n["distance_m"], df_n["c_rate"], color="#ea580c", linewidth=1.8, label="Cell Discharge C-Rate (C)")
    ax5.set_ylabel("Cell C-Rate (C)", color="#ea580c", fontsize=10, fontweight="bold")
    ax5.set_xlabel("Track Distance (meters)", color=TEXT_COLOR, fontsize=11, fontweight="bold")

    ax5_loss = ax5.twinx()
    l2 = ax5_loss.plot(df_n["distance_m"], df_n["joule_heat_kw"], color="#c026d3", linewidth=1.5, linestyle="--", label="Joule I²R Loss (kW)")
    ax5_loss.set_ylabel("Joule Loss (kW)", color="#c026d3", fontsize=10, fontweight="bold")
    ax5_loss.tick_params(axis="y", colors="#c026d3")
    ax5_loss.spines["top"].set_visible(False)

    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax5.legend(lines, labels, loc="upper right", framealpha=0.85, facecolor=PANEL_BG, edgecolor=SPINE_COLOR, fontsize=8)

    # Annotate peak starvation deficit on the main straight
    min_idx = speed_delta_naive.idxmin()
    peak_m = float(df_n["distance_m"].iloc[min_idx])
    peak_v = float(df_n["speed_kmh"].iloc[min_idx])
    peak_deficit = float(speed_delta_naive.iloc[min_idx])

    ax1.annotate(
        f"PEAK STARVATION DEFICIT:\n-{abs(peak_deficit):.1f} km/h vs Baseline\n(MGU-K Depleted to 0 kW)",
        xy=(peak_m, peak_v),
        xytext=(min(df_n['distance_m'].max() - 1100, peak_m - 600), max(60, peak_v - 75)),
        arrowprops=dict(facecolor=COLOR_STARVE, edgecolor=BG_COLOR, shrink=0.08, width=1.5, headwidth=6),
        bbox=dict(boxstyle="round,pad=0.5", fc=COLOR_STARVE, ec=BG_COLOR, lw=1.2, alpha=0.9),
        fontsize=8, fontweight="bold", color="#ffffff"
    )

    plt.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=dpi, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
