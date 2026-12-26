import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from math import ceil

BASE = Path("/mnt/d/Research/Congestion_Control")
RESULTS = BASE / "results/nsu_cluster"
OUT = BASE / "analysis/nsu_cluster"
OUT.mkdir(parents=True, exist_ok=True)

WORKLOADS = ["background", "allreduce", "incast"]
ALGORITHMS = ["hpcc", "dcqcn", "timely"]

COLUMNS = [
    "source_ip", "destination_ip",
    "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns",
    "fct_ns", "standalone_fct_ns"
]

fct_results = []
size_results = []
queue_results = []
pfc_results = []

def percentile_bucket(counts, percentile):
    total = sum(counts)
    target = ceil(total * percentile)
    cumulative = 0

    for i, count in enumerate(counts):
        cumulative += count
        if cumulative >= target:
            return i
    return len(counts) - 1

for workload in WORKLOADS:
    for alg in ALGORITHMS:
        folder = RESULTS / workload / alg

        # ---------- FCT ----------
        fct_file = folder / "fct.txt"
        df = pd.read_csv(
            fct_file, sep=r"\s+",
            names=COLUMNS
        )

        if df.empty:
            raise ValueError(f"Empty FCT: {fct_file}")

        if (df["standalone_fct_ns"] <= 0).any():
            raise ValueError(f"Invalid standalone FCT: {fct_file}")

        df["fct_ms"] = df["fct_ns"] / 1e6
        df["standalone_fct_ms"] = df["standalone_fct_ns"] / 1e6
        df["slowdown"] = df["fct_ns"] / df["standalone_fct_ns"]

        fct_results.append({
            "workload": workload,
            "algorithm": alg.upper(),
            "flows": len(df),
            "avg_fct_ms": df["fct_ms"].mean(),
            "median_fct_ms": df["fct_ms"].median(),
            "p95_fct_ms": df["fct_ms"].quantile(0.95),
            "p99_fct_ms": df["fct_ms"].quantile(0.99),
            "max_fct_ms": df["fct_ms"].max(),
            "avg_slowdown": df["slowdown"].mean()
        })

        # Flow-size groups
        conditions = [
            df["flow_size_bytes"] < 100 * 1024,
            (df["flow_size_bytes"] >= 100 * 1024) &
            (df["flow_size_bytes"] < 1024 * 1024),
            df["flow_size_bytes"] >= 1024 * 1024
        ]

        for label, condition in zip(
            ["Short", "Medium", "Large"], conditions
        ):
            group = df[condition]
            if len(group):
                size_results.append({
                    "workload": workload,
                    "algorithm": alg.upper(),
                    "flow_category": label,
                    "flows": len(group),
                    "avg_fct_ms": group["fct_ms"].mean(),
                    "median_fct_ms": group["fct_ms"].median(),
                    "p95_fct_ms": group["fct_ms"].quantile(0.95),
                    "avg_slowdown": group["slowdown"].mean()
                })

        # ---------- QLEN ----------
        qfile = folder / "qlen.txt"
        snapshots = {}
        timestamp = None

        with qfile.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                if line.startswith("time:"):
                    timestamp = int(line.split(":")[1])
                    snapshots[timestamp] = []
                else:
                    snapshots[timestamp].append(
                        list(map(int, line.split()))
                    )

        if not snapshots:
            raise ValueError(f"No QLEN snapshots: {qfile}")

        timestamp = max(snapshots)
        rows = snapshots[timestamp]

        if len(rows) != 40:
            raise ValueError(
                f"{workload}/{alg}: expected 40 interfaces, "
                f"found {len(rows)}"
            )

        max_bins = max(len(row) - 2 for row in rows)
        counts = [0] * max_bins

        for row in rows:
            for i, count in enumerate(row[2:]):
                counts[i] += count

        total = sum(counts)

        if total != 40000040:
            raise ValueError(
                f"{workload}/{alg}: unexpected samples {total}"
            )

        # Existing simulator histogram uses 1000-byte buckets.
        mean_bytes = sum(
            count * (i * 1000 + 499.5)
            for i, count in enumerate(counts)
        ) / total

        result = {
            "workload": workload,
            "algorithm": alg.upper(),
            "monitoring_window_end_ns": timestamp,
            "interfaces": len(rows),
            "total_samples": total,
            "estimated_mean_queue_bytes": mean_bytes
        }

        for label, p in [
            ("median", 0.50),
            ("p95", 0.95),
            ("p99", 0.99)
        ]:
            b = percentile_bucket(counts, p)
            result[f"{label}_lower_bytes"] = b * 1000
            result[f"{label}_upper_bytes"] = b * 1000 + 999

        nonzero = [i for i, c in enumerate(counts) if c > 0]
        max_bucket = max(nonzero)

        result["max_bucket_lower_bytes"] = max_bucket * 1000
        result["max_bucket_upper_bytes"] = max_bucket * 1000 + 999

        queue_results.append(result)

        # PFC records
        pfc_file = folder / "pfc.txt"
        pfc_rows = sum(
            1 for line in pfc_file.open()
            if line.strip()
        ) if pfc_file.exists() else 0

        pfc_results.append({
            "workload": workload,
            "algorithm": alg.upper(),
            "pfc_records": pfc_rows
        })

# Save CSV files
fct_df = pd.DataFrame(fct_results)
size_df = pd.DataFrame(size_results)
queue_df = pd.DataFrame(queue_results)
pfc_df = pd.DataFrame(pfc_results)

fct_df.to_csv(OUT / "fct_summary.csv", index=False)
size_df.to_csv(OUT / "flow_size_summary.csv", index=False)
queue_df.to_csv(OUT / "queue_summary.csv", index=False)
pfc_df.to_csv(OUT / "pfc_summary.csv", index=False)

# FCT comparison plot
for workload in WORKLOADS:
    data = fct_df[fct_df["workload"] == workload]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(data["algorithm"], data["avg_fct_ms"])
    ax.set_ylabel("Average FCT (ms)")
    ax.set_title(f"{workload.title()} - Average FCT")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / f"{workload}_avg_fct.png", dpi=300)
    plt.close(fig)

# Queue comparison plot
for workload in WORKLOADS:
    data = queue_df[queue_df["workload"] == workload]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        data["algorithm"],
        data["estimated_mean_queue_bytes"] / 1000
    )
    ax.set_ylabel("Estimated mean queue (KB)")
    ax.set_title(f"{workload.title()} - Mean Queue Occupancy")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / f"{workload}_mean_queue.png", dpi=300)
    plt.close(fig)

print("\n===== FCT SUMMARY =====")
print(fct_df.round(5).to_string(index=False))

print("\n===== FLOW SIZE SUMMARY =====")
print(size_df.round(5).to_string(index=False))

print("\n===== QUEUE SUMMARY =====")
print(queue_df.round(2).to_string(index=False))

print("\n===== PFC SUMMARY =====")
print(pfc_df.to_string(index=False))

print(f"\nAll analysis files saved in: {OUT}")
