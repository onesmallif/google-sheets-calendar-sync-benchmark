#!/usr/bin/env python3
"""Generate a deterministic 50-calendar (100-row) stress-test CSV for Scenario 03."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib


def generate(out_path: pathlib.Path, calendars: int = 50, rows_per_calendar: int = 2) -> None:
    start_day = dt.date(2026, 12, 21)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Stable_Test_ID", "Title", "Start Date", "Start Time", "End Time", "Calendar", "Room", "Notes"])
        seq = 1
        for cal_idx in range(1, calendars + 1):
            cal_name = f"Bench-Cal-{cal_idx:02d}"
            room_name = f"Room-{100 + ((cal_idx - 1) % 25)}"
            for r in range(rows_per_calendar):
                day = start_day + dt.timedelta(days=r + ((cal_idx - 1) // 10))
                hour = 8 + ((cal_idx + r) % 9)
                writer.writerow([
                    f"S50-{seq:03d}",
                    f"Session {seq:03d} - {cal_name}",
                    day.isoformat(),
                    f"{hour:02d}:00",
                    f"{hour + 1:02d}:00",
                    cal_name,
                    room_name,
                    f"Stress test row for {cal_name}",
                ])
                seq += 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--calendars", type=int, default=50)
    parser.add_argument("--rows-per-calendar", type=int, default=2)
    args = parser.parse_args()
    generate(args.out, args.calendars, args.rows_per_calendar)
    print(f"Generated {args.calendars * args.rows_per_calendar} rows across {args.calendars} calendars at {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
