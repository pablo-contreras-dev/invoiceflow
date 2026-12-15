"""Create fictional InvoiceFlow records through the API, without n8n setup."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


def load_example(name: str) -> dict:
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def post_invoice(base_url: str, payload: dict, key: str) -> dict:
    request = Request(
        f"{base_url.rstrip('/')}/invoices",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Idempotency-Key": key},
        method="POST",
    )
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="InvoiceFlow API base URL")
    args = parser.parse_args()

    run_id = uuid.uuid4().hex[:10].upper()
    valid_key = f"demo-valid-{run_id}"
    valid_invoice = load_example("invoice-valid.json")
    valid_invoice["invoice_number"] = f"DEMO-{run_id}-VALID"

    review_invoice = load_example("invoice-needs-review.json")
    review_invoice["invoice_number"] = f"DEMO-{run_id}-REVIEW"

    try:
        valid = post_invoice(args.api_url, valid_invoice, valid_key)
        replay = post_invoice(args.api_url, valid_invoice, valid_key)
        review = post_invoice(args.api_url, review_invoice, f"demo-review-{run_id}")
        duplicate = post_invoice(args.api_url, valid_invoice, f"demo-duplicate-{run_id}")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"API returned HTTP {exc.code}: {detail}", file=sys.stderr)
        return 1
    except URLError as exc:
        print(f"Could not reach the API at {args.api_url}: {exc.reason}", file=sys.stderr)
        print("Start the services with `python scripts/start-demo.py` first.", file=sys.stderr)
        return 1

    result = {
        "valid_invoice": {"status": valid["status"], "id": valid["id"]},
        "same_key_retry": {
            "replayed": replay["replayed"],
            "same_id": replay["id"] == valid["id"],
        },
        "total_mismatch": {"status": review["status"], "reasons": review["reasons"]},
        "possible_duplicate": {
            "status": duplicate["status"],
            "reasons": duplicate["reasons"],
            "duplicate_of_id": duplicate["duplicate_of_id"],
        },
        "dashboard": "http://127.0.0.1:8000/dashboard/",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
