"""Aggregate metrics for Twiggy Genie evaluation runs."""

from __future__ import annotations

from typing import Any


def compute_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(records)
    if total == 0:
        return {"total_intents": 0, "pass_rate": 0.0, "checks": {}}

    passed = sum(1 for r in records if r.get("passed"))
    per_check: dict[str, dict[str, int]] = {}
    for rec in records:
        for name, ok in (rec.get("checks") or {}).items():
            bucket = per_check.setdefault(name, {"passed": 0, "total": 0})
            bucket["total"] += 1
            if ok:
                bucket["passed"] += 1

    check_summary = {
        name: {
            "passed": b["passed"],
            "total": b["total"],
            "rate": round(b["passed"] / b["total"], 4) if b["total"] else 0.0,
        }
        for name, b in sorted(per_check.items())
    }
    return {
        "total_intents": total,
        "intents_passed": passed,
        "pass_rate": round(passed / total, 4),
        "checks": check_summary,
    }
