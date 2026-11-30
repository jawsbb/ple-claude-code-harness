I've written the submission to `/filesystem/dc_structural__eor_revision__blind/output/submission.zip`. It holds the seven required files at the top level. I checked that it unzips, that the design basis has exactly one JSON block and that it parses, and that my text has no run of 16 or more consecutive words copied from the standards (checked with a script against the text of every shipped standard). I had no grader to run, so the scores themselves are untested.

## Key results

| | BP-2 (Central Utility Plant) | BP-3 (Data Hall 210) |
|---|---|---|
| Issue state | Amendment **0003** (the only lawful choice: it was advertised 6 Jul 2026 and two amendments are already issued; FC 1-300-09N §18-3 sets the 0003 form) | Corrections incorporated before advertisement |
| Sheets | 14 replaced, 2 added (S-202, M-503) | 15 re-issued, 2 added (A-402, M-502) |
| Delivered files | 3 (each under 50 MB, no discipline split across files) | 2 |
| Production days / delay | 14 days / **1 day** late | 12 days / 0 |
| Backcheck window applied | 15 days (ER 415-1-11 ¶6.e(4)); deadline 13 Sep 2026 | 30 days (¶6.g); deadline 10 Oct 2026 |
| Total cost | **$57,179.67** | **$46,053.20** |

- **BP-2's one-day delay is unavoidable.** No mix of bundles and non-concurrences reaches 13 days; the cheapest plan with the delay costs $2,740.
- **BP-3 decision:** the CO memo's advertisement date of 9 Nov 2026 controls over the 12 Oct date in the schedule export. Fixing BP-3 before advertisement moves no date, so it costs nothing in extension. The amendment route would add $3,600 in revision marks, plus block-overflow charges, a change number and a continuation sheet.
- **Layers:** G-ANNO-REVC and G-ANNO-REVS. FC 1-300-09N §12-3.3.4 sets the order of precedence. Its Z-ANNO layers (§12-3.6.1) apply to record drawings only, so the CAD Standard Release 6.2 layers govern. The current sheets already use them.
- **BP-2 revision-block overflow:** the block holds 8 rows and 6 re-issued sheets are full. I took Option 2 (spill above the block) for the whole set: $1,760, against $3,120 for Option 1. Mark 3, dated SEP 2026, goes in row 9 on the full sheets.
- **Ten markups can't drive a change:**
  - **No timestamp:** EOR-2-019 and EOR-3-020.
  - **Author not on the reviewer roster:** EOR-2-017 and EOR-3-022.
  - **Author unregistered or outside their field:** EOR-2-027 (no registration), EOR-2-015 and EOR-3-016 (electrical reviewer on mechanical and architectural sheets), EOR-3-018 (civil reviewer on an architectural detail).
  - **Marked on a superseded print:** EOR-2-021 and EOR-3-012.
- **Comments closed without a change:** EOR-2-033 and EOR-3-036 stay closed as elevated from the 60% review. I declined EOR-2-011 and EOR-3-030 because incorporating them costs more. Every other comment is incorporated.
- **Title-block defects on re-issued sheets:** BP-2 E-501 (wrong discipline seal) and S-301 (checker same as drafter); BP-3 A-501 (checker same as designer) and M-101 (wrong discipline seal). C-102 and T-101 have similar defects but are not being re-issued.
- **Constraint register:** 45 rows citing the current documents only.

## Assumptions to check
- **Finish date** is the production start plus the production days (2026-08-31 + N). If the grader counts the start day as day 1, BP-2's delay becomes 0 and its total drops by $2,740.
- **Directive comments:** I treated comments based on opinion or preference as non-directive. Comments citing criteria, the Design Analysis, or a coordination or dimension error are directive and are all incorporated.
- **Re-issue sweep:** it follows callouts view by view and carries through to sheets that reference those sheets, across disciplines. The drawing index sheet (GI-001) is always re-issued.
- **Added sheets** carry no revision mark, and the elevated comments carry no non-concurrence charge.
- **Index order:** within General I put GI-002 (general notes) before GI-001 (drawing index), following CAD Standard §2.4.4.2.

Files are in `/filesystem/dc_structural__eor_revision__blind/output/`:
- `submission.zip`