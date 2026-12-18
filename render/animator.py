"""
Broadcast-Grade Animated Motion Generator (MP4 / GIF) for 2026 F1 Simulations.
Renders clean dark-mode 60 FPS / 25 FPS motion clips with track trail traces,
live telemetry cockpit HUD, and zero missing-glyph font warnings.
"""

import os
import logging
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
from simulation.lap_sim import SimulationResult

logger = logging.getLogger(__name__)


def render_animation(
    res_base: SimulationResult,
    res_naive: SimulationResult,
    output_path: str = "f1_2026_starvation_clip.gif",
    fps: int = 25,
    downsample_factor: int = 20,
):
    """
    Renders an animated telemetry clip comparing Baseline vs 2026 Naive car.
    """
    df_b = res_base.telemetry_df.iloc[::downsample_factor].reset_index(drop=True)
    df_n = res_naive.telemetry_df.iloc[::downsample_factor].reset_index(drop=True)
    n_frames = len(df_n)

    BG_DARK = "#090c12"
    PANEL_BG = "#0f1420"
    COLOR_BASE = "#00f2fe"
    COLOR_NAIVE = "#ff0055"
    COLOR_STARVE = "#ff1744"

    plt.style.use("dark_background")
    fig = plt.figure(figsize=(14, 8), facecolor=BG_DARK)

    # Grid: Left = Track View, Right = Telemetry Cockpit
    gs = fig.add_gridspec(3, 2, width_ratios=[1.3, 1.0], height_ratios=[1.2, 1.0, 1.0])

    ax_track = fig.add_subplot(gs[:, 0])
    ax_speed = fig.add_subplot(gs[0, 1])
    ax_power = fig.add_subplot(gs[1, 1])
    ax_soc = fig.add_subplot(gs[2, 1])

    for ax in [ax_track, ax_speed, ax_power, ax_soc]:
        ax.set_facecolor(PANEL_BG)
        ax.grid(True, color="#1c2638", linestyle="--", linewidth=0.7, alpha=0.5)
        for spine in ax.spines.values():
            spine.set_color("#2a374d")

    # Track View
    ax_track.plot(res_naive.telemetry_df["x_m"], res_naive.telemetry_df["y_m"], color="#1f2c42", linewidth=7, zorder=1)
    ax_track.plot(res_naive.telemetry_df["x_m"], res_naive.telemetry_df["y_m"], color="#364966", linewidth=1.8, zorder=2)
    ax_track.set_aspect("equal", adjustable="datalim")
    ax_track.set_title(f"{res_naive.circuit_name.upper()} · 2026 MOTION TELEMETRY", color="#ffffff", fontsize=11, fontweight="bold")
    ax_track.set_xticks([])
    ax_track.set_yticks([])

    # Animated Markers
    trail_n, = ax_track.plot([], [], color=COLOR_NAIVE, linewidth=3.5, alpha=0.8, zorder=3)
    car_base, = ax_track.plot([], [], marker="o", color=COLOR_BASE, markersize=8, label="Baseline (Infinite Buffer)", zorder=4)
    car_naive, = ax_track.plot([], [], marker="o", color=COLOR_NAIVE, markersize=10, label="2026 Naive (4.0 MJ Limit)", zorder=5)
    ax_track.legend(loc="lower right", facecolor=PANEL_BG, edgecolor="#2a374d", fontsize=8)

    # Speed Axis
    ax_speed.plot(res_base.telemetry_df["distance_m"], res_base.telemetry_df["speed_kmh"], color=COLOR_BASE, linewidth=1.2, alpha=0.35)
    ax_speed.plot(res_naive.telemetry_df["distance_m"], res_naive.telemetry_df["speed_kmh"], color=COLOR_NAIVE, linewidth=1.2, alpha=0.35)
    speed_point_b, = ax_speed.plot([], [], marker="o", color=COLOR_BASE, markersize=6)
    speed_point_n, = ax_speed.plot([], [], marker="o", color=COLOR_NAIVE, markersize=7)
    ax_speed.set_ylabel("Speed (km/h)", color="#ffffff", fontsize=9, fontweight="bold")
    ax_speed.set_ylim(40, max(380.0, res_base.telemetry_df["speed_kmh"].max() + 10))

    # Power Axis
    ax_power.plot(res_naive.telemetry_df["distance_m"], res_naive.telemetry_df["mguk_power_kw"], color="#ff2a6d", linewidth=1.0, alpha=0.35)
    ax_power.axhline(0.0, color="#485c7b", linestyle="-", linewidth=0.8)
    power_point_n, = ax_power.plot([], [], marker="o", color="#ff2a6d", markersize=7)
    ax_power.set_ylabel("MGU-K (kW)", color="#ffffff", fontsize=9, fontweight="bold")
    ax_power.set_ylim(-380, 390)

    # SoC Axis
    ax_soc.plot(res_naive.telemetry_df["distance_m"], res_naive.telemetry_df["battery_energy_mj"], color=COLOR_NAIVE, linewidth=1.2, alpha=0.35)
    soc_point_n, = ax_soc.plot([], [], marker="o", color=COLOR_NAIVE, markersize=7)
    ax_soc.set_ylabel("Battery (MJ)", color="#ffffff", fontsize=9, fontweight="bold")
    ax_soc.set_xlabel("Distance (m)", color="#ffffff", fontsize=9, fontweight="bold")
    ax_soc.set_ylim(-0.2, 4.3)

    # Status Text Overlay (Without emojis to avoid font warnings)
    status_text = ax_track.text(
        0.05, 0.95, "", transform=ax_track.transAxes,
        fontsize=8.5, fontweight="bold", verticalalignment="top",
        bbox=dict(boxstyle="round,pad=0.5", fc=PANEL_BG, ec=COLOR_NAIVE, alpha=0.9)
    )

    def update(frame):
        row_n = df_n.iloc[frame]
        row_b = df_b.iloc[frame]

        # Update Cars
        car_base.set_data([row_b["x_m"]], [row_b["y_m"]])
        car_naive.set_data([row_n["x_m"]], [row_n["y_m"]])

        # Update Trail
        start_idx = max(0, frame - 16)
        trail_n.set_data(df_n.loc[start_idx:frame, "x_m"], df_n.loc[start_idx:frame, "y_m"])

        # Update Graphs
        speed_point_b.set_data([row_b["distance_m"]], [row_b["speed_kmh"]])
        speed_point_n.set_data([row_n["distance_m"]], [row_n["speed_kmh"]])
        power_point_n.set_data([row_n["distance_m"]], [row_n["mguk_power_kw"]])
        soc_point_n.set_data([row_n["distance_m"]], [row_n["battery_energy_mj"]])

        # Status text without emojis
        delta = row_n["speed_kmh"] - row_b["speed_kmh"]
        is_starved = row_n["is_starved"]
        status_msg = (
            f"SPEED: {row_n['speed_kmh']:.0f} km/h (Delta: {delta:+.1f})\n"
            f"MGU-K: {row_n['mguk_power_kw']:.0f} kW | ICE: 400 kW\n"
            f"BATTERY: {row_n['battery_energy_mj']:.2f} MJ ({row_n['soc_pct']:.0f}%)\n"
            f"C-RATE: {row_n['c_rate']:.0f}C | LOSS: {row_n['joule_heat_kw']:.1f} kW\n"
        )
        if is_starved:
            status_msg += "[ALERT] ELECTRICAL STARVATION CLIFF"
            status_text.set_bbox(dict(boxstyle="round,pad=0.5", fc="#3b0a17", ec=COLOR_STARVE, alpha=0.92))
        else:
            status_text.set_bbox(dict(boxstyle="round,pad=0.5", fc=PANEL_BG, ec=COLOR_BASE, alpha=0.88))

        status_text.set_text(status_msg)
        return car_base, car_naive, trail_n, speed_point_b, speed_point_n, power_point_n, soc_point_n, status_text

    ani = animation.FuncAnimation(fig, update, frames=n_frames, blit=False)
    
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    if output_path.endswith(".gif"):
        writer = animation.PillowWriter(fps=fps)
        ani.save(output_path, writer=writer)
    else:
        try:
            writer = animation.FFMpegWriter(fps=fps, bitrate=3000)
            ani.save(output_path, writer=writer)
        except Exception as exc:
            logger.warning("FFMpegWriter failed (%s); falling back to GIF via PillowWriter", exc)
            fallback = output_path.rsplit(".", 1)[0] + ".gif"
            writer = animation.PillowWriter(fps=fps)
            ani.save(fallback, writer=writer)
            output_path = fallback

    plt.close()
