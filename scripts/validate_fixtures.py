#!/usr/bin/env python3
"""Strict, zero-dependency, -O-safe validator for all 8 benchmark fixtures (plus pre-existing busy seed)."""

from __future__ import annotations

import csv
import datetime as dt
import pathlib
import re
import sys
from typing import Dict, List, Tuple

SCENARIOS_DIR = pathlib.Path(__file__).resolve().parent.parent / "scenarios"

VALID_BYDAY = {"MO", "TU", "WE", "TH", "FR", "SA", "SU"}
VALID_FREQ = {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
FORMULA_TIME_RE = re.compile(r"^=C\d+\+TIME\(\d+,\d+,\d+\)$")
FORMULA_TEXT_RE = re.compile(r'^=TEXT\(D\d+-C\d+,"h:mm"\)$')
FORMULA_COUNTIF_RE = re.compile(r'^=COUNTIF\(A\$2:A\$5,"\*Lesson\*"\)$')
FORMULA_COUNTA_RE = re.compile(r"^=COUNTA\(A\$2:A\$5\)$")
HHMM_RE = re.compile(r"^(\d{2}):(\d{2})$")
HHMM_OFFSET_RE = re.compile(r"^(\d{2}):(\d{2})([+-])(\d{2}):(\d{2})$")
UTC_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def load_strict_csv(filename: str, expected_headers: List[str], errors: List[str]) -> List[Dict[str, str]]:
    path = SCENARIOS_DIR / filename
    if not path.exists():
        errors.append(f"{filename}: file missing")
        return []
    rows: List[Dict[str, str]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, restkey="__EXTRA__", restval=None)
        if reader.fieldnames != expected_headers:
            errors.append(f"{filename}: header mismatch; got {reader.fieldnames}, expected {expected_headers}")
            return []
        for idx, row in enumerate(reader, start=2):
            if "__EXTRA__" in row:
                errors.append(f"{filename}:{idx}: surplus CSV columns detected: {row['__EXTRA__']}")
                continue
            missing_cols = [k for k, v in row.items() if v is None]
            if missing_cols:
                errors.append(f"{filename}:{idx}: truncated row missing columns: {missing_cols}")
                continue
            rows.append(row)
    return rows


def parse_iso_date(val: str, ctx: str, errors: List[str]) -> dt.date | None:
    try:
        return dt.datetime.strptime(val, "%Y-%m-%d").date()
    except ValueError:
        errors.append(f"{ctx}: invalid YYYY-MM-DD date {val!r}")
        return None


def parse_eu_date(val: str, ctx: str, errors: List[str]) -> dt.date | None:
    try:
        return dt.datetime.strptime(val, "%d/%m/%Y").date()
    except ValueError:
        errors.append(f"{ctx}: invalid DD/MM/YYYY date {val!r}")
        return None


def parse_hhmm(val: str, ctx: str, errors: List[str]) -> int | None:
    m = HHMM_RE.match(val)
    if not m:
        errors.append(f"{ctx}: invalid HH:MM time {val!r}")
        return None
    h, mn = int(m.group(1)), int(m.group(2))
    if not (0 <= h <= 23 and 0 <= mn <= 59):
        errors.append(f"{ctx}: out-of-range time {val!r}")
        return None
    return h * 60 + mn


def check_no_unexpected_formulas(filename: str, rows: List[Dict[str, str]], allowed_cols: set[str], errors: List[str]) -> None:
    for idx, row in enumerate(rows, start=2):
        for col, val in row.items():
            if col in allowed_cols:
                continue
            if val.startswith(("=", "+", "-", "@")):
                errors.append(f"{filename}:{idx}:{col}: unexpected formula/trigger prefix in non-formula column ({val!r})")


def validate_rrule(rrule: str, ctx: str, errors: List[str]) -> None:
    if not rrule.startswith("RRULE:"):
        errors.append(f"{ctx}: Repeat must start with 'RRULE:' (got {rrule!r})")
        return
    body = rrule[len("RRULE:"):]
    parts: Dict[str, str] = {}
    for token in body.split(";"):
        if "=" not in token:
            errors.append(f"{ctx}: malformed RRULE token {token!r}")
            return
        k, v = token.split("=", 1)
        if not k or not v or k in parts:
            errors.append(f"{ctx}: invalid or duplicate RRULE key {k!r}")
            return
        parts[k] = v
    if parts.get("FREQ") not in VALID_FREQ:
        errors.append(f"{ctx}: invalid FREQ {parts.get('FREQ')!r}")
    if "INTERVAL" in parts:
        if not parts["INTERVAL"].isdigit() or int(parts["INTERVAL"]) < 1:
            errors.append(f"{ctx}: INTERVAL must be integer >= 1")
    if "COUNT" in parts:
        if not parts["COUNT"].isdigit() or int(parts["COUNT"]) < 1:
            errors.append(f"{ctx}: COUNT must be integer >= 1")
    if "UNTIL" in parts:
        if not re.match(r"^\d{8}T\d{6}Z$", parts["UNTIL"]):
            errors.append(f"{ctx}: UNTIL must be UTC RFC 5545 format YYYYMMDDTHHMMSSZ")
    if "COUNT" in parts and "UNTIL" in parts:
        errors.append(f"{ctx}: RFC 5545 forbids both COUNT and UNTIL in the same RRULE")
    if "BYDAY" in parts:
        days = parts["BYDAY"].split(",")
        if not days or any(d not in VALID_BYDAY for d in days):
            errors.append(f"{ctx}: invalid BYDAY list {parts['BYDAY']!r}")


def validate_all() -> List[str]:
    errors: List[str] = []

    # 01: row sort & dedup
    f1 = "01_row_sort_dedup.csv"
    r1 = load_strict_csv(f1, ["Stable_Test_ID", "Title", "Owner", "Start Date", "Start Time", "End Time", "Location", "Notes"], errors)
    check_no_unexpected_formulas(f1, r1, set(), errors)
    if len(r1) < 4:
        errors.append(f"{f1}: expected >= 4 rows, got {len(r1)}")
    ids1 = [row["Stable_Test_ID"] for row in r1]
    if len(set(ids1)) != len(ids1) or any(not x.strip() for x in ids1):
        errors.append(f"{f1}: Stable_Test_ID values must be non-empty and unique")
    if len({row["Owner"] for row in r1 if row["Owner"].strip()}) < 3:
        errors.append(f"{f1}: expected >= 3 distinct Owners to test sorting")
    for idx, row in enumerate(r1, start=2):
        parse_iso_date(row["Start Date"], f"{f1}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f1}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f1}:{idx}", errors)
        if s is not None and e is not None and e <= s:
            errors.append(f"{f1}:{idx}: End Time must be after Start Time")

    # 02: formula preservation
    f2 = "02_formula_writeback_preservation.csv"
    r2 = load_strict_csv(f2, ["Title", "Start Date", "Start Time", "End Time", "Location", "Duration_Label", "Lesson_Count_Formula", "Total_Rows_Formula"], errors)
    check_no_unexpected_formulas(f2, r2, {"End Time", "Duration_Label", "Lesson_Count_Formula", "Total_Rows_Formula"}, errors)
    if len(r2) != 4:
        errors.append(f"{f2}: expected exactly 4 data rows matching A$2:A$5 formula bounds, got {len(r2)}")
    for idx, row in enumerate(r2, start=2):
        parse_iso_date(row["Start Date"], f"{f2}:{idx}", errors)
        parse_hhmm(row["Start Time"], f"{f2}:{idx}", errors)
        if not FORMULA_TIME_RE.match(row["End Time"]):
            errors.append(f"{f2}:{idx}: invalid End Time formula {row['End Time']!r}")
        if not FORMULA_TEXT_RE.match(row["Duration_Label"]):
            errors.append(f"{f2}:{idx}: invalid Duration_Label formula {row['Duration_Label']!r}")
        if not FORMULA_COUNTIF_RE.match(row["Lesson_Count_Formula"]):
            errors.append(f"{f2}:{idx}: invalid Lesson_Count_Formula {row['Lesson_Count_Formula']!r}")
        if not FORMULA_COUNTA_RE.match(row["Total_Rows_Formula"]):
            errors.append(f"{f2}:{idx}: invalid Total_Rows_Formula {row['Total_Rows_Formula']!r}")
        if not row["Location"].strip():
            errors.append(f"{f2}:{idx}: Location must be non-empty")

    # 03: multi-calendar routing (10 distinct calendars)
    f3 = "03_1sheet_to_50_calendars_routing.csv"
    r3 = load_strict_csv(f3, ["Stable_Test_ID", "Title", "Start Date", "Start Time", "End Time", "Calendar", "Room", "Notes"], errors)
    check_no_unexpected_formulas(f3, r3, set(), errors)
    cals3 = {row["Calendar"].strip() for row in r3 if row["Calendar"].strip()}
    if len(cals3) < 10:
        errors.append(f"{f3}: expected >= 10 distinct target calendars, got {len(cals3)}")
    for idx, row in enumerate(r3, start=2):
        parse_iso_date(row["Start Date"], f"{f3}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f3}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f3}:{idx}", errors)
        if s is not None and e is not None and e <= s:
            errors.append(f"{f3}:{idx}: End Time must be after Start Time")

    # 04: 2D collisions + pre-existing Calendar busy seed
    f4_seed = "04_preexisting_calendar_busy_seed.csv"
    r4_seed = load_strict_csv(f4_seed, ["Title", "Start Date", "Start Time", "End Time", "Calendar", "Notes"], errors)
    check_no_unexpected_formulas(f4_seed, r4_seed, set(), errors)
    seed_intervals: List[Tuple[str, dt.date, int, int]] = []
    for idx, row in enumerate(r4_seed, start=2):
        d = parse_iso_date(row["Start Date"], f"{f4_seed}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f4_seed}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f4_seed}:{idx}", errors)
        if d and s is not None and e is not None:
            if e <= s:
                errors.append(f"{f4_seed}:{idx}: End Time must be after Start Time")
            seed_intervals.append((row["Calendar"], d, s, e))
    if not seed_intervals:
        errors.append(f"{f4_seed}: must define at least 1 pre-existing Calendar busy seed event")

    f4 = "04_2d_staff_plus_room_collision.csv"
    r4 = load_strict_csv(f4, ["Title", "Start Date", "Start Time", "End Time", "Calendar", "Room", "Expected_Collision"], errors)
    check_no_unexpected_formulas(f4, r4, set(), errors)
    parsed4: List[Tuple[str, str, dt.date, int, int, str]] = []
    for idx, row in enumerate(r4, start=2):
        d = parse_iso_date(row["Start Date"], f"{f4}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f4}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f4}:{idx}", errors)
        if d and s is not None and e is not None:
            if e <= s:
                errors.append(f"{f4}:{idx}: End Time must be after Start Time")
            parsed4.append((row["Calendar"], row["Room"], d, s, e, row["Expected_Collision"]))

    def overlaps(a: Tuple[dt.date, int, int], b: Tuple[dt.date, int, int]) -> bool:
        return a[0] == b[0] and a[1] < b[2] and b[1] < a[2]

    has_cross_cal_room_overlap = False
    has_same_cal_overlap = False
    has_adjacent_non_overlap = False
    has_preexisting_busy_overlap = False
    for i, a in enumerate(parsed4):
        for j, b in enumerate(parsed4):
            if i >= j:
                continue
            if a[1] == b[1] and a[0] != b[0] and overlaps((a[2], a[3], a[4]), (b[2], b[3], b[4])):
                has_cross_cal_room_overlap = True
            if a[0] == b[0] and overlaps((a[2], a[3], a[4]), (b[2], b[3], b[4])):
                has_same_cal_overlap = True
            if a[1] == b[1] and a[2] == b[2] and (a[4] == b[3] or b[4] == a[3]):
                has_adjacent_non_overlap = True
        for s_cal, sd, ss, se in seed_intervals:
            if a[0] == s_cal and overlaps((a[2], a[3], a[4]), (sd, ss, se)):
                has_preexisting_busy_overlap = True
    if not has_cross_cal_room_overlap:
        errors.append(f"{f4}: mathematical verification found NO cross-calendar same-room overlap")
    if not has_same_cal_overlap:
        errors.append(f"{f4}: mathematical verification found NO same-calendar busy overlap")
    if not has_adjacent_non_overlap:
        errors.append(f"{f4}: mathematical verification found NO adjacent-boundary non-overlapping room pair")
    if not has_preexisting_busy_overlap:
        errors.append(f"{f4}: mathematical verification found NO overlap against {f4_seed}")

    # 05: DST folds (Berlin Oct 25 + NY Nov 1) with verified UTC conversion
    f5 = "05_dst_fold_berlin_ny_tz.csv"
    r5 = load_strict_csv(f5, ["Title", "Start Date", "Start Time", "End Time", "Time Zone", "Expected_UTC_Start", "Date_Format_Note"], errors)
    check_no_unexpected_formulas(f5, r5, set(), errors)
    berlin_offsets = set()
    ny_offsets = set()
    has_win_alias = False
    for idx, row in enumerate(r5, start=2):
        d = parse_eu_date(row["Start Date"], f"{f5}:{idx}", errors)
        ms = HHMM_OFFSET_RE.match(row["Start Time"])
        me = HHMM_OFFSET_RE.match(row["End Time"])
        if not ms or not me:
            errors.append(f"{f5}:{idx}: Start/End Time must include explicit UTC offset (HH:MM±HH:MM) to disambiguate DST folds")
            continue
        if not UTC_ISO_RE.match(row["Expected_UTC_Start"]):
            errors.append(f"{f5}:{idx}: Expected_UTC_Start must be YYYY-MM-DDTHH:MM:SSZ")
            continue
        if d:
            sign = 1 if ms.group(3) == "+" else -1
            tzinfo = dt.timezone(dt.timedelta(hours=sign * int(ms.group(4)), minutes=sign * int(ms.group(5))))
            local_start = dt.datetime(d.year, d.month, d.day, int(ms.group(1)), int(ms.group(2)), tzinfo=tzinfo)
            local_end = dt.datetime(d.year, d.month, d.day, int(me.group(1)), int(me.group(2)), tzinfo=tzinfo)
            if local_end <= local_start:
                errors.append(f"{f5}:{idx}: End Time must be after Start Time")
            computed_utc = local_start.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if computed_utc != row["Expected_UTC_Start"]:
                errors.append(f"{f5}:{idx}: computed UTC {computed_utc} != Expected_UTC_Start {row['Expected_UTC_Start']}")
            if row["Time Zone"] == "Europe/Berlin" and d == dt.date(2026, 10, 25):
                berlin_offsets.add(f"{ms.group(3)}{ms.group(4)}:{ms.group(5)}")
            if row["Time Zone"] == "America/New_York" and d == dt.date(2026, 11, 1):
                ny_offsets.add(f"{ms.group(3)}{ms.group(4)}:{ms.group(5)}")
            if row["Time Zone"] == "Eastern Standard Time":
                has_win_alias = True
    if berlin_offsets != {"+02:00", "+01:00"}:
        errors.append(f"{f5}: must cover both halves of Europe/Berlin 2026-10-25 DST fold (+02:00 and +01:00)")
    if ny_offsets != {"-04:00", "-05:00"}:
        errors.append(f"{f5}: must cover both halves of America/New_York 2026-11-01 DST fold (-04:00 and -05:00)")
    if not has_win_alias:
        errors.append(f"{f5}: must include Windows timezone alias 'Eastern Standard Time'")

    # 06: silent writes with unmapped email column
    f6 = "06_silent_sendupdates_none_email_col.csv"
    r6 = load_strict_csv(f6, ["Title", "Start Date", "Start Time", "End Time", "Room", "Client_Email_Unmapped", "Internal_Notes"], errors)
    check_no_unexpected_formulas(f6, r6, set(), errors)
    if len(r6) < 3:
        errors.append(f"{f6}: expected >= 3 rows")
    for idx, row in enumerate(r6, start=2):
        parse_iso_date(row["Start Date"], f"{f6}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f6}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f6}:{idx}", errors)
        if s is not None and e is not None and e <= s:
            errors.append(f"{f6}:{idx}: End Time must be after Start Time")
        if not EMAIL_RE.match(row["Client_Email_Unmapped"]):
            errors.append(f"{f6}:{idx}: invalid email syntax {row['Client_Email_Unmapped']!r}")

    # 07: RFC 5545 RRULE + EXDATE
    f7 = "07_recurring_rrule_and_exdate.csv"
    r7 = load_strict_csv(f7, ["Title", "Start Date", "Start Time", "End Time", "Time Zone", "Repeat", "EXDATE", "Meet", "Notes"], errors)
    check_no_unexpected_formulas(f7, r7, set(), errors)
    if len(r7) < 3:
        errors.append(f"{f7}: expected >= 3 rows")
    has_exdate = False
    has_byday_multi = False
    for idx, row in enumerate(r7, start=2):
        parse_iso_date(row["Start Date"], f"{f7}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f7}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f7}:{idx}", errors)
        if s is not None and e is not None and e <= s:
            errors.append(f"{f7}:{idx}: End Time must be after Start Time")
        validate_rrule(row["Repeat"], f"{f7}:{idx}", errors)
        if "BYDAY=" in row["Repeat"] and "," in row["Repeat"]:
            has_byday_multi = True
        if row["EXDATE"].strip():
            if not UTC_ISO_RE.match(row["EXDATE"]):
                errors.append(f"{f7}:{idx}: EXDATE must be YYYY-MM-DDTHH:MM:SSZ (got {row['EXDATE']!r})")
            else:
                has_exdate = True
        if row["Meet"] not in {"Yes", "No"}:
            errors.append(f"{f7}:{idx}: Meet must be 'Yes' or 'No'")
    if not has_exdate:
        errors.append(f"{f7}: must include at least 1 valid EXDATE exclusion")
    if not has_byday_multi:
        errors.append(f"{f7}: must include a quoted comma-separated BYDAY list")

    # 08: bulk delete + 24h undo + draft gating
    f8 = "08_24h_undo_recovery.csv"
    r8 = load_strict_csv(f8, ["Stable_Test_ID", "Title", "Start Date", "Start Time", "End Time", "Calendar", "Published", "Test_Action"], errors)
    check_no_unexpected_formulas(f8, r8, set(), errors)
    pub_true = sum(1 for row in r8 if row["Published"] == "TRUE")
    pub_false = sum(1 for row in r8 if row["Published"] == "FALSE")
    if pub_true < 10:
        errors.append(f"{f8}: expected >= 10 Published=TRUE rows to support genuine bulk-delete testing, got {pub_true}")
    if pub_false < 2:
        errors.append(f"{f8}: expected >= 2 Published=FALSE draft rows, got {pub_false}")
    for idx, row in enumerate(r8, start=2):
        parse_iso_date(row["Start Date"], f"{f8}:{idx}", errors)
        s = parse_hhmm(row["Start Time"], f"{f8}:{idx}", errors)
        e = parse_hhmm(row["End Time"], f"{f8}:{idx}", errors)
        if s is not None and e is not None and e <= s:
            errors.append(f"{f8}:{idx}: End Time must be after Start Time")
        if row["Published"] not in {"TRUE", "FALSE"}:
            errors.append(f"{f8}:{idx}: Published must be TRUE or FALSE")
        if not row["Test_Action"].strip():
            errors.append(f"{f8}:{idx}: Test_Action must be non-empty")

    return errors


def main() -> int:
    errors = validate_all()
    if errors:
        print(f"FAIL: {len(errors)} validation error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("OK: All 8 benchmark scenarios (+ pre-existing busy seed) passed strict validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
