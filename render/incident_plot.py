"""
Specialized Incident Reconstruction Plot for Kimi Antonelli Turn 14 Recovery Disruption.
Focuses strictly on the Lap 49/50 transition:
- Lift & re-apply on the Strip straight ahead of Turn 14
- Turn 14 braking zone (Normal ~0.68 MJ harvest vs Disrupted 0 kW harvest vs 0.3 MJ Floor Reserve)
- Chicane apex
- Acceleration sprint down start/finish straight toward Turn 1.
"""

import os
import numpy as np
import matplotlib.pyplot as plt

def generate_incident_figure(output_path: str = "output/antonelli_turn14_incident_reconstruction.png"):
    t = np.linspace(0, 15.0, 750)
    dt = t[1] - t[0]

    mguk_normal = np.zeros_like(t)
    mguk_disrupted = np.zeros_like(t)
    mguk_reserve = np.zeros_like(t)

    # Initial usable battery state at end of Strip straight (~0.10 MJ usable above minimum SoC)
    e_norm = 0.10
    e_disrupt = 0.10
    # Floor reserve case holds back exactly 0.30 MJ from earlier straightaway deployment
    # (costing ~0.17s earlier on the straight in exchange for guaranteed exit protection)
    e_res = 0.30  

    soc_normal = np.zeros_like(t)
    soc_disrupted = np.zeros_like(t)
    soc_reserve = np.zeros_like(t)

    speed_normal = np.zeros_like(t)
    speed_disrupted = np.zeros_like(t)
    speed_reserve = np.zeros_like(t)

    v_norm = 88.0    # ~317 km/h approaching Turn 14
    v_disrupt = 88.0
    v_res = 88.0

    mass = 768.0
    cda_x = 0.94
    rho = 1.151

    # Timeline:
    # t = 0.0 to 0.7s: Strip straight approach (Lift & re-apply occurs here)
    # t = 0.7 to 2.8s: Heavy Braking into Turn 14 (2.1s duration down to ~96 km/h)
    # t = 2.8 to 4.4s: Traversing Turn 14 chicane apex at ~96 km/h
    # t = 4.4 to 15.0s: Acceleration sprint down start/finish straight to Turn 1

    for idx, ti in enumerate(t):
        # 1. Approach & Lift on Straight: t in [0.0, 0.7]s
        if ti < 0.7:
            mguk_normal[idx] = 0.0
            mguk_reserve[idx] = 0.0

            # Disrupted car: throttle re-apply triggers an inadvertent MGU-K deployment blip (+160 kW)
            # which quickly drains the remaining 0.10 MJ buffer ahead of the chicane
            if 0.08 <= ti < 0.65 and e_disrupt > 0.005:
                p_inadvertent = 160.0
                mguk_disrupted[idx] = p_inadvertent
                e_disrupt = max(0.0, e_disrupt - (p_inadvertent * dt / 1000.0) / 0.95)
            else:
                mguk_disrupted[idx] = 0.0

            # Aerodynamic drag during lift-off
            drag = 0.5 * rho * cda_x * (v_norm ** 2)
            a = -drag / mass
            v_norm += a * dt
            v_disrupt += a * dt
            v_res += a * dt

        # 2. Braking Phase into Turn 14: t in [0.7, 2.8]s
        elif 0.7 <= ti < 2.8:
            # Normal car harvests at -350 kW
            mguk_normal[idx] = -350.0
            e_norm += (350.0 * dt / 1000.0) * 0.92  # Recovers ~0.67 MJ

            # Disrupted car: harvest suppressed -> 0 kW MGU-K, buffer stays flat at 0.00 MJ
            mguk_disrupted[idx] = 0.0
            e_disrupt = 0.0

            # Floor reserve case: harvesting also disrupted, but 0.3 MJ floor was locked earlier
            mguk_reserve[idx] = 0.0

            # Mechanical braking down to 96 km/h (26.7 m/s)
            v_norm = max(26.7, v_norm - 29.2 * dt)
            v_disrupt = max(26.7, v_disrupt - 29.2 * dt)
            v_res = max(26.7, v_res - 29.2 * dt)

        # 3. Chicane Apex: t in [2.8, 4.4]s
        elif 2.8 <= ti < 4.4:
            mguk_normal[idx] = 0.0
            mguk_disrupted[idx] = 0.0
            mguk_reserve[idx] = 0.0
            v_norm = 26.7
            v_disrupt = 26.7
            v_res = 26.7

        # 4. Acceleration Sprint to Turn 1: t >= 4.4s
        else:
            # Normal: deploys 350 kW until buffer is depleted (~2.0s), then ICE alone
            if e_norm > 0.02:
                mguk_normal[idx] = 350.0
                e_norm -= (350.0 * dt / 1000.0) / 0.95
            else:
                mguk_normal[idx] = 0.0

            # Disrupted: Arrived with ZERO usable boost -> 0 kW MGU-K throughout exit sprint
            mguk_disrupted[idx] = 0.0
            e_disrupt = 0.0

            # Floor Reserve: Deploys 200 kW corner-exit propulsion using the 0.3 MJ floor (~1.5s)
            if e_res > 0.02:
                mguk_reserve[idx] = 200.0
                e_res -= (200.0 * dt / 1000.0) / 0.95
            else:
                mguk_reserve[idx] = 0.0

            # Normal vehicle integration (up to 750 kW hybrid, then 400 kW ICE)
            p_norm = (400.0 + mguk_normal[idx]) * 1000.0
            drag_norm = 0.5 * rho * cda_x * (v_norm ** 2)
            f_norm = (p_norm / v_norm) - drag_norm
            v_norm += (f_norm / mass) * dt

            # Disrupted vehicle integration (400 kW combustion ICE alone throughout)
            p_disrupt = 400.0 * 1000.0
            drag_disrupt = 0.5 * rho * cda_x * (v_disrupt ** 2)
            f_disrupt = (p_disrupt / v_disrupt) - drag_disrupt
            v_disrupt += (f_disrupt / mass) * dt

            # Reserve vehicle integration (600 kW blended output, then 400 kW ICE)
            p_res = (400.0 + mguk_reserve[idx]) * 1000.0
            drag_res = 0.5 * rho * cda_x * (v_res ** 2)
            f_res = (p_res / v_res) - drag_res
            v_res += (f_res / mass) * dt

        soc_normal[idx] = max(0.0, e_norm)
        soc_disrupted[idx] = max(0.0, e_disrupt)
        soc_reserve[idx] = max(0.0, e_res)

        speed_normal[idx] = v_norm * 3.6
        speed_disrupted[idx] = v_disrupt * 3.6
        speed_reserve[idx] = v_res * 3.6

    # Calculate exact time delta over the 600m sprint to finish line
    dist_norm = np.cumsum(speed_normal / 3.6 * dt)
    dist_disrupt = np.cumsum(speed_disrupted / 3.6 * dt)
    dist_res = np.cumsum(speed_reserve / 3.6 * dt)

    idx_exit = int(4.4 / dt)
    exit_dist_norm = dist_norm - dist_norm[idx_exit]
    exit_dist_disrupt = dist_disrupt - dist_disrupt[idx_exit]
    exit_dist_res = dist_res - dist_res[idx_exit]
    
    target_sprint_m = 600.0
    t_norm_600 = np.interp(target_sprint_m, exit_dist_norm[idx_exit:], t[idx_exit:]) - 4.4
    t_disrupt_600 = np.interp(target_sprint_m, exit_dist_disrupt[idx_exit:], t[idx_exit:]) - 4.4
    t_res_600 = np.interp(target_sprint_m, exit_dist_res[idx_exit:], t[idx_exit:]) - 4.4

    delta_t_sim = t_disrupt_600 - t_norm_600
    delta_t_recovered = t_disrupt_600 - t_res_600

    delta_v_final = speed_normal[-1] - speed_disrupted[-1]

    # Plot styling (Light Executive Theme)
    plt.style.use("default")
    fig, axes = plt.subplots(3, 1, figsize=(12, 10.5), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.3, 1.6]})
    fig.patch.set_facecolor("#ffffff")

    BG_PANEL = "#f8fafc"
    GRID_COLOR = "#e2e8f0"
    SPINE_COLOR = "#cbd5e1"
    TEXT_MAIN = "#0f172a"
    TEXT_MUTED = "#64748b"

    COLOR_NORM = "#0284c7"    # Tech Blue (Baseline Full Regen)
    COLOR_DISRUPT = "#e11d48" # Crimson Red (Antonelli Disrupted)
    COLOR_RESERVE = "#16a34a" # Emerald Green (Proposed Floor Reserve)

    for ax in axes:
        ax.set_facecolor(BG_PANEL)
        ax.grid(True, color=GRID_COLOR, linestyle="--", linewidth=0.7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color(SPINE_COLOR)
        ax.spines["left"].set_color(SPINE_COLOR)
        ax.tick_params(colors=TEXT_MUTED, labelsize=9)

    # Shaded Functional Zones (Direct on-plot header labels, no legend pollution)
    for ax in axes:
        ax.axvspan(0.0, 0.7, color="#f1f5f9", alpha=0.6)
        ax.axvspan(0.7, 2.8, color="#e2e8f0", alpha=0.55)
        ax.axvspan(2.8, 4.4, color="#fed7aa", alpha=0.35)
        ax.axvspan(4.4, 15.0, color="#dcfce7", alpha=0.30)

    # Zone pill badges cleanly positioned within each column (zero overlap)
    pill_props = dict(boxstyle="round,pad=0.28", fc="#ffffff", ec="#cbd5e1", lw=0.8)
    axes[0].text(0.35, 388, "① Lift", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(1.75, 388, "② T14 Braking", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(3.6, 388, "③ Chicane Apex", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)
    axes[0].text(9.7, 388, "④ Sprint to Turn 1", ha="center", va="center", fontsize=8, fontweight="bold", color="#334155", bbox=pill_props)

    # -------------------------------------------------------------------------
    # Panel 1: MGU-K Power Flow (kW)
    # -------------------------------------------------------------------------
    ax1 = axes[0]
    ax1.plot(t, mguk_normal, color=COLOR_NORM, linewidth=2.2, label="Normal Strategy (Full 2.1s Harvest @ -350 kW)")
    ax1.plot(t, mguk_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted Case (Inadvertent blip drains buffer on straight -> 0 kW exit)")
    ax1.plot(t, mguk_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label="Floor Reserve Case (Deploys 200 kW corner-exit propulsion)")

    ax1.axhline(0.0, color="#94a3b8", linestyle="-", linewidth=0.8)
    ax1.axhline(350.0, color="#f59e0b", linestyle=":", linewidth=1.0, label="FIA +350 kW Deployment Ceiling")
    ax1.axhline(-350.0, color="#64748b", linestyle="--", linewidth=1.0, label="FIA -350 kW Regen Limit")
    ax1.set_ylabel("MGU-K Power\n(kW)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax1.set_ylim(-400, 440)
    # Place legend in completely empty lower-right quadrant (y < 0, t > 5s has zero curves)
    ax1.legend(loc="lower right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    # -------------------------------------------------------------------------
    # Panel 2: Usable Battery Buffer (MJ)
    # -------------------------------------------------------------------------
    ax2 = axes[1]
    ax2.plot(t, soc_normal, color=COLOR_NORM, linewidth=2.2, label="Normal: Recovers ~0.67 MJ (Peaks at 0.77 MJ)")
    ax2.plot(t, soc_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted: 0.00 MJ usable boost at apex exit")
    ax2.plot(t, soc_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label=f"Floor Reserve: 0.30 MJ held back (+0.17s straight cost, recovers {delta_t_recovered:.2f}s exit)")

    ax2.axhline(0.0, color="#ef4444", linestyle="-", linewidth=1.0)
    ax2.set_ylabel("Usable Buffer (MJ)\n(Above min SoC)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax2.set_ylim(-0.05, 0.95)
    ax2.legend(loc="upper right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    # -------------------------------------------------------------------------
    # Panel 3: Speed out of Chicane to Turn 1 (km/h)
    # -------------------------------------------------------------------------
    ax3 = axes[2]
    ax3.plot(t, speed_normal, color=COLOR_NORM, linewidth=2.2, label="Normal Exit (up to 750 kW hybrid deployment, then ICE)")
    ax3.plot(t, speed_disrupted, color=COLOR_DISRUPT, linewidth=2.4, linestyle="--", label="Disrupted Exit (400 kW Combustion ICE alone throughout)")
    ax3.plot(t, speed_reserve, color=COLOR_RESERVE, linewidth=1.8, linestyle=":", label=f"Floor Reserve Exit (600 kW Blended, recovers {delta_t_recovered:.2f}s)")

    # Direct Simulated Delta Annotation (Placed in lower right, leaving the t=4.4-7s divergence completely unblocked)
    ax3.annotate(
        f"SIMULATED ACCELERATION DEFICIT:\n-{delta_v_final:.1f} km/h final speed  |  +{delta_t_sim:.2f}s over 600m sprint\n"
        f"(Simulation isolates power delta only; driver reported 1–2s total loss)",
        xy=(14.5, speed_disrupted[-1]),
        xytext=(8.0, 95),
        arrowprops=dict(facecolor=COLOR_DISRUPT, edgecolor="#ffffff", shrink=0.08, width=1.5, headwidth=6),
        bbox=dict(boxstyle="round,pad=0.6", fc=COLOR_DISRUPT, ec="#ffffff", lw=1.2, alpha=0.95),
        fontsize=8.5, fontweight="bold", color="#ffffff"
    )

    ax3.set_ylabel("Speed (km/h)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_xlabel("Elapsed Time through Turn 14 Chicane Sequence (seconds)", color=TEXT_MAIN, fontweight="bold", fontsize=10)
    ax3.set_ylim(80, 325)
    # Place legend above annotation box in empty lower-right zone
    ax3.legend(bbox_to_anchor=(0.98, 0.48), loc="upper right", fontsize=8.2, framealpha=0.92, facecolor="#ffffff", edgecolor=SPINE_COLOR)

    # Master Title Block
    fig.suptitle(
        "KIMI ANTONELLI TURN 14 ENERGY RECOVERY DISRUPTION · 2026 LAS VEGAS GP\n"
        "Forward Dynamics Simulation Output (Not Constructor Telemetry)\n"
        "Reconstruction of Lap 49/50 Transition: Normal Recovery vs. Disrupted Harvest vs. 0.3 MJ Floor Reserve",
        fontsize=11.5, fontweight="bold", color=TEXT_MAIN, y=0.98
    )

    # Explanatory Caption at Bottom (Clean, unclipped, without stray asterisks)
    fig.text(
        0.5, 0.015,
        "Model simplifies Turns 14–17 chicane into a single apex. Starting buffer: ~0.10 MJ usable above minimum SoC threshold.\n"
        f"Floor reserve locks 0.30 MJ on the straight (+0.17s cost) to guarantee exit power (+{delta_t_recovered:.2f}s recovered). Simulation isolates powertrain delta only (+{delta_t_sim:.2f}s vs 1–2s reported total loss).",
        ha="center", fontsize=8.5, color=TEXT_MUTED
    )

    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=180, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
    print(f"[Incident Chart Generated] Saved to {output_path}")

if __name__ == "__main__":
    generate_incident_figure()
