#!/usr/bin/env python3
"""Negative mutation self-tests proving scripts/validate_fixtures.py catches broken fixtures (including under python3 -O)."""

from __future__ import annotations

import io
import pathlib
import subprocess
import sys
from unittest.mock import patch

import validate_fixtures as vf


def run_mutation(target_filename: str, mutate_fn) -> list[str]:
    orig_open = pathlib.Path.open
    target_path = vf.SCENARIOS_DIR / target_filename
    mutated_text = mutate_fn(target_path.read_text(encoding="utf-8"))

    def fake_open(self: pathlib.Path, *args, **kwargs):
        if self.resolve() == target_path.resolve():
            return io.StringIO(mutated_text)
        return orig_open(self, *args, **kwargs)

    with patch.object(pathlib.Path, "open", fake_open):
        return vf.validate_all()


def main() -> int:
    # Baseline must pass cleanly
    base_errors = vf.validate_all()
    if base_errors:
        print("FAIL: baseline fixtures failed:", base_errors, file=sys.stderr)
        return 1

    # Verify -O mode passes on valid fixtures
    proc = subprocess.run([sys.executable, "-O", str(pathlib.Path(__file__).parent / "validate_fixtures.py")], capture_output=True, text=True)
    if proc.returncode != 0:
        print("FAIL: python3 -O baseline run failed:", proc.stderr, file=sys.stderr)
        return 1

    mutations = [
        ("01_impossible_date", "01_row_sort_dedup.csv", lambda t: t.replace("2026-12-21", "2026-02-31", 1)),
        ("02_broken_formula", "02_formula_writeback_preservation.csv", lambda t: t.replace("=C2+TIME(1,0,0)", "=C(", 1)),
        ("03_too_few_calendars", "03_1sheet_to_50_calendars_routing.csv", lambda t: "\n".join(t.splitlines()[:5]) + "\n"),
        ("04_remove_room_overlap", "04_2d_staff_plus_room_collision.csv", lambda t: t.replace("09:30,10:30", "11:30,12:30", 1)),
        ("05_wrong_utc_oracle", "05_dst_fold_berlin_ny_tz.csv", lambda t: t.replace("2026-10-25T00:30:00Z", "2026-10-25T01:30:00Z", 1)),
        ("06_invalid_email", "06_silent_sendupdates_none_email_col.csv", lambda t: t.replace("sink+row1@example.com", "@example.com", 1)),
        ("07_unquoted_byday_csv_break", "07_recurring_rrule_and_exdate.csv", lambda t: t.replace('"RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;UNTIL=20270115T235959Z"', "RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;UNTIL=20270115T235959Z", 1)),
        ("07_zero_count_rrule", "07_recurring_rrule_and_exdate.csv", lambda t: t.replace("COUNT=10", "COUNT=0", 1)),
        ("08_empty_test_action", "08_24h_undo_recovery.csv", lambda t: t.replace("Keep untouched", "", 1)),
    ]

    failed = []
    for name, fname, fn in mutations:
        errs = run_mutation(fname, fn)
        if not errs:
            failed.append(name)
        else:
            print(f"  [CAUGHT] {name}: {errs[0]}")

    if failed:
        print(f"FAIL: mutations NOT caught: {failed}", file=sys.stderr)
        return 1

    print(f"OK: All {len(mutations)}/{len(mutations)} negative mutations caught + python3 -O verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
