"""
Track Geometry & 3D Discretization Engine for Formula 1 Circuits.
Features:
- TrackSegment definitions (Straights, Corners, Chicanes)
- High-resolution distance discretization (step_m)
- 3D Coordinates: X, Y, and Z (Elevation / Altitude in meters)
- Slope angle theta and grade percentage calculation
- Curvature kappa (1/R) computation
- Corner apex velocity limits with aerodynamic downforce
"""

import math
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from enum import Enum


class SegmentType(Enum):
    STRAIGHT = "straight"
    CORNER = "corner"
    BRAKING_ZONE = "braking"


@dataclass
class TrackSegment:
    name: str
    segment_type: SegmentType
    length_m: float
    radius_m: float = float("inf")
    corner_apex_speed_kmh: Optional[float] = None
    turn_direction: int = 0  # +1 right, -1 left, 0 straight
    elevation_delta_m: float = 0.0  # Net vertical altitude change over this segment


@dataclass
class TrackPoint:
    index: int
    distance_m: float
    x_m: float
    y_m: float
    z_m: float                  # Altitude / Elevation in meters
    slope_angle_rad: float      # Grade angle theta: positive = uphill, negative = downhill
    grade_pct: float            # 100 * tan(theta)
    heading_rad: float
    radius_m: float
    curvature: float
    speed_limit_ms: float
    segment_name: str
    is_straight: bool


@dataclass
class Circuit:
    name: str
    country: str
    total_length_m: float
    points: List[TrackPoint] = field(default_factory=list)
    air_density_kg_m3: float = 1.225

    @property
    def num_points(self) -> int:
        return len(self.points)

    def get_point_at_distance(self, distance_m: float) -> TrackPoint:
        d_mod = distance_m % self.total_length_m
        ds = self.points[1].distance_m - self.points[0].distance_m if len(self.points) > 1 else 2.0
        idx = int(round(d_mod / max(0.1, ds)))
        idx = max(0, min(len(self.points) - 1, idx))
        return self.points[idx]


def build_discretized_circuit(
    name: str,
    country: str,
    segments: List[TrackSegment],
    vehicle_corner_calc=None,
    step_m: float = 2.0,
    target_total_length_m: Optional[float] = None,
    air_density_kg_m3: float = 1.225,
) -> Circuit:
    # 1. Proportional track length calibration (scale segments to match official FIA length)
    if target_total_length_m is not None and target_total_length_m > 0:
        raw_len = sum(s.length_m for s in segments)
        if raw_len > 0:
            scale_k = target_total_length_m / raw_len
            new_segments = []
            for s in segments:
                new_len = s.length_m * scale_k
                new_rad = s.radius_m * scale_k if s.radius_m < 5000.0 else s.radius_m
                new_apex = s.corner_apex_speed_kmh * math.sqrt(scale_k) if s.corner_apex_speed_kmh is not None else None
                new_segments.append(
                    TrackSegment(
                        name=s.name,
                        segment_type=s.segment_type,
                        length_m=new_len,
                        radius_m=new_rad,
                        corner_apex_speed_kmh=new_apex,
                        turn_direction=s.turn_direction,
                        elevation_delta_m=s.elevation_delta_m,
                    )
                )
            segments = new_segments

    points: List[TrackPoint] = []
    current_dist = 0.0
    current_x = 0.0
    current_y = 0.0
    current_z = 0.0
    current_heading = 0.0
    pt_index = 0

    for seg in segments:
        n_steps = max(1, int(round(seg.length_m / step_m)))
        ds = seg.length_m / n_steps
        dz = seg.elevation_delta_m / n_steps

        # Grade calculation
        slope_angle = math.atan2(dz, ds)
        grade_pct = (dz / ds) * 100.0 if ds > 0 else 0.0

        if seg.segment_type == SegmentType.CORNER and seg.radius_m < 5000.0:
            if seg.corner_apex_speed_kmh is not None:
                v_limit_ms = seg.corner_apex_speed_kmh / 3.6
            elif vehicle_corner_calc:
                v_limit_ms = vehicle_corner_calc(seg.radius_m)
            else:
                v_limit_ms = math.sqrt(1.7 * 9.81 * seg.radius_m)
            is_straight = False
            curvature = 1.0 / seg.radius_m
        else:
            v_limit_ms = 400.0 / 3.6
            is_straight = True
            curvature = 0.0

        for _ in range(n_steps):
            points.append(
                TrackPoint(
                    index=pt_index,
                    distance_m=current_dist,
                    x_m=current_x,
                    y_m=current_y,
                    z_m=current_z,
                    slope_angle_rad=slope_angle,
                    grade_pct=grade_pct,
                    heading_rad=current_heading,
                    radius_m=seg.radius_m,
                    curvature=curvature,
                    speed_limit_ms=v_limit_ms,
                    segment_name=seg.name,
                    is_straight=is_straight,
                )
            )
            pt_index += 1
            current_dist += ds
            current_z += dz

            if seg.segment_type == SegmentType.CORNER and seg.radius_m < 5000.0:
                d_theta = (ds / seg.radius_m) * seg.turn_direction
                current_heading += d_theta
                current_x += ds * math.cos(current_heading)
                current_y += ds * math.sin(current_heading)
            else:
                current_x += ds * math.cos(current_heading)
                current_y += ds * math.sin(current_heading)

    # 2. Smooth 2D and 3D Loop closure: smoothly distribute closure offset so start and end meet tangentially
    if len(points) > 1:
        total_len = current_dist
        end_x = current_x
        end_y = current_y
        end_z = current_z
        for p in points:
            alpha = p.distance_m / max(1.0, total_len)
            p.x_m -= alpha * end_x
            p.y_m -= alpha * end_y
            p.z_m -= alpha * end_z

    return Circuit(
        name=name,
        country=country,
        total_length_m=current_dist,
        points=points,
        air_density_kg_m3=air_density_kg_m3,
    )
