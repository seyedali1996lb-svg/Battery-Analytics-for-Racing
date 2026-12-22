"""
Aerodynamic Model for 2026 Formula 1 Active Aerodynamics:
- Z-Mode: High downforce for cornering stability and maximum braking grip
- X-Mode: Low drag mode for high-speed straights (~18.3% drag reduction, CdA 1.15 -> 0.94 m²)
"""

from enum import Enum
from dataclasses import dataclass
from .constants import (
    AIR_DENSITY_STP,
    AERO_Z_MODE_CDA,
    AERO_Z_MODE_CLA,
    AERO_X_MODE_CDA,
    AERO_X_MODE_CLA,
)


class AeroMode(Enum):
    Z_MODE = "Z-Mode (High Downforce)"
    X_MODE = "X-Mode (Low Drag Active)"


@dataclass
class AeroForces:
    mode: AeroMode
    drag_n: float
    downforce_n: float
    cda: float
    cla: float


class ActiveAeroModel:
    def __init__(
        self,
        rho: float = AIR_DENSITY_STP,
        z_cda: float = AERO_Z_MODE_CDA,
        z_cla: float = AERO_Z_MODE_CLA,
        x_cda: float = AERO_X_MODE_CDA,
        x_cla: float = AERO_X_MODE_CLA,
        drag_scale: float = 1.0,
        downforce_scale: float = 1.0,
    ):
        self.rho = rho
        self.drag_scale = float(drag_scale)
        self.downforce_scale = float(downforce_scale)
        self.z_cda = z_cda * self.drag_scale
        self.z_cla = z_cla * self.downforce_scale
        self.x_cda = x_cda * self.drag_scale
        self.x_cla = x_cla * self.downforce_scale

    def calculate_forces(self, speed_ms: float, mode: AeroMode) -> AeroForces:
        """
        Calculate aerodynamic drag and downforce at a given velocity.
        F_drag = 0.5 * rho * CdA * v^2
        F_downforce = 0.5 * rho * ClA * v^2
        """
        v2 = speed_ms * speed_ms
        q = 0.5 * self.rho * v2  # Dynamic pressure

        if mode == AeroMode.X_MODE:
            cda = self.x_cda
            cla = self.x_cla
        else:
            cda = self.z_cda
            cla = self.z_cla

        drag = q * cda
        downforce = q * cla

        return AeroForces(
            mode=mode,
            drag_n=drag,
            downforce_n=downforce,
            cda=cda,
            cla=cla,
        )
