"""
Lap-Level Quality Auditing & Cleaning for OpenF1 / Race Telemetry.

Nothing is dropped: every lap receives an explicit ``exclude_reason`` ("ok" if usable)
so calibration and degradation fits can be audited without silent filtering.

TrackStatus codes (string of every status seen during a lap):
    1 = clear/green, 2 = yellow, 4 = safety car, 5 = red flag,
    6 = VSC deployed, 7 = VSC ending
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

DRY_COMPOUNDS = {"SOFT", "MEDIUM", "HARD"}
RACE_KEYS = ["Year", "Round"]
STINT_KEYS = ["Year", "Round", "Driver", "Stint"]


def flag_laps(
    df: pd.DataFrame,
    slow_threshold: float = 1.07,
    slow_reference: str = "median",
) -> pd.DataFrame:
    """
    Annotate laps with status flags, stint features, and an explicit exclusion reason.

    Uses the race median by default for the slow-lap threshold (``slow_threshold``)
    so cruising races (e.g., Monaco) do not falsely flag half the field against a
    single outlier hot lap.
    """
    if slow_reference not in ("median", "best"):
        raise ValueError("slow_reference must be 'median' or 'best'")

    df = df.copy()
    status = df["TrackStatus"].fillna("").astype(str)
    df["is_sc"] = status.str.contains("4")
    df["is_vsc"] = status.str.contains("[67]", regex=True)
    df["is_red"] = status.str.contains("5")
    # Anything other than pure green ("1") or empty status is treated as non-green.
    df["non_green"] = ~status.apply(lambda s: s != "" and set(s) <= {"1"})

    if "Deleted" in df:
        deleted = df["Deleted"].fillna(False).astype(bool)
    else:
        deleted = pd.Series(False, index=df.index)

    compound = df["Compound"].fillna("UNKNOWN").astype(str).str.upper()

    if "TyreLife" in df:
        tyre_life_na = df["TyreLife"].isna()
    else:
        tyre_life_na = pd.Series(False, index=df.index)

    conditions = [
        df["LapTimeS"].isna(),
        df["LapNumber"] == 1,
        df["InLap"].fillna(False).astype(bool),
        df["OutLap"].fillna(False).astype(bool),
        ~compound.isin(DRY_COMPOUNDS),
        tyre_life_na,
        df["non_green"],
        deleted,
    ]
    reasons = [
        "missing_time",
        "lap_one",
        "in_lap",
        "out_lap",
        "non_dry_compound",
        "missing_tyre_life",
        "non_green",
        "deleted",
    ]
    df["exclude_reason"] = np.select(conditions, reasons, default="ok")

    agg = "median" if slow_reference == "median" else "min"
    ok_laps = df[df["exclude_reason"] == "ok"]
    if not ok_laps.empty:
        ref = ok_laps.groupby(RACE_KEYS)["LapTimeS"].agg(agg).rename("slow_ref")
        df = df.join(ref, on=RACE_KEYS)
        slow = (df["exclude_reason"] == "ok") & (df["LapTimeS"] > slow_threshold * df["slow_ref"])
        df.loc[slow, "exclude_reason"] = "slow"
    else:
        df["slow_ref"] = np.nan

    if "TotalLaps" in df:
        df["LapsRemaining"] = df["TotalLaps"] - df["LapNumber"]
    if "TyreLife" in df and "Stint" in df:
        df["StintStartAge"] = df.groupby(STINT_KEYS)["TyreLife"].transform("min") - 1
    df["is_clean"] = df["exclude_reason"] == "ok"
    return df


def exclusion_summary(df: pd.DataFrame) -> pd.Series:
    """Return normalized share of laps per ``exclude_reason``."""
    return df["exclude_reason"].value_counts(normalize=True).round(4)


def _rc_message_to_status_code(msg: Dict[str, Any]) -> Optional[str]:
    """Map an OpenF1 race_control message dict to a TrackStatus code."""
    flag = str(msg.get("flag") or "").upper()
    cat = str(msg.get("category") or "").upper()
    text = str(msg.get("message") or "").upper()

    if "RED" in flag or "RED FLAG" in text:
        return "5"
    if cat == "SAFETYCAR" or "SAFETY CAR" in text:
        if "VIRTUAL" in text or "VSC" in text:
            return "7" if "ENDING" in text else "6"
        return "4"
    if "YELLOW" in flag or "DOUBLE YELLOW" in flag:
        return "2"
    if "GREEN" in flag or "CLEAR" in flag:
        return "1"
    return None


def build_openf1_lap_table(
    laps_json: List[Dict[str, Any]],
    stints_json: Optional[List[Dict[str, Any]]] = None,
    race_control_json: Optional[List[Dict[str, Any]]] = None,
    year: int = 2026,
    round_num: int = 1,
    location: str = "",
) -> pd.DataFrame:
    """
    Convert raw OpenF1 ``/v1/laps``, ``/v1/stints``, and ``/v1/race_control`` JSON
    payloads into the standardized DataFrame consumed by ``flag_laps``.
    """
    if not laps_json:
        return pd.DataFrame(
            columns=[
                "Year", "Round", "Location", "Driver", "LapNumber", "TotalLaps",
                "LapTimeS", "InLap", "OutLap", "Compound", "Stint", "TyreLife",
                "TrackStatus", "Deleted",
            ]
        )

    df = pd.DataFrame(laps_json)
    out = pd.DataFrame()
    out["Year"] = year
    out["Round"] = round_num
    out["Location"] = location
    out["Driver"] = df["driver_number"].astype(int).astype(str)
    out["LapNumber"] = pd.to_numeric(df["lap_number"], errors="coerce").astype("Int64")
    total_laps = int(out["LapNumber"].max()) if out["LapNumber"].notna().any() else 0
    out["TotalLaps"] = total_laps
    out["LapTimeS"] = pd.to_numeric(df.get("lap_duration"), errors="coerce")
    out["OutLap"] = df.get("is_pit_out_lap", False).fillna(False).astype(bool)

    # Infer InLap when the driver's next lap is an OutLap (or pit_duration is recorded)
    out = out.sort_values(["Driver", "LapNumber"]).reset_index(drop=True)
    next_out = out.groupby("Driver")["OutLap"].shift(-1, fill_value=False)
    out["InLap"] = next_out.astype(bool)
    out["Deleted"] = False

    # Attach stint compound and tyre age
    out["Compound"] = "UNKNOWN"
    out["Stint"] = 1
    out["TyreLife"] = np.nan

    if stints_json:
        stint_lookup: Dict[str, List[Dict[str, Any]]] = {}
        for st in stints_json:
            drv = str(int(st["driver_number"]))
            stint_lookup.setdefault(drv, []).append(st)

        for idx, row in out.iterrows():
            drv = row["Driver"]
            lap_no = row["LapNumber"]
            if pd.isna(lap_no):
                continue
            for st in stint_lookup.get(drv, []):
                s_start = st.get("lap_start")
                s_end = st.get("lap_end")
                if s_start is not None and s_end is not None and s_start <= lap_no <= s_end:
                    out.at[idx, "Stint"] = int(st.get("stint_number", 1))
                    comp = st.get("compound")
                    if comp:
                        out.at[idx, "Compound"] = str(comp).upper()
                    age_start = st.get("tyre_age_at_start")
                    if age_start is not None:
                        out.at[idx, "TyreLife"] = float(age_start) + float(lap_no - s_start) + 1.0
                    break
    else:
        # Fallback: assume lap number equals tyre life on a single dry stint if unknown
        out["TyreLife"] = out["LapNumber"].astype(float)

    # Rebuild TrackStatus per lap from race_control messages when available
    if race_control_json:
        lap_statuses: Dict[int, str] = {}
        current_code = "1"
        sorted_rc = sorted(
            [m for m in race_control_json if m.get("lap_number") is not None],
            key=lambda m: (int(m["lap_number"]), str(m.get("date", ""))),
        )
        rc_by_lap: Dict[int, List[str]] = {}
        for m in sorted_rc:
            code = _rc_message_to_status_code(m)
            if code:
                rc_by_lap.setdefault(int(m["lap_number"]), []).append(code)

        for lap_no in range(1, total_laps + 1):
            codes = rc_by_lap.get(lap_no, [])
            if not codes:
                lap_statuses[lap_no] = current_code
            else:
                # Track all status codes seen during this lap, updating active state
                seen = [current_code] + codes if current_code != "1" else codes
                # Deduplicate preserving order
                uniq = "".join(dict.fromkeys(seen))
                lap_statuses[lap_no] = uniq
                current_code = codes[-1]
        out["TrackStatus"] = out["LapNumber"].map(lambda l: lap_statuses.get(int(l), "1") if pd.notna(l) else "")
    else:
        out["TrackStatus"] = "1"

    return out
