"""End-to-end evaluation runner against the live Twiggy Genie `/api/chat` endpoint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evaluations.checks import evaluate_intent
from evaluations.metrics import compute_metrics

DEFAULT_INTENTS = (
    PROJECT_ROOT / "1797832421911-twiggy_genie_v1" / "twiggy_genie_v1" / "intents.json"
)
DEFAULT_REPORT = PROJECT_ROOT / "evaluations" / "reports" / "latest_report.json"


def run_eval(api_url: str, intents_path: Path, limit: int, report_path: Path) -> int:
    intents = json.loads(intents_path.read_text(encoding="utf-8"))[:limit]
    records: list[dict] = []

    with httpx.Client(timeout=60.0) as client:
        for intent in intents:
            payload = {
                "session_id": f"eval_intent_{intent['id']}",
                "message": intent["text"],
                "profile": intent.get("profile") or {},
            }
            resp = client.post(f"{api_url.rstrip('/')}/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            if data.get("error"):
                records.append(
                    {
                        "id": intent["id"],
                        "text": intent["text"],
                        "passed": False,
                        "checks": {},
                        "error": data["error"],
                    }
                )
                continue

            checks = evaluate_intent(intent, data)
            records.append(
                {
                    "id": intent["id"],
                    "text": intent["text"],
                    "passed": all(checks.values()) if checks else True,
                    "checks": checks,
                    "security_warnings": data.get("security_warnings") or [],
                }
            )

    summary = compute_metrics(records)
    output = {"summary": summary, "results": records}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["pass_rate"] == 1.0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Twiggy Genie intent evaluations.")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000/api")
    parser.add_argument("--intents", type=Path, default=DEFAULT_INTENTS)
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    raise SystemExit(run_eval(args.api_url, args.intents, args.limit, args.report))
