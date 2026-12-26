import pandas as pd
import numpy as np
from pathlib import Path
from math import ceil

BASE = Path("/mnt/d/Research/Congestion_Control")
BASELINE = BASE / "results/nsu_cluster/allreduce/dcqcn"
LOW = BASE / "results/nsu_cluster/parameter_tuning/allreduce/dcqcn_low_ecn"
OUT = BASE / "analysis/nsu_cluster"
OUT.mkdir(parents=True, exist_ok=True)

cols = [
    "source_ip", "destination_ip",
    "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns",
    "fct_ns", "standalone_fct_ns"
]
keys = cols[:6]

def load_fct(folder):
    df = pd.read_csv(folder / "fct.txt", sep=r"\s+", names=cols)
    if df.empty or df[keys].isna().any().any():
        raise ValueError(f"Invalid FCT data: {folder}")
    if df.duplicated(keys).any():
        raise ValueError(f"Duplicate flow keys: {folder}")
    return df

base = load_fct(BASELINE)
low = load_fct(LOW)

a = base.set_index(keys).sort_index()
b = low.set_index(keys).sort_index()

if not a.index.equals(b.index):
    raise ValueError("Baseline and Low ECN flow keys do not match!")

print("===== FLOW VALIDATION =====")
print("Baseline flows:", len(a))
print("Low ECN flows:", len(b))
print("All flow keys matched:", a.index.equals(b.index))

a["fct_ms"] = a["fct_ns"] / 1e6
b["fct_ms"] = b["fct_ns"] / 1e6
a["slowdown"] = a["fct_ns"] / a["standalone_fct_ns"]
b["slowdown"] = b["fct_ns"] / b["standalone_fct_ns"]

print("\n===== FCT SUMMARY =====")
for name, df in [("Baseline", a), ("Low ECN", b)]:
    print(
        f"{name:10s} "
        f"Avg={df.fct_ms.mean():.6f} ms | "
        f"Median={df.fct_ms.median():.6f} ms | "
        f"P95={df.fct_ms.quantile(.95):.6f} ms | "
        f"P99={df.fct_ms.quantile(.99):.6f} ms | "
        f"Max={df.fct_ms.max():.6f} ms | "
        f"Slowdown={df.slowdown.mean():.6f}"
    )

delta = b["fct_ms"] - a["fct_ms"]
improved = int((delta < 0).sum())
worsened = int((delta > 0).sum())
unchanged = int((delta == 0).sum())

paired = pd.DataFrame({
    "baseline_fct_ms": a["fct_ms"],
    "low_ecn_fct_ms": b["fct_ms"],
    "delta_ms": delta,
    "percent_change": (delta / a["fct_ms"]) * 100
})
paired.to_csv(OUT / "allreduce_ecn_paired_low_ecn.csv")

print("\n===== PAIRED FLOW COMPARISON =====")
print("Improved:", improved)
print("Worsened:", worsened)
print("Unchanged:", unchanged)
print(f"Mean paired FCT delta: {delta.mean():.9f} ms")
print(f"Median paired FCT delta: {delta.median():.9f} ms")
print(f"Mean paired percentage change: {paired.percent_change.mean():.6f}%")

def queue_summary(folder):
    snapshots = {}
    with (folder / "qlen.txt").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("time:"):
                timestamp = int(line.split(":")[1])
                snapshots[timestamp] = []
            else:
                snapshots[timestamp].append(list(map(int, line.split())))

    if not snapshots:
        raise ValueError(f"No QLEN snapshots: {folder}")

    timestamp = max(snapshots)
    rows = snapshots[timestamp]

    if len(rows) != 40:
        raise ValueError(f"Expected 40 interfaces, got {len(rows)}")

    max_bins = max(len(row) - 2 for row in rows)
    counts = [0] * max_bins

    for row in rows:
        for i, count in enumerate(row[2:]):
            counts[i] += count

    total = sum(counts)
    if total != 40000040:
        raise ValueError(f"Unexpected QLEN samples: {total}")

    mean = sum(
        count * (i * 1000 + 499.5)
        for i, count in enumerate(counts)
    ) / total

    def percentile(p):
        target = ceil(total * p)
        cumulative = 0
        for i, count in enumerate(counts):
            cumulative += count
            if cumulative >= target:
                return f"{i*1000:,}-{i*1000+999:,} B"

    max_bin = max(i for i, c in enumerate(counts) if c > 0)

    return {
        "monitoring_window_end_ns": timestamp,
        "samples": total,
        "mean_queue_bytes": mean,
        "median_bucket": percentile(.50),
        "p95_bucket": percentile(.95),
        "p99_bucket": percentile(.99),
        "max_bucket": f"{max_bin*1000:,}-{max_bin*1000+999:,} B"
    }

qa = queue_summary(BASELINE)
qb = queue_summary(LOW)

print("\n===== QUEUE SUMMARY =====")
for name, q in [("Baseline", qa), ("Low ECN", qb)]:
    print(name, q)

print(
    f"Mean queue change: "
    f"{(qb['mean_queue_bytes']/qa['mean_queue_bytes']-1)*100:.4f}%"
)

pd.DataFrame([
    {"configuration": "Baseline", **qa},
    {"configuration": "Low ECN", **qb}
]).to_csv(OUT / "allreduce_ecn_queue_summary.csv", index=False)

print("\n===== PFC RECORDS =====")
for name, folder in [("Baseline", BASELINE), ("Low ECN", LOW)]:
    count = sum(1 for line in (folder / "pfc.txt").open() if line.strip())
    print(f"{name}: {count}")

print("\nSaved paired and queue CSV files in:", OUT)
