"""
Tracks module for Formula 1 circuit layouts and geometries.
"""

from .track import TrackSegment, SegmentType, TrackPoint, Circuit, build_discretized_circuit
from .monza import create_monza_circuit, get_monza_segments
from .spa import create_spa_circuit, get_spa_segments
from .calendar import load_circuit, list_available_tracks, TRACK_REGISTRY
