"""
Prototype: Case review assistant for repetitive "select case -> add comment
-> approve" workflows observed across 5 modules in Dataset B (629 occurrences
total: pi=240, la=146, ob=92, si=82, rt=69).

This version focuses on the 'pi' (payment items) module — highest single-module
volume — but is built so the same classify/generate logic can be reused for
the other modules by supplying a different config.

Design principle: decision-support, not full auto-approval. Standard cases
get a pre-filled comment for one-click confirmation; unusual cases are
flagged for manual review, never auto-approved.

Threshold note: the high-value threshold below (¥123,224) is the 75th
percentile of 114 real amounts observed in Dataset B's payment-items module —
not an arbitrary guess. In a real deployment this would still need sign-off
from the client's finance team.

Note: actual clipboard/comment content is redacted in the source logs
(text_length present but text_content null), so comment templates here are
business-rule templates, not reconstructed historical text.
"""

import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


@dataclass
class ModuleConfig:
    """Per-module settings — this is what would change to extend the tool
    to la/ob/si/rt without touching the core logic."""
    name: str
    high_value_threshold: float
    aged_days_threshold: int
    comment_template: str


PI_CONFIG = ModuleConfig(
    name="payment_items",
    high_value_threshold=123_224,  # 75th percentile of 114 observed amounts
    aged_days_threshold=14,
    comment_template="処理完了 — {vendor} 宛て、金額確認済み。",
)


@dataclass
class PaymentCase:
    case_id: str
    amount: float
    vendor: str
    days_pending: int


class ValidationError(Exception):
    """Raised when a row of input data is malformed — caught and reported
    per-row rather than crashing the whole batch."""
    pass


def validate_row(row: dict) -> PaymentCase:
    """Convert and sanity-check one input row before it reaches the
    classification logic. Fails loudly and specifically, rather than
    letting a bad value silently become 0 or crash deep in the pipeline."""
    required = ["case_id", "amount", "vendor", "days_pending"]
    for field_name in required:
        if field_name not in row or str(row[field_name]).strip() == "":
            raise ValidationError(f"missing required field '{field_name}'")

    try:
        amount = float(str(row["amount"]).replace(",", ""))
    except ValueError:
        raise ValidationError(f"amount '{row['amount']}' is not a valid number")
    if amount <= 0:
        raise ValidationError(f"amount must be positive, got {amount}")

    try:
        days_pending = int(row["days_pending"])
    except ValueError:
        raise ValidationError(f"days_pending '{row['days_pending']}' is not a valid integer")
    if days_pending < 0:
        raise ValidationError(f"days_pending cannot be negative, got {days_pending}")

    vendor = str(row["vendor"]).strip()
    if not vendor:
        raise ValidationError("vendor is empty")

    return PaymentCase(
        case_id=str(row["case_id"]).strip(),
        amount=amount,
        vendor=vendor,
        days_pending=days_pending,
    )


def detect_duplicates(cases: list[PaymentCase]) -> set[str]:
    """Flag cases as duplicates based on matching (vendor, amount) pairs
    within the same batch — a simple, explainable stand-in for what a real
    deployment would check against recent transaction history in the
    client's system. Returns the set of case_ids flagged as duplicates
    (all but the first occurrence of each matching pair)."""
    seen = {}
    duplicate_ids = set()
    for case in cases:
        key = (case.vendor, round(case.amount, 2))
        if key in seen:
            duplicate_ids.add(case.case_id)
        else:
            seen[key] = case.case_id
    return duplicate_ids


def classify_case(case: PaymentCase, config: ModuleConfig, is_duplicate: bool) -> Literal["auto_fillable", "needs_review"]:
    if is_duplicate:
        return "needs_review"
    if case.amount > config.high_value_threshold:
        return "needs_review"
    if case.days_pending > config.aged_days_threshold:
        return "needs_review"
    return "auto_fillable"


def generate_comment(case: PaymentCase, config: ModuleConfig) -> str:
    return config.comment_template.format(vendor=case.vendor)


def load_cases_from_csv(filepath: str) -> tuple[list[PaymentCase], list[str]]:
    """Returns (valid_cases, error_messages). Bad rows are skipped and
    reported, not allowed to crash the whole run."""
    cases = []
    errors = []
    with open(filepath, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=2):  # row 1 is the header
            try:
                cases.append(validate_row(row))
            except ValidationError as e:
                case_id = row.get("case_id", "?")
                errors.append(f"row {i} (case_id={case_id}): {e}")
    return cases, errors


def run_batch(cases: list[PaymentCase], config: ModuleConfig, output_csv: str = None):
    duplicate_ids = detect_duplicates(cases)
    results = []

    print(f"{'Case ID':<15} {'Status':<20} {'Detail'}")
    print("-" * 70)

    for case in cases:
        is_dup = case.case_id in duplicate_ids
        status = classify_case(case, config, is_dup)

        if status == "auto_fillable":
            detail = generate_comment(case, config)
        else:
            reasons = []
            if is_dup:
                reasons.append("duplicate")
            if case.amount > config.high_value_threshold:
                reasons.append("high value")
            if case.days_pending > config.aged_days_threshold:
                reasons.append("aged")
            detail = ", ".join(reasons)

        print(f"{case.case_id:<15} {status.upper():<20} {detail}")
        results.append({
            "case_id": case.case_id,
            "amount": case.amount,
            "vendor": case.vendor,
            "days_pending": case.days_pending,
            "is_duplicate": is_dup,
            "status": status,
            "comment_or_reason": detail,
        })

    auto_count = sum(1 for r in results if r["status"] == "auto_fillable")
    review_count = len(results) - auto_count

    print("-" * 70)
    print(f"\nSummary: {len(results)} cases | {auto_count} auto-fillable "
          f"({auto_count/len(results):.0%}) | {review_count} need manual review "
          f"({review_count/len(results):.0%})")

    if output_csv:
        output_path = Path(output_csv)
        output_path.parent.mkdir(exist_ok=True, parents=True)
        with output_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        print(f"\nResults written to {output_path}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cases, errors = load_cases_from_csv(sys.argv[1])
        if errors:
            print(f"Skipped {len(errors)} invalid row(s):")
            for e in errors:
                print(f"  - {e}")
            print()
    else:
        # Demo cases — includes a deliberate vendor+amount repeat to show
        # duplicate detection working, not just a manual flag
        cases = [
            PaymentCase("PI-2026-001", amount=15000, vendor="ABC商事", days_pending=2),
            PaymentCase("PI-2026-002", amount=250000, vendor="XYZ工業", days_pending=5),
            PaymentCase("PI-2026-003", amount=8000, vendor="DEF株式会社", days_pending=20),
            PaymentCase("PI-2026-004", amount=15000, vendor="ABC商事", days_pending=1),  # duplicate of 001
        ]

    run_batch(cases, PI_CONFIG, output_csv="outputs/pi_review_summary.csv")