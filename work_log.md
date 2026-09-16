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

## Day 2 — Segmentation baseline

**What I was thinking**
- Start simple with a rule-based approach, measure it against ground truth instead of guessing if it's good

**What I tried**
- v1: trigger on every `app_switch` with any extracted text — too noisy (78 predicted vs 31 actual)
- v2: filtered address-bar noise, merged triggers within 10 sec — down to 52, but real matching (not just counts) showed only 15/31 correct
- v3: widened merge window to 15 sec, excluded Word docs and dashboard screens from triggering — 30/31 matched on that session (70% precision)
- v4: added `browser_navigation` (URL changes) as a second trigger, since some process switches don't involve an app switch

**What didn't work**
- Loose text filtering caught address bars and reference documents as "new processes"
- Ran v3 across all 63 sessions — precision dropped to ~50% (recall stayed ~88%), didn't generalize like the single-session result suggested
- Worst session showed two processes alternating every ~1 min with no `app_switch` between them — same-app case switches aren't caught by app-switch-only detection
- v4 didn't fix this: tested on the worst session and recall actually dropped slightly (37% → 33%). Checked why — none of that session's navigation events were anywhere near the missed boundaries. Looked at the raw events right at a missed boundary and found a `browser_click`, but it was an "approve" button finishing the *previous* process, not a signal for the new one
- Conclusion: some process switches happen on the same page with no URL change and no app switch — just a click that closes out one case before the next begins elsewhere in the log. Hard to catch reliably with the current signals

**Decision**
- Keeping v3 as the working baseline — v4 added complexity without improving results
- Treating same-page/no-navigation transitions as a known limitation rather than continuing to chase it, per the task's own "good enough is your call" guidance


## Day 3 — Segment labeling

**What I was thinking**
- Boundaries alone aren't enough — need consistent labels per segment for `segments.jsonl`

**What I tried**
- v1: label from the boundary event's URL/window title — failed badly, since the same URL route (`#/leave-applications`) is reused across different simulated systems (Finance, HR) for different actual processes
- v2: label from extracted_text keyword matching on the full text, using majority vote across the whole segment duration — better, but investigation showed many segments defaulted to the same one label (`bank_reconciliation`) due to ties: sidebar/menu text lists all 15 process names together, so they all got counted equally and the first one in the dictionary always won the tie
- v3: skip any event where 3+ process keywords appear together (sidebar) — fixed the tie issue but was too aggressive; `unlabeled` jumped from 696 to 1,962 segments because most real content also has the sidebar nearby
- v4: instead of skipping the whole event, skip only keyword matches immediately followed by a number (sidebar nav badges look like "経費精算承認 4") — this kept genuine content while filtering out sidebar noise

**Result**
- Ran v4 across all 63 Dataset A sessions: all 15 known processes are now represented (previously only 8 showed up), and unlabeled dropped to ~22% (717/3298)

**Decision**
- Stopping here — labels aren't perfect (task says label text itself isn't evaluated, only consistency and boundary correctness), and further tightening had diminishing returns
- Moving to Dataset B next since Step 2 and Step 3 still need most of the remaining days

## Day 4 — Dataset B segmentation, Step 2 analysis, Step 3 prototype

**Dataset B segmentation**
- Found Dataset B's actual processes via sidebar-style text patterns (different from A — logistics, IT, HR applications)
- Built a Dataset B-specific keyword dictionary, reused the Day 2-3 pipeline
- Result: 268 segments, 15 sessions, 23 labels, ~18% unlabeled — accepted as "good enough"
- Exported `outputs/segments.jsonl` in the required format

**Step 2 — analysis and priority**
- Ranked processes by total time (frequency × duration); checked session spread and variance for top candidates
- `inventory_management` had the highest total time but turned out to be a mislabeled mix of several processes sharing one UI pattern
- Found the real signal by drilling into raw events: a generic "select case → fill note → approve" interaction repeated across 5 modules (`pi`, `la`, `ob`, `si`, `rt`) — 629 occurrences total, `pi` (payment items) alone at 240
- Prioritized this pattern over any single labeled process — most frequent, most consistent, simplest structure in the dataset
- Scoped Step 3 to the `pi` module specifically, designed to be reusable for the other 4 later

**Step 3 — automation prototype**
- Considered full browser automation but rejected it — auto-approving payment cases without human review is a governance risk
- Checked if real comment text could be reconstructed from logs — found `clipboard_change.text_content` and `browser_form_input.value` are both null (redacted), so comments can't be replayed from history
- Built `src/pi_review_assistant.py`: rule-based classifier (duplicate flag, amount threshold, days pending) that marks each case `auto_fillable` or `needs_review`, with a template comment for auto-fillable ones
- Supports CSV input; didn't build end-to-end UI automation — the value is in the triage logic, not clicking through a mocked UI

**AI use**
- Used AI to debug notebook errors, structure analysis code, and think through the automation risk trade-off
- All numbers/findings came from running code against actual data

## Day 5 — Improved the automation prototype

**What I did**
- Extracted real payment amounts from Dataset B's extracted_text (114 values found via regex) to check whether the hardcoded ¥100,000 threshold was reasonable
- Found the actual distribution: median ¥29,690, but highly skewed (max ¥3.16M) — the 75th percentile came out to ¥123,224, close to my original guess but now data-justified instead of arbitrary
- Refactored `pi_review_assistant.py`:
  - Replaced the hardcoded threshold with a `ModuleConfig` dataclass, so the same classification logic can be reused for the other 4 modules (`la`, `ob`, `si`, `rt`) later by supplying a different config — not implemented yet, just designed for it
  - Added CSV export (`outputs/pi_review_summary.csv`) so results are a usable artifact, not just console output
  - Added CSV input support so the tool isn't limited to the 4 hardcoded demo cases

**Clarified an important limitation while explaining the tool**
- The tool's classification logic is fully dynamic — it can handle any case, not just the 4 hardcoded examples (confirmed by testing with a 5th, previously-unseen case)
- The tool itself does NOT automatically pull case data from Dataset B's raw logs — it expects a case list (CSV) as input. I'd assumed this wasn't recoverable because clipboard/form-input content is redacted in the logs (text_length present, text_content null)

**Open question going into Day 6**
- Realized the 4 demo cases were fully made up, not pulled from the dataset at all — even though amount data (114 values) was sitting right there from earlier analysis. Decided this was worth revisiting rather than accepting as a fixed limitation: the comment text is redacted, but amount and vendor name might still be recoverable from `extracted_text` near each `btn-pi-ok` click, since those aren't the redacted clipboard field
- Did not resolve this today — flagged it to check first thing on Day 6 before writing it into the report as a limitation


## Day 6 — Tried recovering real case data, added a second module, hardened the prototype

**What I did**
- Went back to the "4 hardcoded demo cases" issue from Day 5 instead of treating it as settled. Tried to actually recover real case data (amount + vendor) from Dataset B's raw logs, near each `btn-pi-ok` click, since I still had the regex from the earlier amount-distribution analysis
- Searched the ±10 events around each of the 240 `pi`-module approval clicks for amount and vendor mentions in `extracted_text`

**Result**
- Only 2 out of 240 cases had both amount and vendor recoverable nearby. Confirms what I suspected on Day 5 — `extracted_text` is only populated on a small fraction of events, and even when populated, rarely has both fields together
- This isn't just a "prototype used fake data" gap — it's a real finding: log-based screen-scraping isn't a workable way to source case data for this kind of automation. A real deployment would need direct system/API access, not log-mining

**Extensibility check**
- Built a second, much smaller module (`src/la_review_assistant.py`) for leave applications, using different but analogous rules (leave type + duration instead of amount) to check whether the `pi` module's design pattern (classify as auto-fillable vs needs-review) generalizes
- Kept it intentionally minimal — no CSV support, no full docstring — since the goal was just to prove the pattern transfers, not to build a second full deliverable

**Prototype hardening**
- Replaced the manual `is_duplicate_flag` input in `pi_review_assistant.py` with actual duplicate-detection logic — it now matches cases by vendor + amount within a batch instead of requiring someone to already know a case is a duplicate
- Added input validation so a malformed CSV row is reported with a specific reason and skipped, instead of crashing the whole run

**Decision**
- Not building out the remaining 3 modules (`ob`, `si`, `rt`) — one extensibility example is enough to support the design claim


## Day 7

- Added and updated the `README.md` file 
- Worked on the project report
