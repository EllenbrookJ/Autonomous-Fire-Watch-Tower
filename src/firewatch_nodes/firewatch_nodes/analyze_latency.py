#!/usr/bin/env python3
import argparse
import json
from collections import defaultdict
from typing import Dict, List, Tuple


def percentile(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return float("nan")
    if p <= 0:
        return sorted_vals[0]
    if p >= 100:
        return sorted_vals[-1]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def summarize(name: str, vals_ms: List[float]) -> str:
    vals_ms = sorted(vals_ms)
    return (
        f"{name}: n={len(vals_ms)} "
        f"p50={percentile(vals_ms, 50):.2f}ms "
        f"p95={percentile(vals_ms, 95):.2f}ms "
        f"p99={percentile(vals_ms, 99):.2f}ms "
        f"max={vals_ms[-1]:.2f}ms"
        if vals_ms else f"{name}: n=0"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace_jsonl", help="Path to JSONL trace (e.g., /tmp/fw_trace.jsonl)")
    args = ap.parse_args()

    stage_times: Dict[str, Dict[str, List[Tuple[int, int]]]] = defaultdict(lambda: defaultdict(list))

    with open(args.trace_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            evt = json.loads(line)

            trace_id = evt.get("trace_id")
            stage = evt.get("stage")
            t_mono_ns = int(evt.get("t_mono_ns"))
            t0_mono_ns = int(evt.get("t0_mono_ns"))

            if trace_id and stage:
                stage_times[trace_id][stage].append((t_mono_ns, t0_mono_ns))

    per_stage_ms: Dict[str, List[float]] = defaultdict(list)
    derived_ms: Dict[str, List[float]] = defaultdict(list)

    for trace_id, stages in stage_times.items():
        first = {}
        for st, lst in stages.items():
            lst_sorted = sorted(lst, key=lambda x: x[0])
            t_mono_ns, t0_mono_ns = lst_sorted[0]
            first[st] = (t_mono_ns, t0_mono_ns)

            delta_ms = (t_mono_ns - t0_mono_ns) / 1e6
            per_stage_ms[st].append(delta_ms)

        if "sensor_ingest" in first:
            t0 = first["sensor_ingest"][1]
            if "fire_event_signal_out" in first:
                derived_ms["e2e_sensor_to_fire_event"].append((first["fire_event_signal_out"][0] - t0) / 1e6)
            elif "location_estimate_out" in first:
                derived_ms["e2e_sensor_to_location"].append((first["location_estimate_out"][0] - t0) / 1e6)

        if "pushIncident_publish" in first and "incidentAck_received" in first:
            derived_ms["ack_dispatch_incident"].append(
                (first["incidentAck_received"][0] - first["pushIncident_publish"][0]) / 1e6
            )
        if "createAlert_publish" in first and "alertAck_received" in first:
            derived_ms["ack_gateway_alert"].append(
                (first["alertAck_received"][0] - first["createAlert_publish"][0]) / 1e6
            )

        if "fire_event_received" in first and "monitor_complete" in first:
            derived_ms["monitor_fire_to_complete"].append(
                (first["monitor_complete"][0] - first["fire_event_received"][0]) / 1e6
            )

    print("\n=== Per-stage latency (delta from t0_mono_ns) ===")
    for st in sorted(per_stage_ms.keys()):
        print(summarize(st, per_stage_ms[st]))

    print("\n=== Derived metrics ===")
    for name in sorted(derived_ms.keys()):
        print(summarize(name, derived_ms[name]))

    resend_count = 0
    failed_count = 0
    for trace_id, stages in stage_times.items():
        resend_count += len(stages.get("ack_timeout_resend", []))
        failed_count += len(stages.get("monitor_failed_max_retries", []))

    print("\n=== Monitor reliability ===")
    print(f"Total resend events: {resend_count}")
    print(f"Total failures (max retries): {failed_count}")
if __name__ == "__main__":
    main()
