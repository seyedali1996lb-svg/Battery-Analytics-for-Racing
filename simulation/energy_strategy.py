"""
Energy Deployment Strategy Profiles for 2026 F1 Simulation.
"""

from enum import Enum
from dataclasses import dataclass


class StrategyMode(Enum):
    UNCONSTRAINED = "Unconstrained Baseline (Infinite Energy Store)"
    NAIVE_BOOST = "2026 Naive Deployment (Immediate 350 kW Boost -> Starvation)"
    TACTICAL_MANAGED = "2026 Tactical Management (Lift & Coast + High-Speed Clipping)"
    DOWNCHARGING = "2026 Straightaway Downcharging (ICE Charges MGU-K on Straights)"
    OPTIMAL_CONTROL = "2026 Mathematical Optimal Control (SQP Energy Allocation)"
    MANUAL_OVERRIDE = "2026 Manual Override Mode (FIA Art 5.4.9 Overtake Boost)"


@dataclass
class StrategyParameters:
    mode: StrategyMode
    enforce_battery_limit: bool = True
    manual_override: bool = False
    enable_downcharging: bool = False
    lift_and_coast_distance_m: float = 0.0
    high_speed_clip_kmh: float = 350.0
    derating_factor: float = 1.0


def get_strategy_config(mode: StrategyMode) -> StrategyParameters:
    if mode == StrategyMode.UNCONSTRAINED:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=False,
            manual_override=False,
            enable_downcharging=False,
            lift_and_coast_distance_m=0.0,
            high_speed_clip_kmh=350.0,
            derating_factor=1.0,
        )
    elif mode == StrategyMode.NAIVE_BOOST:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=False,
            lift_and_coast_distance_m=0.0,
            high_speed_clip_kmh=350.0,
            derating_factor=1.0,
        )
    elif mode == StrategyMode.TACTICAL_MANAGED:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=False,
            lift_and_coast_distance_m=120.0,
            high_speed_clip_kmh=295.0,
            derating_factor=0.88,
        )
    elif mode == StrategyMode.DOWNCHARGING:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=True,
            lift_and_coast_distance_m=80.0,
            high_speed_clip_kmh=310.0,
            derating_factor=0.92,
        )
    elif mode == StrategyMode.OPTIMAL_CONTROL:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=True,
            lift_and_coast_distance_m=100.0,
            high_speed_clip_kmh=290.0,
            derating_factor=0.90,
        )
    elif mode == StrategyMode.MANUAL_OVERRIDE:
        return StrategyParameters(
            mode=mode,
            enforce_battery_limit=True,
            manual_override=True,
            enable_downcharging=False,
            lift_and_coast_distance_m=0.0,
            high_speed_clip_kmh=355.0,
            derating_factor=1.0,
        )
    raise ValueError(f"Unknown strategy mode: {mode}")
