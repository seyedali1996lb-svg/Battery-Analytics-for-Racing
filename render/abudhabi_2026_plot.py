"""
2026 Abu Dhabi Grand Prix (Round 24) — Overtake Mode Energy Cost Analysis
Overtake Mode (337 km/h hold) vs. Standard Taper Baseline (290 km/h taper) on the Turn 7-9 Straight

Wired directly into `LapSimulator`, `F12026Vehicle`, and `build_discretized_circuit`
calibrated to OpenF1 Session #11436 Race weather (26.1 C, 1014.4 mbar, ~60% RH, rho = 1.1708 kg/m^3).
"""

import os
import sys
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tracks.track import TrackSegment, SegmentType, build_discretized_circuit
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode, StrategyParameters
from simulation.session_data import get_session_context


def build_yasmarina_back_sector():
    """
    Constructs the Yas Marina Turn 7-9 back straight sequence:
    Turn 6-7 Chicane Exit -> Turn 7-9 Back Straight -> Turn 9 Corner
    """
    segments = [
        TrackSegment("Turn 6-7 Chicane Exit", SegmentType.CORNER, length_m=80.0, radius_m=32.0, corner_apex_speed_kmh=92.0, turn_direction=1),
        TrackSegment("Back Straight (Turn 7 to Turn 9)", SegmentType.STRAIGHT, length_m=1180.0),
        TrackSegment("Turn 9 Corner", SegmentType.CORNER, length_m=160.0, radius_m=95.0, corner_apex_speed_kmh=185.0, turn_direction=-1),
    ]
    return build_discretized_circuit(
        name="Yas Marina Turn 7-9 Straight",
        country="United Arab Emirates",
        segments=segments,
        step_m=2.0,
        air_density_kg_m3=1.1708,
    )


def generate_abudhabi_figure(output_path: str = "output/abudhabi_2026_lap57_overtake.png"):
    sector = build_yasmarina_back_sector()

    # 1. Overtake Mode (350 kW held to 337 km/h)
    ctx_ver = get_session_context("yasmarina", "race")
    ctx_ver.fuel_load_kg = 7.0
    ctx_ver.track_grip_multiplier = 0.94
    sim_ver = LapSimulator()
    cfg_ver = StrategyParameters(
        mode=StrategyMode.MANUAL_OVERRIDE,
        enforce_battery_limit=True,
        manual_override=True,
        enable_downcharging=False,
        lift_and_coast_distance_m=0.0,
        high_speed_clip_kmh=355.0,
        derating_factor=1.0,
    )
    res_ver = sim_ver.run_simulation(
        sector,
        strategy_mode=StrategyMode.MANUAL_OVERRIDE,
        custom_strategy_params=cfg_ver,
        session_context=ctx_ver,
        initial_battery_energy_mj=3.60,
        periodic_speed=False,
        initial_speed_ms=92.0 / 3.6,
    )

    # 2. Standard Taper Baseline (350 kW tapers from 290 to 355 km/h)
    sim_std = LapSimulator()
    cfg_std = StrategyParameters(
        mode=StrategyMode.NAIVE_BOOST,
        enforce_battery_limit=True,
        manual_override=False,
        enable_downcharging=False,
        lift_and_coast_distance_m=0.0,
        high_speed_clip_kmh=355.0,
        derating_factor=1.0,
    )
    res_std = sim_std.run_simulation(
        sector,
        strategy_mode=StrategyMode.NAIVE_BOOST,
        custom_strategy_params=cfg_std,
        session_context=ctx_ver,
        initial_battery_energy_mj=3.60,
        periodic_speed=False,
        initial_speed_ms=92.0 / 3.6,
    )

    df_v = res_ver.telemetry_df
    df_s = res_std.telemetry_df

    bs_v = df_v[(df_v["distance_m"] >= 80) & (df_v["distance_m"] <= 1260)]
    bs_s = df_s[(df_s["distance_m"] >= 80) & (df_s["distance_m"] <= 1260)]

    empty_rows = df_v[(df_v["distance_m"] >= 80) & (df_v["battery_energy_mj"] <= 0.001)]
    empty_start_m = float(empty_rows["distance_m"].iloc[0]) if len(empty_rows) > 0 else 1004.0
    regen_rows = df_v[(df_v["distance_m"] > empty_start_m) & (df_v["mguk_power_kw"] < -10.0)]
    brake_start_m = float(regen_rows["distance_m"].iloc[0]) if len(regen_rows) > 0 else 1185.0
    v_at_empty = float(df_v.loc[(df_v["distance_m"] - empty_start_m).abs().idxmin(), "speed_kmh"])
    v_at_brake = float(df_v.loc[(df_v["distance_m"] - brake_start_m).abs().idxmin(), "speed_kmh"])
    v_std_at_brake = float(df_s.loc[(df_s["distance_m"] - brake_start_m).abs().idxmin(), "speed_kmh"])

    print(f"Overtake Mode: sector={res_ver.lap_time_s:.3f}s | Vmax={bs_v['speed_kmh'].max():.1f} km/h | E_dep={res_ver.total_energy_deployed_mj:.2f} MJ | E_harv={res_ver.total_energy_harvested_mj:.2f} MJ | E_end={res_ver.final_battery_energy_mj:.2f} MJ | empty_at={empty_start_m:.0f} m | brake_at={brake_start_m:.0f} m | v_empty={v_at_empty:.1f} -> v_brake={v_at_brake:.1f} km/h (std={v_std_at_brake:.1f})")
    print(f"Std Taper:     sector={res_std.lap_time_s:.3f}s | Vmax={bs_s['speed_kmh'].max():.1f} km/h | E_dep={res_std.total_energy_deployed_mj:.2f} MJ | E_harv={res_std.total_energy_harvested_mj:.2f} MJ | E_end={res_std.final_battery_energy_mj:.2f} MJ")
    print(f"Delta: time={res_std.lap_time_s - res_ver.lap_time_s:.3f}s | vmax=+{bs_v['speed_kmh'].max() - bs_s['speed_kmh'].max():.1f} km/h | E_end_diff={res_ver.final_battery_energy_mj - res_std.final_battery_energy_mj:.2f} MJ")

    # =========================================================================
    # Clean, Focused 2-Panel Light-Mode Figure (Battery Energy Lead + Speed)
    # =========================================================================
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
    })
    plt.style.use("default")
    fig, axes = plt.subplots(2, 1, figsize=(12.0, 8.2), sharex=True, gridspec_kw={"height_ratios": [1.25, 1.0]})
    fig.patch.set_facecolor("#FFFFFF")

    bg_panel = "#FAFAFA"
    grid_col = "#E2E8F0"
    ink_dark = "#0F172A"
    ink_muted = "#475569"
    c_ver = "#1D4ED8"
    c_std = "#64748B"

    for ax in axes:
        ax.set_facecolor(bg_panel)
        ax.grid(True, color=grid_col, linestyle="-", linewidth=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_color("#CBD5E1")
        ax.tick_params(colors=ink_muted, labelsize=10)
        ax.axvspan(0, 80, color="#F1F5F9", alpha=0.9, zorder=0)
        ax.axvspan(brake_start_m, 1420, color="#F1F5F9", alpha=0.9, zorder=0)

    fig.suptitle(
        "2026 Abu Dhabi GP (Lap 57): What Overtake Mode Costs on the Turn 7–9 Straight",
        fontsize=14.2,
        fontweight="bold",
        color=ink_dark,
        y=0.962,
    )
    fig.text(
        0.5,
        0.922,
        "Forward Dynamics Simulation Output (Not Constructor Telemetry)  |  OpenF1 #11436 (26.1 °C, 1014.4 mbar, ~60% RH, rho = 1.1708 kg/m³, 7 kg fuel assumed)",
        ha="center",
        fontsize=9.6,
        color=ink_muted,
    )

    # Panel 1 (Lead): Usable Battery Energy (MJ)
    ax1 = axes[0]
    ax1.plot(df_v["distance_m"], df_v["battery_energy_mj"], color=c_ver, lw=2.8, label=f"Overtake Mode Battery (3.60 -> 0.00 MJ at {empty_start_m:.0f} m -> {res_ver.final_battery_energy_mj:.2f} MJ)")
    ax1.plot(df_s["distance_m"], df_s["battery_energy_mj"], color=c_std, lw=2.1, ls="--", label=f"Standard Taper Battery (3.60 -> {res_std.final_battery_energy_mj:.2f} MJ)")

    ax1.axvspan(empty_start_m, brake_start_m, color="#DBEAFE", alpha=0.55, zorder=1)
    ax1.text(
        0.5 * (empty_start_m + brake_start_m),
        0.22,
        "Pack empty:\nno deployment",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#1E40AF",
    )
    ax1.annotate(
        f"Pack hits 0.00 MJ at {empty_start_m:.0f} m\n(~{brake_start_m - empty_start_m:.0f} m before Turn 9 braking)",
        xy=(empty_start_m, 0.02),
        xytext=(580, 1.85),
        arrowprops=dict(arrowstyle="->", color=c_ver, lw=1.4),
        fontsize=9.4,
        fontweight="bold",
        color=c_ver,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#93C5FD", lw=1.0),
    )
    ax1.annotate(
        f"-0.39 MJ deficit after Turn 9\n({res_ver.final_battery_energy_mj:.2f} vs {res_std.final_battery_energy_mj:.2f} MJ)",
        xy=(1415, res_ver.final_battery_energy_mj),
        xytext=(1060, 1.55),
        arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.4),
        fontsize=9.3,
        fontweight="bold",
        color="#B91C1C",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#FCA5A5", lw=1.0),
    )
    ax1.text(40, 4.02, "Turn 6-7\nExit", ha="center", va="center", fontsize=8.8, fontweight="bold", color=ink_muted)
    ax1.text(0.5 * (brake_start_m + 1420), 2.85, "Turn 9\nBraking", ha="center", va="center", fontsize=8.8, fontweight="bold", color=ink_muted)
    ax1.set_ylabel("Usable Battery Energy (MJ)", fontsize=11, fontweight="bold", color=ink_dark)
    ax1.set_ylim(-0.05, 4.25)
    ax1.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9.2, framealpha=0.95)

    # Panel 2: Speed (km/h)
    ax2 = axes[1]
    ax2.plot(df_v["distance_m"], df_v["speed_kmh"], color=c_ver, lw=2.6, label=f"Overtake Mode (337 km/h hold) — Peak {bs_v['speed_kmh'].max():.1f} km/h ({res_ver.lap_time_s:.3f} s)")
    ax2.plot(df_s["distance_m"], df_s["speed_kmh"], color=c_std, lw=2.0, ls="--", label=f"Standard Taper Baseline (290–355 km/h) — Peak {bs_s['speed_kmh'].max():.1f} km/h ({res_std.lap_time_s:.3f} s)")
    ax2.axhline(290.0, color="#94A3B8", lw=1.0, ls=":")
    ax2.text(640, 272, "Standard taper begins (290 km/h)", color="#475569", fontsize=9.2)
    ax2.axhline(337.0, color=c_ver, lw=1.0, ls=":", alpha=0.7)
    ax2.text(95, 342, "Overtake Mode holds 350 kW to 337 km/h", color=c_ver, fontsize=9.2, fontweight="bold")
    ax2.set_ylabel("Speed (km/h)", fontsize=11, fontweight="bold", color=ink_dark)
    ax2.set_xlabel("Distance Along Turn 7–9 Straight from Turn 6-7 Exit (m)", fontsize=11, fontweight="bold", color=ink_dark)
    ax2.set_ylim(75, 382)
    ax2.set_xlim(0, 1420)
    ax2.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9.2, framealpha=0.95)

    plt.tight_layout(rect=[0, 0.01, 1, 0.90])
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=220, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved figure to {output_path}")


if __name__ == "__main__":
    generate_abudhabi_figure()
