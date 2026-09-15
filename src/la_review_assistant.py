from dataclasses import dataclass
from typing import Literal


@dataclass
class LeaveCase:
    case_id: str
    leave_type: str          # e.g. "annual", "childcare", "caregiving", "maternity"
    duration_days: int
    is_duplicate_flag: bool


SENSITIVE_LEAVE_TYPES = {"childcare", "caregiving", "maternity"}  # legally sensitive — always review


def classify_leave_case(case: LeaveCase) -> Literal["auto_fillable", "needs_review"]:
    if case.is_duplicate_flag:
        return "needs_review"
    if case.leave_type in SENSITIVE_LEAVE_TYPES:
        return "needs_review"  # legal/HR sensitivity — always human review, regardless of duration
    if case.duration_days > 5:  # illustrative threshold — longer leave needs a closer look
        return "needs_review"
    return "auto_fillable"


def generate_leave_comment(case: LeaveCase) -> str:
    return f"承認済み — {case.leave_type}休暇、{case.duration_days}日間を確認しました。"


if __name__ == "__main__":
    leave_cases = [
        LeaveCase("LA-2026-001", leave_type="annual", duration_days=2, is_duplicate_flag=False),
        LeaveCase("LA-2026-002", leave_type="childcare", duration_days=30, is_duplicate_flag=False),
        LeaveCase("LA-2026-003", leave_type="annual", duration_days=10, is_duplicate_flag=False),
        LeaveCase("LA-2026-004", leave_type="compensatory", duration_days=1, is_duplicate_flag=True),
    ]

    for case in leave_cases:
        status = classify_leave_case(case)
        if status == "auto_fillable":
            print(f"[{case.case_id}] AUTO-FILL READY | {generate_leave_comment(case)}")
        else:
            print(f"[{case.case_id}] NEEDS REVIEW | type={case.leave_type}, duration={case.duration_days}")