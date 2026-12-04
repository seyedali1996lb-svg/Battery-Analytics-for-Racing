"""
Specialized Incident Reconstruction Plot for Kimi Antonelli Turn 14 Recovery Disruption.
Wired directly into the core `LapSimulator`, `F12026Vehicle`, and `build_discretized_circuit`
physics engine (no standalone toy integrator).

Models the Lap 49/50 transition:
- Lift & re-apply on the Strip straight ahead of Turn 14
- Turn 14 braking zone (Normal harvest vs Disrupted 0 kW harvest vs 0.30 MJ Floor Reserve)
- Chicane apex
- Acceleration sprint down start/finish straight toward Turn 1.
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tracks.track import TrackSegment, SegmentType, build_discretized_circuit
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode, StrategyParameters


def build_t14_chicane_sector():
    """Constructs a 3-segment Las Vegas Turn 14 chicane + S/F sprint sector."""
    segments = [
        TrackSegment("Strip Approach (Lift)", SegmentType.STRAIGHT, length_m=180.0),
        TrackSegment("Turn 14 Chicane Apex", SegmentType.CORNER, length_m=45.0, radius_m=28.0, corner_apex_speed_kmh=96.0, turn_direction=1),
        TrackSegment("Start/Finish Sprint to T1", SegmentType.STRAIGHT, length_m=700.0),
    ]
    return build_discretized_circuit(
        name="Las Vegas T14 Chicane Sequence",
        country="USA",
        segments=segments,
        step_m=2.0,
        air_density_kg_m3=1.151,
    )


def generate_incident_figure(output_path: str = "output/antonelli_turn14_incident_reconstruction.png"):
    sector = build_t14_chicane_sector()

    # 1. Normal Recovery Case (0.10 MJ arrival, lift into T14, full -350 kW regen, 350 kW exit)
    sim_norm = LapSimulator()
    cfg_norm = StrategyParameters(
        mode=StrategyMode.TACTICAL_MANAGED,
        enforce_battery_limit=True,
        lift_and_coast_distance_m=60.0,
        high_speed_clip_kmh=355.0,
        derating_factor=1.0,
    )
    res_norm = sim_norm.run_simulation(
        sector,
        strategy_mode=StrategyMode.TACTICAL_MANAGED,
        initial_battery_energy_mj=0.10,
        custom_strategy_params=cfg_norm,
        periodic_speed=False,
        initial_speed_ms=88.0,
    )

    # 2. Disrupted Harvest Case (inadvertent +160 kW blip on lift + regen suppressed in braking)
    sim_disrupt = LapSimulator()
    res_disrupt = sim_disrupt.run_simulation(
        sector,
        strategy_mode=StrategyMode.TACTICAL_MANAGED,
        initial_battery_energy_mj=0.10,
        custom_strategy_params=cfg_norm,
        periodic_speed=False,
        initial_speed_ms=88.0,
        fault_windows=[
            (0.05, 0.70, "inadvertent_deploy", 160.0),
            (0.50, 4.50, "regen_suppressed", 0.0),
        ],
    )

    # 3. 0.30 MJ Floor Reserve Case (regen suppressed, 200 kW blended exit from 0.30 MJ floor)
    sim_res = LapSimulator()
    cfg_res = StrategyParameters(
        mode=StrategyMode.TACTICAL_MANAGED,
        enforce_battery_limit=True,
        lift_and_coast_distance_m=60.0,
        high_speed_clip_kmh=355.0,
        derating_factor=200.0 / 350.0,
    )
    res_reserve = sim_res.run_simulation(
        sector,
        strategy_mode=StrategyMode.TACTICAL_MANAGED,
        initial_battery_energy_mj=0.30,
        custom_strategy_params=cfg_res,
        periodic_speed=False,
        initial_speed_ms=88.0,
        fault_windows=[
            (0.50, 4.50, "regen_suppressed", 0.0),
        ],
    )

    df_n = res_norm.telemetry_df
    df_d = res_disrupt.telemetry_df
    df_r = res_reserve.telemetry_df

    t_max = min(
        float(df_n["time_s"].iloc[-1]),
        float(df_d["time_s"].iloc[-1]),
        float(df_r["time_s"].iloc[-1]),
    )
    t = np.linspace(0.0, t_max, 600)

    mguk_normal = np.interp(t, df_n["time_s"].values, df_n["mguk_power_kw"].values)
    mguk_disrupted = np.interp(t, df_d["time_s"].values, df_d["mguk_power_kw"].values)
    mguk_reserve = np.interp(t, df_r["time_s"].values, df_r["mguk_power_kw"].values)

    soc_normal = np.interp(t, df_n["time_s"].values, df_n["battery_energy_mj"].values)
    soc_disrupted = np.interp(t, df_d["time_s"].values, df_d["battery_energy_mj"].values)
    soc_reserve = np.interp(t, df_r["time_s"].values, df_r["battery_energy_mj"].values)

    speed_normal = np.interp(t, df_n["time_s"].values, df_n["speed_kmh"].values)
    speed_disrupted = np.interp(t, df_d["time_s"].values, df_d["speed_kmh"].values)
    speed_reserve = np.interp(t, df_r["time_s"].values, df_r["speed_kmh"].values)

    # Calculate exact time delta over the 600m sprint from chicane exit (225m -> 825m)
    t_exit_n = float(np.interp(225.0, df_n["distance_m"].values, df_n["time_s"].values))
    t_exit_d = float(np.interp(225.0, df_d["distance_m"].values, df_d["time_s"].values))
    t_exit_r = float(np.interp(225.0, df_r["distance_m"].values, df_r["time_s"].values))

    t_600_n = float(np.interp(825.0, df_n["distance_m"].values, df_n["time_s"].values)) - t_exit_n
    t_600_d = float(np.interp(825.0, df_d["distance_m"].values, df_d["time_s"].values)) - t_exit_d
    t_600_r = float(np.interp(825.0, df_r["distance_m"].values, df_r["time_s"].values)) - t_exit_r

    delta_t_sim = t_600_d - t_600_n
    delta_t_recovered = t_600_d - t_600_r
    v_600_n = float(np.interp(825.0, df_n["distance_m"].values, df_n["speed_kmh"].values))
    v_600_d = float(np.interp(825.0, df_d["distance_m"].values, df_d["speed_kmh"].values))
    delta_v_final = v_600_n - v_600_d

    # Plot styling (Light Executive Theme)
    plt.style.use("default")
    fig, axes = plt.subplots(3, 1, figsize=(12, 10.5), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.3, 1.6]})
    fig.patch.set_facecolor("#ffffff")

    BG_PANEL = "#f8fafc"
    GRID_COLOR = "#e2e8f0"
    SPINE_COLOR = "#cbd5e1"
    TEXT_MAIN = "#0f172a"
    TEXT_MUTED = "#64748b"

    COLOR_NORM = "#0284c7"
    COLOR_DISRUPT = "#e11d48"
    COLOR_RESERVE = "#16a34a"

    for ax in axes:
        ax.set_facecolor(BG_PANEL)
        ax.grid(True, color=GRID_COLOR, linestyle="--", linewidth=0.7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color(SPINE_COLOR)
        ax.spines["left"].set_color(SPINE_COLOR)
        ax.tick_params(colors=TEXT_MUTED, labelsize=9)

    for ax in axes:
        ax.axvspan(0.0, 0.7, color="#f1f5f9", alpha=0.6)
        ax.axvspan(0.7, t_exit_n - 0.5, color="#e2e8f0", alpha=0.55)
        ax.axvspan(t_exit_n - 0.5, t_exit_n, color="#fed7aa", alpha=0.35)
        ax.axvspan(t_exit_n, t_max, color="#dcfce7", alpha=0.30)

    pill_props = dict(boxstyle="round,pad=0.28", fc="#ffffff", ec="#cbd5e1", lw=0.8)
    axes[0].text(0.35, 388, "① Lift", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(0.5 * (0.7 + t_exit_n - 0.5), 388, "② T14 Braking", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(t_exit_n - 0.25, 388, "③ Apex", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(0.5 * (t_exit_n + t_max), 388, "④ Sprint to Turn 1", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)

    ax1 = axes[0]
    ax1.plot(t, mguk_normal, color=COLOR_NORM, linewidth=2.2, label="Normal Strategy (Core LapSimulator Harvest @ -350 kW)")
    ax1.plot(t, mguk_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted Case (Inadvertent blip + regen suppressed -> 0 kW exit)")
    ax1.plot(t, mguk_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label="Floor Reserve Case (200 kW corner-exit propulsion)")
    ax1.axhline(0.0, color="#94a3b8", linestyle="-", linewidth=0.8)
    ax1.axhline(350.0, color="#f59e0b", linestyle=":", linewidth=1.0, label="FIA +350 kW Deployment Ceiling")
    ax1.axhline(-350.0, color="#64748b", linestyle="--", linewidth=1.0, label="FIA -350 kW Regen Limit")
    ax1.set_ylabel("MGU-K Power\n(kW)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax1.set_ylim(-400, 440)
    ax1.legend(loc="lower right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    ax2 = axes[1]
    peak_n = float(np.max(soc_normal))
    ax2.plot(t, soc_normal, color=COLOR_NORM, linewidth=2.2, label=f"Normal: Recovers to {peak_n:.2f} MJ")
    ax2.plot(t, soc_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted: 0.00 MJ usable boost at apex exit")
    ax2.plot(t, soc_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label=f"Floor Reserve: 0.30 MJ held back (recovers {delta_t_recovered:.2f}s exit)")
    ax2.axhline(0.0, color="#ef4444", linestyle="-", linewidth=1.0)
    ax2.set_ylabel("Usable Buffer (MJ)\n(Above min SoC)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax2.set_ylim(-0.05, max(0.85, peak_n + 0.15))
    ax2.legend(loc="upper right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    ax3 = axes[2]
    ax3.plot(t, speed_normal, color=COLOR_NORM, linewidth=2.2, label="Normal Exit (ICE + 350 kW MGU-K, then ICE)")
    ax3.plot(t, speed_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted Exit (400 kW ICE alone)")
    ax3.plot(t, speed_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label=f"Floor Reserve Exit (600 kW Blended, recovers {delta_t_recovered:.2f}s)")

    ax3.annotate(
        f"SIMULATED ACCELERATION DEFICIT:\n-{delta_v_final:.1f} km/h final speed  |  +{delta_t_sim:.2f}s over 600m sprint\n"
        f"(Core LapSimulator isolates power delta only; driver reported 1–2s total loss)",
        xy=(t[-1] * 0.96, speed_disrupted[-1]),
        xytext=(t_max * 0.52, 95),
        arrowprops=dict(facecolor=COLOR_DISRUPT, edgecolor="#ffffff", shrink=0.08, width=1.5, headwidth=6),
        bbox=dict(boxstyle="round,pad=0.6", fc=COLOR_DISRUPT, ec="#ffffff", lw=1.2, alpha=0.95),
        fontsize=8.5, fontweight="bold", color="#ffffff"
    )

    ax3.set_ylabel("Speed (km/h)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_xlabel("Elapsed Time through Turn 14 Chicane Sequence (seconds)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_ylim(80, 325)
    ax3.legend(bbox_to_anchor=(0.98, 0.48), loc="upper right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    fig.suptitle(
        "KIMI ANTONELLI TURN 14 ENERGY RECOVERY DISRUPTION · 2026 LAS VEGAS GP\n"
        "Forward Dynamics Simulation Output (Not Constructor Telemetry)\n"
        "Core LapSimulator Reconstruction: Normal Recovery vs. Disrupted Harvest vs. 0.30 MJ Floor Reserve",
        fontsize=11.5, fontweight="bold", color=TEXT_MAIN, y=0.98
    )

    fig.text(
        0.5, 0.015,
        "Simulated via core LapSimulator + F12026Vehicle + AdvancedEnergyStoreModel on a 3-segment T14 chicane sector.\n"
        f"Floor reserve locks 0.30 MJ (+{delta_t_recovered:.2f}s recovered on exit). Simulation isolates powertrain delta only (+{delta_t_sim:.2f}s vs 1–2s reported total loss).",
        ha="center", fontsize=8.5, color=TEXT_MUTED
    )

    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=180, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
    print(f"[Incident Chart Generated] Saved to {output_path}")
    return {
        "delta_t_sim_s": delta_t_sim,
        "delta_t_recovered_s": delta_t_recovered,
        "delta_v_final_kmh": delta_v_final,
    }


if __name__ == "__main__":
    generate_incident_figure()
