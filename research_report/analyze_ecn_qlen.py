import pandas as pd
from pathlib import Path
from math import ceil

base = Path("/mnt/d/Research/Congestion_Control/results")

experiments = {
    "Baseline": "experiment_02_websearch_dcqcn",
    "Low_ECN": "parameter_tuning/dcqcn_low_ecn",
    "High_ECN": "parameter_tuning/dcqcn_high_ecn"
}

def percentile_bucket(counts, percentile):
    total = sum(counts)
    target = ceil(total * percentile)
    cumulative = 0

    for bucket, count in enumerate(counts):
        cumulative += count
        if cumulative >= target:
            return bucket

    return len(counts) - 1

summaries = []

for name, folder in experiments.items():
    path = base / folder / "qlen.txt"

    snapshots = {}
    current_time = None

    with path.open() as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            if line.startswith("time:"):
                current_time = int(line.split(":")[1])
                snapshots[current_time] = []
            else:
                values = list(map(int, line.split()))
                snapshots[current_time].append(values)

    if not snapshots:
        raise ValueError(f"{name}: No snapshots found")

    timestamp = max(snapshots)
    rows = snapshots[timestamp]

    if len(rows) != 960:
        raise ValueError(
            f"{name}: Expected 960 interfaces, found {len(rows)}"
        )

    max_bins = max(len(row) - 2 for row in rows)
    counts = [0] * max_bins

    for row in rows:
        for i, count in enumerate(row[2:]):
            counts[i] += count

    total = sum(counts)

    if total != 960000960:
        raise ValueError(
            f"{name}: Unexpected sample count {total}"
        )

    mean = sum(
        count * (i * 1000 + 499.5)
        for i, count in enumerate(counts)
    ) / total

    result = {
        "Configuration": name,
        "Timestamp_ns": timestamp,
        "Interfaces": len(rows),
        "Total_samples": total,
        "Estimated_mean_queue_bytes": mean
    }

    for label, percentile in [
        ("Median", 0.50),
        ("P95", 0.95),
        ("P99", 0.99)
    ]:
        bucket = percentile_bucket(counts, percentile)
        result[f"{label}_lower_bytes"] = bucket * 1000
        result[f"{label}_upper_bytes"] = bucket * 1000 + 999

    max_bucket = max(
        i for i, count in enumerate(counts) if count > 0
    )

    result["Maximum_lower_bytes"] = max_bucket * 1000
    result["Maximum_upper_bytes"] = max_bucket * 1000 + 999

    summaries.append(result)

    print(f"\n===== {name} QUEUE ANALYSIS =====")
    for key, value in result.items():
        print(f"{key}: {value}")

summary_df = pd.DataFrame(summaries)

output = base / "parameter_tuning"
output.mkdir(exist_ok=True)

summary_df.to_csv(
    output / "ecn_qlen_summary.csv",
    index=False
)

print("\n===== QUEUE COMPARISON =====")
print(summary_df.to_string(index=False))

print("\nSaved:", output / "ecn_qlen_summary.csv")
