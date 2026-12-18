"""
Main Execution Engine for Formula 1 2026 Battery & Energy Dynamics Simulation Platform.
Features:
- Full 24-race championship calendar support (Round 1 to Round 24)
- 3D Track Elevation & Gravitational Grade Modeling
- Dual-Node Battery Thermal State (Core vs Surface gradient)
- 2026 Straightaway Downcharging (ICE charging MGU-K on straights)
- Calibrated Clip & Derate Energy Allocation
- Multi-Lap Grand Prix Stint Simulation (Fuel Burn & Thermal Heat Soak)
- High-impact terminal dashboard with progress bars and box-drawing aesthetics
- Publication-grade 5-panel dark telemetry charts (PNG)
- Standalone 60 FPS interactive HTML5 telemetry HUDs with Regulatory Sandbox (HTML)
- Animated motion clips (GIF/MP4)
"""

import argparse
import sys
import os

from physics.constants import ES_USABLE_CAPACITY_MJ, MGUK_MAX_POWER_KW, ICE_MAX_POWER_KW, get_regulation_spec
from tracks.calendar import load_circuit, list_available_tracks, TRACK_REGISTRY
from simulation.lap_sim import LapSimulator, SimulationResult
from simulation.energy_strategy import StrategyMode
from simulation.optimizer import EnergyOptimizer
from simulation.stint_sim import StintSimulator
from simulation.session_data import get_session_context, SessionType
from render.telemetry_plot import plot_telemetry_comparison
from render.interactive_html import generate_interactive_html
from render.animator import render_animation


def make_bar(val: float, max_val: float, width: int = 24, filled_char: str = "█", empty_char: str = "░") -> str:
    ratio = max(0.0, min(1.0, val / max_val))
    filled_len = int(round(ratio * width))
    return filled_char * filled_len + empty_char * (width - filled_len)


def run_single_simulation(track_key: str, args, track_info: dict):
    circuit = load_circuit(track_key, step_m=2.0)
    round_no = track_info.get("round", 0)
    gp_name = track_info.get("gp_title", circuit.name)
    country = track_info.get("country", circuit.country)
    category = track_info.get("category", "")

    print("\n" + "┌" + "─" * 78 + "┐")
    print(f"│  ROUND {round_no:02d} / 24 · {gp_name.upper():<45} │")
    print(f"│  {circuit.name} ({country}) · {circuit.total_length_m:.0f} meters{' ' * (37 - len(circuit.name) - len(country))}│")
    print("├" + "─" * 78 + "┤")
    print(f"│  Profile: {category:<67}│")
    print("└" + "─" * 78 + "┘")

    # Fetch Session Context & Empirical Weather
    sess_type = SessionType(getattr(args, "session", "fp1"))
    fetch_live = getattr(args, "fetch_live", True)
    session_ctx = get_session_context(track_key, session_type=sess_type, fetch_live=fetch_live)

    ref_str = f"{session_ctx.reference_real_lap_time_s:.3f}s ({session_ctx.reference_driver_name})" if session_ctx.reference_real_lap_time_s else "N/A (Historical/Simulated)"
    prov_str = session_ctx.provenance_source[:56]

    print("┌─ SESSION CONTEXT & EMPIRICAL PROVENANCE ─────────────────────────────────────┐")
    print(f"│  Session:          {session_ctx.session_name:<57} │")
    print(f"│  Data Source:      {prov_str:<57} │")
    print(f"│  Track Temp:       {session_ctx.track_temp_c:4.1f} °C  ·  Ambient: {session_ctx.air_temp_c:4.1f} °C  (Rho: {session_ctx.air_density_kg_m3:.4f} kg/m³)   │")
    print(f"│  Fuel Load:        {session_ctx.fuel_load_kg:4.1f} kg  ·  Tire: {session_ctx.tire_compound:<6}  (Grip Mult: {session_ctx.track_grip_multiplier:4.2f}x)    │")
    print(f"│  Real F1 Ref Lap:  {ref_str:<57} │")
    print("└──────────────────────────────────────────────────────────────────────────────┘")

    reg_year = getattr(args, "reg_year", 2026)
    sim = LapSimulator(reg_year=reg_year)

    # 1. Baseline
    res_base = sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED, session_context=session_ctx)
    deficit = res_base.total_energy_deployed_mj - res_base.total_energy_harvested_mj

    # 2. Naive 2026
    res_naive = sim.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST, baseline_result=res_base, session_context=session_ctx)
    delta_s = res_naive.lap_time_s - res_base.lap_time_s

    # 3. Tactical / Downcharging / Optimal Strategy
    if args.downcharge:
        selected_strategy = StrategyMode.DOWNCHARGING
        strat_label = "2026 Straightaway Downcharge"
        res_tactical = sim.run_simulation(circuit, strategy_mode=selected_strategy, baseline_result=res_base, session_context=session_ctx)
    elif args.optimize:
        selected_strategy = StrategyMode.OPTIMAL_CONTROL
        strat_label = "2026 Calibrated Clip Strategy"
        optimizer = EnergyOptimizer(sim)
        res_tactical = optimizer.optimize_lap(circuit)
    else:
        selected_strategy = StrategyMode.TACTICAL_MANAGED
        strat_label = "2026 Tactical Managed"
        res_tactical = sim.run_simulation(circuit, strategy_mode=selected_strategy, baseline_result=res_base, session_context=session_ctx)
    tact_delta = res_tactical.lap_time_s - res_base.lap_time_s
    time_saved = res_naive.lap_time_s - res_tactical.lap_time_s

    # Starvation info
    starvation_events = [e for e in res_naive.events if e.event_type == "ELECTRICAL_STARVATION"]
    starve_str = f"METER {starvation_events[0].meter:.0f}m" if starvation_events else "NONE"

    # Energy deficit bar
    deficit_bar = make_bar(deficit, 25.0, width=20)

    # Print Clean Dashboard
    print(f"\n  ┌─ LAP TIME COMPARISON ────────────────────────────────────────────────────────┐")
    print(f"  │  Unconstrained Baseline:    {res_base.lap_time_s:6.2f}s  (Top Speed: {res_base.top_speed_kmh:5.1f} km/h)          │")
    print(f"  │  2026 Naive Deployment:     {res_naive.lap_time_s:6.2f}s  (+{delta_s:4.2f}s DELTA · {res_naive.top_speed_kmh:5.1f} km/h)      │")
    print(f"  │  {strat_label:<26}: {res_tactical.lap_time_s:6.2f}s  (+{tact_delta:4.2f}s DELTA · SAVES {time_saved:4.2f}s)    │")
    print(f"  └──────────────────────────────────────────────────────────────────────────────┘")

    reg_spec = get_regulation_spec(reg_year)
    print(f"  ┌─ {reg_year} HIGH-FIDELITY THERMAL & GRAVITATIONAL METRICS ────────────────────────┐")
    print(f"  │  Electrical Boost Consumed: {res_base.total_energy_deployed_mj:5.2f} MJ (Demanded by chassis)            │")
    print(f"  │  Kinetic Regen Harvested:   {res_base.total_energy_harvested_mj:5.2f} MJ (Absorbed under braking)          │")
    print(f"  │  Net Energy Deficit:       [{deficit_bar}] {deficit:5.2f} MJ / lap              │")
    print(f"  │  First Starvation Cliff:    {starve_str:<18} (MGU-K cuts {reg_spec.mguk_max_deploy_kw:.0f}kW -> 0kW)       │")
    print(f"  │  Peak Cell Core Temp:       {res_naive.peak_core_temp_c:5.1f} °C      (Jelly-Roll Hotspot)         │")
    print(f"  │  Max Thermal Gradient:      {res_naive.max_thermal_gradient_c:5.1f} °C      (Core vs Surface delta)      │")
    print(f"  │  Peak Cell C-Rate:          {res_naive.peak_c_rate:5.1f} C       (Thermal Shock Level)        │")
    print(f"  │  Peak Joule I²R Heat Loss:  {res_naive.peak_joule_heat_loss_kw:5.2f} kW      (Cell core heat generation)  │")
    print(f"  └──────────────────────────────────────────────────────────────────────────────┘")

    # Multi-Lap Stint Simulation if requested
    if args.stint:
        print(f"\n  ┌─ MULTI-LAP GRAND PRIX STINT EVOLUTION ({args.stint} LAPS) ───────────────────────┐")
        stint_sim = StintSimulator(sim)
        res_stint = stint_sim.run_stint(circuit, num_laps=args.stint, strategy_mode=selected_strategy)
        print(f"  │  Lap │  Pace (s)  │ Fuel (kg) │ Car Mass │ Core Temp │ Surface T │ Top Speed │")
        print(f"  ├──────┼────────────┼───────────┼──────────┼───────────┼───────────┼───────────┤")
        for s in res_stint.lap_summaries[:8]:
            print(f"  │  L{s.lap_number:02d} │  {s.lap_time_s:6.2f}s   │  {s.fuel_remaining_kg:5.1f}kg  │  {s.vehicle_mass_kg:5.1f}kg │   {s.battery_core_temp_c:4.1f}°C  │   {s.battery_surface_temp_c:4.1f}°C   │ {s.top_speed_kmh:5.1f}km/h │")
        if len(res_stint.lap_summaries) > 8:
            last = res_stint.lap_summaries[-1]
            print(f"  │  ... │    ...     │    ...    │   ...    │    ...    │    ...    │    ...    │")
            print(f"  │  L{last.lap_number:02d} │  {last.lap_time_s:6.2f}s   │  {last.fuel_remaining_kg:5.1f}kg  │  {last.vehicle_mass_kg:5.1f}kg │   {last.battery_core_temp_c:4.1f}°C  │   {last.battery_surface_temp_c:4.1f}°C   │ {last.top_speed_kmh:5.1f}km/h │")
        print(f"  └──────┴────────────┴───────────┴──────────┴───────────┴───────────┴───────────┘")

    # Export Artifacts
    plot_file = os.path.join(args.outdir, f"{track_key}_telemetry_comparison.png")
    html_file = os.path.join(args.outdir, f"{track_key}_motion_hud.html")
    anim_file = os.path.join(args.outdir, f"{track_key}_motion_clip.gif")

    if args.render_plot:
        plot_telemetry_comparison(res_base, res_naive, res_tactical, output_path=plot_file)
        print(f"  [Artifact] High-Res Telemetry Chart:     {plot_file}")

    if args.render_html:
        generate_interactive_html(res_base, res_naive, res_tactical, output_html_path=html_file)
        print(f"  [Artifact] Interactive 60 FPS Web HUD:   {html_file}")

    if args.render_anim:
        render_animation(res_base, res_naive, output_path=anim_file, fps=25, downsample_factor=20)
        print(f"  [Artifact] Motion Trail Animation (GIF): {anim_file}")

    return {
        "round": round_no,
        "key": track_key,
        "track": gp_name,
        "base_time": res_base.lap_time_s,
        "naive_time": res_naive.lap_time_s,
        "tactical_time": res_tactical.lap_time_s,
        "deficit_mj": deficit,
        "starvations": len(starvation_events),
    }


def resolve_circuit_key(args) -> str:
    """
    Resolves the target circuit key from --round or --track argument.
    --round takes precedence if specified.
    """
    if args.round is not None:
        for k, v in TRACK_REGISTRY.items():
            if v["round"] == args.round:
                return k
        print(f"[Error] Round {args.round} not found in 2026 calendar (must be 1 to 24).")
        sys.exit(1)
    if args.track and args.track.lower() != "all":
        return args.track.lower()
    return "monza"


def main():
    parser = argparse.ArgumentParser(description="F1 2026 Battery & Energy Dynamics Simulation Engine")
    parser.add_argument("--track", default="monza", help="Circuit key (e.g. monza, lasvegas, baku, spa, monaco, or 'all')")
    parser.add_argument("--round", type=int, default=None, help="Round number (1 to 24) on the F1 calendar")
    parser.add_argument("--session", choices=["fp1", "fp2", "fp3", "sprint_quali", "sprint", "quali", "race"], default="fp1", help="Select weekend session (fp1, fp2, fp3, sprint_quali, sprint, quali, race)")
    parser.add_argument("--fetch-live", action=argparse.BooleanOptionalAction, default=True, help="Fetch real empirical weather & benchmarks via OpenF1 / Jolpica / Open-Meteo")
    parser.add_argument("--downcharge", action="store_true", help="Enable straight-line ICE generation (downcharging)")
    parser.add_argument("--optimize", action="store_true", help="Use Pontryagin/SQP optimal energy allocation")
    parser.add_argument("--stint", type=int, default=None, help="Simulate a multi-lap race stint of N laps (e.g. --stint 15)")
    parser.add_argument("--strategy", action="store_true", help="Run CRN Monte Carlo multi-stint pit strategy & sensitivity grid")
    parser.add_argument("--list-tracks", action="store_true", help="List all 24 registered championship circuits and exit")
    parser.add_argument("--render-plot", action=argparse.BooleanOptionalAction, default=True, help="Generate high-res comparison plot (use --no-render-plot to disable)")
    parser.add_argument("--render-html", action=argparse.BooleanOptionalAction, default=True, help="Generate interactive 60 FPS HTML5 HUD (use --no-render-html to disable)")
    parser.add_argument("--render-anim", action=argparse.BooleanOptionalAction, default=False, help="Generate animated motion GIF/MP4 clip")
    parser.add_argument("--web", action="store_true", help="Open the Unified 24-Track F1 2026 Web Hub in browser")
    parser.add_argument("--build-hub", action="store_true", help="Rebuild master 24-circuit dataset for the Web Hub")
    parser.add_argument("--battle", nargs=2, metavar=("DRIVER_A", "DRIVER_B"), help="Simulate a head-to-head battle between two drivers (e.g. --battle verstappen hamilton)")
    parser.add_argument("--grid", action="store_true", help="Simulate a full 22-car grid shootout for the selected circuit")
    parser.add_argument("--linkedin-post", action="store_true", help="Generate a narrative storytelling LinkedIn post & carousel outline")
    parser.add_argument("--reg-year", type=int, choices=[2026, 2027], default=2026, help="FIA Power Unit regulation spec year (2026 baseline or 2027 package)")
    parser.add_argument("--outdir", default="output", help="Output directory for generated media")

    args = parser.parse_args()

    if args.build_hub:
        from render.build_hub_data import build_championship_hub_data
        from render.generate_web_hub import build_index_html
        build_championship_hub_data()
        build_index_html()
        return

    if args.web:
        import webbrowser
        hub_path = os.path.abspath(os.path.join(args.outdir, "index.html"))
        data_path = os.path.abspath(os.path.join(args.outdir, "tracks", "manifest.js"))
        if not os.path.exists(hub_path) or not os.path.exists(data_path):
            print("\n[Initializing Web Hub] Pre-computing 24-circuit championship dataset...")
            from render.build_hub_data import build_championship_hub_data
            from render.generate_web_hub import build_index_html
            build_championship_hub_data()
            build_index_html()
        print(f"\n[Launching Web Hub] Opening: {hub_path}")
        webbrowser.open(f"file:///{hub_path}")
        return

    if args.strategy:
        circuit_key = resolve_circuit_key(args)
        from simulation.race_strategy import run_circuit_strategy_crn
        ranking, grid = run_circuit_strategy_crn(circuit_key)
        print(f"\n=== CRN PIT STRATEGY RANKING: {circuit_key.upper()} ===")
        print(ranking.head(8).to_string(index=False))
        print("\n=== 2D SENSITIVITY GRID (soft_adv_s x deg_scale) ===")
        print(grid.to_string(index=False))
        return

    # Driver Battle Mode
    if args.battle:
        circuit_key = resolve_circuit_key(args)
        circuit = load_circuit(circuit_key)
        from simulation.driver_battle import simulate_driver_battle
        da_id, db_id = args.battle[0], args.battle[1]
        print(f"\n" + "=" * 78)
        print(f"  F1 2026 HEAD-TO-HEAD BATTLE: {da_id.upper()} vs {db_id.upper()}")
        print(f"  CIRCUIT: {circuit.name.upper()} ({circuit.country})")
        print("=" * 78)

        battle = simulate_driver_battle(circuit, da_id, db_id, reg_year=args.reg_year)
        da, db = battle.driver_a, battle.driver_b
        ta, tb = battle.team_a, battle.team_b

        print(f"\n  [CAR A] {da.name} #{da.number} | {ta.full_name} ({ta.pu_supplier})")
        print(f"    • Lap Time:  {battle.sim_a.lap_time_s:.3f} s")
        print(f"    • Top Speed: {battle.sim_a.top_speed_kmh:.1f} km/h")
        print(f"    • Strategy:  {da.tactical_style.value.upper()}")
        print(f"    • Starvation Cliff: {'Meter ' + str(round(battle.starvation_meter_a)) + 'm' if battle.starvation_meter_a else 'NONE (Preserved)'}")

        print(f"\n  [CAR B] {db.name} #{db.number} | {tb.full_name} ({tb.pu_supplier})")
        print(f"    • Lap Time:  {battle.sim_b.lap_time_s:.3f} s")
        print(f"    • Top Speed: {battle.sim_b.top_speed_kmh:.1f} km/h")
        print(f"    • Strategy:  {db.tactical_style.value.upper()}")
        print(f"    • Starvation Cliff: {'Meter ' + str(round(battle.starvation_meter_b)) + 'm' if battle.starvation_meter_b else 'NONE (Preserved)'}")

        print("\n" + "-" * 78)
        print(f"  VERDICT: {battle.winner_driver.name.upper()} ({battle.winner_team.name}) wins by {abs(battle.lap_delta_s):.3f}s")
        if battle.overtake_events:
            print(f"  KEY MOMENT: Overtake at meter {battle.overtake_events[0]['meter']}m ({battle.overtake_events[0]['segment_name']})")
            print(f"    -> {battle.overtake_events[0]['passer']} passed {battle.overtake_events[0]['passed']} with {battle.overtake_events[0]['speed_delta_kmh']:+.1f} km/h overspeed")
        print("-" * 78 + "\n")

        if args.linkedin_post:
            from briefings.linkedin_generator import generate_linkedin_post
            generate_linkedin_post(circuit_key, da_id, db_id, reg_year=args.reg_year)
        return

    # Full Grid Shootout Mode
    if args.grid:
        circuit_key = resolve_circuit_key(args)
        circuit = load_circuit(circuit_key)
        from simulation.driver_battle import simulate_full_grid_shootout
        results = simulate_full_grid_shootout(circuit, reg_year=args.reg_year)

        print("\n" + "=" * 84)
        print(f"  F1 2026 QUALIFYING & PACE GRID · {circuit.name.upper()} ({circuit.country})")
        print("=" * 84)
        print(f"  {'POS':<4} {'DRIVER':<20} {'TEAM':<16} {'LAP TIME':<10} {'GAP':<8} {'TOP SPD':<10} {'TACTIC':<16}")
        print("  " + "-" * 82)
        for e in results:
            d = e["driver"]
            t = e["team"]
            gap_str = "POLE" if e["position"] == 1 else f"+{e['gap_to_pole_s']:.3f}s"
            print(f"  P{e['position']:02d}  {d.name:<20} {t.name:<16} {e['lap_time_s']:<10.3f} {gap_str:<8} {e['top_speed_kmh']:<6.1f}km/h {d.tactical_style.value:<16}")
        print("=" * 84 + "\n")
        return

    # Standalone LinkedIn Post Generation
    if args.linkedin_post:
        circuit_key = resolve_circuit_key(args)
        from briefings.linkedin_generator import generate_linkedin_post
        generate_linkedin_post(circuit_key, "verstappen", "hamilton", session_type=SessionType(args.session), reg_year=args.reg_year)
        return

    if args.list_tracks:
        print("\n" + "╔" + "═" * 78 + "╗")
        print("║      FORMULA 1 WORLD CHAMPIONSHIP · 24-RACE CALENDAR REGISTRY                ║")
        print("╠" + "═" * 78 + "╣")
        for t in list_available_tracks():
            print(f"║  ROUND {t['round']:02d}  [{t['key']:<12}]  {t['gp_title']:<28} ({t['country']}) ║")
            print(f"║            Profile: {t['category']:<59} ║")
            print("╟" + "─" * 78 + "╢")
        print("╚" + "═" * 78 + "╝")
        return

    os.makedirs(args.outdir, exist_ok=True)

    reg_spec = get_regulation_spec(args.reg_year)
    print("\n" + "═" * 80)
    print(f"   FORMULA 1 {args.reg_year} BATTERY & ENERGY DYNAMICS SIMULATION ENGINE")
    print(f"   {reg_spec.label}")
    print("═" * 80)

    if args.round is not None:
        selected_key = resolve_circuit_key(args)
        track_keys = [selected_key]
    elif args.track.lower() == "all":
        sorted_items = sorted(TRACK_REGISTRY.items(), key=lambda x: x[1]["round"])
        track_keys = [k for k, v in sorted_items]
    else:
        track_keys = [args.track.lower()]

    results = []
    for k in track_keys:
        track_info = TRACK_REGISTRY.get(k, {})
        res = run_single_simulation(k, args, track_info)
        results.append(res)

    if len(results) > 1:
        print("\n" + "╔" + "═" * 80 + "╗")
        print("║   CHAMPIONSHIP SUMMARY · 2026 POWER UNIT ENERGY DEFICIT & STARVATION TABLE     ║")
        print("╠══════╦══════════════════════════╦════════════╦════════════╦════════════╦═════════╣")
        print("║ RND  ║ Grand Prix               ║ Baseline   ║ 2026 Naive ║ Deficit MJ ║ Starved ║")
        print("╠══════╬══════════════════════════╬════════════╬════════════╬════════════╬═════════╣")
        for r in results:
            print(f"║ R{r['round']:02d}  ║ {r['track']:<24} ║ {r['base_time']:>8.2f}s  ║ {r['naive_time']:>8.2f}s  ║ {r['deficit_mj']:>8.2f}MJ ║    {r['starvations']}    ║")
        print("╚══════╩══════════════════════════╩════════════╩════════════╩════════════╩═════════╝")


if __name__ == "__main__":
    main()
