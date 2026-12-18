"""
High-Authority Technical Engineering Publication & LinkedIn Post Generator.
Parameterizes prose dynamically from simulation outputs and session provenance,
adhering strictly to AGENTS.md voice, plain-text, and <=4-hashtag standards.
"""

import os
from tracks.calendar import load_circuit
from simulation.driver_battle import simulate_driver_battle
from simulation.session_data import get_session_context, SessionType
from physics.constants import ES_INTERNAL_RESISTANCE, get_regulation_spec


def generate_linkedin_post(
    circuit_key: str = "lasvegas",
    driver_a_id: str = "verstappen",
    driver_b_id: str = "hamilton",
    session_type: SessionType = SessionType.FP1,
    output_dir: str = "briefings",
    reg_year: int = 2026,
) -> str:
    """Generates a circuit-specific LinkedIn engineering post from live simulation outputs."""
    circuit = load_circuit(circuit_key)
    session_ctx = get_session_context(circuit_key, session_type=session_type, fetch_live=False)
    battle = simulate_driver_battle(circuit, driver_a_id, driver_b_id, reg_year=reg_year)
    reg_spec = get_regulation_spec(reg_year)

    da = battle.driver_a
    db = battle.driver_b
    sim_a = battle.sim_a
    sim_b = battle.sim_b

    lap_a = sim_a.lap_time_s
    lap_b = sim_b.lap_time_s
    v_top_a = sim_a.top_speed_kmh
    v_top_b = sim_b.top_speed_kmh
    e_dep = sim_a.total_energy_deployed_mj
    e_harv = sim_a.total_energy_harvested_mj
    net_deficit = max(0.0, e_dep - e_harv)
    starve_m_a = battle.starvation_meter_a
    starve_str = f"around meter {int(starve_m_a)}" if starve_m_a is not None else "under heavy full-throttle load"

    length_km = circuit.total_length_m / 1000.0
    r_int_mohm = ES_INTERNAL_RESISTANCE * 1000.0
    ice_kw = reg_spec.ice_max_power_kw
    mguk_kw = reg_spec.mguk_max_deploy_kw
    pack_mj = reg_spec.es_usable_capacity_mj
    combined_kw = ice_kw + mguk_kw

    ref_note = ""
    if session_ctx.reference_real_lap_time_s is not None:
        ref_note = f" Reference session benchmark: {session_ctx.reference_real_lap_time_s:.3f} s."

    post_content = f"""Running cars around the {length_km:.2f} km {circuit.name} layout at {v_top_a:.1f} km/h exposes the electrical energy budget of the {reg_year} FIA Power Unit rules.

Under this regulation spec, MGU-K output is capped at {mguk_kw:.0f} kW alongside {ice_kw:.0f} kW of ICE power ({combined_kw:.0f} kW combined), while the usable battery window sits at {pack_mj:.1f} MJ per lap.{ref_note}

I reconstructed a head-to-head comparison between {da.name} and {db.name} from first principles using my forward longitudinal lap simulator ({session_ctx.provenance_source}).

Across one lap of {circuit.name}, {da.name}'s car deploys {e_dep:.2f} MJ of electrical energy against {e_harv:.2f} MJ of kinetic recovery, leaving a net deficit of {net_deficit:.2f} MJ per lap that must be managed through clipping or downcharging.

Even with FIA Article 5.4.8 tapering boost linearly from {mguk_kw:.0f} kW at 290 km/h to 0 kW at 355 km/h, aggressive deployment drains the {pack_mj:.1f} MJ buffer {starve_str}. Once the pack empties, propulsive output drops to the {ice_kw:.0f} kW combustion baseline and drag stalls straightaway acceleration.

On the cell side, pulling peak power across a 216s 800 V pack with {r_int_mohm:.1f} mOhm internal resistance drives {sim_a.peak_c_rate:.0f} C pulses and {sim_a.peak_joule_heat_loss_kw:.2f} kW of peak Joule heating. My model projects {lap_a:.2f} s ({v_top_a:.1f} km/h) for {da.name} versus {lap_b:.2f} s ({v_top_b:.1f} km/h) for {db.name}.

Forward dynamics simulation output, not constructor telemetry.

#Formula1 #F1{reg_year} #Powertrain #BatteryTech
"""

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"linkedin_engineering_{circuit_key}_{driver_a_id}_vs_{driver_b_id}.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(post_content)

    print(f"[Engineering Publication Generated] {out_path}")
    return post_content
