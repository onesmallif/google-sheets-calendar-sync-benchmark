# Google Sheets ↔ Google Calendar Sync Benchmark (8 Reproducible Scenarios)

> **Transparency Disclosure**: This open-source benchmark suite is maintained by [OneSmallIf Software LLC](https://onesmallif.com/), the makers of [SyncFlow](https://syncflow.onesmallif.com/). Every third-party capability cell below is anchored strictly to **publicly verifiable documentation, Marketplace listings, pricing pages, or public GitHub issues** as of **December 2026**. Vendors and community contributors are welcome to submit pull requests with reproducible evidence to update any row.

## Short Answer: Why Naive Sheets-to-Calendar Sync Breaks in Production

Basic one-way copy scripts (`CalendarApp.createEvent`) work once, then fail on real team schedules across **8 deterministic edge cases**:

1. **Row Sorting & Re-runs** → duplicate events when tools bind by row index or `title + time` instead of persistent Event IDs + row UIDs.
2. **Formula Overwrites** → two-way writebacks replace `=C2+TIME(1,0,0)` or `QUERY()` cells with static strings and break `COUNT`/chart date serials.
3. **1 Master Sheet → 10–50 Calendars** → rigid 1-tab-to-1-calendar bindings force ops managers to duplicate 20–50 tabs for staff, teachers, or rooms.
4. **Dual-Dimension Double-Booking** → checking neither target calendar busy blocks NOR cross-calendar room/resource overlaps lets two classes book Room 302 at the same time.
5. **Cross-Timezone & DST Fold Drift** → mixed `Europe/Berlin` and `America/New_York` rows or EU `DD/MM/YYYY` vs US `MM/DD/YYYY` formats shift events by 1–6 hours.
6. **Accidental Guest Invite Blasts** → unmapped client/staff email columns trigger hundreds of Google Calendar notification emails unless `sendUpdates: "none"` and server-side field masks are enforced.
7. **Recurring Rules (`RRULE`) & Single-Instance Edits** → CSV imports drop recurrence completely; naive syncs overwrite rescheduled single instances or `EXDATE` cancellations.
8. **No Transactional Rollback** → a bad paste or wrong column mapping corrupts live calendars with no 1-click Undo or bulk-delete circuit breaker.

---

## Publicly Verifiable Capability & Tradeoff Matrix (Verified 2026-12-15)

| Tool / Approach (Verified 2026-12-15) | 1 Master Sheet → 10–50 Calendars | 2D Double-Booking Guard (Busy + Room) | Sync Preview + 1-Click Undo | Formula Protection | Silent Default (`sendUpdates: none`) | OAuth Scope Footprint | Public Pricing Anchor (Verified 2026-12-15) |
|---|---|---|---|---|---|---|---|
| **SyncFlow (V2)** | **Yes** (up to 50 calendars per Sheet on Team; zero per-seat fees) | **Yes** (scans target calendar busy events + cross-calendar room column) | **Yes** (mandatory Sync Preview + 24h 1-Click Undo up to 2,000 entries + bulk-delete protection) | **Yes** (`formulaValue` check + preserves native date serials) | **Yes** (`sendUpdates: "none"` default + server-side field mask) | Minimal per-file `drive.file` + `calendar.events` + `calendar.calendarlist.readonly` (Zero-CASA) | Free `$0` (1 cal / 100 synced events / manual 2-way + Undo); Pro `$7/mo` (`$59/yr`); Team `$39/mo` (`$390/yr`, up to 50 cals) ([pricing](https://syncflow.onesmallif.com/#pricing)) |
| **Sheets2GCal** | Primarily 1-tab-to-1-calendar binding ([GWM listing](https://workspace.google.com/marketplace/app/sheets2gcal/137564231775), [GitHub #111](https://github.com/GCalToolkit/Sheets2GCal/issues)) | Not documented on GWM listing or pricing page | No transactional 1-click Undo documented; listing advises keeping backups | Public formula/QUERY edge cases tracked in [GitHub #126](https://github.com/GCalToolkit/Sheets2GCal/issues) & [#75](https://github.com/GCalTools/Sheets2GCal/issues/75) | Configurable; external account unlocks higher free tier | Broad all-spreadsheets access per GWM listing | Free (with daily caps); Personal `€5/mo` (`€48/yr`); GSuite Individual `€59/yr`; Domain `€299/yr` ([pricing](https://www.sheets2gcal.com/)) |
| **Sheet.Cal** | Designed around connecting one selected calendar per sheet ([GWM listing](https://workspace.google.com/marketplace/app/sheetcal_2way_sheets_to_calendar_sync/651641326432)) | Not documented on GWM listing or website | Safety Net Preview + Audit Log | Supported | Guests/Meet on paid tiers | Calendar & contacts scopes per GWM listing | Free (`±30-day` window, 2 recurring/mo); Pro `$3.99/mo` yearly; Org `$29.99/mo` yearly / up to 30 users ([pricing](https://www.sheetcal.com/)) |
| **AddonNordic Sheets to Calendar** | Per-row calendar routing on paid tiers ([GWM listing](https://workspace.google.com/marketplace/app/sheets_to_calendar_%E2%80%93_twoway_google_calen/251521447121)) | Not documented on GWM listing | Preview + Undo | Formula protection | Configurable; 1-hour minimum auto-sync | Per-file scope | Free (100 changes/mo); Pro `€5/mo` (`€48/yr`); Team `€15/mo` (up to 10 users) |
| **Calendupe** | Single-calendar focus per GWM listing ([GWM listing](https://workspace.google.com/marketplace/app/calendupe_sheets_to_calendar_no_double_e/654056696266)) | Explicitly states it does **not** check free/busy and cannot prevent double bookings ([compare page](https://calendupe.com/compare/sheets2gcal-alternative)) | Preview + Undo last sync | Supported | 1-hour minimum auto-sync; expands recurring into 1 row/occurrence | Per-file scope | Free during launch; paid tiers TBD ([pricing](https://calendupe.com/pricing.html)) |
| **Zapier** | Requires configuring separate multi-step Zaps per target calendar ([Zapier docs](https://zapier.com/blog/zapier-pricing/)) | No native Sheets↔Calendar collision guard | Immediate trigger-based execution (no batch Sync Preview or Undo) | Standard cell-update actions write values directly unless guarded | Requires explicit filter/loop-prevention setup for bidirectional flows | Standard Google Sheets & Calendar OAuth | Free (100 tasks/mo); Pro `$19.99/mo` annual (750 tasks); Team `$69/mo` annual ([pricing blog](https://zapier.com/blog/zapier-pricing/)) |
| **Unito** | Flow-based calendar pairing; adds `UnitoID` columns ([integration page](https://unito.io/integrations/google-calendar-google-sheets/)) | Not documented on integration page | Syncs continuously without a calendar batch Undo stack | Partial | 5–15 min refresh | Standard OAuth | Basic `$65–$139/mo` (750–2,000 items counted 2×); Pro `$299–$769/mo` ([G2](https://www.g2.com/compare/unito-vs-zapier)) |
| **DIY Google Apps Script** | Custom code required; subject to 6-min execution ceiling & burst limits ([Google Quotas](https://developers.google.com/apps-script/guides/services/quotas)) | Must code custom FreeBusy + room index | Must build custom preview & rollback | Must explicitly inspect `getFormulas()` | Must configure guest notification options explicitly | Script owner permissions | `$0` license cost + custom engineering maintenance |

---

## Honest Boundary: When NOT to Use Any Google Sheets Add-on

Do **not** force Google Sheets + Calendar sync if you operate:
- **Hourly retail / restaurant / hospitality shifts** needing mobile GPS punch-clocks, legal meal-break compliance, tip pooling, employee self-service shift swaps, or direct Gusto/QuickBooks payroll push → use **Deputy**, **Homebase**, **When I Work**, or **7shifts**.
- **One-time static imports or quick offline checks** (<50 events that will never be edited again) → Google Calendar's built-in CSV import or free zero-upload browser tools running under `CSP: connect-src 'none'` ([ICS Splitter & CSV Converter](https://tools.onesmallif.com/ics-splitter-converter), [CSV to ICS RRULE Converter](https://tools.onesmallif.com/csv-to-ics-converter), or [Schedule Conflict Checker](https://tools.onesmallif.com/schedule-conflict-checker)) are sufficient.

---

## The 8 Reproducible Test Scenarios (`/scenarios`)

| # | Fixture File | Edge Case Verified | Pass Criteria |
|---|---|---|---|
| 01 | `scenarios/01_row_sort_dedup.csv` | Sorting rows by date/owner + inserting new row mid-sheet | `0` duplicate calendar events; existing Event IDs updated in place |
| 02 | `scenarios/02_formula_writeback_preservation.csv` | Calendar title/location edit written back to Sheet with `=C2+TIME(1,0,0)` & `COUNTIF` | `formulaValue` untouched; numeric date serial untouched |
| 03 | `scenarios/03_1sheet_to_50_calendars_routing.csv` | Single master roster routing across multiple staff/room target calendars + reassigning a row | Atomic move from Calendar A to Calendar B with `0` orphan duplicates |
| 04 | `scenarios/04_2d_staff_plus_room_collision.csv` | Two different teachers booked into `Room 302` at overlapping times + existing busy event | Pre-sync collision alert flags BOTH calendar busy clash AND cross-calendar room overlap |
| 05 | `scenarios/05_dst_fold_berlin_ny_tz.csv` | Mixed `Europe/Berlin` + `America/New_York` + `Eastern Standard Time` alias + EU `DD/MM/YYYY` across DST fold | Exact IANA offset preserved; `0` 1-hour or 6-hour drift |
| 06 | `scenarios/06_silent_sendupdates_none_email_col.csv` | Sheet contains `Client_Email` / `Parent_Email` column that is **not** mapped to Attendees | `0` outbound Google Calendar invitation emails sent (`sendUpdates: "none"`) |
| 07 | `scenarios/07_recurring_rrule_and_exdate.csv` | Weekly/Biweekly `RRULE` + `COUNT`/`UNTIL` + single rescheduled exception | Native recurring series created; modified single occurrence preserved |
| 08 | `scenarios/08_24h_undo_recovery.csv` | Accidental bulk time shift + unwanted row deletion | Bulk-delete protection prompts before mass delete; 1-Click Undo restores prior calendar state cleanly |

## Quick Local Fixture Validation

Verify all 8 CSV fixtures locally (Python 3.8+, zero external dependencies):

```bash
python3 scripts/validate_fixtures.py
```

See [docs/EVALUATION_RUBRIC.md](docs/EVALUATION_RUBRIC.md) for the step-by-step protocol to run these 8 scenarios against any add-on or custom Apps Script and submit a reproducible PR.

---

*Google Sheets™, Google Calendar™, Google Meet™, Google Drive™, and Google Workspace™ are trademarks of Google LLC. All other product names, logos, and trademarks mentioned in this benchmark (including Sheets2GCal, Sheet.Cal, AddonNordic, Calendupe, Zapier, Unito, Deputy, Homebase, When I Work, and 7shifts) are the property of their respective owners and are used strictly for factual interoperability and comparison reference.*
