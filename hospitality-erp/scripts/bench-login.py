#!/usr/bin/env python3
"""Measure login latency against a running API.

Usage:
  .venv/bin/python scripts/bench-login.py --url http://127.0.0.1:8000 \
      --tenant demo --email demo@example.com --password demo-password --runs 20

Prints min / median / p95 in milliseconds. Credentials come from arguments or
HOSPITALITY_BENCH_* environment variables - nothing is hardcoded.
"""
import argparse
import json
import os
import statistics
import time
import urllib.error
import urllib.request


def login_once(url: str, tenant: str, email: str, password: str) -> tuple[int, float]:
    body = json.dumps({"email": email, "password": password, "tenant_code": tenant}).encode()
    request = urllib.request.Request(
        f"{url.rstrip('/')}/api/v1/auth/login",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            status = response.status
            response.read()
    except urllib.error.HTTPError as error:
        status = error.code
        error.read()
    return status, (time.perf_counter() - start) * 1000


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=os.environ.get("HOSPITALITY_BENCH_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--tenant", default=os.environ.get("HOSPITALITY_BENCH_TENANT", ""))
    parser.add_argument("--email", default=os.environ.get("HOSPITALITY_BENCH_EMAIL", ""))
    parser.add_argument("--password", default=os.environ.get("HOSPITALITY_BENCH_PASSWORD", ""))
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()
    if not (args.tenant and args.email and args.password):
        parser.error("tenant, email and password are required (arguments or HOSPITALITY_BENCH_*)")

    samples = []
    for index in range(args.runs):
        status, elapsed = login_once(args.url, args.tenant, args.email, args.password)
        samples.append(elapsed)
        print(f"run {index + 1:02d}: {elapsed:8.1f} ms  status={status}")
    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    print(
        f"\nmin={ordered[0]:.1f} ms  median={statistics.median(ordered):.1f} ms  p95={p95:.1f} ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
