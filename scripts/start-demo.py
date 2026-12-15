"""Start the local InvoiceFlow demo and wait for its HTTP services."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


def get_json(url: str, timeout: float = 3.0):
    try:
        with urlopen(url, timeout=timeout) as response:
            return json.load(response)
    except (OSError, URLError, ValueError):
        return None


def main() -> int:
    docker = shutil.which("docker")
    if docker is None:
        print("Docker CLI was not found. Install Docker Desktop and try again.", file=sys.stderr)
        return 1

    daemon = subprocess.run(
        [docker, "info", "--format", "{{.ServerVersion}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if daemon.returncode != 0:
        print("Start Docker Desktop, then run this script again.", file=sys.stderr)
        return 1

    started = subprocess.run(
        [docker, "compose", "up", "--build", "-d"],
        check=False,
    )
    if started.returncode != 0:
        return started.returncode

    endpoints = {
        "API": "http://127.0.0.1:8000/health",
        "n8n": "http://127.0.0.1:5678/healthz",
        "Mailpit": "http://127.0.0.1:8025/api/v1/info",
    }
    ready = {name: False for name in endpoints}
    deadline = time.monotonic() + 120

    while time.monotonic() < deadline:
        for name, url in endpoints.items():
            if not ready[name]:
                ready[name] = get_json(url) is not None
        if all(ready.values()):
            break
        time.sleep(3)

    for name, is_ready in ready.items():
        print(f"{name}: {'OK' if is_ready else 'not ready'}")

    if not all(ready.values()):
        print("Some services did not become ready in 120 seconds. Check `docker compose logs`.", file=sys.stderr)
        return 1

    settings = get_json("http://127.0.0.1:5678/rest/settings")
    if settings and settings.get("data", {}).get("userManagement", {}).get("showSetupOnFirstLoad"):
        print("Create the local n8n owner account at http://127.0.0.1:5678.")

    print("\nInvoiceFlow services are ready:")
    print("  Dashboard: http://127.0.0.1:8000/dashboard/")
    print("  API docs:  http://127.0.0.1:8000/docs")
    print("  n8n:       http://127.0.0.1:5678")
    print("  Mailpit:   http://127.0.0.1:8025")
    print("\nFor local email capture, configure SMTP host `mailpit`, port `1025`, user/password `demo`, and TLS disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
