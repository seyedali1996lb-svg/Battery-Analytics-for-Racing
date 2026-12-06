"""
Formula 1 World Championship Full 24-Race Calendar & Track Geometry Engine.
Provides complete technical definitions, segment sequences, and 2D layouts
for all 24 Grand Prix circuits on the modern Formula 1 calendar.
"""

from typing import Dict, List, Optional
from .track import TrackSegment, SegmentType, Circuit, build_discretized_circuit


# =============================================================================
# 1. BAHRAIN - Bahrain International Circuit (Sakhir) · 5,412 m
# =============================================================================
def get_bahrain_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Pit Straight", SegmentType.STRAIGHT, 1050.0),
        TrackSegment("Turn 1 Braking Zone", SegmentType.BRAKING_ZONE, 160.0),
        TrackSegment("Turn 1 Michael Schumacher", SegmentType.CORNER, 70.0, radius_m=32.0, corner_apex_speed_kmh=75.0, turn_direction=1),
        TrackSegment("Turn 2 Left", SegmentType.CORNER, 60.0, radius_m=50.0, corner_apex_speed_kmh=110.0, turn_direction=-1),
        TrackSegment("Turn 3 Right onto Oasis Straight", SegmentType.CORNER, 90.0, radius_m=120.0, corner_apex_speed_kmh=180.0, turn_direction=1),
        TrackSegment("Oasis Straight to Turn 4", SegmentType.STRAIGHT, 680.0),
        TrackSegment("Turn 4 Braking Zone", SegmentType.BRAKING_ZONE, 140.0),
        TrackSegment("Turn 4 Right Hand Sweep", SegmentType.CORNER, 80.0, radius_m=65.0, corner_apex_speed_kmh=135.0, turn_direction=1),
        TrackSegment("High Speed S-Curves (T5-T7)", SegmentType.CORNER, 360.0, radius_m=140.0, corner_apex_speed_kmh=220.0, turn_direction=-1),
        TrackSegment("Turn 8 Hairpin", SegmentType.CORNER, 70.0, radius_m=28.0, corner_apex_speed_kmh=72.0, turn_direction=1),
        TrackSegment("Straight to Tricky Turn 9-10", SegmentType.STRAIGHT, 320.0),
        TrackSegment("Turn 9-10 Downhill Off-Camber Lockup", SegmentType.CORNER, 110.0, radius_m=38.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Back Straight", SegmentType.STRAIGHT, 680.0),
        TrackSegment("Turn 11 Uphill Fast Left", SegmentType.CORNER, 90.0, radius_m=130.0, corner_apex_speed_kmh=195.0, turn_direction=-1),
        TrackSegment("Turn 12 Flat Out Right", SegmentType.CORNER, 110.0, radius_m=260.0, corner_apex_speed_kmh=270.0, turn_direction=1),
        TrackSegment("Turn 13 Right onto Infield Chute", SegmentType.CORNER, 85.0, radius_m=75.0, corner_apex_speed_kmh=140.0, turn_direction=1),
        TrackSegment("Straight to Final Turn 14-15", SegmentType.STRAIGHT, 420.0),
        TrackSegment("Turn 14-15 Final Double Right", SegmentType.CORNER, 120.0, radius_m=60.0, corner_apex_speed_kmh=125.0, turn_direction=1),
    ]


# =============================================================================
# 2. SAUDI ARABIA - Jeddah Corniche Circuit · 6,174 m
# =============================================================================
def get_jeddah_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Pit Straight", SegmentType.STRAIGHT, 850.0),
        TrackSegment("T1-T2 Chicane Braking", SegmentType.BRAKING_ZONE, 140.0),
        TrackSegment("Turn 1-2 Chicane", SegmentType.CORNER, 90.0, radius_m=35.0, corner_apex_speed_kmh=90.0, turn_direction=-1),
        TrackSegment("High Speed S-Curves (T3-T12)", SegmentType.CORNER, 1300.0, radius_m=290.0, corner_apex_speed_kmh=270.0, turn_direction=1),
        TrackSegment("Turn 13 Banked Hairpin", SegmentType.CORNER, 140.0, radius_m=60.0, corner_apex_speed_kmh=130.0, turn_direction=-1),
        TrackSegment("Back Sweep Section 1 (T14-T21)", SegmentType.STRAIGHT, 1200.0),
        TrackSegment("Turn 22-23 High Speed Chicane", SegmentType.CORNER, 130.0, radius_m=180.0, corner_apex_speed_kmh=230.0, turn_direction=1),
        TrackSegment("Back Sweep Section 2 (T24-T26)", SegmentType.STRAIGHT, 1350.0),
        TrackSegment("Turn 27 Final Hairpin Braking", SegmentType.BRAKING_ZONE, 150.0),
        TrackSegment("Turn 27 Final Hairpin", SegmentType.CORNER, 80.0, radius_m=32.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
    ]


# =============================================================================
# 3. AUSTRALIA - Albert Park Circuit (Melbourne) · 5,278 m
# =============================================================================
def get_melbourne_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Pit Straight", SegmentType.STRAIGHT, 780.0),
        TrackSegment("Turn 1-2 Chicane", SegmentType.CORNER, 130.0, radius_m=70.0, corner_apex_speed_kmh=145.0, turn_direction=1),
        TrackSegment("Straight to Turn 3", SegmentType.STRAIGHT, 540.0),
        TrackSegment("Turn 3 Right", SegmentType.CORNER, 60.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=1),
        TrackSegment("Turn 4 Left", SegmentType.CORNER, 60.0, radius_m=45.0, corner_apex_speed_kmh=105.0, turn_direction=-1),
        TrackSegment("Turn 5 Fast Right", SegmentType.CORNER, 110.0, radius_m=220.0, corner_apex_speed_kmh=240.0, turn_direction=1),
        TrackSegment("Turn 6-7 Complex", SegmentType.CORNER, 120.0, radius_m=90.0, corner_apex_speed_kmh=165.0, turn_direction=1),
        TrackSegment("Lakeside Flat Out Sweep (Old T9-10)", SegmentType.STRAIGHT, 1350.0),
        TrackSegment("Turn 9-10 High Speed Chicane", SegmentType.CORNER, 130.0, radius_m=190.0, corner_apex_speed_kmh=245.0, turn_direction=-1),
        TrackSegment("Straight to Turn 11", SegmentType.STRAIGHT, 520.0),
        TrackSegment("Turn 11-12 Fast Chute", SegmentType.CORNER, 110.0, radius_m=110.0, corner_apex_speed_kmh=180.0, turn_direction=1),
        TrackSegment("Turn 13-14 Final Complex", SegmentType.CORNER, 140.0, radius_m=65.0, corner_apex_speed_kmh=120.0, turn_direction=-1),
    ]


# =============================================================================
# 4. JAPAN - Suzuka International Racing Course · 5,807 m
# =============================================================================
def get_suzuka_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Pit Straight", SegmentType.STRAIGHT, 850.0),
        TrackSegment("Turn 1-2 Fast Entry", SegmentType.CORNER, 140.0, radius_m=160.0, corner_apex_speed_kmh=230.0, turn_direction=1),
        TrackSegment("The Esses (T3-T6)", SegmentType.CORNER, 680.0, radius_m=130.0, corner_apex_speed_kmh=215.0, turn_direction=-1),
        TrackSegment("Dunlop Curve (T7)", SegmentType.CORNER, 160.0, radius_m=220.0, corner_apex_speed_kmh=245.0, turn_direction=-1),
        TrackSegment("Degner 1 (T8)", SegmentType.CORNER, 80.0, radius_m=95.0, corner_apex_speed_kmh=185.0, turn_direction=1),
        TrackSegment("Degner 2 (T9)", SegmentType.CORNER, 70.0, radius_m=45.0, corner_apex_speed_kmh=120.0, turn_direction=1),
        TrackSegment("Underpass Straight to Hairpin", SegmentType.STRAIGHT, 480.0),
        TrackSegment("Hairpin (T11)", SegmentType.CORNER, 70.0, radius_m=25.0, corner_apex_speed_kmh=68.0, turn_direction=-1),
        TrackSegment("200R Sweeper", SegmentType.STRAIGHT, 550.0),
        TrackSegment("Spoon Curve 1 (T13)", SegmentType.CORNER, 120.0, radius_m=140.0, corner_apex_speed_kmh=190.0, turn_direction=-1),
        TrackSegment("Spoon Curve 2 (T14)", SegmentType.CORNER, 130.0, radius_m=110.0, corner_apex_speed_kmh=165.0, turn_direction=-1),
        TrackSegment("Back Straight", SegmentType.STRAIGHT, 950.0),
        TrackSegment("130R (T15)", SegmentType.CORNER, 160.0, radius_m=340.0, corner_apex_speed_kmh=305.0, turn_direction=-1),
        TrackSegment("Casio Triangle Chicane (T16-T17)", SegmentType.CORNER, 80.0, radius_m=32.0, corner_apex_speed_kmh=75.0, turn_direction=1),
    ]


# =============================================================================
# 5. CHINA - Shanghai International Circuit · 5,451 m
# =============================================================================
def get_shanghai_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Straight", SegmentType.STRAIGHT, 780.0),
        TrackSegment("Turn 1-2 Snail Curve", SegmentType.CORNER, 290.0, radius_m=50.0, corner_apex_speed_kmh=90.0, turn_direction=1),
        TrackSegment("Turn 3-4 Exit", SegmentType.CORNER, 130.0, radius_m=60.0, corner_apex_speed_kmh=105.0, turn_direction=-1),
        TrackSegment("Turn 6 Hairpin", SegmentType.CORNER, 70.0, radius_m=35.0, corner_apex_speed_kmh=80.0, turn_direction=1),
        TrackSegment("High Speed S-Curves (T7-T8)", SegmentType.CORNER, 280.0, radius_m=180.0, corner_apex_speed_kmh=235.0, turn_direction=-1),
        TrackSegment("Turn 9-10 Complex", SegmentType.CORNER, 160.0, radius_m=85.0, corner_apex_speed_kmh=140.0, turn_direction=-1),
        TrackSegment("Turn 11-13 Banked Carousel", SegmentType.CORNER, 320.0, radius_m=130.0, corner_apex_speed_kmh=180.0, turn_direction=1),
        # 1.2 km Back Straight: Massive Energy Starvation Zone!
        TrackSegment("1.2 km Back Straight", SegmentType.STRAIGHT, 1200.0),
        TrackSegment("Turn 14 Hairpin Braking", SegmentType.BRAKING_ZONE, 160.0),
        TrackSegment("Turn 14 Hairpin", SegmentType.CORNER, 70.0, radius_m=28.0, corner_apex_speed_kmh=70.0, turn_direction=1),
        TrackSegment("Turn 16 Final Corner onto Straight", SegmentType.CORNER, 140.0, radius_m=90.0, corner_apex_speed_kmh=155.0, turn_direction=-1),
    ]


# =============================================================================
# 6. MIAMI - Miami International Autodrome · 5,412 m
# =============================================================================
def get_miami_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 650.0),
        TrackSegment("Turn 1 Right", SegmentType.CORNER, 65.0, radius_m=40.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("High Speed Sweeper (T2-T6)", SegmentType.CORNER, 480.0, radius_m=210.0, corner_apex_speed_kmh=240.0, turn_direction=-1),
        TrackSegment("Turn 7-8 Complex", SegmentType.CORNER, 140.0, radius_m=65.0, corner_apex_speed_kmh=120.0, turn_direction=1),
        TrackSegment("Straight to Marina Turn 11", SegmentType.STRAIGHT, 850.0),
        TrackSegment("Turn 11-13 Marina Section", SegmentType.CORNER, 180.0, radius_m=45.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Turn 14-15 Overpass Chicane", SegmentType.CORNER, 80.0, radius_m=25.0, corner_apex_speed_kmh=60.0, turn_direction=1),
        TrackSegment("1.3 km Long Back Straight", SegmentType.STRAIGHT, 1300.0),
        TrackSegment("Turn 17 Hairpin Braking", SegmentType.BRAKING_ZONE, 160.0),
        TrackSegment("Turn 17 Hairpin", SegmentType.CORNER, 70.0, radius_m=30.0, corner_apex_speed_kmh=75.0, turn_direction=-1),
        TrackSegment("Turn 18-19 onto Pit Straight", SegmentType.CORNER, 160.0, radius_m=110.0, corner_apex_speed_kmh=175.0, turn_direction=-1),
    ]


# =============================================================================
# 7. IMOLA - Autodromo Enzo e Dino Ferrari · 4,909 m
# =============================================================================
def get_imola_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Start/Finish Straight", SegmentType.STRAIGHT, 750.0),
        TrackSegment("Variante Tamburello (T2-T4)", SegmentType.CORNER, 140.0, radius_m=65.0, corner_apex_speed_kmh=130.0, turn_direction=-1),
        TrackSegment("Straight to Villeneuve", SegmentType.STRAIGHT, 480.0),
        TrackSegment("Variante Villeneuve (T5-T6)", SegmentType.CORNER, 130.0, radius_m=90.0, corner_apex_speed_kmh=175.0, turn_direction=1),
        TrackSegment("Tosa Hairpin (T7)", SegmentType.CORNER, 70.0, radius_m=30.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
        TrackSegment("Uphill to Piratella", SegmentType.STRAIGHT, 380.0, elevation_delta_m=28.0),
        TrackSegment("Piratella Blind Left (T9)", SegmentType.CORNER, 110.0, radius_m=120.0, corner_apex_speed_kmh=195.0, turn_direction=-1, elevation_delta_m=4.0),
        TrackSegment("Acque Minerali Complex (T11-T13)", SegmentType.CORNER, 180.0, radius_m=75.0, corner_apex_speed_kmh=140.0, turn_direction=1, elevation_delta_m=-12.0),
        TrackSegment("Variante Alta (T14-T15)", SegmentType.CORNER, 80.0, radius_m=35.0, corner_apex_speed_kmh=90.0, turn_direction=1, elevation_delta_m=4.0),
        TrackSegment("Downhill to Rivazza", SegmentType.STRAIGHT, 480.0, elevation_delta_m=-20.0),
        TrackSegment("Rivazza 1 & 2 (T17-T18)", SegmentType.CORNER, 150.0, radius_m=65.0, corner_apex_speed_kmh=125.0, turn_direction=-1, elevation_delta_m=-4.0),
    ]


# =============================================================================
# 8. MONACO - Circuit de Monaco · 3,337 m (Tight, High Regen)
# =============================================================================
def get_monaco_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Boulevard Albert 1er Straight", SegmentType.STRAIGHT, 280.0),
        TrackSegment("Sainte Devote (T1)", SegmentType.CORNER, 65.0, radius_m=30.0, corner_apex_speed_kmh=75.0, turn_direction=1, elevation_delta_m=2.0),
        TrackSegment("Beau Rivage Uphill Straight", SegmentType.STRAIGHT, 420.0, elevation_delta_m=38.0),
        TrackSegment("Massenet (T2)", SegmentType.CORNER, 80.0, radius_m=65.0, corner_apex_speed_kmh=145.0, turn_direction=-1, elevation_delta_m=2.0),
        TrackSegment("Casino Square (T3)", SegmentType.CORNER, 70.0, radius_m=45.0, corner_apex_speed_kmh=110.0, turn_direction=1, elevation_delta_m=-4.0),
        TrackSegment("Mirabeau Haute (T4)", SegmentType.CORNER, 60.0, radius_m=25.0, corner_apex_speed_kmh=70.0, turn_direction=1, elevation_delta_m=-8.0),
        TrackSegment("Grand Hotel Hairpin (T5)", SegmentType.CORNER, 50.0, radius_m=12.0, corner_apex_speed_kmh=45.0, turn_direction=-1, elevation_delta_m=-12.0),
        TrackSegment("Mirabeau Bas (T6)", SegmentType.CORNER, 60.0, radius_m=25.0, corner_apex_speed_kmh=68.0, turn_direction=1, elevation_delta_m=-8.0),
        TrackSegment("Portier (T7)", SegmentType.CORNER, 70.0, radius_m=28.0, corner_apex_speed_kmh=72.0, turn_direction=1, elevation_delta_m=-8.0),
        TrackSegment("Tunnel Straight", SegmentType.STRAIGHT, 620.0, elevation_delta_m=-2.0),
        TrackSegment("Nouvelle Chicane (T8-T9)", SegmentType.CORNER, 70.0, radius_m=25.0, corner_apex_speed_kmh=60.0, turn_direction=-1),
        TrackSegment("Tabac (T10)", SegmentType.CORNER, 65.0, radius_m=55.0, corner_apex_speed_kmh=150.0, turn_direction=-1),
        TrackSegment("Louis Chiron Swimming Pool (T11-T12)", SegmentType.CORNER, 120.0, radius_m=110.0, corner_apex_speed_kmh=195.0, turn_direction=1),
        TrackSegment("Swimming Pool Exit Chicane (T13-T14)", SegmentType.CORNER, 80.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("La Rascasse (T15)", SegmentType.CORNER, 65.0, radius_m=18.0, corner_apex_speed_kmh=55.0, turn_direction=1),
        TrackSegment("Anthony Noghes (T16)", SegmentType.CORNER, 60.0, radius_m=24.0, corner_apex_speed_kmh=68.0, turn_direction=1),
    ]


# =============================================================================
# 9. CANADA - Circuit Gilles Villeneuve (Montreal) · 4,361 m
# =============================================================================
def get_montreal_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 620.0),
        TrackSegment("Senna Curve T1-T2 Complex", SegmentType.CORNER, 140.0, radius_m=45.0, corner_apex_speed_kmh=95.0, turn_direction=-1),
        TrackSegment("Straight to T3-T4 Chicane", SegmentType.STRAIGHT, 450.0),
        TrackSegment("Turn 3-4 Chicane", SegmentType.CORNER, 80.0, radius_m=40.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("Turn 6-7 Chicane", SegmentType.CORNER, 90.0, radius_m=45.0, corner_apex_speed_kmh=105.0, turn_direction=-1),
        TrackSegment("Straight to Turn 8-9", SegmentType.STRAIGHT, 480.0),
        TrackSegment("Turn 8-9 Chicane", SegmentType.CORNER, 85.0, radius_m=45.0, corner_apex_speed_kmh=110.0, turn_direction=1),
        TrackSegment("Straight to Hairpin", SegmentType.STRAIGHT, 380.0),
        TrackSegment("L'Epingle Hairpin (T10)", SegmentType.CORNER, 70.0, radius_m=28.0, corner_apex_speed_kmh=68.0, turn_direction=1),
        # Droit du Casino Straight: 1.1 km flat out!
        TrackSegment("Droit du Casino Straight", SegmentType.STRAIGHT, 1100.0),
        TrackSegment("Wall of Champions Chicane Braking", SegmentType.BRAKING_ZONE, 150.0),
        TrackSegment("Wall of Champions Chicane (T13-T14)", SegmentType.CORNER, 80.0, radius_m=35.0, corner_apex_speed_kmh=95.0, turn_direction=1),
    ]


# =============================================================================
# 10. SPAIN - Circuit de Barcelona-Catalunya · 4,657 m
# =============================================================================
def get_barcelona_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Straight", SegmentType.STRAIGHT, 1040.0),
        TrackSegment("Elf Chicane T1-T2", SegmentType.CORNER, 130.0, radius_m=75.0, corner_apex_speed_kmh=140.0, turn_direction=1),
        TrackSegment("Renault Long Sweeper (T3)", SegmentType.CORNER, 240.0, radius_m=160.0, corner_apex_speed_kmh=225.0, turn_direction=1),
        TrackSegment("Repsol (T4)", SegmentType.CORNER, 90.0, radius_m=65.0, corner_apex_speed_kmh=130.0, turn_direction=1),
        TrackSegment("Seat Hairpin (T5)", SegmentType.CORNER, 80.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Wurth (T7-T8)", SegmentType.CORNER, 140.0, radius_m=95.0, corner_apex_speed_kmh=165.0, turn_direction=-1),
        TrackSegment("Campsa Fast Right (T9)", SegmentType.CORNER, 120.0, radius_m=180.0, corner_apex_speed_kmh=240.0, turn_direction=1),
        TrackSegment("Back Straight", SegmentType.STRAIGHT, 680.0),
        TrackSegment("La Caixa Hairpin (T10)", SegmentType.CORNER, 70.0, radius_m=38.0, corner_apex_speed_kmh=90.0, turn_direction=-1),
        TrackSegment("Turn 11-12 Sweepers", SegmentType.CORNER, 160.0, radius_m=90.0, corner_apex_speed_kmh=150.0, turn_direction=1),
        TrackSegment("High Speed Final Turn 13-14 onto Straight", SegmentType.CORNER, 180.0, radius_m=170.0, corner_apex_speed_kmh=230.0, turn_direction=1),
    ]


# =============================================================================
# 11. AUSTRIA - Red Bull Ring (Spielberg) · 4,318 m (65m Uphill Climb)
# =============================================================================
def get_redbullring_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Start/Finish Straight", SegmentType.STRAIGHT, 680.0, elevation_delta_m=12.0),
        TrackSegment("Turn 1 Niki Lauda", SegmentType.CORNER, 70.0, radius_m=45.0, corner_apex_speed_kmh=120.0, turn_direction=1, elevation_delta_m=4.0),
        # Steep uphill straight to Turn 3 (+45m climb!)
        TrackSegment("Uphill Straight to Turn 3", SegmentType.STRAIGHT, 880.0, elevation_delta_m=45.0),
        TrackSegment("Turn 3 Hairpin", SegmentType.CORNER, 60.0, radius_m=28.0, corner_apex_speed_kmh=70.0, turn_direction=1, elevation_delta_m=2.0),
        # Downhill straight to Turn 4 (-30m descent)
        TrackSegment("Downhill Straight to Turn 4", SegmentType.STRAIGHT, 760.0, elevation_delta_m=-30.0),
        TrackSegment("Turn 4", SegmentType.CORNER, 75.0, radius_m=48.0, corner_apex_speed_kmh=110.0, turn_direction=1, elevation_delta_m=-5.0),
        TrackSegment("Infield Sweep T5", SegmentType.CORNER, 120.0, radius_m=110.0, corner_apex_speed_kmh=175.0, turn_direction=-1, elevation_delta_m=-8.0),
        TrackSegment("Turn 6 Fast Left", SegmentType.CORNER, 140.0, radius_m=130.0, corner_apex_speed_kmh=190.0, turn_direction=-1, elevation_delta_m=-8.0),
        TrackSegment("Turn 7 Right", SegmentType.CORNER, 110.0, radius_m=95.0, corner_apex_speed_kmh=160.0, turn_direction=1, elevation_delta_m=-4.0),
        TrackSegment("Jochen Rindt Kurve (T8)", SegmentType.CORNER, 120.0, radius_m=125.0, corner_apex_speed_kmh=185.0, turn_direction=1, elevation_delta_m=-4.0),
        TrackSegment("Final Turn 9-10 onto Straight", SegmentType.CORNER, 150.0, radius_m=140.0, corner_apex_speed_kmh=205.0, turn_direction=1, elevation_delta_m=-4.0),
    ]


# =============================================================================
# 12. GREAT BRITAIN - Silverstone Circuit · 5,891 m
# =============================================================================
def get_silverstone_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Hamilton Straight", SegmentType.STRAIGHT, 380.0),
        TrackSegment("Abbey (T1)", SegmentType.CORNER, 120.0, radius_m=280.0, corner_apex_speed_kmh=275.0, turn_direction=1),
        TrackSegment("Farm Curve (T2)", SegmentType.CORNER, 110.0, radius_m=320.0, corner_apex_speed_kmh=290.0, turn_direction=-1),
        TrackSegment("Village Corner (T3)", SegmentType.CORNER, 65.0, radius_m=45.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("The Loop (T4)", SegmentType.CORNER, 90.0, radius_m=35.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
        TrackSegment("Aintree (T5)", SegmentType.CORNER, 110.0, radius_m=160.0, corner_apex_speed_kmh=195.0, turn_direction=-1),
        TrackSegment("Wellington Straight", SegmentType.STRAIGHT, 770.0),
        TrackSegment("Brooklands (T6)", SegmentType.CORNER, 130.0, radius_m=90.0, corner_apex_speed_kmh=145.0, turn_direction=-1),
        TrackSegment("Luffield Complex (T7)", SegmentType.CORNER, 160.0, radius_m=75.0, corner_apex_speed_kmh=115.0, turn_direction=1),
        TrackSegment("Woodcote (T8)", SegmentType.CORNER, 140.0, radius_m=260.0, corner_apex_speed_kmh=265.0, turn_direction=1),
        TrackSegment("Copse (T9)", SegmentType.CORNER, 120.0, radius_m=240.0, corner_apex_speed_kmh=270.0, turn_direction=1),
        TrackSegment("Maggotts (T10)", SegmentType.CORNER, 90.0, radius_m=280.0, corner_apex_speed_kmh=295.0, turn_direction=-1),
        TrackSegment("Becketts Complex (T11-T12)", SegmentType.CORNER, 155.0, radius_m=150.0, corner_apex_speed_kmh=235.0, turn_direction=1),
        TrackSegment("Chapel (T13)", SegmentType.CORNER, 110.0, radius_m=220.0, corner_apex_speed_kmh=255.0, turn_direction=1),
        TrackSegment("Hangar Straight", SegmentType.STRAIGHT, 980.0),
        TrackSegment("Stowe (T14)", SegmentType.CORNER, 110.0, radius_m=130.0, corner_apex_speed_kmh=190.0, turn_direction=1),
        TrackSegment("Vale Chicane (T15)", SegmentType.CORNER, 55.0, radius_m=40.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Club Corner (T16-T17)", SegmentType.CORNER, 195.0, radius_m=100.0, corner_apex_speed_kmh=150.0, turn_direction=1),
    ]


# =============================================================================
# 13. HUNGARY - Hungaroring · 4,381 m (Twisty, Non-Stop Cornering)
# =============================================================================
def get_hungaroring_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 780.0),
        TrackSegment("Turn 1 Downhill Right", SegmentType.CORNER, 80.0, radius_m=42.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("Turn 2 Downhill Off-Camber Left", SegmentType.CORNER, 90.0, radius_m=60.0, corner_apex_speed_kmh=120.0, turn_direction=-1),
        TrackSegment("Turn 3 Flat Out Right", SegmentType.CORNER, 90.0, radius_m=180.0, corner_apex_speed_kmh=230.0, turn_direction=1),
        TrackSegment("Turn 4 Blind Crest Left", SegmentType.CORNER, 100.0, radius_m=110.0, corner_apex_speed_kmh=190.0, turn_direction=-1),
        TrackSegment("Turn 5 Long Right", SegmentType.CORNER, 140.0, radius_m=75.0, corner_apex_speed_kmh=130.0, turn_direction=1),
        TrackSegment("Chicane (T6-T7)", SegmentType.CORNER, 80.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=1),
        TrackSegment("Infield Twisty Complex (T8-T11)", SegmentType.CORNER, 480.0, radius_m=85.0, corner_apex_speed_kmh=150.0, turn_direction=-1),
        TrackSegment("Turn 12 Right 90-Deg", SegmentType.CORNER, 70.0, radius_m=50.0, corner_apex_speed_kmh=110.0, turn_direction=1),
        TrackSegment("Turn 13 Left Carousel", SegmentType.CORNER, 130.0, radius_m=65.0, corner_apex_speed_kmh=125.0, turn_direction=-1),
        TrackSegment("Turn 14 Final Carousel onto Pit Straight", SegmentType.CORNER, 160.0, radius_m=75.0, corner_apex_speed_kmh=135.0, turn_direction=1),
    ]


# =============================================================================
# 14. BELGIUM - Circuit de Spa-Francorchamps · 7,004 m
# =============================================================================
def get_spa_full_segments() -> List[TrackSegment]:
    from .spa import get_spa_segments
    return get_spa_segments()


# =============================================================================
# 15. NETHERLANDS - Circuit Zandvoort · 4,259 m (Banked Corners)
# =============================================================================
def get_zandvoort_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 680.0),
        TrackSegment("Tarzanbocht (T1)", SegmentType.CORNER, 85.0, radius_m=42.0, corner_apex_speed_kmh=100.0, turn_direction=1),
        TrackSegment("Gerlachbocht (T2)", SegmentType.CORNER, 80.0, radius_m=85.0, corner_apex_speed_kmh=165.0, turn_direction=1, elevation_delta_m=2.0),
        TrackSegment("Hugenholtzbocht Banked Hairpin (T3)", SegmentType.CORNER, 110.0, radius_m=35.0, corner_apex_speed_kmh=110.0, turn_direction=-1, elevation_delta_m=6.0),
        TrackSegment("Hunserug Crest Straight", SegmentType.STRAIGHT, 420.0, elevation_delta_m=4.0),
        TrackSegment("Slotemakerbocht (T5-T6)", SegmentType.CORNER, 130.0, radius_m=160.0, corner_apex_speed_kmh=230.0, turn_direction=1, elevation_delta_m=-3.0),
        TrackSegment("Scheivlak High Speed Downhill (T7)", SegmentType.CORNER, 120.0, radius_m=150.0, corner_apex_speed_kmh=225.0, turn_direction=1, elevation_delta_m=-12.0),
        TrackSegment("Mastersbocht (T8)", SegmentType.CORNER, 110.0, radius_m=110.0, corner_apex_speed_kmh=180.0, turn_direction=1, elevation_delta_m=-4.0),
        TrackSegment("Infield Chute (T9-T10)", SegmentType.CORNER, 160.0, radius_m=55.0, corner_apex_speed_kmh=115.0, turn_direction=1, elevation_delta_m=2.0),
        TrackSegment("Hans Ernst Chicane (T11-T12)", SegmentType.CORNER, 80.0, radius_m=30.0, corner_apex_speed_kmh=80.0, turn_direction=-1),
        TrackSegment("Kumhobocht (T13)", SegmentType.CORNER, 90.0, radius_m=95.0, corner_apex_speed_kmh=165.0, turn_direction=1),
        TrackSegment("Arie Luyendykbocht 18-Deg Banked Final Turn (T14)", SegmentType.CORNER, 210.0, radius_m=260.0, corner_apex_speed_kmh=275.0, turn_direction=1, elevation_delta_m=5.0),
    ]


# =============================================================================
# 16. ITALY - Autodromo Nazionale Monza · 5,793 m
# =============================================================================
def get_monza_full_segments() -> List[TrackSegment]:
    from .monza import get_monza_segments
    return get_monza_segments()


# =============================================================================
# 17. AZERBAIJAN - Baku City Circuit · 6,003 m (Monster Straight)
# =============================================================================
def get_baku_full_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Neftchilar Main Straight (Part 1)", SegmentType.STRAIGHT, 1000.0),
        TrackSegment("Neftchilar Main Straight (Part 2)", SegmentType.STRAIGHT, 1050.0),
        TrackSegment("Turn 1 90-Deg Left", SegmentType.CORNER, 50.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Straight to Turn 2", SegmentType.STRAIGHT, 420.0),
        TrackSegment("Turn 2 90-Deg Left", SegmentType.CORNER, 50.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Straight to Turn 3", SegmentType.STRAIGHT, 480.0),
        TrackSegment("Turn 3 90-Deg Right", SegmentType.CORNER, 50.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=1),
        TrackSegment("Turn 5-6 Chicane", SegmentType.CORNER, 90.0, radius_m=45.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("Old City Castle Section (T7-T12)", SegmentType.CORNER, 420.0, radius_m=35.0, corner_apex_speed_kmh=75.0, turn_direction=-1),
        TrackSegment("Turn 15 Downhill Left", SegmentType.CORNER, 60.0, radius_m=45.0, corner_apex_speed_kmh=95.0, turn_direction=-1),
        TrackSegment("Turn 16 90-Deg Left", SegmentType.CORNER, 55.0, radius_m=40.0, corner_apex_speed_kmh=90.0, turn_direction=-1),
        TrackSegment("Turn 17-20 Flat Out Kinks", SegmentType.CORNER, 680.0, radius_m=420.0, corner_apex_speed_kmh=310.0, turn_direction=1),
    ]


# =============================================================================
# 18. SINGAPORE - Marina Bay Street Circuit · 4,940 m
# =============================================================================
def get_singapore_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 580.0),
        TrackSegment("Sheares Chicane (T1-T3)", SegmentType.CORNER, 130.0, radius_m=40.0, corner_apex_speed_kmh=95.0, turn_direction=-1),
        TrackSegment("Raffles Boulevard Straight", SegmentType.STRAIGHT, 780.0),
        TrackSegment("Turn 5 90-Deg Right", SegmentType.CORNER, 50.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=1),
        TrackSegment("St. Andrew's Road Straight", SegmentType.STRAIGHT, 650.0),
        TrackSegment("Turn 7 Memorial Corner Left", SegmentType.CORNER, 60.0, radius_m=40.0, corner_apex_speed_kmh=90.0, turn_direction=-1),
        TrackSegment("Turn 8-9 Padang Chute", SegmentType.CORNER, 120.0, radius_m=45.0, corner_apex_speed_kmh=100.0, turn_direction=1),
        TrackSegment("Anderson Bridge to Hairpin (T10-T13)", SegmentType.CORNER, 280.0, radius_m=35.0, corner_apex_speed_kmh=75.0, turn_direction=-1),
        TrackSegment("Esplanade Drive Straight", SegmentType.STRAIGHT, 650.0),
        TrackSegment("Turn 14 Right onto Marina", SegmentType.CORNER, 60.0, radius_m=40.0, corner_apex_speed_kmh=85.0, turn_direction=1),
        TrackSegment("Turn 16-17 Final Double Left", SegmentType.CORNER, 140.0, radius_m=75.0, corner_apex_speed_kmh=135.0, turn_direction=-1),
    ]


# =============================================================================
# 19. UNITED STATES - Circuit of the Americas (Austin) · 5,513 m
# =============================================================================
def get_cota_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Straight (Uphill 11% Grade)", SegmentType.STRAIGHT, 680.0, elevation_delta_m=30.5),
        TrackSegment("Turn 1 Blind Crest Hairpin", SegmentType.CORNER, 70.0, radius_m=32.0, corner_apex_speed_kmh=75.0, turn_direction=-1, elevation_delta_m=1.5),
        TrackSegment("Maggotts-Style Esses (T2-T6)", SegmentType.CORNER, 620.0, radius_m=160.0, corner_apex_speed_kmh=230.0, turn_direction=1, elevation_delta_m=-18.0),
        TrackSegment("Turn 7-9 Downhill Switchbacks", SegmentType.CORNER, 280.0, radius_m=95.0, corner_apex_speed_kmh=160.0, turn_direction=-1, elevation_delta_m=-14.0),
        TrackSegment("Turn 11 Hairpin", SegmentType.CORNER, 65.0, radius_m=28.0, corner_apex_speed_kmh=68.0, turn_direction=-1),
        # 1.2 km COTA Back Straight
        TrackSegment("1.2 km COTA Back Straight", SegmentType.STRAIGHT, 1150.0),
        TrackSegment("Turn 12 Heavy Braking 90-Deg Left", SegmentType.CORNER, 60.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Stadium Infield Complex (T13-T15)", SegmentType.CORNER, 260.0, radius_m=50.0, corner_apex_speed_kmh=105.0, turn_direction=1, elevation_delta_m=8.0),
        TrackSegment("Triple-Apex Carousel (T16-T18)", SegmentType.CORNER, 320.0, radius_m=140.0, corner_apex_speed_kmh=205.0, turn_direction=1, elevation_delta_m=8.0),
        TrackSegment("Turn 19-20 Final Corners", SegmentType.CORNER, 140.0, radius_m=80.0, corner_apex_speed_kmh=140.0, turn_direction=-1, elevation_delta_m=-16.0),
    ]


# =============================================================================
# 20. MEXICO - Autódromo Hermanos Rodríguez · 4,304 m (Altitude 2,250 m)
# =============================================================================
def get_mexico_segments() -> List[TrackSegment]:
    return [
        # Longest Main Straight into Turn 1 (~1.3 km)
        TrackSegment("Main Pit Straight (1.3 km)", SegmentType.STRAIGHT, 1250.0),
        TrackSegment("Moisés Solana Chicane (T1-T3)", SegmentType.CORNER, 120.0, radius_m=42.0, corner_apex_speed_kmh=95.0, turn_direction=1),
        TrackSegment("Straight to Turn 4", SegmentType.STRAIGHT, 550.0),
        TrackSegment("Turn 4-5 Chicane", SegmentType.CORNER, 110.0, radius_m=45.0, corner_apex_speed_kmh=100.0, turn_direction=-1),
        TrackSegment("Turn 6 Hairpin", SegmentType.CORNER, 70.0, radius_m=32.0, corner_apex_speed_kmh=78.0, turn_direction=1),
        TrackSegment("Esses High Speed Section (T7-T11)", SegmentType.CORNER, 520.0, radius_m=140.0, corner_apex_speed_kmh=210.0, turn_direction=1),
        TrackSegment("Foro Sol Baseball Stadium (T12-T16)", SegmentType.CORNER, 280.0, radius_m=28.0, corner_apex_speed_kmh=65.0, turn_direction=1),
        TrackSegment("Peraltada Exit (T17)", SegmentType.CORNER, 140.0, radius_m=110.0, corner_apex_speed_kmh=175.0, turn_direction=1),
    ]


# =============================================================================
# 21. BRAZIL - Autódromo José Carlos Pace (Interlagos) · 4,309 m
# =============================================================================
def get_interlagos_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Senna 'S' Downhill (T1-T2)", SegmentType.CORNER, 140.0, radius_m=50.0, corner_apex_speed_kmh=110.0, turn_direction=-1, elevation_delta_m=-12.0),
        TrackSegment("Curva do Sol (T3)", SegmentType.CORNER, 110.0, radius_m=160.0, corner_apex_speed_kmh=225.0, turn_direction=-1, elevation_delta_m=-4.0),
        TrackSegment("Reta Oposta Straight", SegmentType.STRAIGHT, 780.0, elevation_delta_m=-6.0),
        TrackSegment("Descida do Lago (T4-T5)", SegmentType.CORNER, 130.0, radius_m=75.0, corner_apex_speed_kmh=140.0, turn_direction=-1, elevation_delta_m=-4.0),
        TrackSegment("Ferradura Fast Right (T6-T7)", SegmentType.CORNER, 160.0, radius_m=130.0, corner_apex_speed_kmh=195.0, turn_direction=1),
        TrackSegment("Curva do Laranjinha (T8)", SegmentType.CORNER, 90.0, radius_m=75.0, corner_apex_speed_kmh=130.0, turn_direction=1),
        TrackSegment("Bico de Pato Hairpin (T10)", SegmentType.CORNER, 65.0, radius_m=28.0, corner_apex_speed_kmh=70.0, turn_direction=1),
        TrackSegment("Mergulho Fast Left (T11)", SegmentType.CORNER, 110.0, radius_m=180.0, corner_apex_speed_kmh=235.0, turn_direction=-1),
        TrackSegment("Junção Left (T12)", SegmentType.CORNER, 80.0, radius_m=55.0, corner_apex_speed_kmh=115.0, turn_direction=-1, elevation_delta_m=2.0),
        # Subida dos Boxes Uphill Drag onto Main Straight: Critical Starvation Climb
        TrackSegment("Subida dos Boxes Uphill Drag", SegmentType.STRAIGHT, 850.0, elevation_delta_m=18.0),
        TrackSegment("Arquibancadas Final Sweep (T14-T15)", SegmentType.CORNER, 160.0, radius_m=280.0, corner_apex_speed_kmh=275.0, turn_direction=-1, elevation_delta_m=6.0),
    ]


# =============================================================================
# 22. LAS VEGAS - Las Vegas Strip Circuit · 6,201 m (1.9 km Strip Straight!)
# =============================================================================
def get_lasvegas_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Pit Straight", SegmentType.STRAIGHT, 680.0),
        TrackSegment("Turn 1-2 Hairpin Chicane", SegmentType.CORNER, 110.0, radius_m=35.0, corner_apex_speed_kmh=85.0, turn_direction=-1),
        TrackSegment("Koval Lane Straight", SegmentType.STRAIGHT, 820.0),
        TrackSegment("Turn 5-9 Sphere Carousel", SegmentType.CORNER, 380.0, radius_m=65.0, corner_apex_speed_kmh=120.0, turn_direction=1),
        TrackSegment("Sands Ave Chute", SegmentType.STRAIGHT, 480.0),
        TrackSegment("Turn 12 Left onto The Strip", SegmentType.CORNER, 65.0, radius_m=42.0, corner_apex_speed_kmh=95.0, turn_direction=-1),
        # The Legendary 1.9 km Las Vegas Strip Straight (Bellagio to Venetian)
        # THE BIGGEST 2026 BATTERY DRAIN ON THE PLANET!
        TrackSegment("Las Vegas Strip Flat Out (Part 1)", SegmentType.STRAIGHT, 950.0),
        TrackSegment("Las Vegas Strip Flat Out (Part 2)", SegmentType.STRAIGHT, 950.0),
        TrackSegment("Turn 14 Heavy Braking Chicane", SegmentType.BRAKING_ZONE, 180.0),
        TrackSegment("Turn 14-16 Chicane", SegmentType.CORNER, 110.0, radius_m=38.0, corner_apex_speed_kmh=90.0, turn_direction=-1),
        TrackSegment("Turn 17 Final Corner", SegmentType.CORNER, 80.0, radius_m=85.0, corner_apex_speed_kmh=150.0, turn_direction=1),
    ]


# =============================================================================
# 23. QATAR - Lusail International Circuit · 5,419 m
# =============================================================================
def get_lusail_segments() -> List[TrackSegment]:
    return [
        # 1.068 km Main Straight
        TrackSegment("Main Pit Straight (1.068 km)", SegmentType.STRAIGHT, 1068.0),
        TrackSegment("Turn 1 Braking Zone", SegmentType.BRAKING_ZONE, 150.0),
        TrackSegment("Turn 1 Right", SegmentType.CORNER, 75.0, radius_m=45.0, corner_apex_speed_kmh=105.0, turn_direction=1),
        TrackSegment("Turn 2 Left onto Fast S-Curves", SegmentType.CORNER, 80.0, radius_m=75.0, corner_apex_speed_kmh=135.0, turn_direction=-1),
        TrackSegment("High Speed Triple Apex (T4-T5)", SegmentType.CORNER, 240.0, radius_m=160.0, corner_apex_speed_kmh=225.0, turn_direction=1),
        TrackSegment("Turn 6 Hairpin", SegmentType.CORNER, 65.0, radius_m=32.0, corner_apex_speed_kmh=75.0, turn_direction=-1),
        TrackSegment("Turn 7-9 Fast Flowing Sweepers", SegmentType.CORNER, 360.0, radius_m=190.0, corner_apex_speed_kmh=240.0, turn_direction=1),
        TrackSegment("Turn 10 Left", SegmentType.CORNER, 90.0, radius_m=85.0, corner_apex_speed_kmh=145.0, turn_direction=-1),
        TrackSegment("Turn 12-14 Triple Right Apex", SegmentType.CORNER, 380.0, radius_m=180.0, corner_apex_speed_kmh=230.0, turn_direction=1),
        TrackSegment("Turn 15 Left", SegmentType.CORNER, 80.0, radius_m=65.0, corner_apex_speed_kmh=125.0, turn_direction=-1),
        TrackSegment("Turn 16 Final Right onto Pit Straight", SegmentType.CORNER, 120.0, radius_m=90.0, corner_apex_speed_kmh=155.0, turn_direction=1),
    ]


# =============================================================================
# 24. ABU DHABI - Yas Marina Circuit · 5,281 m
# =============================================================================
def get_yasmarina_segments() -> List[TrackSegment]:
    return [
        TrackSegment("Main Pit Straight", SegmentType.STRAIGHT, 680.0),
        TrackSegment("Turn 1 Left onto High Speed Chute", SegmentType.CORNER, 70.0, radius_m=55.0, corner_apex_speed_kmh=120.0, turn_direction=-1),
        TrackSegment("Turn 2-3 Sweeper", SegmentType.CORNER, 160.0, radius_m=180.0, corner_apex_speed_kmh=235.0, turn_direction=1),
        TrackSegment("Turn 5 Hairpin", SegmentType.CORNER, 65.0, radius_m=28.0, corner_apex_speed_kmh=70.0, turn_direction=-1),
        # 1.2 km Back Straight: Major Starvation Zone
        TrackSegment("1.2 km Back Straight", SegmentType.STRAIGHT, 1200.0),
        TrackSegment("Turn 6-7 Chicane Braking", SegmentType.BRAKING_ZONE, 160.0),
        TrackSegment("Marsa South Straight", SegmentType.STRAIGHT, 850.0),
        TrackSegment("Turn 9 Banked Hairpin", SegmentType.CORNER, 130.0, radius_m=65.0, corner_apex_speed_kmh=135.0, turn_direction=-1),
        TrackSegment("Marina Hotel Complex (T12-T14)", SegmentType.CORNER, 240.0, radius_m=60.0, corner_apex_speed_kmh=110.0, turn_direction=1),
        TrackSegment("Turn 15-16 Final Sweepers onto Pit Straight", SegmentType.CORNER, 160.0, radius_m=110.0, corner_apex_speed_kmh=165.0, turn_direction=1),
    ]


# =============================================================================
# MASTER 24-RACE CHAMPIONSHIP REGISTRY
# =============================================================================
TRACK_REGISTRY: Dict[str, Dict] = {
    # Round 1
    "bahrain": {
        "round": 1,
        "name": "Bahrain International Circuit",
        "gp_title": "Bahrain Grand Prix",
        "country": "Bahrain",
        "category": "Heavy Braking & Traction Demands (4 Straight Zones)",
        "official_length_m": 5412.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Bahrain International Circuit", "Bahrain", get_bahrain_segments(), step_m=step_m, target_total_length_m=5412.0, air_density_kg_m3=1.225),
    },
    # Round 2
    "jeddah": {
        "round": 2,
        "name": "Jeddah Corniche Circuit",
        "gp_title": "Saudi Arabian Grand Prix",
        "country": "Saudi Arabia",
        "category": "Extreme High-Speed Street Circuit (~80% Full Throttle)",
        "official_length_m": 6174.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Jeddah Corniche Circuit", "Saudi Arabia", get_jeddah_segments(), step_m=step_m, target_total_length_m=6174.0, air_density_kg_m3=1.225),
    },
    # Round 3
    "melbourne": {
        "round": 3,
        "name": "Albert Park Circuit",
        "gp_title": "Australian Grand Prix",
        "country": "Australia",
        "category": "Fast Flowing Lakeside Sweeps & High Hybrid Recovery",
        "official_length_m": 5278.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Albert Park Circuit", "Australia", get_melbourne_segments(), step_m=step_m, target_total_length_m=5278.0, air_density_kg_m3=1.225),
    },
    # Round 4
    "suzuka": {
        "round": 4,
        "name": "Suzuka International Racing Course",
        "gp_title": "Japanese Grand Prix",
        "country": "Japan",
        "category": "Figure-8 Flow, Lateral G Loading, 130R Full Boost",
        "official_length_m": 5807.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Suzuka International Racing Course", "Japan", get_suzuka_segments(), step_m=step_m, target_total_length_m=5807.0, air_density_kg_m3=1.225),
    },
    # Round 5
    "shanghai": {
        "round": 5,
        "name": "Shanghai International Circuit",
        "gp_title": "Chinese Grand Prix",
        "country": "China",
        "category": "Massive 1.2 km Back Straight & Snail Curve Regen",
        "official_length_m": 5451.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Shanghai International Circuit", "China", get_shanghai_segments(), step_m=step_m, target_total_length_m=5451.0, air_density_kg_m3=1.225),
    },
    # Round 6
    "miami": {
        "round": 6,
        "name": "Miami International Autodrome",
        "gp_title": "Miami Grand Prix",
        "country": "United States",
        "category": "1.3 km Drag Strip with Tight Marina Infield",
        "official_length_m": 5412.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Miami International Autodrome", "United States", get_miami_segments(), step_m=step_m, target_total_length_m=5412.0, air_density_kg_m3=1.225),
    },
    # Round 7
    "imola": {
        "round": 7,
        "name": "Autodromo Enzo e Dino Ferrari",
        "gp_title": "Emilia Romagna Grand Prix",
        "country": "Italy",
        "category": "Old School Rolling Elevation & Fast Chicanes",
        "official_length_m": 4909.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Autodromo Enzo e Dino Ferrari", "Italy", get_imola_segments(), step_m=step_m, target_total_length_m=4909.0, air_density_kg_m3=1.225),
    },
    # Round 8
    "monaco": {
        "round": 8,
        "name": "Circuit de Monaco",
        "gp_title": "Monaco Grand Prix",
        "country": "Monaco",
        "category": "Extreme High Regen / Low Starvation (Tight Street Circuit)",
        "official_length_m": 3337.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit de Monaco", "Monaco", get_monaco_segments(), step_m=step_m, target_total_length_m=3337.0, air_density_kg_m3=1.225),
    },
    # Round 9
    "montreal": {
        "round": 9,
        "name": "Circuit Gilles Villeneuve",
        "gp_title": "Canadian Grand Prix",
        "country": "Canada",
        "category": "Stop-and-Go Brutal Braking & Casino Straight Starvation",
        "official_length_m": 4361.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit Gilles Villeneuve", "Canada", get_montreal_segments(), step_m=step_m, target_total_length_m=4361.0, air_density_kg_m3=1.225),
    },
    # Round 10
    "barcelona": {
        "round": 10,
        "name": "Circuit de Barcelona-Catalunya",
        "gp_title": "Spanish Grand Prix",
        "country": "Spain",
        "category": "Benchmark Aerodynamic Efficiency & Long Turn 3 Load",
        "official_length_m": 4657.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit de Barcelona-Catalunya", "Spain", get_barcelona_segments(), step_m=step_m, target_total_length_m=4657.0, air_density_kg_m3=1.225),
    },
    # Round 11
    "redbullring": {
        "round": 11,
        "name": "Red Bull Ring",
        "gp_title": "Austrian Grand Prix",
        "country": "Austria",
        "category": "High Power Sensitivity (Short Lap, Steep Uphill Straights)",
        "official_length_m": 4318.0,
        "air_density_kg_m3": 1.150,
        "builder": lambda step_m=2.0: build_discretized_circuit("Red Bull Ring", "Austria", get_redbullring_segments(), step_m=step_m, target_total_length_m=4318.0, air_density_kg_m3=1.150),
    },
    # Round 12
    "silverstone": {
        "round": 12,
        "name": "Silverstone Circuit",
        "gp_title": "British Grand Prix",
        "country": "Great Britain",
        "category": "High Speed Hybrid Flow (Hangar Straight & Sweepers)",
        "official_length_m": 5891.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Silverstone Circuit", "Great Britain", get_silverstone_segments(), step_m=step_m, target_total_length_m=5891.0, air_density_kg_m3=1.225),
    },
    # Round 13
    "hungaroring": {
        "round": 13,
        "name": "Hungaroring",
        "gp_title": "Hungarian Grand Prix",
        "country": "Hungary",
        "category": "Monaco Without Walls (Non-Stop Twisting Infield)",
        "official_length_m": 4381.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Hungaroring", "Hungary", get_hungaroring_segments(), step_m=step_m, target_total_length_m=4381.0, air_density_kg_m3=1.225),
    },
    # Round 14
    "spa": {
        "round": 14,
        "name": "Circuit de Spa-Francorchamps",
        "gp_title": "Belgian Grand Prix",
        "country": "Belgium",
        "category": "Extreme Starvation (Kemmel Straight + Uphill Climb)",
        "official_length_m": 7004.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit de Spa-Francorchamps", "Belgium", get_spa_full_segments(), step_m=step_m, target_total_length_m=7004.0, air_density_kg_m3=1.225),
    },
    # Round 15
    "zandvoort": {
        "round": 15,
        "name": "Circuit Zandvoort",
        "gp_title": "Dutch Grand Prix",
        "country": "Netherlands",
        "category": "18-Degree Banked Corners & Short Punchy Straights",
        "official_length_m": 4259.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit Zandvoort", "Netherlands", get_zandvoort_segments(), step_m=step_m, target_total_length_m=4259.0, air_density_kg_m3=1.225),
    },
    # Round 16
    "monza": {
        "round": 16,
        "name": "Autodromo Nazionale Monza",
        "gp_title": "Italian Grand Prix",
        "country": "Italy",
        "category": "Extreme Starvation (Temple of Speed, 78% Full Throttle)",
        "official_length_m": 5793.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Autodromo Nazionale Monza", "Italy", get_monza_full_segments(), step_m=step_m, target_total_length_m=5793.0, air_density_kg_m3=1.225),
    },
    # Round 17
    "baku": {
        "round": 17,
        "name": "Baku City Circuit",
        "gp_title": "Azerbaijan Grand Prix",
        "country": "Azerbaijan",
        "category": "Extreme Starvation (2.2 km Monster Straight)",
        "official_length_m": 6003.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Baku City Circuit", "Azerbaijan", get_baku_full_segments(), step_m=step_m, target_total_length_m=6003.0, air_density_kg_m3=1.225),
    },
    # Round 18
    "singapore": {
        "round": 18,
        "name": "Marina Bay Street Circuit",
        "gp_title": "Singapore Grand Prix",
        "country": "Singapore",
        "category": "Humid Night Race, High Thermal Heat Soak & Non-Stop Regen",
        "official_length_m": 4940.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Marina Bay Street Circuit", "Singapore", get_singapore_segments(), step_m=step_m, target_total_length_m=4940.0, air_density_kg_m3=1.225),
    },
    # Round 19
    "cota": {
        "round": 19,
        "name": "Circuit of the Americas",
        "gp_title": "United States Grand Prix",
        "country": "United States",
        "category": "Uphill Turn 1, High-Speed Esses & 1.2 km Straight",
        "official_length_m": 5513.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Circuit of the Americas", "United States", get_cota_segments(), step_m=step_m, target_total_length_m=5513.0, air_density_kg_m3=1.225),
    },
    # Round 20
    "mexico": {
        "round": 20,
        "name": "Autódromo Hermanos Rodríguez",
        "gp_title": "Mexico City Grand Prix",
        "country": "Mexico",
        "category": "Thin Air (2,250m Altitude) & 1.3 km Straight into Foro Sol",
        "official_length_m": 4304.0,
        "air_density_kg_m3": 0.965,
        "builder": lambda step_m=2.0: build_discretized_circuit("Autódromo Hermanos Rodríguez", "Mexico", get_mexico_segments(), step_m=step_m, target_total_length_m=4304.0, air_density_kg_m3=0.965),
    },
    # Round 21
    "interlagos": {
        "round": 21,
        "name": "Autódromo José Carlos Pace",
        "gp_title": "São Paulo Grand Prix",
        "country": "Brazil",
        "category": "Anti-Clockwise Rollercoaster & Steep Uphill Drag to Finish",
        "official_length_m": 4309.0,
        "air_density_kg_m3": 1.140,
        "builder": lambda step_m=2.0: build_discretized_circuit("Autódromo José Carlos Pace", "Brazil", get_interlagos_segments(), step_m=step_m, target_total_length_m=4309.0, air_density_kg_m3=1.140),
    },
    # Round 22
    "lasvegas": {
        "round": 22,
        "name": "Las Vegas Strip Circuit",
        "gp_title": "Las Vegas Grand Prix",
        "country": "United States",
        "category": "1.9 km Strip Straight: The Biggest Electrical Starvation Crisis",
        "official_length_m": 6201.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Las Vegas Strip Circuit", "United States", get_lasvegas_segments(), step_m=step_m, target_total_length_m=6201.0, air_density_kg_m3=1.225),
    },
    # Round 23
    "lusail": {
        "round": 23,
        "name": "Lusail International Circuit",
        "gp_title": "Qatar Grand Prix",
        "country": "Qatar",
        "category": "Medium-to-High Speed Relentless G-Force Curves",
        "official_length_m": 5419.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Lusail International Circuit", "Qatar", get_lusail_segments(), step_m=step_m, target_total_length_m=5419.0, air_density_kg_m3=1.225),
    },
    # Round 24
    "yasmarina": {
        "round": 24,
        "name": "Yas Marina Circuit",
        "gp_title": "Abu Dhabi Grand Prix",
        "country": "United Arab Emirates",
        "category": "Season Finale: Dual Straights & Hotel Marina Sector",
        "official_length_m": 5281.0,
        "air_density_kg_m3": 1.225,
        "builder": lambda step_m=2.0: build_discretized_circuit("Yas Marina Circuit", "United Arab Emirates", get_yasmarina_segments(), step_m=step_m, target_total_length_m=5281.0, air_density_kg_m3=1.225),
    },
}


def list_available_tracks() -> List[Dict]:
    """Returns sorted list of all 24 Grand Prix circuits by round number."""
    tracks = []
    for k, v in TRACK_REGISTRY.items():
        tracks.append({
            "round": v["round"],
            "key": k,
            "name": v["name"],
            "gp_title": v["gp_title"],
            "country": v["country"],
            "category": v["category"],
        })
    tracks.sort(key=lambda x: x["round"])
    return tracks


def load_circuit(track_key: str, step_m: float = 2.0) -> Circuit:
    """Loads a circuit by its registered key, round number, or alias."""
    key = str(track_key).lower().replace("-", "").replace("_", "").replace(" ", "")
    
    # Check if user entered a round number, e.g. "22" for Las Vegas
    if key.isdigit():
        round_num = int(key)
        for k, v in TRACK_REGISTRY.items():
            if v["round"] == round_num:
                return v["builder"](step_m=step_m)

    aliases = {
        "austin": "cota",
        "usa": "cota",
        "vegas": "lasvegas",
        "abudhabi": "yasmarina",
        "qatar": "lusail",
        "brazil": "interlagos",
        "saopaulo": "interlagos",
        "sakhir": "bahrain",
        "saudi": "jeddah",
        "albertpark": "melbourne",
        "australia": "melbourne",
        "japan": "suzuka",
        "china": "shanghai",
        "catalunya": "barcelona",
        "spain": "barcelona",
        "austria": "redbullring",
        "rbr": "redbullring",
        "britain": "silverstone",
        "uk": "silverstone",
        "hungary": "hungaroring",
        "belgium": "spa",
        "holland": "zandvoort",
        "dutch": "zandvoort",
        "italy": "monza",
        "azerbaijan": "baku",
    }
    resolved = aliases.get(key, key)
    if resolved not in TRACK_REGISTRY:
        avail = ", ".join([f"R{v['round']}:{k}" for k, v in TRACK_REGISTRY.items()])
        raise ValueError(f"Unknown track '{track_key}'.\nAvailable 24 calendar tracks: {avail}")
    return TRACK_REGISTRY[resolved]["builder"](step_m=step_m)


def validate_calendar_registry(step_m: float = 10.0) -> Dict:
    """
    Cross-check the 24-round TRACK_REGISTRY for contiguous round numbering (1..24),
    matching CIRCUIT_RACE_PRIORS entries, and discretized length accuracy (<1%).
    """
    from simulation.race_priors import CIRCUIT_RACE_PRIORS

    rounds = sorted(int(v["round"]) for v in TRACK_REGISTRY.values())
    missing_priors = [k for k in TRACK_REGISTRY if k not in CIRCUIT_RACE_PRIORS]
    length_mismatches = []

    for key, meta in TRACK_REGISTRY.items():
        circuit = meta["builder"](step_m=step_m)
        official_len = float(meta["official_length_m"])
        err_pct = abs(circuit.total_length_m - official_len) / official_len * 100.0
        if err_pct > 1.0:
            length_mismatches.append({
                "circuit": key,
                "built_m": round(circuit.total_length_m, 1),
                "official_m": official_len,
                "error_pct": round(err_pct, 2),
            })

    return {
        "n_tracks": len(TRACK_REGISTRY),
        "rounds_contiguous_1_to_24": rounds == list(range(1, 25)),
        "missing_priors": missing_priors,
        "length_mismatches": length_mismatches,
        "is_valid": (
            rounds == list(range(1, 25))
            and len(missing_priors) == 0
            and len(length_mismatches) == 0
        ),
    }
