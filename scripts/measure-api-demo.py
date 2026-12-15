"""Measure local API round-trip latency across repeatable demo scenarios."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import uuid
from collections import Counter, defaultdict
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def load_example(name: str) -> dict:
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def post_invoice(base_url: str, payload: dict, key: str) -> tuple[dict, float]:
    request = Request(
        f"{base_url.rstrip('/')}/invoices",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Idempotency-Key": key},
        method="POST",
    )
    started = time.perf_counter()
    with urlopen(request, timeout=15) as response:
        result = json.load(response)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return result, elapsed_ms


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="InvoiceFlow API base URL")
    parser.add_argument("--runs", type=int, default=5, help="Number of repetitions per scenario (default: 5)")
    args = parser.parse_args()
    if args.runs < 3 or args.runs > 50:
        parser.error("--runs must be between 3 and 50")

    measurements: dict[str, list[float]] = defaultdict(list)
    observed: dict[str, Counter[str]] = defaultdict(Counter)
    run_id = uuid.uuid4().hex[:8].upper()

    try:
        for iteration in range(1, args.runs + 1):
            suffix = f"{run_id}-{iteration:02d}"
            valid = load_example("invoice-valid.json")
            valid["invoice_number"] = f"BENCH-{suffix}-VALID"
            valid_key = f"bench-valid-{suffix}"

            response, elapsed = post_invoice(args.api_url, valid, valid_key)
            measurements["valid_create"].append(elapsed)
            observed["valid_create"][response["status"]] += 1

            response, elapsed = post_invoice(args.api_url, valid, valid_key)
            measurements["idempotent_replay"].append(elapsed)
            observed["idempotent_replay"][str(response["replayed"]).lower()] += 1

            review = load_example("invoice-needs-review.json")
            review["invoice_number"] = f"BENCH-{suffix}-REVIEW"
            response, elapsed = post_invoice(args.api_url, review, f"bench-review-{suffix}")
            measurements["total_mismatch"].append(elapsed)
            observed["total_mismatch"][response["status"]] += 1

            response, elapsed = post_invoice(args.api_url, valid, f"bench-duplicate-{suffix}")
            measurements["possible_duplicate"].append(elapsed)
            observed["possible_duplicate"][response["status"]] += 1
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"API returned HTTP {exc.code}: {detail}", file=sys.stderr)
        return 1
    except URLError as exc:
        print(f"Could not reach the API at {args.api_url}: {exc.reason}", file=sys.stderr)
        print("Start the services with `python scripts/start-demo.py` first.", file=sys.stderr)
        return 1

    summary = {}
    for scenario, samples in measurements.items():
        summary[scenario] = {
            "runs": len(samples),
            "median_ms": round(statistics.median(samples), 2),
            "min_ms": round(min(samples), 2),
            "max_ms": round(max(samples), 2),
            "observed": dict(observed[scenario]),
        }

    print(json.dumps({
        "measurement_scope": "Python client round trip to the local InvoiceFlow API; excludes n8n, email, and manual processing",
        "runs_per_scenario": args.runs,
        "results": summary,
        "dashboard": "http://127.0.0.1:8000/dashboard/",
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
