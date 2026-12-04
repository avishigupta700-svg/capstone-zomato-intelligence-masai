"""Check the eight official generator outputs before starting Part A."""

import csv
import json
from pathlib import Path


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def verify(data):
    files = (
        "orders.csv",
        "restaurants.csv",
        "customers.csv",
        "anomaly_truth.csv",
        "interactions.csv",
        "tickets.csv",
        "help_center.json",
        "golden_set.json",
    )
    missing = [name for name in files if not (data / name).is_file()]
    if missing:
        raise ValueError("Missing generator outputs: " + ", ".join(missing))

    orders = read_csv(data / "orders.csv")
    ids = {row["order_id"] for row in orders}
    distinct_rows = {tuple(row.items()) for row in orders}
    anomaly_ids = [row["order_id"] for row in read_csv(data / "anomaly_truth.csv")]
    tickets = read_csv(data / "tickets.csv")
    policies = json.loads((data / "help_center.json").read_text(encoding="utf-8"))
    golden = json.loads((data / "golden_set.json").read_text(encoding="utf-8"))
    policy_ids = {doc["doc_id"] for doc in policies}
    checks = [
        ("Raw orders", len(orders), 12400),
        ("Unique order IDs", len(ids), 12000),
        ("Exact duplicate rows", len(orders) - len(distinct_rows), 400),
        ("Anomaly truth rows", len(anomaly_ids), 120),
        ("Distinct anomaly IDs present in orders", len(set(anomaly_ids) & ids), 120),
        ("Tickets", len(tickets), 600),
        ("Ticket categories", len({row["category"] for row in tickets}), 6),
        ("Policy documents", len(policies), 18),
        ("Distinct policy IDs", len(policy_ids), 18),
        ("Golden questions", len(golden), 16),
        (
            "Golden questions with a matching policy",
            sum(query["expected_doc_id"] in policy_ids for query in golden),
            16,
        ),
    ]
    failures = []
    for label, observed, expected in checks:
        print(f"{label}: {observed} (expected {expected})")
        if observed != expected:
            failures.append(label)
    if failures:
        raise ValueError("Unexpected generator output: " + ", ".join(failures))


if __name__ == "__main__":
    try:
        verify(Path("data"))
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(str(error))
