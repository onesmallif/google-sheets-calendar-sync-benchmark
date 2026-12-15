# Google Sheets ↔ Google Calendar Sync — Open Test Specification & Fixture Collection

> **Project Status**: `Spec v0.2` (Open Test Specification + Deterministic Fixtures + Vendor-Documented Baseline).  
> **Important Note on Results**: This repository currently publishes **reproducible test fixtures, an evaluation rubric, and a vendor-documented capability baseline** (all dated **2026-12-15**). Live end-to-end test execution artifacts per tool are marked `PENDING_EVIDENCE` until reproducible before/after recordings and API dumps are contributed under `results/`.
>
> **Maintainer Disclosure**: Maintained by [OneSmallIf Software LLC](https://onesmallif.com/) (YouTube: [@OneSmallIfSoftware](https://www.youtube.com/@OneSmallIfSoftware)), creators of [SyncFlow](https://syncflow.onesmallif.com/). Because we build one of the tools in this category, **every capability cell uses explicit evidence tags** (`VENDOR-DOCUMENTED`, `TESTED`, `UNKNOWN`, `UNSUPPORTED`) and third-party PRs with reproducible evidence are welcome to correct or add any tool.

---

## 1. Eight Reproducible Edge-Case Scenarios (`/scenarios`)

Every fixture is validated by [`scripts/validate_fixtures.py`](scripts/validate_fixtures.py) (explicit runtime checks, immune to `python3 -O`, verified against negative mutation tests in [`scripts/test_validator.py`](scripts/test_validator.py)).

| # | Fixture File(s) | Scenario Tested | Verification Oracle (See `docs/EVALUATION_RUBRIC.md`) |
|---|---|---|---|
| **01** | `scenarios/01_row_sort_dedup.csv` | Row sorting by `Owner` / `Start Date`, mid-sheet row insertion, and title rename on Run 2 | `0` duplicate events; each `Stable_Test_ID` maps 1:1 to its original Calendar Event ID |
| **02** | `scenarios/02_formula_writeback_preservation.csv` | Two-way Calendar → Sheet writeback when Sheet contains `=C2+TIME(...)`, `=TEXT(...)`, `=COUNTIF(...)`, and `=COUNTA(...)` | All formula cells remain formulas (`userEnteredValue.formulaValue` intact); unmodified date serials remain numeric |
| **03** | `scenarios/03_1sheet_to_50_calendars_routing.csv` (+ `scripts/generate_50_calendar_stress.py`) | Dynamic column routing from 1 master Sheet to 10 distinct calendars (and 50-calendar stress generator) + reassigning a row to another calendar | Row reassignment moves event cleanly from Calendar A to Calendar B with `0` orphaned copies |
| **04** | `scenarios/04_2d_staff_plus_room_collision.csv` + `scenarios/04_preexisting_calendar_busy_seed.csv` | Dual-dimension conflict check against **pre-existing** Calendar busy events AND cross-calendar Room overlaps (`Room 302`), plus adjacent boundary (`10:30`) | Flags both pre-existing busy overlap and cross-calendar `Room 302` overlap; allows adjacent `10:30` slot without false positive |
| **05** | `scenarios/05_dst_fold_berlin_ny_tz.csv` | Explicit UTC offsets on `Europe/Berlin` fall-back fold (`2026-10-25 02:30+02:00` vs `+01:00`), `America/New_York` fall-back fold (`2026-11-01 01:30-04:00` vs `-05:00`), and Windows alias (`Eastern Standard Time` → `America/New_York`) | Created UTC instants match `Expected_UTC_Start` column exactly (`0` 1-hour or 6-hour drift) |
| **06** | `scenarios/06_silent_sendupdates_none_email_col.csv` | Unmapped email column present in Sheet + Calendar API `sendUpdates` / `attendees` payload inspection | `0` emails delivered to substituted test inbox; `events.get` confirms unmapped address absent from `attendees` |
| **07** | `scenarios/07_recurring_rrule_and_exdate.csv` | Quoted RFC 5545 `RRULE` (`BYDAY=MO,TU,WE,TH,FR;UNTIL=...`, `INTERVAL=2;COUNT=6`) + explicit `EXDATE` exclusion + single rescheduled instance | Valid recurring series created; `EXDATE` instance skipped; rescheduled instance preserved across re-sync |
| **08** | `scenarios/08_24h_undo_recovery.csv` | 12 published rows + 2 unpublished drafts (`Published=FALSE`); mass deletion of 6/12 rows (50%) + Undo rollback + concurrent manual edit test | Drafts never sync; bulk delete triggers safety gate; Undo restores deleted events without overwriting concurrent manual edits |

---

## 2. Vendor-Documented Capability Baseline (Checked 2026-12-15; Live Execution Runs Pending)

> **Evidence Status Legend**:
> - `VENDOR-DOCUMENTED`: Explicitly stated on the vendor's public Marketplace listing, official docs, or comparison page as of **2026-12-15** (not yet independently verified via recorded benchmark run in this repo).
> - `UNSUPPORTED (VENDOR-STATED)`: Vendor explicitly states the capability is not supported on their own public page.
> - `UNKNOWN`: Not documented in checked public sources; PRs with official doc links or reproducible runs welcome.

| Tool / Approach (Baseline Checked 2026-12-15) | Multi-Calendar Routing from 1 Sheet | Pre-Sync Double-Booking Check (Busy + Cross-Cal Room) | Batch Preview & 1-Click Undo | Formula Preservation on Writeback | Guest Notification Default (`sendUpdates`) | OAuth Scope Notes (Per Public Listing / Docs) |
|---|---|---|---|---|---|---|
| **SyncFlow (V2)** *(Maintainer)* | `VENDOR-DOCUMENTED`: Up to 50 target calendars via Calendar/Owner column on Team ([docs](https://syncflow.onesmallif.com/)) | `VENDOR-DOCUMENTED`: Scans target calendar busy events + cross-cal Room column; see caveats in §3 | `VENDOR-DOCUMENTED`: Mandatory Sync Preview + 24h Undo (up to 2,000 entries) + bulk-delete protection | `VENDOR-DOCUMENTED`: Inspects `formulaValue` before writeback; preserves unchanged date serials | `VENDOR-DOCUMENTED`: Defaults to `sendUpdates: "none"` + server-side `fields` mask when Attendees unmapped | `drive.file` (selected Sheet only), `calendar.events` (read/write across accessible calendars per [Google API docs](https://developers.google.com/workspace/calendar/api/auth)), `calendar.calendarlist.readonly` |
| **Sheets2GCal** | `VENDOR-DOCUMENTED`: Centered on 1-sheet-to-1-calendar binding ([GWM listing](https://workspace.google.com/marketplace/app/sheets2gcal/137564231775)) | `UNKNOWN` (not documented on GWM listing) | `UNKNOWN` (listing recommends keeping backups) | `VENDOR-DOCUMENTED` on [GWM listing](https://workspace.google.com/marketplace/app/sheets2gcal/137564231775); public edge-case issues tracked in [GitHub #126](https://github.com/GCalToolkit/Sheets2GCal/issues) (`QUERY` overwrite) & [#75](https://github.com/GCalTools/Sheets2GCal/issues/75) (ID/duplicate) & [#111](https://github.com/GCalToolkit/Sheets2GCal/issues) (1h TZ shift) | `VENDOR-DOCUMENTED`: Configurable guest invite controls | Requests broad all-spreadsheets access per GWM listing |
| **Sheet.Cal** | `VENDOR-DOCUMENTED`: Connects one selected calendar per sheet ([GWM listing](https://workspace.google.com/marketplace/app/sheetcal_2way_sheets_to_calendar_sync/651641326432)) | `UNKNOWN` (not documented on GWM listing or website) | `VENDOR-DOCUMENTED`: Safety Net Preview + Audit Log | `VENDOR-DOCUMENTED` | `VENDOR-DOCUMENTED`: Guest invites available on paid tiers | Requests calendar & contacts scopes per GWM listing |
| **AddonNordic Sheets to Calendar** | `VENDOR-DOCUMENTED`: Per-row calendar routing on paid tiers ([GWM listing](https://workspace.google.com/marketplace/app/sheets_to_calendar_%E2%80%93_twoway_google_calen/251521447121)) | `UNKNOWN` (not documented on GWM listing) | `VENDOR-DOCUMENTED`: Preview + Undo | `VENDOR-DOCUMENTED`: Formula protection | `UNKNOWN` | Per-file spreadsheet scope per GWM listing |
| **Calendupe** | `UNKNOWN` (single-calendar focus on [GWM listing](https://workspace.google.com/marketplace/app/calendupe_sheets_to_calendar_no_double_e/654056696266)) | `UNSUPPORTED (VENDOR-STATED)`: Explicitly states it does not check free/busy and cannot prevent double bookings ([compare page](https://calendupe.com/compare/sheets2gcal-alternative)) | `VENDOR-DOCUMENTED`: Preview + Undo last sync | `VENDOR-DOCUMENTED` | `UNKNOWN` | Per-file spreadsheet scope per GWM listing |
| **Zapier** | `VENDOR-DOCUMENTED`: Supports dynamic calendar ID fields in Google Calendar actions ([Zapier Community](https://community.zapier.com/how-do-i-3/how-do-i-incorporate-resources-in-the-create-detailed-event-in-google-calendar-action-23209)) | `UNKNOWN` (no built-in cross-calendar room collision engine; requires custom Lookup/Filter steps) | `UNSUPPORTED (VENDOR-STATED)`: Trigger-based live execution without batch dry-run preview or batch Undo | `UNKNOWN` (standard Update Row actions write cell values directly unless guarded) | `VENDOR-DOCUMENTED`: Configurable per Zap action; requires explicit loop guards for bidirectional Zaps | Standard Google Sheets & Google Calendar OAuth |
| **Unito** | `VENDOR-DOCUMENTED`: Flow-based pairing between Sheets & Calendar ([integration page](https://unito.io/integrations/google-calendar-google-sheets/)) | `UNKNOWN` (not documented on integration page) | `UNKNOWN` (continuous sync; no batch calendar Undo documented) | `UNKNOWN` | `UNKNOWN` | Standard OAuth |
| **DIY Google Apps Script** | `VENDOR-DOCUMENTED`: Custom code; subject to 6-min execution limit & burst quotas ([Google Quotas](https://developers.google.com/apps-script/guides/services/quotas)) | Custom code required | Custom code required | Custom code required (`getFormulas()`) | Custom code required (`sendInvites` / `sendUpdates`) | Script owner permissions |

---

## 3. Known Limitations & Engineering Disclosures (SyncFlow — Maintainer Disclosure)

To apply the same scrutiny to our own product as to every competitor, SyncFlow's current V2 (`HEAD 5a25bcc`, checked **2026-12-15**) has the following documented boundaries and operational caps:

1. **Collision Scan Caps (Fail-Closed)**:
   - Maximum scan window: **365 days**.
   - Recurring expansion cap during collision projection: **52 occurrences per rule**, up to **25,000 projected slots** and **20,000 existing calendar busy events**. If a target calendar exceeds these caps, SyncFlow halts with a `collision_scan_cap_exceeded` alert rather than silently passing unchecked slots.
2. **24-Hour Undo Boundaries**:
   - Single rollback snapshot cap: **2,000 entries** / **~1.2 MB**; snapshots auto-expire after **24 hours** (Durable Object TTL) or upon a newer mutating sync.
   - Concurrent edits: Undo uses Google Calendar `If-Match` ETag checks; if someone manually edited an event in Google Calendar after the sync, Google returns `412` and SyncFlow skips that event rather than overwriting their manual edit. Non-SyncFlow events and Sheet formulas are never modified.
3. **Google Meet Generation Caveat**:
   - Uses `conferenceDataVersion=1` (`hangoutsMeet`). Works on personal Gmail and Workspace accounts, **unless** a Google Workspace admin has disabled Google Meet at the organizational policy level—in which case the Google Calendar API returns an error for Meet creation.
4. **Google API `sendUpdates: "none"` Tradeoff**:
   - Per [Google Calendar API `events.insert` documentation](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert), `sendUpdates=none` suppresses notification emails, which Google notes can leave external (non-Google) invitees out of sync if you *do* map Attendees. SyncFlow defaults to `sendUpdates: "none"` for internal/silent rosters and leaves Attendees unmapped unless explicitly configured.
5. **OAuth Scope Reality**:
   - While `drive.file` restricts Sheets access strictly to spreadsheets you explicitly pick, Google's `calendar.events` scope grants event-level read/write access across calendars accessible to the authorizing account (per [Google Calendar API scopes](https://developers.google.com/workspace/calendar/api/auth)); SyncFlow restricts writes in application logic to selected target calendars and SyncFlow-managed events.
6. **When Not to Use Any Google Sheets Sync Add-on**:
   - Hourly retail/restaurant shift operations requiring mobile GPS punch-clocks, legal break compliance, tip pooling, or payroll exports should use dedicated workforce management platforms (e.g., Deputy, Homebase, When I Work, or 7shifts).

---

## 4. Quick Local Verification & Buyer-Ready Templates

Run the strict fixture validator (both normal and optimized `-O` mode) plus negative mutation tests (Python 3.8+, zero external dependencies):

```bash
python3 scripts/validate_fixtures.py
python3 -O scripts/validate_fixtures.py
python3 scripts/test_validator.py
```

Generate a 50-calendar stress-test CSV locally:

```bash
python3 scripts/generate_50_calendar_stress.py --out /tmp/stress_50_calendars.csv
```

- **Evaluation Protocol & PR Submission Rules**: See [docs/EVALUATION_RUBRIC.md](docs/EVALUATION_RUBRIC.md).
- **Dated Pricing & Reference Appendix**: See [docs/PRICING_AND_LINKS_APPENDIX.md](docs/PRICING_AND_LINKS_APPENDIX.md).
- **Ready-to-Use Roster Templates (Google Sheets™ `/copy`, `.xlsx`, and CSV)** (Tutoring/Studio, Outpatient Clinic, Multi-TZ Agency/Field): See [templates/README.md](templates/README.md).

---

*Google Sheets™, Google Calendar™, Google Meet™, Google Drive™, and Google Workspace™ are trademarks of Google LLC. All other product names and trademarks mentioned in this specification (including Sheets2GCal, Sheet.Cal, AddonNordic, Calendupe, Zapier, Unito, Deputy, Homebase, When I Work, and 7shifts) are the property of their respective owners and are used strictly for factual interoperability reference.*
