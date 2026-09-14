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
from dataclasses import dataclass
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
    is_duplicate_flag: bool


def classify_case(case: PaymentCase, config: ModuleConfig) -> Literal["auto_fillable", "needs_review"]:
    if case.is_duplicate_flag:
        return "needs_review"
    if case.amount > config.high_value_threshold:
        return "needs_review"
    if case.days_pending > config.aged_days_threshold:
        return "needs_review"
    return "auto_fillable"


def generate_comment(case: PaymentCase, config: ModuleConfig) -> str:
    return config.comment_template.format(vendor=case.vendor)


def load_cases_from_csv(filepath: str) -> list[PaymentCase]:
    cases = []
    with open(filepath, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cases.append(PaymentCase(
                case_id=row["case_id"],
                amount=float(row["amount"]),
                vendor=row["vendor"],
                days_pending=int(row["days_pending"]),
                is_duplicate_flag=row["is_duplicate_flag"].lower() == "true",
            ))
    return cases


def run_batch(cases: list[PaymentCase], config: ModuleConfig, output_csv: str = None):
    results = []

    print(f"{'Case ID':<15} {'Status':<20} {'Detail'}")
    print("-" * 70)

    for case in cases:
        status = classify_case(case, config)
        if status == "auto_fillable":
            comment = generate_comment(case, config)
            detail = comment
        else:
            reasons = []
            if case.is_duplicate_flag:
                reasons.append("duplicate")
            if case.amount > config.high_value_threshold:
                reasons.append("high value")
            if case.days_pending > config.aged_days_threshold:
                reasons.append("aged")
            comment = ""
            detail = ", ".join(reasons)

        print(f"{case.case_id:<15} {status.upper():<20} {detail}")
        results.append({
            "case_id": case.case_id,
            "amount": case.amount,
            "vendor": case.vendor,
            "days_pending": case.days_pending,
            "is_duplicate": case.is_duplicate_flag,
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
        cases = load_cases_from_csv(sys.argv[1])
    else:
        cases = [
            PaymentCase("PI-2026-001", amount=15000, vendor="ABC商事", days_pending=2, is_duplicate_flag=False),
            PaymentCase("PI-2026-002", amount=250000, vendor="XYZ工業", days_pending=5, is_duplicate_flag=False),
            PaymentCase("PI-2026-003", amount=8000, vendor="DEF株式会社", days_pending=20, is_duplicate_flag=False),
            PaymentCase("PI-2026-004", amount=12000, vendor="GHI商店", days_pending=1, is_duplicate_flag=True),
        ]

    run_batch(cases, PI_CONFIG, output_csv="outputs/pi_review_summary.csv")