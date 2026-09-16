# From Operation Logs to an Automation Proposal

**Name:** Nitin Kumar
**University:** IIT Bhubaneswar
**Department:** Electronics and Communication Engineering
**Email:** nitin478kumar@gmail.com

---

## What this project is

This repository is my submission for the 7-day intern selection task. The task
gave me two sets of recorded PC-activity logs from a company (every click,
keystroke, and application switch, in order, with no labels) and asked me to:

1. **Segment** the raw logs into individual business-process executions (Step 1)
2. **Analyze** the results to figure out which repeated process is most worth
   automating, and explain the reasoning (Step 2)
3. **Build a working prototype** that automates the process I picked, and be
   honest about its scope, what still needs a human, and what could go wrong
   (Step 3)

Full details of my reasoning, findings, and decisions are in **`Final_Report.pdf`**.
This README just explains how the repository is organized and how to run the code.

## How the repository is organized

```
notebooks/
  01_data_inventory.ipynb         First look at the data: file structure, event
                                   types, and how raw events line up with
                                   Dataset A's answer key (ground truth)

  02_segmentation_baseline.ipynb  Building the method that detects where one
                                   business process ends and the next begins.
                                   Shows several iterations, each tested against
                                   Dataset A's ground truth, plus a full
                                   evaluation across all 63 Dataset A sessions

  03_segment_labeling.ipynb       Giving each detected segment a consistent
                                   name, including a labeling bug I found and
                                   fixed (menu/sidebar text was causing the
                                   wrong label to be picked)

  04_dataset_b_analysis.ipynb     Running the finished pipeline on Dataset B
                                   (the real, unlabeled data) to produce
                                   segments.jsonl

  05_step2_analysis.ipynb         Analyzing segments.jsonl: how often each
                                   process happens, how long it takes, and which
                                   one is worth automating. This is also where I
                                   found the bigger pattern behind the Step 3
                                   prototype (see below), and where I tested
                                   whether real case data could be pulled from
                                   the logs

src/
  pi_review_assistant.py          The main Step 3 prototype. Looks at a list of
                                   pending payment-approval cases and decides,
                                   case by case, whether it's safe to pre-fill
                                   and one-click approve, or whether a person
                                   needs to review it. Rule-based and fully
                                   explainable — no AI/ML involved (see the
                                   report for why)

  la_review_assistant.py          A smaller, second version of the same idea,
                                   built for a different process (leave
                                   applications) just to show the design isn't
                                   specific to payment items

outputs/
  segments.jsonl                  The required Step 1 deliverable: every
                                   detected segment across all 15 Dataset B
                                   sessions, with a start time, end time, and label

  pi_review_summary.csv           Example output produced by running
                                   pi_review_assistant.py

Final_Report.pdf / .docx          The full write-up: Step 2 analysis and
                                   priority reasoning, Step 3 justification,
                                   what still needs a human, risks, and how I
                                   spent the 7 days

work_log.md                       A day-by-day log of what I actually did, what
                                   didn't work, and why I made each decision
                                   along the way
```

`dataset_a/` and `dataset_b/` (the log files provided for the task) are **not**
included in this repository — they're excluded via `.gitignore` since they are
the provided input data, not something I produced.

## How to run the Step 3 prototype

No installation needed — everything uses Python's standard library only
(Python 3.10 or newer).

**Run it with the built-in example cases:**
```bash
python src/pi_review_assistant.py
```

**Run it against your own list of cases**, provided as a CSV file with the
columns `case_id, amount, vendor, days_pending`:
```bash
python src/pi_review_assistant.py path/to/your_cases.csv
```

Either way, it prints a case-by-case decision to the terminal and writes a
results file to `outputs/pi_review_summary.csv`.

The second, smaller prototype can be run the same way, with no arguments:
```bash
python src/la_review_assistant.py
```

## Suggested order to review this submission

1. **`Final_Report.pdf`** — start here. It explains everything: the reasoning
   behind the segmentation approach, why the payment-items process was chosen
   for automation, why the tool was built the way it was, and the risks I
   anticipate.
2. **`work_log.md`** — for the day-by-day detail of how the work actually
   progressed, including things that didn't work on the first try.
3. **`notebooks/`** — for the underlying analysis and code behind the report's
   numbers, in the order the work was done (01 through 05).
4. **`src/`** — the automation prototype itself.