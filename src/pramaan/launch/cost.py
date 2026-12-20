"""Conservative cost upper bound in integer cents. A planning tool; cannot enforce a bill."""
from __future__ import annotations

import math

# Modal published per-second rates (USD) checked 2026-12-19; re-verify before any approval.
GPU_RATE = {"L4": 0.000206, "A10": 0.000275, "L40S": 0.000553, "A100-40GB": 0.000608}
CPU_CORE_RATE = 0.0000131
RAM_GIB_RATE = 0.00000222


def upper_bound_cents(*, gpu: str = "L4", calls: int, p95_seconds_per_call: float,
                      startup_s: float = 300, idle_s: float = 120, prep_cpu_s: float = 0,
                      cores: float = 2, ram_gib: float = 16, margin_pct: int = 30,
                      other_usd: float = 0.0) -> int:
    per_s = GPU_RATE[gpu] + cores * CPU_CORE_RATE + ram_gib * RAM_GIB_RATE
    gpu_seconds = calls * p95_seconds_per_call + startup_s + idle_s
    prep = prep_cpu_s * (cores * CPU_CORE_RATE + ram_gib * RAM_GIB_RATE)
    usd = (gpu_seconds * per_s + prep + other_usd) * (1 + margin_pct / 100)
    return math.ceil(usd * 100)


def worst_case_cents(*, gpu: str, timeout_s: int, startup_s: int, idle_s: int, attempts: int = 1,
                     cores: float = 2, ram_gib: float = 16, margin_pct: int = 30) -> int:
    """Bound by the maximum approved wall time, not mean page time."""
    per_s = GPU_RATE[gpu] + cores * CPU_CORE_RATE + ram_gib * RAM_GIB_RATE
    return math.ceil((timeout_s + startup_s + idle_s) * attempts * per_s * (1 + margin_pct / 100) * 100)
