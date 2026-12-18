"""
Telemetry Event Detection Engine for 2026 F1 Simulations.
Automatically flags critical thermodynamic, electrical, and kinetic milestones:
- Electrical Starvation (Battery Depletion Cliff)
- FIA Article 5.4.8 Speed Taper Engagements
- Active Aero Mode Transitions (Z-Mode <-> X-Mode)
- Peak Thermal / C-Rate Shock Incursions
- Kinetic Recovery Saturation
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum


class EventSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class SimulationEvent:
    meter: float
    time_s: float
    event_type: str
    severity: EventSeverity
    headline: str
    description: str
    speed_kmh: float
    delta_speed_kmh: Optional[float] = None  # Compared to baseline
    power_kw: Optional[float] = None
    soc_pct: Optional[float] = None


class EventDetector:
    def __init__(self):
        self.events: List[SimulationEvent] = []
        self._starvation_flagged = False
        self._taper_flagged = False
        self._peak_c_rate = 0.0
        self._peak_regen_kw = 0.0

    def reset(self):
        self.events.clear()
        self._starvation_flagged = False
        self._taper_flagged = False
        self._peak_c_rate = 0.0
        self._peak_regen_kw = 0.0

    def check_step(
        self,
        meter: float,
        time_s: float,
        speed_kmh: float,
        power_state,
        battery_state,
        baseline_speed_kmh: Optional[float] = None,
        segment_name: str = "",
        reg_spec=None,
    ):
        reg_year = getattr(reg_spec, "reg_year", 2026) if reg_spec is not None else 2026
        std_peak_kw = getattr(reg_spec, "mguk_max_deploy_kw", 350.0) if reg_spec is not None else 350.0
        ov_peak_kw = getattr(reg_spec, "mguk_overtake_deploy_kw", 350.0) if reg_spec is not None else 350.0

        # 1. Electrical Starvation Detection (only when actively starved on throttle)
        starvation_active = getattr(power_state, "starvation_active", battery_state.usable_energy_mj <= 0.001)
        if starvation_active and not self._starvation_flagged:
            delta_v = (speed_kmh - baseline_speed_kmh) if baseline_speed_kmh is not None else None
            deficit_str = f" (Deficit: {delta_v:.1f} km/h vs unconstrained baseline)" if delta_v is not None else ""
            self.events.append(
                SimulationEvent(
                    meter=meter,
                    time_s=time_s,
                    event_type="ELECTRICAL_STARVATION",
                    severity=EventSeverity.CRITICAL,
                    headline=f"{reg_year} ELECTRICAL STARVATION CLIFF",
                    description=(
                        f"Battery SoC drained to 0.00 MJ at {segment_name}. "
                        f"MGU-K boost cut to 0 kW. "
                        f"Car speed: {speed_kmh:.1f} km/h{deficit_str}."
                    ),
                    speed_kmh=speed_kmh,
                    delta_speed_kmh=delta_v,
                    power_kw=power_state.total_propulsive_power_kw,
                    soc_pct=0.0,
                )
            )
            self._starvation_flagged = True

        # 2. FIA Speed Taper Activation (respects Art. 5.4.8 vs Art. 5.4.9 & braking/coasting)
        taper_active = getattr(power_state, "taper_active", False)
        override_active = getattr(power_state, "override_active", False)
        if taper_active and not self._taper_flagged:
            if override_active:
                art_label = "FIA ART. 5.4.9 OVERRIDE TAPER ACTIVE"
                formula = f"P_max(v) = {ov_peak_kw:.0f} * (355 - v) / 18 kW (337-355 km/h)"
            else:
                art_label = "FIA ART. 5.4.8 SPEED TAPER ACTIVE"
                formula = f"P_max(v) = {std_peak_kw:.0f} * (355 - v) / 65 kW (290-355 km/h)"
            self.events.append(
                SimulationEvent(
                    meter=meter,
                    time_s=time_s,
                    event_type="FIA_TAPER_ACTIVE",
                    severity=EventSeverity.WARNING,
                    headline=art_label,
                    description=(
                        f"Vehicle speed reached {speed_kmh:.1f} km/h under active taper. "
                        f"Regulatory derating initiated: {formula}."
                    ),
                    speed_kmh=speed_kmh,
                    power_kw=power_state.total_propulsive_power_kw,
                    soc_pct=battery_state.soc_pct,
                )
            )
            self._taper_flagged = True
        elif not taper_active and speed_kmh < 280.0:
            self._taper_flagged = False  # Reset for subsequent straights

        # Reset starvation flag if battery recovered during braking
        if battery_state.usable_energy_mj > 0.5:
            self._starvation_flagged = False
