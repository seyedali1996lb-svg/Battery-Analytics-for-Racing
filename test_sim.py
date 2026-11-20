"""
Test verification script for 2026 F1 lap and energy simulation.
"""

from tracks.monza import create_monza_circuit
from tracks.spa import create_spa_circuit
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode

def run_test():
    print("=== Initializing Circuit: Autodromo Nazionale Monza ===")
    monza = create_monza_circuit(step_m=2.0)
    print(f"Monza Circuit points: {len(monza.points)}, length: {monza.total_length_m:.1f} m")

    sim = LapSimulator()

    print("\n--- 1. Running Unconstrained Baseline (Infinite Energy Store) ---")
    res_base = sim.run_simulation(monza, strategy_mode=StrategyMode.UNCONSTRAINED)
    print(f"Baseline Lap Time: {res_base.lap_time_s:.3f} s ({res_base.lap_time_s/60:.0f}:{res_base.lap_time_s%60:06.3f})")
    print(f"Baseline Top Speed: {res_base.top_speed_kmh:.1f} km/h | Avg Speed: {res_base.avg_speed_kmh:.1f} km/h")
    print(f"Total Boost Energy Consumed: {res_base.total_energy_deployed_mj:.2f} MJ")
    print(f"Total Braking Energy Harvested: {res_base.total_energy_harvested_mj:.2f} MJ")
    print(f"Net Energy Deficit: {res_base.total_energy_deployed_mj - res_base.total_energy_harvested_mj:.2f} MJ")

    print("\n--- 2. Running 2026 Naive Deployment (4.0 MJ Buffer -> Starvation Cliff) ---")
    res_naive = sim.run_simulation(monza, strategy_mode=StrategyMode.NAIVE_BOOST, baseline_result=res_base)
    print(f"Naive 2026 Lap Time: {res_naive.lap_time_s:.3f} s (Delta: +{res_naive.lap_time_s - res_base.lap_time_s:.3f} s)")
    print(f"Naive Top Speed: {res_naive.top_speed_kmh:.1f} km/h")
    print(f"Peak C-Rate: {res_naive.peak_c_rate:.1f} C")
    print(f"Peak Joule Heat Loss: {res_naive.peak_joule_heat_loss_kw:.2f} kW")
    print(f"Final Battery Temp: {res_naive.final_battery_temp_c:.1f} °C")
    print(f"Final Battery Energy: {res_naive.final_battery_energy_mj:.3f} MJ")

    print(f"\nEvents Detected: {len(res_naive.events)}")
    for ev in res_naive.events:
        print(f"  [{ev.meter:6.1f}m | {ev.time_s:5.2f}s] {ev.headline} -> {ev.description}")

    print("\n--- 3. Running 2026 Tactical Management (Lift & Coast + Smart Clipping) ---")
    res_tactical = sim.run_simulation(monza, strategy_mode=StrategyMode.TACTICAL_MANAGED, baseline_result=res_base)
    print(f"Tactical Lap Time: {res_tactical.lap_time_s:.3f} s (Delta: +{res_tactical.lap_time_s - res_base.lap_time_s:.3f} s)")
    print(f"Tactical Top Speed: {res_tactical.top_speed_kmh:.1f} km/h")
    print(f"Final Battery Energy: {res_tactical.final_battery_energy_mj:.3f} MJ")
    print(f"Final Battery Temp: {res_tactical.final_battery_temp_c:.1f} °C")

if __name__ == "__main__":
    run_test()
