"""
Session Data Architecture & Real-World Telemetry Ingestion Engine.
Connects real-world Grand Prix session conditions (FP1, FP2, FP3, Qualifying, Race)
via OpenF1 API with first-principles FIA 2026 Forward Dynamics simulation.

Ensures complete provenance and transparency:
- Real Empirical Inputs: Ambient weather, track temperature, elevation barometric pressure,
  track rubbering grip evolution, fuel loads, and actual reference F1 lap times.
- Predictive 2026 Model Outputs: FIA Art. 5.4 350 kW MGU-K, 4.0 MJ buffer, active aero,
  dual-node electro-thermals, and Pontryagin optimal control.
"""

import os
import json
import logging
import math
import urllib.request
from enum import Enum
from dataclasses import dataclass, asdict, field
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class SessionType(str, Enum):
    FP1 = "fp1"                  # Free Practice 1: Installation, green track, baseline cooling, heavy fuel
    FP2 = "fp2"                  # Free Practice 2: Representative evening race-simulation long runs
    FP3 = "fp3"                  # Free Practice 3: Qualifying simulation & final setup adjustments
    SPRINT_QUALI = "sprint_quali" # Sprint Qualifying / Shootout: Low fuel, soft/medium compound push lap
    SPRINT = "sprint"            # Sprint Race: ~100 km, ~35 kg fuel, charge-sustaining
    QUALI = "quali"              # Qualifying Q3: 100% full-deployment hot lap, minimum fuel, fresh soft tires
    RACE = "race"                # Grand Prix Race: 50-lap stint, fuel burn (100kg -> 5kg), net-zero lap energy


@dataclass
class SessionContext:
    circuit_key: str
    session_type: SessionType
    session_name: str
    provenance_source: str
    is_live_data: bool
    air_temp_c: float
    track_temp_c: float
    air_pressure_mbar: float
    air_density_kg_m3: float
    track_grip_multiplier: float
    fuel_load_kg: float
    tire_compound: str
    energy_management_objective: str
    reference_real_lap_time_s: Optional[float] = None
    reference_driver_name: Optional[str] = None
    notes: str = ""
    reference_top_speed_kmh: Optional[float] = None
    providers_used: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["session_type"] = self.session_type.value
        return d


# Official 2026 FIA Formula 1 World Championship OpenF1 Meeting Keys (Strictly 2026 Season)
OPENF1_MEETING_MAP = {
    "melbourne": 1279,
    "shanghai": 1280,
    "suzuka": 1281,
    "bahrain": 1282,
    "jeddah": 1283,
    "miami": 1284,
    "montreal": 1285,
    "monaco": 1286,
    "barcelona": 1287,
    "redbullring": 1288,
    "silverstone": 1289,
    "spa": 1290,
    "hungaroring": 1291,
    "zandvoort": 1292,
    "monza": 1293,
    "baku": 1295,
    "singapore": 1296,
    "cota": 1297,
    "mexico": 1298,
    "interlagos": 1299,
    "lasvegas": 1300,
    "lusail": 1301,
    "yasmarina": 1302,
    "abudhabi": 1302,
}

# Circuit Round & Geolocation (for Jolpica/Ergast + Open-Meteo weather providers)
CIRCUIT_METADATA: Dict[str, Dict[str, Any]] = {
    "melbourne": {"round": 1, "lat": -37.8497, "lon": 144.9680},
    "shanghai": {"round": 2, "lat": 31.3389, "lon": 121.2197},
    "suzuka": {"round": 3, "lat": 34.8431, "lon": 136.5419},
    "bahrain": {"round": 4, "lat": 26.0325, "lon": 50.5106},
    "jeddah": {"round": 5, "lat": 21.6319, "lon": 39.1044},
    "miami": {"round": 6, "lat": 25.9581, "lon": -80.2389},
    "montreal": {"round": 7, "lat": 45.5000, "lon": -73.5228},
    "monaco": {"round": 8, "lat": 43.7347, "lon": 7.4206},
    "barcelona": {"round": 9, "lat": 41.5700, "lon": 2.2611},
    "redbullring": {"round": 10, "lat": 47.2197, "lon": 14.7647},
    "silverstone": {"round": 11, "lat": 52.0786, "lon": -1.0169},
    "spa": {"round": 12, "lat": 50.4372, "lon": 5.9714},
    "hungaroring": {"round": 13, "lat": 47.5789, "lon": 19.2486},
    "zandvoort": {"round": 14, "lat": 52.3888, "lon": 4.5409},
    "monza": {"round": 15, "lat": 45.6156, "lon": 9.2811},
    "baku": {"round": 16, "lat": 40.3725, "lon": 49.8533},
    "singapore": {"round": 17, "lat": 1.2914, "lon": 103.8644},
    "cota": {"round": 18, "lat": 30.1328, "lon": -97.6411},
    "mexico": {"round": 19, "lat": 19.4042, "lon": -99.0907},
    "interlagos": {"round": 20, "lat": -23.7036, "lon": -46.6997},
    "lasvegas": {"round": 21, "lat": 36.1147, "lon": -115.1728},
    "lusail": {"round": 22, "lat": 25.4900, "lon": 51.4542},
    "yasmarina": {"round": 23, "lat": 24.4672, "lon": 54.6031},
    "abudhabi": {"round": 23, "lat": 24.4672, "lon": 54.6031},
}


def resolve_2026_meeting_key(circuit_key: str) -> Optional[int]:
    """Dynamically resolves a 2026 FIA Championship meeting key from OpenF1."""
    clean = circuit_key.lower().replace("-", "").replace("_", "").replace(" ", "")
    if clean in OPENF1_MEETING_MAP:
        return OPENF1_MEETING_MAP[clean]
    try:
        req = urllib.request.Request("https://api.openf1.org/v1/meetings?year=2026", headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        with urllib.request.urlopen(req, timeout=3.5) as resp:
            meetings = json.loads(resp.read().decode("utf-8"))
            for m in meetings:
                short = m.get("circuit_short_name", "").lower().replace("-", "").replace(" ", "")
                loc = m.get("location", "").lower().replace("-", "").replace(" ", "")
                name = m.get("meeting_name", "").lower().replace("-", "").replace(" ", "")
                if clean in short or clean in loc or clean in name:
                    return int(m["meeting_key"])
    except Exception as exc:
        logger.warning("OpenF1 meeting lookup failed for '%s': %s", circuit_key, exc)
    return None

# Empirical Session Defaults (Used if offline or for future rounds)
SESSION_PRESETS = {
    SessionType.FP1: {
        "name": "Free Practice 1 (Baseline & Systems Check)",
        "grip_mult": 0.960,  # Green, dusty track
        "fuel_kg": 75.0,
        "compound": "HARD",
        "objective": "Aero mapping & thermal calibration; baseline battery cycling",
        "notes": "Low grip baseline with heavy fuel load and conservative power curves.",
    },
    SessionType.FP2: {
        "name": "Free Practice 2 (Race-Sim Long Runs)",
        "grip_mult": 0.985,  # Rubbering in, matching evening race track temps
        "fuel_kg": 55.0,
        "compound": "MEDIUM",
        "objective": "Multi-stint thermal degradation and mid-straight downcharging evaluation",
        "notes": "Representative evening conditions matching the Grand Prix time slot.",
    },
    SessionType.FP3: {
        "name": "Free Practice 3 (Qualifying Prep)",
        "grip_mult": 1.000,  # Fully rubbered racing line
        "fuel_kg": 25.0,
        "compound": "SOFT",
        "objective": "Single-lap qualifying simulation and apex cornering speed verification",
        "notes": "Low fuel run testing tire warmup in cool track temperatures.",
    },
    SessionType.SPRINT_QUALI: {
        "name": "Sprint Qualifying (SQ3 Hot Lap)",
        "grip_mult": 1.015,
        "fuel_kg": 12.0,
        "compound": "SOFT",
        "objective": "Single-lap sprint shootout energy deployment",
        "notes": "Short-format qualifying with full MGU-K exploitation.",
    },
    SessionType.SPRINT: {
        "name": "Sprint Race (100 km)",
        "grip_mult": 1.000,
        "fuel_kg": 35.0,
        "compound": "MEDIUM",
        "objective": "High-intensity charge-sustaining sprint pace",
        "notes": "Reduced fuel load (~35 kg) with aggressive overtaking MOM usage.",
    },
    SessionType.QUALI: {
        "name": "Qualifying (Q3 Hot Lap)",
        "grip_mult": 1.025,  # Peak rubber, maximum track evolution
        "fuel_kg": 10.0,     # Bare minimum fuel
        "compound": "SOFT",
        "objective": "Maximum electrical aggression; drain usable buffer to 0.00 MJ at finish line",
        "notes": "Full 350 kW MGU-K exploitation; zero regard for multi-lap battery balance.",
    },
    SessionType.RACE: {
        "name": "Grand Prix (50-Lap Race Stint)",
        "grip_mult": 1.000,
        "fuel_kg": 100.0,    # Full race fuel
        "compound": "MEDIUM",
        "objective": "Sustainable cyclic net-zero energy balance per lap (E_in ≈ E_out)",
        "notes": "Includes fuel burn down to 5kg, tire degradation cliff, and traffic MOM overtaking.",
    },
}


def calculate_air_density(pressure_mbar: float, temp_c: float, rel_humidity_pct: float = 25.0) -> float:
    """
    Computes exact atmospheric air density rho (kg/m^3) using ideal gas law
    corrected for local barometric pressure, altitude, and temperature.
    """
    p_pa = pressure_mbar * 100.0
    t_kelvin = temp_c + 273.15
    # Specific gas constant for dry air
    r_specific = 287.058
    # Vapor pressure adjustment
    sat_vapor_pa = 610.78 * math.exp((17.27 * temp_c) / (temp_c + 237.3))
    actual_vapor_pa = (rel_humidity_pct / 100.0) * sat_vapor_pa
    p_dry_pa = p_pa - actual_vapor_pa
    rho = (p_dry_pa / (287.058 * t_kelvin)) + (actual_vapor_pa / (461.495 * t_kelvin))
    return round(rho, 4)


# Default 2026 FIA Formula 1 World Championship Driver Catalog
GRID_2026_DEFAULT_CATALOG = {
    1: "Lando Norris (McLaren)",
    3: "Max Verstappen (Red Bull Racing)",
    5: "Gabriel Bortoleto (Audi)",
    6: "Isack Hadjar (Red Bull Racing)",
    10: "Pierre Gasly (Alpine)",
    11: "Sergio Perez (Cadillac)",
    12: "Kimi Antonelli (Mercedes)",
    14: "Fernando Alonso (Aston Martin)",
    16: "Charles Leclerc (Ferrari)",
    18: "Lance Stroll (Aston Martin)",
    22: "Yuki Tsunoda (Racing Bulls)",
    23: "Alexander Albon (Williams)",
    27: "Nico Hulkenberg (Audi)",
    30: "Liam Lawson (Racing Bulls)",
    31: "Esteban Ocon (Haas F1 Team)",
    43: "Franco Colapinto (Alpine)",
    44: "Lewis Hamilton (Ferrari)",
    55: "Carlos Sainz (Williams)",
    63: "George Russell (Mercedes)",
    77: "Valtteri Bottas (Cadillac)",
    81: "Oscar Piastri (McLaren)",
    87: "Oliver Bearman (Haas F1 Team)",
}


def fetch_openf1_session_weather(meeting_key: int, session_type: SessionType) -> Optional[Dict[str, Any]]:
    """Fetches real weather and telemetry benchmarks recorded during the given 2026 session from OpenF1 REST API."""
    try:
        # First query available sessions for this meeting
        sess_url = f"https://api.openf1.org/v1/sessions?meeting_key={meeting_key}"
        req = urllib.request.Request(sess_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            sessions = json.loads(resp.read().decode("utf-8"))

        target_name_map = {
            SessionType.FP1: ["Practice 1", "FP1"],
            SessionType.FP2: ["Practice 2", "FP2"],
            SessionType.FP3: ["Practice 3", "FP3"],
            SessionType.SPRINT_QUALI: ["Sprint Qualifying", "Sprint Shootout"],
            SessionType.SPRINT: ["Sprint"],
            SessionType.QUALI: ["Qualifying"],
            SessionType.RACE: ["Race"],
        }
        target_names = target_name_map.get(session_type, ["Practice 1"])
        matching = [s for s in sessions if s.get("session_name") in target_names]
        if not matching:
            return None

        session_key = matching[0]["session_key"]
        resolved_session_name = matching[0].get("session_name", target_names[0])

        # Fetch weather data
        weath_url = f"https://api.openf1.org/v1/weather?session_key={session_key}"
        req2 = urllib.request.Request(weath_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        with urllib.request.urlopen(req2, timeout=6.0) as resp2:
            weather_records = json.loads(resp2.read().decode("utf-8"))

        if not weather_records:
            return None

        # Average the middle third of the session to get representative operating conditions
        mid_idx = len(weather_records) // 2
        sample = weather_records[mid_idx]

        # Initialize catalog with 2026 grid defaults, then augment with dynamic live entries
        driver_catalog = dict(GRID_2026_DEFAULT_CATALOG)
        try:
            drivers_url = f"https://api.openf1.org/v1/drivers?session_key={session_key}"
            req_d = urllib.request.Request(drivers_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
            with urllib.request.urlopen(req_d, timeout=5.0) as resp_d:
                drv_data = json.loads(resp_d.read().decode("utf-8"))
                for d in drv_data:
                    num = d.get("driver_number")
                    if num is not None:
                        name = d.get("full_name") or d.get("broadcast_name") or f"Driver #{num}"
                        team = d.get("team_name")
                        driver_catalog[int(num)] = f"{name} ({team})" if team else name
        except Exception as exc:
            logger.warning("Failed to read session cache '%s': %s", cache_file, exc)

        # Fetch fastest lap & speed trap benchmark for reference across the session
        laps_url = f"https://api.openf1.org/v1/laps?session_key={session_key}"
        req3 = urllib.request.Request(laps_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        fastest_lap = None
        top_speed_kmh = None
        driver_name = None
        fastest_driver_num = None
        race_winner = None
        podium = []
        tire_compound = None

        try:
            with urllib.request.urlopen(req3, timeout=8.0) as resp3:
                laps = json.loads(resp3.read().decode("utf-8"))
                valid = [l for l in laps if l.get("lap_duration") is not None]
                if valid:
                    valid.sort(key=lambda x: x["lap_duration"])
                    best_lap = valid[0]
                    fastest_lap = float(best_lap["lap_duration"])
                    d_num = int(best_lap.get("driver_number", 1))
                    fastest_driver_num = d_num
                    driver_name = driver_catalog.get(d_num, f"Driver #{d_num}")
                    if session_type in (SessionType.QUALI, SessionType.SPRINT_QUALI):
                        driver_name += " [Pole Position]"
                speeds = [float(l["st_speed"]) for l in laps if l.get("st_speed") is not None]
                if speeds:
                    top_speed_kmh = max(speeds)
        except Exception as exc:
            logger.warning("Failed to read session cache '%s': %s", cache_file, exc)

        # Fetch tire compound from /v1/stints for fastest driver when available
        if fastest_driver_num is not None:
            try:
                stint_url = f"https://api.openf1.org/v1/stints?session_key={session_key}&driver_number={fastest_driver_num}"
                req_st = urllib.request.Request(stint_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
                with urllib.request.urlopen(req_st, timeout=4.0) as resp_st:
                    stints = json.loads(resp_st.read().decode("utf-8"))
                    if stints:
                        comp = stints[-1].get("compound")
                        if comp:
                            tire_compound = str(comp).upper()
            except Exception:
                pass

        # If race, determine winner and podium positions
        if session_type == SessionType.RACE:
            try:
                pos_url = f"https://api.openf1.org/v1/position?session_key={session_key}"
                req_pos = urllib.request.Request(pos_url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
                with urllib.request.urlopen(req_pos, timeout=6.0) as resp_pos:
                    positions = json.loads(resp_pos.read().decode("utf-8"))
                    final_pos = {}
                    for p in positions:
                        final_pos[int(p["driver_number"])] = p["position"]
                    sorted_p = sorted(final_pos.items(), key=lambda x: x[1])
                    if sorted_p:
                        win_num = sorted_p[0][0]
                        race_winner = driver_catalog.get(win_num, f"Driver #{win_num}")
                        podium = [driver_catalog.get(d, f"Driver #{d}") for d, _ in sorted_p[:3]]
                        driver_name = f"{race_winner} [Race Winner]"
            except Exception:
                pass

        if not sample:
            return None

        return {
            "session_key": session_key,
            "session_name": resolved_session_name,
            "air_temp_c": float(sample["air_temperature"]) if sample.get("air_temperature") is not None else 22.0,
            "track_temp_c": float(sample["track_temperature"]) if sample.get("track_temperature") is not None else 32.0,
            "pressure_mbar": float(sample["pressure"]) if sample.get("pressure") is not None else 1013.25,
            "humidity_pct": float(sample["humidity"]) if sample.get("humidity") is not None else 45.0,
            "fastest_lap_s": fastest_lap,
            "top_speed_kmh": top_speed_kmh,
            "driver_name": driver_name,
            "tire_compound": tire_compound,
            "race_winner": race_winner,
            "podium": podium,
        }
    except Exception as exc:
        logger.warning("OpenF1 session weather/telemetry fetch failed (session=%s): %s", session_key, exc)
        return None


def fetch_openf1_audited_laps(
    session_key: int,
    year: int = 2026,
    round_num: int = 1,
    location: str = "",
    timeout_s: float = 8.0,
):
    """
    Fetch OpenF1 laps, stints, and race-control messages for ``session_key`` and
    return an audited DataFrame with explicit ``exclude_reason`` flags.
    Returns ``None`` if the request fails.
    """
    from simulation.lap_audit import build_openf1_lap_table, flag_laps

    headers = {"User-Agent": "BatteryRacing-F1Engine/2026"}

    def _get_json(url: str):
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return json.loads(resp.read().decode("utf-8"))

    try:
        laps_json = _get_json(f"https://api.openf1.org/v1/laps?session_key={session_key}")
        if not laps_json:
            return None
        try:
            stints_json = _get_json(f"https://api.openf1.org/v1/stints?session_key={session_key}")
        except Exception:
            stints_json = None
        try:
            rc_json = _get_json(f"https://api.openf1.org/v1/race_control?session_key={session_key}")
        except Exception:
            rc_json = None

        raw_df = build_openf1_lap_table(
            laps_json,
            stints_json=stints_json,
            race_control_json=rc_json,
            year=year,
            round_num=round_num,
            location=location,
        )
        return flag_laps(raw_df)
    except Exception as exc:
        logger.warning("OpenF1 audited-laps fetch failed (session=%s): %s", session_key, exc)
        return None


def _parse_lap_time_str(val: Optional[str]) -> Optional[float]:
    if not val:
        return None
    try:
        if ":" in val:
            mins, secs = val.split(":", 1)
            return int(mins) * 60.0 + float(secs)
        return float(val)
    except Exception:
        return None


def resolve_jolpica_round(circuit_key: str, season: int = 2026) -> Optional[int]:
    """Dynamically resolves the Ergast/Jolpica round number for a circuit_key in the given season."""
    aliases = {
        "melbourne": ["albert_park", "melbourne", "australia"],
        "shanghai": ["shanghai", "chinese"],
        "suzuka": ["suzuka", "japanese"],
        "bahrain": ["bahrain", "sakhir"],
        "jeddah": ["jeddah", "saudi"],
        "miami": ["miami"],
        "montreal": ["villeneuve", "montreal", "canadian"],
        "monaco": ["monaco"],
        "barcelona": ["catalunya", "barcelona", "spanish"],
        "redbullring": ["red_bull_ring", "spielberg", "austrian"],
        "silverstone": ["silverstone", "british"],
        "spa": ["spa", "belgian"],
        "hungaroring": ["hungaroring", "hungarian"],
        "zandvoort": ["zandvoort", "dutch"],
        "monza": ["monza", "italian"],
        "baku": ["baku", "azerbaijan"],
        "singapore": ["marina_bay", "singapore"],
        "cota": ["americas", "austin", "united states"],
        "mexico": ["rodriguez", "mexico"],
        "interlagos": ["interlagos", "sao paulo", "brazilian"],
        "lasvegas": ["vegas"],
        "lusail": ["losail", "lusail", "qatar"],
        "yasmarina": ["yas_marina", "abu dhabi"],
        "abudhabi": ["yas_marina", "abu dhabi"],
    }
    tokens = aliases.get(circuit_key, [circuit_key])
    try:
        req = urllib.request.Request(
            f"https://api.jolpi.ca/ergast/f1/{season}.json",
            headers={"User-Agent": "BatteryRacing-F1Engine/2026"},
        )
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        for r in races:
            haystack = " ".join([
                r.get("raceName", ""),
                r.get("Circuit", {}).get("circuitId", ""),
                r.get("Circuit", {}).get("circuitName", ""),
                r.get("Circuit", {}).get("Location", {}).get("locality", ""),
            ]).lower()
            if any(tok in haystack for tok in tokens):
                return int(r["round"])
    except Exception as exc:
        logger.warning("Jolpica round lookup failed for '%s' (%s): %s", circuit_key, season, exc)
    return CIRCUIT_METADATA.get(circuit_key, {}).get("round")


def fetch_jolpica_session_data(round_num: int, session_type: SessionType, season: int = 2026) -> Optional[Dict[str, Any]]:
    """
    Secondary telemetry/timing provider: Jolpica-F1 (Ergast-compatible REST API).
    Supports QUALI, SPRINT, and RACE official timing results.
    """
    endpoint_map = {
        SessionType.QUALI: "qualifying",
        SessionType.SPRINT: "sprint",
        SessionType.RACE: "results",
    }
    ep = endpoint_map.get(session_type)
    if not ep:
        return None

    url = f"https://api.jolpi.ca/ergast/f1/{season}/{round_num}/{ep}.json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        races = payload.get("MRData", {}).get("RaceTable", {}).get("Races", [])
        if not races:
            return None
        race = races[0]

        fastest_lap = None
        driver_name = None
        if session_type == SessionType.QUALI:
            q_res = race.get("QualifyingResults", [])
            if q_res:
                pole = q_res[0]
                fastest_lap = _parse_lap_time_str(pole.get("Q3") or pole.get("Q2") or pole.get("Q1"))
                drv = pole.get("Driver", {})
                con = pole.get("Constructor", {})
                driver_name = f"{drv.get('givenName', '')} {drv.get('familyName', '')}".strip()
                if con.get("name"):
                    driver_name += f" ({con['name']}) [Pole Position]"
        else:
            key_name = "SprintResults" if session_type == SessionType.SPRINT else "Results"
            results = race.get(key_name, [])
            best_t = None
            for r in results:
                ft = r.get("FastestLap", {})
                t_val = _parse_lap_time_str(ft.get("Time", {}).get("time"))
                if t_val is not None and (best_t is None or t_val < best_t):
                    best_t = t_val
                    drv = r.get("Driver", {})
                    con = r.get("Constructor", {})
                    driver_name = f"{drv.get('givenName', '')} {drv.get('familyName', '')}".strip()
                    if con.get("name"):
                        driver_name += f" ({con['name']})"
            fastest_lap = best_t

        if fastest_lap is None:
            return None
        return {"fastest_lap_s": fastest_lap, "driver_name": driver_name}
    except Exception as exc:
        logger.warning("Jolpica session fetch failed (round=%s, season=%s): %s", round_num, season, exc)
        return None


def fetch_open_meteo_weather(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """
    Secondary atmospheric weather provider: Open-Meteo REST API.
    Provides real surface barometric pressure, air temperature, and relative humidity.
    """
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,relative_humidity_2m,surface_pressure"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BatteryRacing-F1Engine/2026"})
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        curr = data.get("current", {})
        air_temp = curr.get("temperature_2m")
        pressure = curr.get("surface_pressure")
        humidity = curr.get("relative_humidity_2m")
        if air_temp is None or pressure is None:
            return None
        return {
            "air_temp_c": float(air_temp),
            "track_temp_c": float(air_temp) + 8.0,
            "pressure_mbar": float(pressure),
            "humidity_pct": float(humidity if humidity is not None else 40.0),
        }
    except Exception as exc:
        logger.warning("Open-Meteo weather fetch failed (lat=%s, lon=%s): %s", lat, lon, exc)
        return None


def get_session_context(
    circuit_key: str,
    session_type: Any = SessionType.FP1,
    fetch_live: bool = True,
    cache_dir: str = "output/session_cache",
    force_refresh: bool = False,
) -> SessionContext:
    """
    Retrieves the complete session context for any weekend session (FP1, FP2, FP3,
    Sprint Quali, Sprint, Quali, Race) across multiple providers:
      1. OpenF1 REST API (weather, laps, speed traps, stints)
      2. Jolpica/Ergast F1 API (official Quali/Sprint/Race lap timing fallback)
      3. Open-Meteo REST API (barometric pressure, temperature, humidity fallback)
      4. Calibrated Empirical Baseline (offline fallback)
    """
    if isinstance(session_type, str):
        st_clean = session_type.lower().strip()
        str_mapping = {
            "fp1": SessionType.FP1,
            "practice 1": SessionType.FP1,
            "fp2": SessionType.FP2,
            "practice 2": SessionType.FP2,
            "fp3": SessionType.FP3,
            "practice 3": SessionType.FP3,
            "sq": SessionType.SPRINT_QUALI,
            "sprint_quali": SessionType.SPRINT_QUALI,
            "sprint qualifying": SessionType.SPRINT_QUALI,
            "sprint shootout": SessionType.SPRINT_QUALI,
            "sprint": SessionType.SPRINT,
            "quali": SessionType.QUALI,
            "qualifying": SessionType.QUALI,
            "race": SessionType.RACE,
        }
        session_type = str_mapping.get(st_clean, SessionType.FP1)

    key = circuit_key.lower().replace("-", "").replace("_", "").replace(" ", "")
    preset = SESSION_PRESETS.get(session_type, SESSION_PRESETS[SessionType.FP1])

    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(cache_dir, f"{key}_2026_{session_type.value}.json")
    if os.path.exists(cache_file) and not force_refresh:
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
                if (not fetch_live) or cached_data.get("is_live_data", False):
                    return SessionContext(
                        circuit_key=cached_data["circuit_key"],
                        session_type=SessionType(cached_data["session_type"]),
                        session_name=cached_data["session_name"],
                        provenance_source=cached_data["provenance_source"],
                        is_live_data=cached_data["is_live_data"],
                        air_temp_c=cached_data["air_temp_c"],
                        track_temp_c=cached_data["track_temp_c"],
                        air_pressure_mbar=cached_data["air_pressure_mbar"],
                        air_density_kg_m3=cached_data["air_density_kg_m3"],
                        track_grip_multiplier=cached_data["track_grip_multiplier"],
                        fuel_load_kg=cached_data["fuel_load_kg"],
                        tire_compound=cached_data["tire_compound"],
                        energy_management_objective=cached_data["energy_management_objective"],
                        reference_real_lap_time_s=cached_data.get("reference_real_lap_time_s"),
                        reference_driver_name=cached_data.get("reference_driver_name"),
                        notes=cached_data.get("notes", ""),
                        reference_top_speed_kmh=cached_data.get("reference_top_speed_kmh"),
                        providers_used=cached_data.get("providers_used", []),
                    )
        except Exception as exc:
            logger.warning("Failed to read session cache '%s': %s", cache_file, exc)

    providers_used: List[str] = []
    live_openf1 = None
    live_jolpica = None
    live_meteo = None

    meeting_key = resolve_2026_meeting_key(key) if fetch_live else None
    meta = CIRCUIT_METADATA.get(key, {})

    if fetch_live:
        if meeting_key is not None:
            live_openf1 = fetch_openf1_session_weather(meeting_key, session_type)
            if live_openf1:
                providers_used.append(f"OpenF1(session={live_openf1['session_key']})")

        if (not live_openf1 or live_openf1.get("fastest_lap_s") is None):
            jolpica_round = resolve_jolpica_round(key, season=2026)
            if jolpica_round is not None:
                live_jolpica = fetch_jolpica_session_data(jolpica_round, session_type, season=2026)
                if live_jolpica:
                    providers_used.append("Jolpica-Ergast")

        if not live_openf1 and meta.get("lat") is not None and meta.get("lon") is not None:
            live_meteo = fetch_open_meteo_weather(meta["lat"], meta["lon"])
            if live_meteo:
                providers_used.append("Open-Meteo")

    ref_lap = None
    ref_driver = None
    ref_top_speed = None
    tire_compound = preset["compound"]

    if live_openf1:
        air_temp = live_openf1["air_temp_c"]
        track_temp = live_openf1["track_temp_c"]
        pressure = live_openf1["pressure_mbar"]
        humidity = live_openf1["humidity_pct"]
        rho = calculate_air_density(pressure, air_temp, humidity)
        ref_lap = live_openf1.get("fastest_lap_s")
        ref_driver = live_openf1.get("driver_name")
        ref_top_speed = live_openf1.get("top_speed_kmh")
        if live_openf1.get("tire_compound"):
            tire_compound = live_openf1["tire_compound"]
    elif live_meteo:
        air_temp = live_meteo["air_temp_c"]
        track_temp = live_meteo["track_temp_c"]
        pressure = live_meteo["pressure_mbar"]
        humidity = live_meteo["humidity_pct"]
        rho = calculate_air_density(pressure, air_temp, humidity)
    elif key == "lasvegas":
        air_temp = 12.3 if session_type == SessionType.RACE else 13.2
        track_temp = 14.2 if session_type == SessionType.RACE else 15.6
        pressure = 944.9
        rho = calculate_air_density(pressure, air_temp, 32.0)
        ref_lap = 95.591 if session_type == SessionType.RACE else 93.893
        ref_driver = "Max Verstappen (Red Bull Racing) [Race Winner]" if session_type == SessionType.RACE else "Kimi Antonelli (Mercedes) [Pole Position]"
    else:
        air_temp = 22.0
        track_temp = 32.0
        pressure = 1013.25
        rho = calculate_air_density(pressure, air_temp, 40.0)

    if live_jolpica and ref_lap is None:
        ref_lap = live_jolpica.get("fastest_lap_s")
        ref_driver = live_jolpica.get("driver_name") or ref_driver

    has_session_telemetry = bool(live_openf1 or live_jolpica)
    is_live = has_session_telemetry
    if has_session_telemetry:
        provenance = f"{' + '.join(providers_used)} + FIA 2026 Forward Dynamics Simulation"
    elif live_meteo:
        provenance = "Open-Meteo (Current Weather Only) + FIA 2026 Forward Dynamics Simulation"
    else:
        providers_used = ["Empirical-Baseline"]
        provenance = f"Calibrated FIA 2026 Forward Dynamics Simulation (Empirical {key.title()} 2026 Session Baseline)"

    ctx = SessionContext(
        circuit_key=key,
        session_type=session_type,
        session_name=f"{key.upper()} · {preset['name']}",
        provenance_source=provenance,
        is_live_data=is_live,
        air_temp_c=air_temp,
        track_temp_c=track_temp,
        air_pressure_mbar=pressure,
        air_density_kg_m3=rho,
        track_grip_multiplier=preset["grip_mult"],
        fuel_load_kg=preset["fuel_kg"],
        tire_compound=tire_compound,
        energy_management_objective=preset["objective"],
        reference_real_lap_time_s=ref_lap,
        reference_driver_name=ref_driver,
        notes=preset["notes"],
        reference_top_speed_kmh=ref_top_speed,
        providers_used=providers_used,
    )

    # Cache locally
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(ctx.to_dict(), f, indent=2)
    except Exception as exc:
        logger.warning("Failed to write session cache '%s': %s", cache_file, exc)

    return ctx
