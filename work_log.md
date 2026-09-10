# Work Log

## Day 1 — Data exploration

**What I did**
- Explored both datasets before writing any segmentation logic
- Built a small notebook (`notebooks/01_data_inventory.ipynb`) to check the event schema and compare it with DATA_SCHEMA.md
- Cross-checked raw events against Dataset A's ground truth to see how they line up

**Setup issue**
- Found that screenshots for every session got split into a separate orphaned folder during extraction (looks like a Windows path-length issue)
- Wrote a small fix script but didn't run it — only needed if I end up using screenshots directly, `extracted_text` already covers most of what I need

**Data overview**
- Dataset A: 63 sessions, ~162,768 events, has ground truth
- Dataset B: 15 sessions, ~20,477 events, no ground truth — this is the actual target
- Ground truth in A has 15 recurring processes (coded A–O), e.g. H = bank reconciliation, C = childcare leave check

**Key finding**
- Process boundaries in `gt.jsonl` line up closely with `app_switch` events, followed by `extracted_text` showing real business content (form fields, system names)
- Checked one screenshot too — turned out to be just a setup screen, not a real process, matches the README's note about noise events mixed in

**Cross-session check (looked at 3 sessions)**
- Process codes are shared across sessions, not session-specific
- Order is random, no fixed sequence
- Same process can repeat within a session, sometimes back-to-back
- Durations are short in this test data (~20–60 sec per process), so segmentation needs to work at second-level precision
- Multiple machines involved, so likely multiple simulated operators

**Decisions going into Day 2**
- Can't rely on `app_switch` alone, need to combine app context + extracted_text + browser activity
- Chunk boundaries are just a recording artifact, not real process boundaries
- Dataset B uses different apps than A, so I can't just reuse the same approach without checking it separately

**AI use**
- Used AI to help interpret the schema, translate the Japanese process/UI text, and think through the event-to-process pattern
- Double-checked all findings above against the actual log/screenshot output before writing them down
