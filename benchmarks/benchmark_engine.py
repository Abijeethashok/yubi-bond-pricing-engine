"""Repeatable local microbenchmark for one representative bond valuation."""

from __future__ import annotations

import json
import platform
import statistics
import sys
from datetime import date
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bond_engine.conventions import DayCount
from bond_engine.models import Bond
from bond_engine.pricing import dirty_price


def percentile(sorted_values: list[int], p: float) -> int:
    index = min(len(sorted_values) - 1, max(0, round((len(sorted_values) - 1) * p)))
    return sorted_values[index]


def main() -> None:
    iterations = 20_000
    bond = Bond(date(2023, 6, 15), date(2028, 6, 15), 0.04, 2, 100.0, DayCount.ACT_ACT_ISDA)
    settlement = date(2026, 12, 7)
    samples: list[int] = []
    for _ in range(iterations):
        start = perf_counter_ns()
        dirty_price(bond, settlement, 0.045)
        samples.append(perf_counter_ns() - start)
    samples.sort()
    print(json.dumps({
        "python": platform.python_version(),
        "platform": platform.platform(),
        "iterations": iterations,
        "bond": "5-year semiannual fixed-rate bullet, synthetic terms",
        "latency_ns": {
            "mean": round(statistics.fmean(samples)),
            "p50": percentile(samples, 0.50),
            "p95": percentile(samples, 0.95),
            "p99": percentile(samples, 0.99),
        },
        "method": "single-process perf_counter_ns around dirty_price; warmup is not excluded",
    }, indent=2))


if __name__ == "__main__":
    main()
