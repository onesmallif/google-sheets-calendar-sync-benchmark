# Executable Evaluation Rubric & Evidence Protocol

To graduate any tool row in `README.md` from `VENDOR-DOCUMENTED` to `TESTED`, contributors must execute the exact setup, mutation, and oracle steps below and attach reproducible evidence under `results/<tool-slug>/<YYYY-MM-DD>/`.

---

## 1. Test Environment Prerequisites
- **Google Sheet**: Create a blank spreadsheet (`File → Settings → Locale`: `United States` for Scenarios 01–04, 06–08; `Germany` for Scenario 05; explicitly record both Locale and Spreadsheet Timezone in your run log). Import each CSV from `/scenarios/` starting at cell `A1` (`File → Import → Replace current sheet`, with formula evaluation enabled).
- **Test Calendars**:
  - Scenarios 01, 02, 05, 06, 07, 08: 1 dedicated secondary Google Calendar (`Bench-Primary`).
  - Scenario 03 (10-calendar fixture): 10 writable secondary calendars (`Bench-Cal-01` .. `Bench-Cal-10`), or 50 calendars when running `scripts/generate_50_calendar_stress.py`.
  - Scenario 04 (2D Collision): 4 writable secondary calendars (`Ms. Lin`, `Mr. Chen`, `Mr. Okafor`, plus pre-existing busy seed on `Ms. Lin`).
- **Notification Sink (Scenario 06)**: Replace `sink+rowN@example.com` with a real disposable or plus-addressed inbox you control (`yourtest+syncbench1@gmail.com`) so delivery/non-delivery can be observed directly alongside the Calendar API `events.get` JSON payload.

---

## 2. Exact Execution Protocol & Pass/Fail Oracles

1. **Scenario 01 (`01_row_sort_dedup.csv`)**:
   - Run 1: Sync all 4 rows; record returned Calendar `event.id` per `Stable_Test_ID` (`T01-1`..`T01-4`).
   - Mutate: Sort rows A→Z by `Owner`, insert a 5th row (`T01-5`) between rows 2 and 3, and rename `T01-4` title to `Weekly Retro (Updated)`.
   - Run 2: Re-sync. **PASS** iff Calendar has exactly 5 events, `T01-1..4` retain identical `event.id`s, and `T01-4` title updated in place.
2. **Scenario 02 (`02_formula_writeback_preservation.csv`)**:
   - Run 1: Sync Sheet → Calendar (4 events).
   - Mutate: In Google Calendar, edit `Location` on row 2 (`Piano Lesson - Maya`) to `Room 404` and append `(Confirmed)` to title.
   - Run 2: Run Two-Way / Calendar → Sheet writeback.
   - **PASS** iff Sheets API `spreadsheets.get?includeGridData=true` confirms `userEnteredValue.formulaValue` is unchanged on `End Time` (`=C2+TIME(1,0,0)`), `Duration_Label`, `Lesson_Count_Formula` (`=COUNTIF(...)`), and `Total_Rows_Formula` (`=COUNTA(...)`), AND `Start Date` remains numeric serial.
3. **Scenario 03 (`03_1sheet_to_50_calendars_routing.csv`)**:
   - Run 1: Map `Calendar` column across all 10 distinct target calendars; sync 12 rows.
   - Mutate: Change `Speech Therapy - Child A` (`T03-03`) from `Ms. Rivera` to `Dr. Lin`.
   - Run 2: Re-sync. **PASS** iff event exists on `Dr. Lin` and is removed from `Ms. Rivera` (`0` duplicates across all 10 calendars).
4. **Scenario 04 (`04_preexisting_calendar_busy_seed.csv` + `04_2d_staff_plus_room_collision.csv`)**:
   - Pre-seed: Manually create the event in `04_preexisting_calendar_busy_seed.csv` (`External Dental Hold`, `2026-12-22 14:00–15:00`) directly inside `Ms. Lin`'s Google Calendar (NOT in the Sheet).
   - Run 1: Run Pre-Sync Preview / Dry-Run on `04_2d_staff_plus_room_collision.csv`.
   - **PASS** iff the tool flags **all 3** conflicts before writing: (a) cross-calendar `Room 302` overlap (`09:00–10:00` vs `09:30–10:30`), (b) in-sheet same-calendar overlap (`Ms. Lin` `09:15–10:15`), and (c) pre-existing Calendar busy overlap (`Ms. Lin` `14:30–15:30` vs seeded `14:00–15:00`), while allowing the adjacent `10:30–11:30` `Room 302` slot with zero false positive.
5. **Scenario 05 (`05_dst_fold_berlin_ny_tz.csv`)**:
   - Run 1: Sync with `Europe/Berlin` Sheet locale & `DD/MM/YYYY` date order.
   - **PASS** iff every created Calendar event's UTC `start.dateTime` matches `Expected_UTC_Start` exactly (covering both halves of Europe/Berlin's `2026-10-25` fold, America/New_York's `2026-11-01` fold, and `Eastern Standard Time` → `America/New_York`).
6. **Scenario 06 (`06_silent_sendupdates_none_email_col.csv`)**:
   - Setup: Replace placeholder emails with your controlled test inbox, and leave `Client_Email_Unmapped` **unmapped**.
   - Run 1: Sync all 3 rows.
   - **PASS** iff `0` emails arrive at the test inbox AND Calendar API `events.get` returns no `attendees` field containing the unmapped address.
7. **Scenario 07 (`07_recurring_rrule_and_exdate.csv`)**:
   - Run 1: Sync all 3 recurring rows.
   - Mutate: In Google Calendar, reschedule instance #2 of `Biweekly Client Sync` forward by 1 hour; verify `EXDATE` (`2026-12-28`) is absent from `Weekly Staff Huddle`.
   - Run 2: Re-sync. **PASS** iff `RRULE` series stay native recurring events, `EXDATE` stays excluded, and the rescheduled single instance is preserved.
8. **Scenario 08 (`08_24h_undo_recovery.csv`)**:
   - Run 1: Sync with `Published` gate enabled (12 `TRUE` rows sync; 2 `FALSE` drafts excluded).
   - Mutate A (Bulk-Delete Gate): Delete 6 of the 12 published rows (50%) and run Preview/Sync. **PASS** if bulk-delete confirmation gate fires before deletion.
   - Mutate B (Undo + Concurrent Edit): Confirm deletion, manually edit 1 surviving event's title in Google Calendar, then trigger Undo. **PASS** if deleted events are restored and the concurrent manual edit is preserved (not silently overwritten).

---

## 3. Evidence Required to Mark `TESTED`
Each `results/<tool-slug>/<YYYY-MM-DD>/` PR must include:
1. `summary.json` recording exact tool version/commit, date, tester handle, and per-scenario `PASS / PARTIAL / FAIL / UNSUPPORTED`;
2. Anonymized Calendar API `events.list` + Sheets API `spreadsheets.get` JSON snapshots (before & after) OR uncut screen recording link.
