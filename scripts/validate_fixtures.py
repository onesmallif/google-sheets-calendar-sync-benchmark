#!/usr/bin/env python3
"""Deterministic zero-dependency validator for all 8 Google Sheets <-> Calendar benchmark fixtures."""

import csv
import pathlib
import sys

SCENARIOS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scenarios"

EXPECTED_FILES = [
    "01_row_sort_dedup.csv",
    "02_formula_writeback_preservation.csv",
    "03_1sheet_to_50_calendars_routing.csv",
    "04_2d_staff_plus_room_collision.csv",
    "05_dst_fold_berlin_ny_tz.csv",
    "06_silent_sendupdates_none_email_col.csv",
    "07_recurring_rrule_and_exdate.csv",
    "08_24h_undo_recovery.csv",
]


def load_csv(name: str):
    path = SCENARIOS_DIR / name
    assert path.exists(), f"Missing fixture: {path}"
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 3, f"{name} must contain at least 3 test rows"
    return rows


def main() -> int:
    # 01: row sort & dedup
    r1 = load_csv(EXPECTED_FILES[0])
    assert {"Title", "Start Date", "Start Time", "End Time"}.issubset(r1[0].keys())

    # 02: formula cells present
    r2 = load_csv(EXPECTED_FILES[1])
    assert all(row["End Time"].startswith("=C") for row in r2), "02 must contain formula End Time cells"
    assert all(row["Total_Shifts_Formula"].startswith("=COUNTA") for row in r2)

    # 03: multi-calendar routing has >= 4 distinct target calendars
    r3 = load_csv(EXPECTED_FILES[2])
    assert len({row["Calendar"] for row in r3}) >= 4, "03 must span >= 4 target calendars"

    # 04: 2D collision contains both same-room overlap and same-calendar overlap
    r4 = load_csv(EXPECTED_FILES[3])
    markers = {row["Expected_Collision"] for row in r4}
    assert "INTENTIONAL_ROOM_COLLISION_WITH_ROW_2" in markers
    assert "INTENTIONAL_CALENDAR_BUSY_COLLISION_WITH_ROW_2" in markers

    # 05: DST + IANA + Windows alias
    r5 = load_csv(EXPECTED_FILES[4])
    tzs = {row["Time Zone"] for row in r5}
    assert {"Europe/Berlin", "America/New_York", "Eastern Standard Time"}.issubset(tzs)

    # 06: unmapped email column uses RFC 2606 .invalid addresses (zero real PII)
    r6 = load_csv(EXPECTED_FILES[5])
    assert all(row["Client_Email_Unmapped"].endswith("@example.invalid") for row in r6)

    # 07: recurring rules cover natural language + RFC 5545 RRULE
    r7 = load_csv(EXPECTED_FILES[6])
    repeats = [row["Repeat"] for row in r7]
    assert any(r.startswith("RRULE:FREQ=WEEKLY") for r in repeats)
    assert any("Weekly x" in r for r in repeats)

    # 08: undo + draft gating
    r8 = load_csv(EXPECTED_FILES[7])
    pubs = {row["Published"] for row in r8}
    assert {"TRUE", "FALSE"}.issubset(pubs)

    print(f"OK: {len(EXPECTED_FILES)}/{len(EXPECTED_FILES)} benchmark fixtures validated cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
