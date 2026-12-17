import os
import random
from datetime import datetime, timedelta, timezone

import requests

CLICKHOUSE_URL = os.getenv("CLICKHOUSE_URL", "http://localhost:8123")
JOB_NAMES = ["etl_orders", "etl_users", "sync_billing", "daily_report", "clean_logs"]


def generate_rows(count=10):
    now = datetime.now(timezone.utc)
    lines = []

    for _ in range(count):
        job_id = random.choice(JOB_NAMES)
        ts = (now - timedelta(minutes=random.randint(0, 120))).strftime("%Y-%m-%d %H:%M:%S")
        duration = random.randint(5, 600)
        success = "true" if random.random() > 0.2 else "false"
        lines.append(f"{job_id}\t{ts}\t{duration}\t{success}")

    return "\n".join(lines) + "\n"


def main():
    payload = generate_rows(10)
    query = "INSERT INTO job_metrics FORMAT TabSeparated"

    try:
        resp = requests.post(
            CLICKHOUSE_URL,
            params={"query": query},
            data=payload.encode("utf-8"),
            timeout=10,
        )
        resp.raise_for_status()
        print("10 lignes inserees dans job_metrics.")
    except requests.RequestException as exc:
        print(f"Erreur lors de l'ingestion ClickHouse : {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()