# Work log

## Day 1 — Data inventory

- Built a reproducible notebook to inventory both supplied datasets.
- Confirmed Dataset A has 63 sessions, 133 chunk folders, 117 event files, and 162,768 events. Dataset B has 15 sessions, 20 chunks, 20 event files, and 20,477 events.
- Found that some Dataset A chunk folders do not contain an event file, so later loaders must skip missing chunks safely.
- Active-application context is present in about 99% of events in both datasets. Browser-tab context is available for about half of events, while extracted screen text is available for only about 4–5%.
- Dataset A is dominated by Google Chrome activity, while Dataset B is dominated by Microsoft Edge, Word, and Excel. The segmentation approach must therefore generalize beyond Dataset A-specific apps and workflows.
- I made a second notebook to check whether Dataset A ground truth is reliable enough for testing segmentation.
- I found that all 2,009 execution starts are available in the raw ground-truth log, either as `process_started` or `process_resumed`.
- There are 257 manifest rows without an end time. For the first evaluation, I will measure process-start boundaries and handle end boundaries separately.
- Used an AI assistant to understand the log fields and plan the checks, then ran the analysis locally.