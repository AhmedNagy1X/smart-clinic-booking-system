"""Race two authenticated requests for the same doctor/time and require one winner."""
import asyncio
import json
import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx

API = os.getenv("CONCURRENCY_TEST_API", "http://api:8000/api")
EMAIL = os.getenv("CONCURRENCY_TEST_EMAIL", "patient@harborclinic.example.com")
PASSWORD = os.getenv("CONCURRENCY_TEST_PASSWORD")


async def main() -> None:
    if not PASSWORD:
        raise SystemExit("Set CONCURRENCY_TEST_PASSWORD to a synthetic account password before running this script")
    async with httpx.AsyncClient(timeout=20) as client:
        login = await client.post(f"{API}/auth/login", json={"email": EMAIL, "password": PASSWORD})
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        doctors = await client.get(f"{API}/doctors", headers=headers)
        doctors.raise_for_status()
        slots = None
        target = None
        start_day = date.today() + timedelta(days=45)
        for offset in range(14):
            day = start_day + timedelta(days=offset)
            if day.weekday() > 4:
                continue
            response = await client.get(f"{API}/doctors/{doctors.json()[0]['id']}/availability?from_date={day.isoformat()}&to_date={day.isoformat()}", headers=headers)
            response.raise_for_status()
            for candidate in response.json():
                if datetime.fromisoformat(candidate["starts_at"]).hour >= 14:
                    target = candidate["starts_at"]
                    break
            if target:
                break
        if not target:
            raise SystemExit("No open future slot was found for the concurrency check")
        payload = {"doctor_id": doctors.json()[0]["id"], "starts_at": target}
        responses = await asyncio.gather(*(client.post(f"{API}/appointments", json=payload, headers=headers) for _ in range(2)))
        results = [response.status_code for response in responses]
        print(json.dumps({"slot": target, "status_codes": results, "one_winner": results.count(201) == 1 and results.count(409) == 1}, indent=2))
        if results.count(201) != 1 or results.count(409) != 1:
            raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
