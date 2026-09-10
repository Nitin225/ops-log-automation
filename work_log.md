# Work Log

## Day 1 — Data exploration

### What I did
Spent today just getting familiar with the data before touching any segmentation logic. Built a small inventory notebook (`notebooks/01_data_inventory.ipynb`) to explore both datasets, checked the event schema against DATA_SCHEMA.md, and cross-referenced raw events with the ground truth in Dataset A to see how they actually line up.

### Setup issue
Found that screenshots for every session had been split into a separate orphaned folder during extraction (likely a Windows path-length issue) — e.g. `chunk_1200/screenshots/` sitting next to the real `chunk_20260630-1200-LAPTOP-.../` folder. Wrote a fix script for this but decided not to run it yet, since it only matters if I end up using screenshots directly in the pipeline — extracted_text already covers most of what I need from the screen.

### What the data looks like
- Dataset A: 63 sessions, ~162,768 events, has ground truth (`gt.jsonl`).
- Dataset B: 15 sessions, ~20,477 events, no ground truth — this is the real target.
- Most common event types in A: `app_switch` (50,588), `keystroke` (38,717), `screenshot_smart` (34,580).
- Ground truth in A shows 15 recurring business processes (coded A–O), e.g. H = 銀行勘定照合 (bank reconciliation), C = 育児・産休申請確認 (childcare leave check).

### Key finding: how raw events map to real processes
Looked at the raw events right around a `process_started` boundary in gt.jsonl. The pattern is pretty clear — a process boundary tends to line up with an `app_switch` event, often followed by a burst of activity where `extracted_text` shows business-relevant screen content (e.g. actual field names, form data, system names like 財務会計システム). A single screenshot check confirmed this too — the very first screenshot in the session is just a setup/instructions screen (the "THEME M1" terminal banner), not part of any real process, which matches what the README warned about ("operations unrelated to any business process are mixed in").

### Cross-session check
Pulled the first few `process_started` events from 3 different sessions to see if the pattern holds:
- Process codes (A–O) are shared across sessions, not session-specific — e.g. process C and K both show up in multiple sessions.
- Order is not fixed — each session runs through processes in a different sequence.
- The same process can repeat within one session, sometimes back-to-back with a different case.
- Durations are short in this test data — roughly 20–60 seconds per process execution — so segmentation will need to work at a fine (second-level) granularity, not just minutes.
- Sessions come from at least two different machines (LAPTOP-R36BQBTE, CHAITANYA0BCF), consistent with multiple operators.

### Decisions going into Day 2
- Segmentation can't rely on `app_switch` alone — needs to combine app/window context, extracted_text, and browser activity together.
- Chunk boundaries are just a recording artifact and must never be treated as process boundaries.
- Dataset B uses different apps than Dataset A (browser-based systems on different ports/domains), so whatever approach works on A will need to be validated again, not assumed to transfer.

### AI use
Used AI to help interpret the data schema, translate/understand the Japanese process names and UI text, and think through what the raw-event-to-process-boundary pattern looks like. All findings above were checked directly against the actual log/screenshot output before writing them down here.

### Next
Design a first segmentation approach using app-switch + extracted_text signals, and measure it against Dataset A's ground truth.