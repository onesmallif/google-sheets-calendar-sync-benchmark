# Reproducible Evaluation Rubric

To keep this benchmark fair and verifiable across all Google Sheets ↔ Google Calendar tools, every PR updating the matrix in `README.md` must follow this protocol:

## 1. Environment Baseline
- **Spreadsheet**: Fresh Google Sheet created from the target CSV in `/scenarios/` (paste starting at `A1`).
- **Calendars**: At least 2 writable secondary Google Calendars (e.g., `Bench-Cal-A`, `Bench-Cal-B`) so tests never pollute a personal primary calendar.
- **Locale check**: Note the Sheet locale (`File → Settings → Locale`, e.g. `United States` vs `Germany` / `United Kingdom`) and timezone (`Europe/Berlin` or `America/New_York`).

## 2. Scoring Rules per Scenario
- **PASS**: Matches expected outcome with zero manual cleanup, zero duplicate events, zero overwritten formulas, and zero unexpected guest emails.
- **PARTIAL**: Requires manual workaround (e.g., creating separate tabs per calendar, manually clearing hidden IDs, or disabling two-way sync).
- **FAIL**: Produces duplicate events, overwrites formula cells into static text, shifts event times across timezones/DST, emails unmapped addresses, or silently overwrites colliding room bookings.

## 3. Evidence Required for Matrix Updates
Attach at least one of:
1. Official vendor documentation / Marketplace listing / pricing page URL;
2. Public GitHub issue or reproducible Apps Script snippet;
3. Screen recording or anonymized API payload showing the before/after state of the test Sheet and Calendar.
