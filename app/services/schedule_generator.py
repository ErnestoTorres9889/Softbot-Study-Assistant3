"""
schedule_generator.py
Rule-based study-time suggestion engine.
No AI used — pure interval math.

Logic:
  - Study window is fixed: 06:00 to 22:00 (6 AM to 10 PM), a reasonable waking-hours range.
  - For each day of the week that has at least one busy slot recorded:
      1. Sort that day's busy slots by start time.
      2. Walk through the study window, subtracting busy slots, to find free gaps.
      3. Keep only gaps long enough to fit the requested session length.
      4. If any qualifying gaps exist, pick one at random and pick a random
         valid start time inside it (so the suggestion isn't always glued to
         the edge of a gap).
  - Days with no busy slots recorded are skipped (we don't know their
    availability, so we don't guess).
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

STUDY_WINDOW_START = "06:00"
STUDY_WINDOW_END   = "22:00"


def _to_minutes(hhmm: str) -> int:
    """Convert 'HH:MM' to minutes since midnight."""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _to_hhmm(minutes: int) -> str:
    """Convert minutes since midnight back to 'HH:MM'."""
    h = (minutes // 60) % 24
    m = minutes % 60
    return f"{h:02d}:{m:02d}"


def _to_12h(hhmm: str) -> str:
    """Convert 'HH:MM' (24h) to readable 12h format, e.g. '14:30' -> '2:30 PM'."""
    dt = datetime.strptime(hhmm, "%H:%M")
    return dt.strftime("%I:%M %p").lstrip("0")


def _find_free_gaps(busy_ranges: List[Tuple[int, int]], window_start: int, window_end: int) -> List[Tuple[int, int]]:
    """
    Given busy ranges (in minutes, possibly overlapping/unsorted) and a study window,
    return a list of free (start, end) gaps within that window.
    """
    if not busy_ranges:
        return [(window_start, window_end)]

    # Sort and merge overlapping busy ranges
    sorted_busy = sorted(busy_ranges)
    merged = [sorted_busy[0]]
    for start, end in sorted_busy[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))

    # Walk the window, subtracting merged busy ranges
    gaps = []
    cursor = window_start
    for b_start, b_end in merged:
        # Clip busy range to window
        b_start = max(b_start, window_start)
        b_end   = min(b_end, window_end)
        if b_start >= b_end:
            continue
        if cursor < b_start:
            gaps.append((cursor, b_start))
        cursor = max(cursor, b_end)

    if cursor < window_end:
        gaps.append((cursor, window_end))

    return gaps


def _round_to_nearest_5(minutes: int, gap_start: int, gap_end: int, session_length: int) -> int:
    """
    Round a minute value to the nearest 5-minute mark (e.g. :00, :05, :10...),
    while staying inside [gap_start, gap_end - session_length] so the
    resulting session still fits inside the free gap.
    """
    rounded = round(minutes / 5) * 5

    latest_valid_start = gap_end - session_length

    # Clamp so rounding never pushes the suggestion out of the usable gap
    if rounded < gap_start:
        rounded = gap_start if gap_start % 5 == 0 else gap_start + (5 - gap_start % 5)
    if rounded > latest_valid_start:
        rounded = latest_valid_start - (latest_valid_start % 5)
        if rounded < gap_start:
            rounded = gap_start  # gap too tight to round cleanly — fall back to exact start

    return rounded


def generate_suggestions(
    busy_slots: List[Dict],
    session_length_minutes: int,
) -> List[Dict]:
    """
    Generate one suggested study slot per day that has reported busy times.

    Args:
        busy_slots: list of dicts with keys: day, start_time, end_time
        session_length_minutes: desired study session length

    Returns:
        list of dicts: { day, suggested_start, suggested_end, suggested_start_12h, suggested_end_12h }
        One entry per day that has at least one qualifying free gap.
        Days with busy slots but NO gap big enough are included with
        suggestion=None so the frontend can show "No suitable time found".

    Note: suggested start times are rounded to the nearest 5-minute mark
    (e.g. 9:05, 9:10, 9:15) instead of arbitrary minutes like 9:07 — this
    reads much more naturally as a study time suggestion.
    """
    window_start = _to_minutes(STUDY_WINDOW_START)
    window_end   = _to_minutes(STUDY_WINDOW_END)

    # Group busy slots by day
    by_day: Dict[str, List[Tuple[int, int]]] = {}
    for slot in busy_slots:
        day = slot["day"]
        start = _to_minutes(slot["start_time"])
        end   = _to_minutes(slot["end_time"])
        by_day.setdefault(day, []).append((start, end))

    results = []

    for day in DAY_ORDER:
        if day not in by_day:
            continue  # no reported busy data for this day — skip, don't guess

        gaps = _find_free_gaps(by_day[day], window_start, window_end)

        # Keep only gaps big enough for the session
        usable_gaps = [(s, e) for (s, e) in gaps if (e - s) >= session_length_minutes]

        if not usable_gaps:
            results.append({
                "day": day,
                "suggested_start": None,
                "suggested_end": None,
                "suggested_start_12h": None,
                "suggested_end_12h": None,
                "has_suggestion": False,
            })
            continue

        # Pick a random gap, then a random valid start time within it,
        # then round that start time to the nearest 5-minute mark.
        gap_start, gap_end = random.choice(usable_gaps)
        latest_start = gap_end - session_length_minutes
        raw_start = random.randint(gap_start, latest_start)
        suggested_start = _round_to_nearest_5(raw_start, gap_start, gap_end, session_length_minutes)
        suggested_end = suggested_start + session_length_minutes

        results.append({
            "day": day,
            "suggested_start": _to_hhmm(suggested_start),
            "suggested_end": _to_hhmm(suggested_end),
            "suggested_start_12h": _to_12h(_to_hhmm(suggested_start)),
            "suggested_end_12h": _to_12h(_to_hhmm(suggested_end)),
            "has_suggestion": True,
        })

    return results