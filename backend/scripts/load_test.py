"""Small repeatable authenticated search/availability load check (100 sessions)."""
import asyncio
import json
import os
import statistics
import time
from datetime import date, timedelta

import httpx

API = os.getenv("LOAD_TEST_API", "http://api:8000/api")
EMAIL = os.getenv("LOAD_TEST_EMAIL", "patient@harborclinic.example.com")
PASSWORD = os.getenv("LOAD_TEST_PASSWORD")
USERS = int(os.getenv("LOAD_TEST_USERS", "100"))


async def main() -> None:
    if not PASSWORD:
        raise SystemExit("Set LOAD_TEST_PASSWORD to a synthetic account password before running this script")
    limits = httpx.Limits(max_connections=250, max_keepalive_connections=100)
    async with httpx.AsyncClient(timeout=20, limits=limits) as client:
        async def login_one():
            response = await client.post(f"{API}/auth/login", json={"email": EMAIL, "password": PASSWORD})
            response.raise_for_status()
            return response.json()["access_token"]

        tokens = await asyncio.gather(*(login_one() for _ in range(USERS)))
        doctor_response = await client.get(f"{API}/doctors", headers={"Authorization": f"Bearer {tokens[0]}"})
        doctor_response.raise_for_status()
        doctor_id = doctor_response.json()[0]["id"]
        first = date.today() + timedelta(days=1)
        last = first + timedelta(days=13)
        endpoints = [
            ("doctor_search", f"{API}/doctors?q=Dr",),
            ("available_slots", f"{API}/doctors/{doctor_id}/availability?from_date={first.isoformat()}&to_date={last.isoformat()}"),
        ]
        observations: dict[str, list[float]] = {name: [] for name, _ in endpoints}
        errors: list[str] = []

        async def hit(name: str, url: str, token: str):
            began = time.perf_counter()
            response = await client.get(url, headers={"Authorization": f"Bearer {token}"})
            elapsed = (time.perf_counter() - began) * 1000
            if response.status_code != 200:
                errors.append(f"{name}:{response.status_code}")
            observations[name].append(elapsed)

        start = time.perf_counter()
        await asyncio.gather(*(hit(name, url, token) for token in tokens for name, url in endpoints))
        total_seconds = time.perf_counter() - start
        summary = {}
        for name, samples in observations.items():
            sorted_samples = sorted(samples)
            p95 = sorted_samples[min(len(sorted_samples)-1, int(len(sorted_samples)*0.95))]
            summary[name] = {"requests": len(samples), "p50_ms": round(statistics.median(samples), 1), "p95_ms": round(p95, 1), "max_ms": round(max(samples), 1)}
        print(json.dumps({"concurrent_authenticated_users": USERS, "requests_per_endpoint": USERS, "elapsed_seconds": round(total_seconds, 2), "results": summary, "errors": errors}, indent=2))
        if errors or any(stats["p95_ms"] >= 2000 for stats in summary.values()):
            raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
