"""
Circuit Definition: Autodromo Nazionale Monza ("Temple of Speed")
Length: 5,793 meters
The canonical track for F1 energy dynamics: extreme full-throttle percentage (~78%),
long straights (Rettifilo, Curva Grande, Serraglio, Rettifilo delle Tribune), and heavy braking
chicanes (Variante del Rettifilo, Roggia, Ascari).
"""

from typing import List
from .track import TrackSegment, SegmentType, Circuit, build_discretized_circuit


def get_monza_segments() -> List[TrackSegment]:
    """
    Returns official segment sequence for Monza:
    Total length: ~5,793 m
    """
    return [
        # Main Straight / Rettifilo Tribune (Start/Finish)
        TrackSegment("Rettifilo (Main Straight Part 1)", SegmentType.STRAIGHT, 750.0),
        TrackSegment("Rettifilo (Braking Zone)", SegmentType.BRAKING_ZONE, 250.0),
        
        # Turn 1 & 2: Variante del Rettifilo (Prima Variante)
        TrackSegment("Variante del Rettifilo T1", SegmentType.CORNER, 55.0, radius_m=35.0, corner_apex_speed_kmh=75.0, turn_direction=1),
        TrackSegment("Variante del Rettifilo T2", SegmentType.CORNER, 65.0, radius_m=40.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
        
        # Acceleration out of Rettifilo into Curva Grande (Biassono)
        TrackSegment("Curva Grande Entry", SegmentType.STRAIGHT, 250.0),
        # Turn 3: Curva Grande (Biassono) - long fast sweeping right hander
        TrackSegment("Curva Grande (Biassono T3)", SegmentType.CORNER, 580.0, radius_m=420.0, corner_apex_speed_kmh=295.0, turn_direction=1),
        
        # Straight to Variante della Roggia
        TrackSegment("Straight to Roggia", SegmentType.STRAIGHT, 430.0),
        TrackSegment("Roggia Braking Zone", SegmentType.BRAKING_ZONE, 160.0),
        
        # Turn 4 & 5: Variante della Roggia (Seconda Variante)
        TrackSegment("Variante Roggia T4", SegmentType.CORNER, 60.0, radius_m=50.0, corner_apex_speed_kmh=115.0, turn_direction=-1),
        TrackSegment("Variante Roggia T5", SegmentType.CORNER, 65.0, radius_m=55.0, corner_apex_speed_kmh=125.0, turn_direction=1),
        
        # Acceleration to Lesmo 1
        TrackSegment("Roggia to Lesmo 1", SegmentType.STRAIGHT, 220.0),
        
        # Turn 6: Curva di Lesmo 1 (Prima di Lesmo)
        TrackSegment("Curva di Lesmo 1 (T6)", SegmentType.CORNER, 95.0, radius_m=95.0, corner_apex_speed_kmh=165.0, turn_direction=1),
        
        # Short chute between Lesmo 1 and Lesmo 2
        TrackSegment("Lesmo 1-2 Chute", SegmentType.STRAIGHT, 180.0),
        
        # Turn 7: Curva di Lesmo 2 (Seconda di Lesmo)
        TrackSegment("Curva di Lesmo 2 (T7)", SegmentType.CORNER, 105.0, radius_m=80.0, corner_apex_speed_kmh=150.0, turn_direction=1),
        
        # Serraglio Straight (passing under old banking)
        TrackSegment("Curva del Serraglio Straight", SegmentType.STRAIGHT, 960.0),
        TrackSegment("Ascari Braking Zone", SegmentType.BRAKING_ZONE, 180.0),
        
        # Turn 8, 9, 10: Variante Ascari
        TrackSegment("Variante Ascari T8", SegmentType.CORNER, 80.0, radius_m=110.0, corner_apex_speed_kmh=210.0, turn_direction=-1),
        TrackSegment("Variante Ascari T9", SegmentType.CORNER, 70.0, radius_m=130.0, corner_apex_speed_kmh=225.0, turn_direction=1),
        TrackSegment("Variante Ascari T10", SegmentType.CORNER, 90.0, radius_m=140.0, corner_apex_speed_kmh=240.0, turn_direction=-1),
        
        # Rettifilo delle Tribune (Back Straight towards Parabolica)
        # CRITICAL 2026 ENERGY STARVATION ZONE!
        TrackSegment("Back Straight (Rettifilo Tribune)", SegmentType.STRAIGHT, 950.0),
        TrackSegment("Parabolica Braking Zone", SegmentType.BRAKING_ZONE, 140.0),
        
        # Turn 11: Curva Parabolica (Curva Alboreto)
        TrackSegment("Curva Parabolica Entry (T11)", SegmentType.CORNER, 180.0, radius_m=180.0, corner_apex_speed_kmh=175.0, turn_direction=1),
        TrackSegment("Curva Parabolica Exit onto Straight", SegmentType.CORNER, 208.0, radius_m=280.0, corner_apex_speed_kmh=245.0, turn_direction=1),
    ]


def create_monza_circuit(step_m: float = 2.0) -> Circuit:
    """Creates a discretized 2D simulation circuit for Monza."""
    segments = get_monza_segments()
    return build_discretized_circuit(
        name="Autodromo Nazionale Monza",
        country="Italy",
        segments=segments,
        step_m=step_m,
    )
