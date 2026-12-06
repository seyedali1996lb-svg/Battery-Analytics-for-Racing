"""
F1 2026 Team & Driver Specifications Engine.
Defines official technical attributes, power unit manufacturer partnerships,
aerodynamic package efficiencies, and driver tactical energy deployment styles
for all 11 Formula 1 constructors and 22 drivers competing in 2026.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class TacticalStyle(Enum):
    AGGRESSIVE_BURST = "aggressive_burst"      # Dumps 350 kW immediately at corner exit; builds quick gap but starvates early
    SMART_CLIP = "smart_clip"                  # Tapers boost at 285 km/h; preserves 0.8 MJ buffer for late-straight defense
    HYBRID_DOWNCHARGE = "hybrid_downcharge"    # Uses ICE surplus on straights to charge MGU-K; avoids complete starvation
    BALANCED = "balanced"                      # Standard baseline tactical deployment


@dataclass
class DriverProfile:
    id: str
    name: str
    short_code: str
    number: int
    team_id: str
    tactical_style: TacticalStyle
    regen_efficiency_bonus: float = 0.0     # Driver braking technique bonus (-0.02 to +0.03)
    reaction_bias_ms: float = 0.0           # Corner throttle application sharpness


@dataclass
class TeamProfile:
    id: str
    name: str
    full_name: str
    pu_supplier: str
    primary_color: str      # Hex color for visualization and HUD
    secondary_color: str
    ice_power_kw: float
    ice_thermal_efficiency: float
    battery_internal_resistance_mohm: float
    x_mode_drag_reduction_pct: float
    cornering_downforce_cl: float
    drivers: List[DriverProfile]


# =============================================================================
# 2026 FORMULA 1 CONSTRUCTOR & DRIVER REGISTRY
# =============================================================================

GRID_2026: Dict[str, TeamProfile] = {
    "redbull": TeamProfile(
        id="redbull",
        name="Red Bull",
        full_name="Oracle Red Bull Racing",
        pu_supplier="Red Bull Ford Powertrains",
        primary_color="#3671C6",
        secondary_color="#CC1E4A",
        ice_power_kw=400.0,
        ice_thermal_efficiency=0.518,
        battery_internal_resistance_mohm=3.3,
        x_mode_drag_reduction_pct=56.5,   # Class-leading aero efficiency in low drag mode
        cornering_downforce_cl=3.25,
        drivers=[
            DriverProfile("verstappen", "Max Verstappen", "VER", 1, "redbull", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.02),
            DriverProfile("lawson", "Liam Lawson", "LAW", 30, "redbull", TacticalStyle.BALANCED, regen_efficiency_bonus=0.00),
        ]
    ),
    "ferrari": TeamProfile(
        id="ferrari",
        name="Ferrari",
        full_name="Scuderia Ferrari HP",
        pu_supplier="Ferrari 067/12",
        primary_color="#E8002D",
        secondary_color="#FFF200",
        ice_power_kw=408.0,               # High ICE combustion power and thermal efficiency
        ice_thermal_efficiency=0.528,
        battery_internal_resistance_mohm=3.2,
        x_mode_drag_reduction_pct=54.5,
        cornering_downforce_cl=3.28,
        drivers=[
            DriverProfile("hamilton", "Lewis Hamilton", "HAM", 44, "ferrari", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.025),
            DriverProfile("leclerc", "Charles Leclerc", "LEC", 16, "ferrari", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.02),
        ]
    ),
    "mclaren": TeamProfile(
        id="mclaren",
        name="McLaren",
        full_name="McLaren Formula 1 Team",
        pu_supplier="Mercedes-AMG HPP (Customer)",
        primary_color="#FF8000",
        secondary_color="#47C7FC",
        ice_power_kw=402.0,
        ice_thermal_efficiency=0.522,
        battery_internal_resistance_mohm=3.0,
        x_mode_drag_reduction_pct=55.8,
        cornering_downforce_cl=3.32,      # High mechanical and aerodynamic cornering grip
        drivers=[
            DriverProfile("norris", "Lando Norris", "NOR", 4, "mclaren", TacticalStyle.HYBRID_DOWNCHARGE, regen_efficiency_bonus=0.015),
            DriverProfile("piastri", "Oscar Piastri", "PIA", 81, "mclaren", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.015),
        ]
    ),
    "mercedes": TeamProfile(
        id="mercedes",
        name="Mercedes",
        full_name="Mercedes-AMG PETRONAS F1 Team",
        pu_supplier="Mercedes-AMG HPP (Works)",
        primary_color="#27F4D2",
        secondary_color="#C0C0C0",
        ice_power_kw=404.0,
        ice_thermal_efficiency=0.525,
        battery_internal_resistance_mohm=2.9,   # Very low internal resistance, low Joule heating
        x_mode_drag_reduction_pct=55.0,
        cornering_downforce_cl=3.24,
        drivers=[
            DriverProfile("russell", "George Russell", "RUS", 63, "mercedes", TacticalStyle.HYBRID_DOWNCHARGE, regen_efficiency_bonus=0.015),
            DriverProfile("antonelli", "Kimi Antonelli", "ANT", 12, "mercedes", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.01),
        ]
    ),
    "astonmartin": TeamProfile(
        id="astonmartin",
        name="Aston Martin",
        full_name="Aston Martin Aramco F1 Team",
        pu_supplier="Honda Racing Corporation (Works)",
        primary_color="#229971",
        secondary_color="#CEDC00",
        ice_power_kw=398.0,
        ice_thermal_efficiency=0.519,
        battery_internal_resistance_mohm=3.3,
        x_mode_drag_reduction_pct=55.2,
        cornering_downforce_cl=3.22,
        drivers=[
            DriverProfile("alonso", "Fernando Alonso", "ALO", 14, "astonmartin", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.03), # Master energy tactician
            DriverProfile("stroll", "Lance Stroll", "STR", 18, "astonmartin", TacticalStyle.BALANCED, regen_efficiency_bonus=0.00),
        ]
    ),
    "audi": TeamProfile(
        id="audi",
        name="Audi",
        full_name="Audi Revolut F1 Team",
        pu_supplier="Audi Formula Racing GmbH",
        primary_color="#00E5FF",
        secondary_color="#FF3E24",
        ice_power_kw=392.0,               # First-generation German works PU learning curve
        ice_thermal_efficiency=0.495,
        battery_internal_resistance_mohm=3.8,   # Higher internal cell resistance
        x_mode_drag_reduction_pct=53.8,
        cornering_downforce_cl=3.15,
        drivers=[
            DriverProfile("hulkenberg", "Nico Hülkenberg", "HUL", 27, "audi", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.015),
            DriverProfile("bortoleto", "Gabriel Bortoleto", "BOR", 5, "audi", TacticalStyle.BALANCED, regen_efficiency_bonus=0.00),
        ]
    ),
    "alpine": TeamProfile(
        id="alpine",
        name="Alpine",
        full_name="BWT Alpine F1 Team",
        pu_supplier="Mercedes-AMG HPP (Customer)",
        primary_color="#0093CC",
        secondary_color="#FF69B4",
        ice_power_kw=400.0,
        ice_thermal_efficiency=0.520,
        battery_internal_resistance_mohm=3.1,
        x_mode_drag_reduction_pct=54.2,
        cornering_downforce_cl=3.16,
        drivers=[
            DriverProfile("gasly", "Pierre Gasly", "GAS", 10, "alpine", TacticalStyle.BALANCED, regen_efficiency_bonus=0.01),
            DriverProfile("doohan", "Jack Doohan", "DOO", 7, "alpine", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.00),
        ]
    ),
    "williams": TeamProfile(
        id="williams",
        name="Williams",
        full_name="Williams Racing",
        pu_supplier="Mercedes-AMG HPP (Customer)",
        primary_color="#64C4FF",
        secondary_color="#002244",
        ice_power_kw=401.0,
        ice_thermal_efficiency=0.521,
        battery_internal_resistance_mohm=3.1,
        x_mode_drag_reduction_pct=56.2,   # Traditional slippery straight-line aero package
        cornering_downforce_cl=3.14,
        drivers=[
            DriverProfile("albon", "Alexander Albon", "ALB", 23, "williams", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.015),
            DriverProfile("sainz", "Carlos Sainz", "SAI", 55, "williams", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.025), # Renowned strategic manager
        ]
    ),
    "racingbulls": TeamProfile(
        id="racingbulls",
        name="Racing Bulls",
        full_name="Visa Cash App Racing Bulls",
        pu_supplier="Red Bull Ford Powertrains",
        primary_color="#6692FF",
        secondary_color="#FFFFFF",
        ice_power_kw=399.0,
        ice_thermal_efficiency=0.516,
        battery_internal_resistance_mohm=3.3,
        x_mode_drag_reduction_pct=55.0,
        cornering_downforce_cl=3.18,
        drivers=[
            DriverProfile("tsunoda", "Yuki Tsunoda", "TSU", 22, "racingbulls", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.01),
            DriverProfile("hadjar", "Isack Hadjar", "HAD", 6, "racingbulls", TacticalStyle.BALANCED, regen_efficiency_bonus=0.00),
        ]
    ),
    "haas": TeamProfile(
        id="haas",
        name="Haas",
        full_name="MoneyGram Haas F1 Team",
        pu_supplier="Ferrari 067/12 (Customer / Toyota Tech)",
        primary_color="#B6BABD",
        secondary_color="#E10600",
        ice_power_kw=403.0,
        ice_thermal_efficiency=0.524,
        battery_internal_resistance_mohm=3.2,
        x_mode_drag_reduction_pct=54.6,
        cornering_downforce_cl=3.17,
        drivers=[
            DriverProfile("ocon", "Esteban Ocon", "OCO", 31, "haas", TacticalStyle.BALANCED, regen_efficiency_bonus=0.01),
            DriverProfile("bearman", "Oliver Bearman", "BEA", 87, "haas", TacticalStyle.AGGRESSIVE_BURST, regen_efficiency_bonus=0.01),
        ]
    ),
    "cadillac": TeamProfile(
        id="cadillac",
        name="Cadillac",
        full_name="Cadillac Formula 1 Team",
        pu_supplier="Ferrari 067/12 (Customer)",
        primary_color="#C8102E",
        secondary_color="#1D1D1B",
        ice_power_kw=401.0,
        ice_thermal_efficiency=0.521,
        battery_internal_resistance_mohm=3.3,
        x_mode_drag_reduction_pct=54.0,
        cornering_downforce_cl=3.12,
        drivers=[
            DriverProfile("perez", "Sergio Perez", "PER", 11, "cadillac", TacticalStyle.SMART_CLIP, regen_efficiency_bonus=0.015),
            DriverProfile("bottas", "Valtteri Bottas", "BOT", 77, "cadillac", TacticalStyle.BALANCED, regen_efficiency_bonus=0.015),
        ]
    ),
}


def get_all_drivers() -> List[DriverProfile]:
    """Returns a flat list of all 22 drivers on the 2026 grid."""
    drivers = []
    for team in GRID_2026.values():
        drivers.extend(team.drivers)
    return drivers


def get_driver_by_id(driver_id: str) -> Optional[DriverProfile]:
    """Finds a driver by their ID (e.g. 'verstappen', 'hamilton', 'norris')."""
    d_id = driver_id.lower().strip()
    for team in GRID_2026.values():
        for d in team.drivers:
            if d.id == d_id or d.short_code.lower() == d_id:
                return d
    return None


def get_team_for_driver(driver: DriverProfile) -> TeamProfile:
    """Finds the team profile for a given driver."""
    return GRID_2026[driver.team_id]
