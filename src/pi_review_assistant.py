"""
Prototype: Payment Items (pi) review assistant.

Scope: Automates the repetitive "review case -> add comment -> approve" pattern
observed in Dataset B (629 occurrences across 5 modules; 'pi' = payment items
was the highest-volume single module at 240 occurrences).

This is a decision-support tool, not a full auto-approver:
- Standard cases are pre-filled with a template comment for one-click confirm
- Unusual cases are flagged for manual review, not auto-approved

Note: actual clipboard/comment content is redacted in the source logs
(text_length present but text_content null), so comment templates here are
business-rule-based placeholders, not reconstructed from real historical data.
"""

import csv
import sys
from dataclasses import dataclass
from typing import Literal


@dataclass
class PaymentCase:
    case_id: str
    amount: float
    vendor: str
    days_pending: int
    is_duplicate_flag: bool


def classify_case(case: PaymentCase) -> Literal["auto_fillable", "needs_review"]:
    """
    Simple, explainable rule set for what's safe to pre-fill vs. what needs
    a human's judgment. Thresholds here are illustrative — in a real deployment
    these would be set with the client's finance team.
    """
    if case.is_duplicate_flag:
        return "needs_review"
    if case.amount > 100_000:
        return "needs_review"
    if case.days_pending > 14:
        return "needs_review"
    return "auto_fillable"


def generate_comment(case: PaymentCase) -> str:
    """Template comment for standard cases — a real deployment would source
    this wording from the client's approved templates, not invent new text."""
    return f"処理完了 — {case.vendor} 宛て、金額確認済み。"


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


def run_batch(cases: list[PaymentCase]):
    auto_count = 0
    review_count = 0

    print(f"{'Case ID':<15} {'Status':<20} {'Detail'}")
    print("-" * 70)

    for case in cases:
        status = classify_case(case)
        if status == "auto_fillable":
            auto_count += 1
            comment = generate_comment(case)
            print(f"{case.case_id:<15} {'AUTO-FILL READY':<20} {comment}")
        else:
            review_count += 1
            reasons = []
            if case.is_duplicate_flag:
                reasons.append("duplicate")
            if case.amount > 100_000:
                reasons.append("high value")
            if case.days_pending > 14:
                reasons.append("aged")
            print(f"{case.case_id:<15} {'NEEDS REVIEW':<20} {', '.join(reasons)}")

    print("-" * 70)
    total = len(cases)
    print(f"\nSummary: {total} cases | {auto_count} auto-fillable "
          f"({auto_count/total:.0%}) | {review_count} need manual review ({review_count/total:.0%})")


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

    run_batch(cases)