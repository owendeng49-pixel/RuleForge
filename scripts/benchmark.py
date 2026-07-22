from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.engine import execute_rules
from app.templates_data import shipping_template


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark deterministic RuleForge evaluations.")
    parser.add_argument("--runs", type=int, default=10_000)
    args = parser.parse_args()

    project = shipping_template()
    scenario = {"customer_type": "premium", "order_total": 75, "oversized": False, "coupon": "WELCOME10"}
    samples = []
    for _ in range(args.runs):
        start = time.perf_counter_ns()
        execute_rules(scenario, project["inputs"], project["rules"])
        samples.append((time.perf_counter_ns() - start) / 1_000_000)

    print(f"runs: {args.runs}")
    print(f"median_ms: {statistics.median(samples):.4f}")
    print(f"p95_ms: {sorted(samples)[int(len(samples) * .95) - 1]:.4f}")
    print(f"max_ms: {max(samples):.4f}")


if __name__ == "__main__":
    main()
