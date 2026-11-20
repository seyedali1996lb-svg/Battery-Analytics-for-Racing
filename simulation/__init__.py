"""
Simulation module for 2026 F1 forward lap, energy dynamics, optimal control, and stint modeling.
"""

from .energy_strategy import StrategyMode, StrategyParameters, get_strategy_config
from .events import EventDetector, SimulationEvent, EventSeverity
from .lap_sim import LapSimulator, SimulationResult
from .optimizer import EnergyOptimizer
from .stint_sim import StintSimulator, StintSimulationResult, StintLapSummary
