"""Sends normal requests, a few errors and some slow requests to the API.

Usage:
    python scripts/generate_traffic.py                 # 60 seconds against localhost:8000
    python scripts/generate_traffic.py --duration 120 --url http://localhost:8000

Only uses the Python standard library, so no install is needed.
"""
import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(base_url: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        base_url + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--duration", type=int, default=60, help="seconds")
    args = parser.parse_args()

    tasks = ["Buy milk", "Write report", "Fix pipeline", "Study for exam", "Walk the dog"]
    created_ids: list[int] = []
    counts: dict[int, int] = {}
    end = time.time() + args.duration

    print(f"Sending traffic to {args.url} for {args.duration}s ...")
    while time.time() < end:
        r = random.random()
        if r < 0.30:
            status, body = call(args.url, "POST", "/todos", {"title": random.choice(tasks)})
            if status == 201:
                created_ids.append(body["id"])
        elif r < 0.33 and created_ids:
            status, _ = call(args.url, "DELETE", f"/todos/{created_ids.pop(0)}")
        elif r < 0.55:
            status, _ = call(args.url, "GET", "/todos")
        elif r < 0.70 and created_ids:
            status, _ = call(args.url, "GET", f"/todos/{random.choice(created_ids)}")
        elif r < 0.78:
            status, _ = call(args.url, "GET", f"/todos/{random.randint(1000, 9999)}")  # 404
        elif r < 0.83:
            status, _ = call(args.url, "POST", "/todos", {"title": ""})  # 400 warning
        elif r < 0.88:
            status, _ = call(args.url, "GET", "/simulate/error")  # 500 error
        elif r < 0.91:
            status, _ = call(args.url, "GET", f"/simulate/slow?seconds={random.uniform(0.5, 2):.1f}")
        else:
            status, _ = call(args.url, "GET", "/health")

        counts[status] = counts.get(status, 0) + 1
        time.sleep(random.uniform(0.05, 0.3))

    print("Done. Responses by status code:")
    for code in sorted(counts):
        print(f"  {code}: {counts[code]}")


if __name__ == "__main__":
    main()
