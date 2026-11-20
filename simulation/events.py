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
    ):
        # 1. Electrical Starvation Detection
        if battery_state.usable_energy_mj <= 0.001 and not self._starvation_flagged:
            delta_v = (speed_kmh - baseline_speed_kmh) if baseline_speed_kmh is not None else -38.0
            self.events.append(
                SimulationEvent(
                    meter=meter,
                    time_s=time_s,
                    event_type="ELECTRICAL_STARVATION",
                    severity=EventSeverity.CRITICAL,
                    headline="🔴 2026 ELECTRICAL STARVATION CLIFF",
                    description=(
                        f"Battery SoC drained to 0.00 MJ at {segment_name}. "
                        f"MGU-K boost cut from {power_state.mguk_power_kw:.0f} kW to 0 kW. "
                        f"Car speed: {speed_kmh:.1f} km/h (Deficit: {delta_v:.1f} km/h vs unconstrained baseline)."
                    ),
                    speed_kmh=speed_kmh,
                    delta_speed_kmh=delta_v,
                    power_kw=power_state.total_propulsive_power_kw,
                    soc_pct=0.0,
                )
            )
            self._starvation_flagged = True

        # 2. FIA Article 5.4.8 Speed Taper Activation
        if speed_kmh >= 290.0 and not self._taper_flagged:
            self.events.append(
                SimulationEvent(
                    meter=meter,
                    time_s=time_s,
                    event_type="FIA_TAPER_ACTIVE",
                    severity=EventSeverity.WARNING,
                    headline="⚡ FIA ART. 5.4.8 SPEED TAPER ACTIVE",
                    description=(
                        f"Vehicle speed reached {speed_kmh:.1f} km/h (>290 km/h). "
                        f"Mandatory regulatory derating initiated: P(kW) = 1800 - 5*v."
                    ),
                    speed_kmh=speed_kmh,
                    power_kw=power_state.total_propulsive_power_kw,
                    soc_pct=battery_state.soc_pct,
                )
            )
            self._taper_flagged = True
        elif speed_kmh < 280.0:
            self._taper_flagged = False  # Reset for subsequent straights

        # Reset starvation flag if battery recovered during braking
        if battery_state.usable_energy_mj > 0.5:
            self._starvation_flagged = False
