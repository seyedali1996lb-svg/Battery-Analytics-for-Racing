"""
Qatar GP 2026 Reconstruction: The 0.75 s/lap Floor Debris Paradox at Lusail.
Compares three forward-dynamics scenarios over the 5,419 m Lusail International Circuit:
1. Healthy Car — Naive Burst (empties 4.0 MJ buffer at 2,988 m; 1.44 MJ braking harvest)
2. Healthy Chaser — Art. 5.4.9 Overtake Mode (MOM up to 337 km/h, still hits starvation)
3. Damaged Mercedes (-21% Cl, +7.5% CdA -> +0.75 s/lap) — Defensive Downcharging / Super-Clipping
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracks.calendar import load_circuit
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode
from simulation.session_data import get_session_context
from physics.vehicle import F12026Vehicle


def generate_qatar_figure(output_path: str = "output/qatar_2026_lusail_debris_analysis.png"):
    circuit = load_circuit("lusail")
    ctx = get_session_context("lusail", session_type="Race")

    # 1. Healthy Naive Burst (hits starvation cliff at ~2,988 m)
    res_naive = LapSimulator(F12026Vehicle()).run_simulation(
        circuit, strategy_mode=StrategyMode.NAIVE_BOOST, session_context=ctx
    )

    # 2. Healthy Chaser with Art. 5.4.9 Manual Override Mode (MOM)
    res_mom = LapSimulator(F12026Vehicle()).run_simulation(
        circuit, strategy_mode=StrategyMode.MANUAL_OVERRIDE, session_context=ctx
    )

    # 3. Healthy Downcharging / Super-Clipping Benchmark
    res_dc_ok = LapSimulator(F12026Vehicle()).run_simulation(
        circuit, strategy_mode=StrategyMode.DOWNCHARGING, session_context=ctx
    )

    # 4. Damaged Mercedes (T-tray/bib debris: -21% Z-Mode Cl, +7.5% CdA -> ~+0.75 s/lap)
    v_dmg = F12026Vehicle()
    v_dmg.aero.z_cla *= 0.79
    v_dmg.aero.z_cda *= 1.075
    v_dmg.aero.x_cda *= 1.075
    res_dmg = LapSimulator(v_dmg).run_simulation(
        circuit, strategy_mode=StrategyMode.DOWNCHARGING, session_context=ctx
    )

    damage_delta_s = res_dmg.lap_time_s - res_dc_ok.lap_time_s

    df_naive = res_naive.telemetry_df
    df_mom = res_mom.telemetry_df
    df_dmg = res_dmg.telemetry_df

    dist = df_naive["distance_m"].values

    # Find first starvation meter (battery <= 0.02 MJ)
    starv_idx_naive = np.where(df_naive["battery_energy_mj"].values <= 0.02)[0]
    starv_m_naive = dist[starv_idx_naive[0]] if len(starv_idx_naive) > 0 else 5419.0

    starv_idx_mom = np.where(df_mom["battery_energy_mj"].values <= 0.02)[0]
    starv_m_mom = dist[starv_idx_mom[0]] if len(starv_idx_mom) > 0 else 5419.0

    # Plot styling (Light Executive Theme matching incident_plot.py)
    plt.style.use("default")
    fig, axes = plt.subplots(
        3, 1, figsize=(12.5, 10.8), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.25, 1.55]}
    )
    fig.patch.set_facecolor("#ffffff")

    BG_PANEL = "#f8fafc"
    GRID_COLOR = "#e2e8f0"
    SPINE_COLOR = "#cbd5e1"
    TEXT_MAIN = "#0f172a"
    TEXT_MUTED = "#64748b"

    COLOR_NAIVE = "#0284c7"   # Tech Blue (Naive Burst)
    COLOR_MOM = "#ea580c"     # McLaren Papaya Orange (Art. 5.4.9 MOM Chaser)
    COLOR_DMG = "#0d9488"     # Mercedes Teal (Damaged Floor + Downcharging)

    for ax in axes:
        ax.set_facecolor(BG_PANEL)
        ax.grid(True, color=GRID_COLOR, linestyle="--", linewidth=0.7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color(SPINE_COLOR)
        ax.spines["left"].set_color(SPINE_COLOR)
        ax.tick_params(colors=TEXT_MUTED, labelsize=9)

    # Shaded Lusail Functional Zones (aligned to actual telemetry features)
    for ax in axes:
        ax.axvspan(0, 1068, color="#dbeafe", alpha=0.35)      # 1.068 km Main Pit Straight
        ax.axvspan(1068, 2250, color="#fef3c7", alpha=0.25)   # T1-T5 Fast Sweepers
        ax.axvspan(2250, 2600, color="#e2e8f0", alpha=0.60)   # T6 Hairpin Braking
        ax.axvspan(2600, 5419, color="#dcfce7", alpha=0.25)   # T7-T16 High-Speed Run

    # Zone pill badges cleanly positioned at top of Panel 1
    pill_props = dict(boxstyle="round,pad=0.28", fc="#ffffff", ec="#cbd5e1", lw=0.8)
    axes[0].text(534, 405, "① 1.068 km Pit Straight", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(1659, 405, "② T1–T5 Fast Sweepers", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(2425, 405, "③ T6", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(4010, 405, "④ T7–T16 High-Speed Run (Low Regen)", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)

    # Smooth high-frequency bang-bang downcharging oscillation for clean visual readability
    dmg_mguk_smooth = df_dmg["mguk_power_kw"].rolling(15, center=True, min_periods=1).mean()

    # -------------------------------------------------------------------------
    # Panel 1: MGU-K Power Flow (kW)
    # -------------------------------------------------------------------------
    ax1 = axes[0]
    ax1.plot(dist, df_naive["mguk_power_kw"], color=COLOR_NAIVE, linewidth=1.9, alpha=0.85,
             label=f"Healthy Naive Burst (Starves at {starv_m_naive:.0f} m; {res_naive.total_energy_harvested_mj:.2f} MJ regen)")
    ax1.plot(dist, df_mom["mguk_power_kw"], color=COLOR_MOM, linewidth=2.0, linestyle="--",
             label=f"Healthy Chaser Art. 5.4.9 MOM (350 kW to 337 km/h; starves at {starv_m_mom:.0f} m)")
    ax1.plot(dist, dmg_mguk_smooth, color=COLOR_DMG, linewidth=2.2,
             label=f"Damaged Floor (+{damage_delta_s:.2f} s/lap) + Downcharging ({res_dmg.total_energy_harvested_mj:.2f} MJ harvested)")

    ax1.axhline(0.0, color="#94a3b8", linestyle="-", linewidth=0.8)
    ax1.axhline(350.0, color="#f59e0b", linestyle=":", linewidth=1.0, label="FIA +350 kW Deployment Ceiling")
    ax1.axhline(-350.0, color="#64748b", linestyle="--", linewidth=1.0, label="FIA -350 kW Regen Limit")
    ax1.set_ylabel("MGU-K Power\n(kW)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax1.set_ylim(-410, 455)
    ax1.legend(loc="lower right", fontsize=8.0, framealpha=0.93, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    # -------------------------------------------------------------------------
    # Panel 2: Usable Battery Buffer (MJ)
    # -------------------------------------------------------------------------
    ax2 = axes[1]
    ax2.plot(dist, df_naive["battery_energy_mj"], color=COLOR_NAIVE, linewidth=1.9, alpha=0.85,
             label="Naive Burst: Hits 0.00 MJ wall before Sector 3")
    ax2.plot(dist, df_mom["battery_energy_mj"], color=COLOR_MOM, linewidth=2.0, linestyle="--",
             label="Chaser MOM: Burns buffer faster down Pit Straight")
    ax2.plot(dist, df_dmg["battery_energy_mj"], color=COLOR_DMG, linewidth=2.2,
             label="Damaged Floor + Downcharging: Sustained buffer via straightaway harvest")

    ax2.axvline(starv_m_naive, color=COLOR_NAIVE, linestyle=":", linewidth=1.2, alpha=0.8)
    ax2.axhline(0.0, color="#ef4444", linestyle="-", linewidth=1.0)
    ax2.set_ylabel("Usable Buffer (MJ)\n(4.0 MJ Window)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax2.set_ylim(-0.15, 4.35)
    ax2.legend(loc="upper right", fontsize=8.0, framealpha=0.93, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    # -------------------------------------------------------------------------
    # Panel 3: Speed Profile (km/h)
    # -------------------------------------------------------------------------
    ax3 = axes[2]
    ax3.plot(dist, df_naive["speed_kmh"], color=COLOR_NAIVE, linewidth=1.9, alpha=0.85,
             label=f"Naive Burst: {res_naive.lap_time_s:.2f} s ({res_naive.top_speed_kmh:.1f} km/h peak)")
    ax3.plot(dist, df_mom["speed_kmh"], color=COLOR_MOM, linewidth=2.0, linestyle="--",
             label=f"Chaser MOM (Art. 5.4.9): {res_mom.lap_time_s:.2f} s ({res_mom.top_speed_kmh:.1f} km/h peak)")
    ax3.plot(dist, df_dmg["speed_kmh"], color=COLOR_DMG, linewidth=2.2,
             label=f"Damaged Floor + Downcharging: {res_dmg.lap_time_s:.2f} s ({res_dmg.top_speed_kmh:.1f} km/h peak)")

    # Callout box placed in empty lower-right quadrant (t/dist > 3400m, y < 145 km/h)
    ax3.annotate(
        f"LUSAIL ENERGY BOTTLENECK:\n"
        f"Braking harvest only {res_naive.total_energy_harvested_mj:.2f} MJ/lap vs ~18.1 MJ demand\n"
        f"Floor debris (-21% Cl, +7.5% CdA) costs +{damage_delta_s:.2f} s/lap,\n"
        f"but straightaway downcharging ({res_dmg.total_energy_harvested_mj:.2f} MJ) defends T16 exit",
        xy=(1068, df_dmg["speed_kmh"].iloc[int(1068 / 2.0)]),
        xytext=(3420, 86),
        arrowprops=dict(facecolor=COLOR_DMG, edgecolor="#ffffff", shrink=0.04, width=1.4, headwidth=6),
        bbox=dict(boxstyle="round,pad=0.55", fc=COLOR_DMG, ec="#ffffff", lw=1.2, alpha=0.95),
        fontsize=8.2, fontweight="bold", color="#ffffff"
    )

    ax3.set_ylabel("Speed (km/h)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_xlabel("Track Distance around Lusail International Circuit (meters)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_ylim(75, 365)
    ax3.set_xlim(0, 5419)
    ax3.legend(loc="lower left", fontsize=8.0, framealpha=0.93, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    fig.suptitle(
        "2026 QATAR GP · LUSAIL ENERGY & FLOOR DEBRIS PARADOX\n"
        "Forward Dynamics Simulation Output (Not Constructor Telemetry)\n"
        "Why a +0.75 s/lap Floor Penalty Held P2: Low Braking Harvest (1.44 MJ) vs. Defensive Downcharging",
        fontsize=11.5, fontweight="bold", color=TEXT_MAIN, y=0.98
    )

    fig.text(
        0.5, 0.012,
        f"Calibrated to Lusail (5,419 m) with OpenF1 Session #11428 (Race) conditions ({ctx.air_temp_c:.1f} °C air, {ctx.track_temp_c:.1f} °C track, rho = {ctx.air_density_kg_m3:.4f} kg/m^3, {ctx.fuel_load_kg:.0f} kg fuel).\n"
        f"Floor/bib debris modeled as -21% Z-Mode downforce and +7.5% drag (+{damage_delta_s:.2f} s/lap). Downcharging harvests surplus ICE power on straights.",
        ha="center", fontsize=8.3, color=TEXT_MUTED
    )

    plt.tight_layout(rect=[0, 0.032, 1, 0.935])
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=180, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
    print(f"[Qatar Plot Generated] Saved to {output_path}")
    print(f"Naive: {res_naive.lap_time_s:.3f}s, starv={starv_m_naive:.0f}m, harvest={res_naive.total_energy_harvested_mj:.2f}MJ, top={res_naive.top_speed_kmh:.1f}km/h")
    print(f"MOM:   {res_mom.lap_time_s:.3f}s, starv={starv_m_mom:.0f}m, harvest={res_mom.total_energy_harvested_mj:.2f}MJ, top={res_mom.top_speed_kmh:.1f}km/h")
    print(f"DC OK: {res_dc_ok.lap_time_s:.3f}s, harvest={res_dc_ok.total_energy_harvested_mj:.2f}MJ, top={res_dc_ok.top_speed_kmh:.1f}km/h")
    print(f"DMG:   {res_dmg.lap_time_s:.3f}s (delta={damage_delta_s:+.3f}s), harvest={res_dmg.total_energy_harvested_mj:.2f}MJ, top={res_dmg.top_speed_kmh:.1f}km/h")


if __name__ == "__main__":
    generate_qatar_figure()
