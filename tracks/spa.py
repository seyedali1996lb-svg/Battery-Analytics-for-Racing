"""
Circuit Definition: Circuit de Spa-Francorchamps
Length: 7,004 meters
Legendary Belgian Grand Prix track featuring the Kemmel Straight,
Eau Rouge/Raidillon full-throttle climb, Pouhon, and Blanchimont.
"""

from typing import List
from .track import TrackSegment, SegmentType, Circuit, build_discretized_circuit


def get_spa_segments() -> List[TrackSegment]:
    return [
        # Start/Finish straight to La Source
        TrackSegment("Start/Finish Straight", SegmentType.STRAIGHT, 420.0, elevation_delta_m=-5.0),
        TrackSegment("La Source Braking Zone", SegmentType.BRAKING_ZONE, 120.0, elevation_delta_m=-2.0),
        
        # Turn 1: La Source Hairpin
        TrackSegment("La Source Hairpin (T1)", SegmentType.CORNER, 70.0, radius_m=30.0, corner_apex_speed_kmh=68.0, turn_direction=1, elevation_delta_m=-2.0),
        
        # Descent towards Eau Rouge (-20m drop into the valley)
        TrackSegment("Descent to Eau Rouge", SegmentType.STRAIGHT, 480.0, elevation_delta_m=-18.0),
        
        # Turn 2, 3, 4: Eau Rouge / Raidillon uphill crest (+42m brutal climb!)
        TrackSegment("Eau Rouge Left (T2)", SegmentType.CORNER, 90.0, radius_m=260.0, corner_apex_speed_kmh=290.0, turn_direction=-1, elevation_delta_m=12.0),
        TrackSegment("Raidillon Right Crest (T3)", SegmentType.CORNER, 140.0, radius_m=290.0, corner_apex_speed_kmh=305.0, turn_direction=1, elevation_delta_m=22.0),
        TrackSegment("Raidillon Exit (T4)", SegmentType.CORNER, 80.0, radius_m=340.0, corner_apex_speed_kmh=315.0, turn_direction=-1, elevation_delta_m=8.0),
        
        # Kemmel Straight: uphill climb onto high plateau (+20m)
        TrackSegment("Kemmel Straight Part 1", SegmentType.STRAIGHT, 600.0, elevation_delta_m=12.0),
        TrackSegment("Kemmel Straight Part 2 (High Speed)", SegmentType.STRAIGHT, 700.0, elevation_delta_m=8.0),
        TrackSegment("Les Combes Braking Zone", SegmentType.BRAKING_ZONE, 180.0, elevation_delta_m=1.0),
        
        # Turn 5, 6, 7: Les Combes / Malmedy chicane
        TrackSegment("Les Combes Right (T5)", SegmentType.CORNER, 65.0, radius_m=65.0, corner_apex_speed_kmh=135.0, turn_direction=1, elevation_delta_m=-2.0),
        TrackSegment("Les Combes Left (T6)", SegmentType.CORNER, 70.0, radius_m=70.0, corner_apex_speed_kmh=140.0, turn_direction=-1, elevation_delta_m=-3.0),
        TrackSegment("Malmedy (T7)", SegmentType.CORNER, 75.0, radius_m=85.0, corner_apex_speed_kmh=170.0, turn_direction=1, elevation_delta_m=-4.0),
        
        # Descent towards Bruxelles & Pouhon (-45m drop)
        TrackSegment("Descent to Bruxelles", SegmentType.STRAIGHT, 350.0, elevation_delta_m=-15.0),
        TrackSegment("Bruxelles Hairpin (T8)", SegmentType.CORNER, 120.0, radius_m=50.0, corner_apex_speed_kmh=105.0, turn_direction=1, elevation_delta_m=-8.0),
        TrackSegment("Corner 9 Left", SegmentType.CORNER, 80.0, radius_m=80.0, corner_apex_speed_kmh=145.0, turn_direction=-1, elevation_delta_m=-6.0),
        
        # Double Gauche / Pouhon
        TrackSegment("Approach to Pouhon", SegmentType.STRAIGHT, 320.0, elevation_delta_m=-12.0),
        TrackSegment("Pouhon Double Left (T10-T11)", SegmentType.CORNER, 250.0, radius_m=160.0, corner_apex_speed_kmh=245.0, turn_direction=-1, elevation_delta_m=-8.0),
        
        # Fagnes / Campus
        TrackSegment("Pouhon to Fagnes Straight", SegmentType.STRAIGHT, 410.0),
        TrackSegment("Fagnes Chicane (T12-T13)", SegmentType.CORNER, 130.0, radius_m=90.0, corner_apex_speed_kmh=165.0, turn_direction=1),
        
        # Stavelot
        TrackSegment("Chute to Stavelot", SegmentType.STRAIGHT, 260.0, elevation_delta_m=4.0),
        TrackSegment("Stavelot (T14-T15)", SegmentType.CORNER, 160.0, radius_m=140.0, corner_apex_speed_kmh=220.0, turn_direction=1),
        
        # Blanchimont High Speed Sweeper
        TrackSegment("Blanchimont Approach", SegmentType.STRAIGHT, 650.0, elevation_delta_m=8.0),
        TrackSegment("Blanchimont Sweeper (T16-T17)", SegmentType.CORNER, 300.0, radius_m=420.0, corner_apex_speed_kmh=310.0, turn_direction=-1),
        TrackSegment("Approach to Bus Stop", SegmentType.STRAIGHT, 450.0, elevation_delta_m=9.0),
        TrackSegment("Bus Stop Braking Zone", SegmentType.BRAKING_ZONE, 160.0),
        
        # Bus Stop Chicane (T18-T19)
        TrackSegment("Bus Stop Right (T18)", SegmentType.CORNER, 60.0, radius_m=35.0, corner_apex_speed_kmh=75.0, turn_direction=1),
        TrackSegment("Bus Stop Left (T19)", SegmentType.CORNER, 64.0, radius_m=40.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
    ]


def create_spa_circuit(step_m: float = 2.0) -> Circuit:
    segments = get_spa_segments()
    return build_discretized_circuit(
        name="Circuit de Spa-Francorchamps",
        country="Belgium",
        segments=segments,
        step_m=step_m,
    )
