import pandas as pd
from pathlib import Path
from math import ceil

base = Path("/mnt/d/Research/Congestion_Control/results")

experiments = {
    "HPCC": "experiment_01_websearch_hpcc",
    "DCQCN": "experiment_02_websearch_dcqcn",
    "TIMELY": "experiment_03_websearch_timely"
}

summaries = []
distributions = []

def percentile_bucket(counts, percentile):
    total = sum(counts)
    target = ceil(total * percentile)
    cumulative = 0

    for bucket, count in enumerate(counts):
        cumulative += count
        if cumulative >= target:
            return bucket

    return len(counts) - 1

for algorithm, folder in experiments.items():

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
        raise ValueError(f"{algorithm}: No snapshots found")

    timestamp = max(snapshots)
    rows = snapshots[timestamp]

    if len(rows) != 960:
        raise ValueError(
            f"{algorithm}: Expected 960 interfaces, found {len(rows)}"
        )

    max_bins = max(len(row) - 2 for row in rows)
    counts = [0] * max_bins

    for row in rows:
        for i, count in enumerate(row[2:]):
            counts[i] += count

    total = sum(counts)

    if total != 960000960:
        raise ValueError(
            f"{algorithm}: Unexpected sample count {total}"
        )

    # Approximate mean using bucket midpoints.
    estimated_mean = sum(
        count * (i * 1000 + 499.5)
        for i, count in enumerate(counts)
    ) / total

    result = {
        "algorithm": algorithm,
        "timestamp_ns": timestamp,
        "interfaces": len(rows),
        "total_samples": total,
        "estimated_mean_queue_bytes": estimated_mean
    }

    for label, percentile in [
        ("median", 0.50),
        ("p95", 0.95),
        ("p99", 0.99)
    ]:
        bucket = percentile_bucket(counts, percentile)
        result[f"{label}_bucket_lower_bytes"] = bucket * 1000
        result[f"{label}_bucket_upper_bytes"] = bucket * 1000 + 999

    max_bucket = max(i for i, count in enumerate(counts) if count > 0)
    result["maximum_bucket_lower_bytes"] = max_bucket * 1000
    result["maximum_bucket_upper_bytes"] = max_bucket * 1000 + 999

    summaries.append(result)

    for bucket, count in enumerate(counts):
        if count > 0:
            distributions.append({
                "algorithm": algorithm,
                "queue_bucket_lower_bytes": bucket * 1000,
                "queue_bucket_upper_bytes": bucket * 1000 + 999,
                "sample_count": count,
                "sample_percentage": count / total * 100
            })

    print(f"\n===== {algorithm} QUEUE ANALYSIS =====")
    for key, value in result.items():
        print(f"{key}: {value}")

summary_df = pd.DataFrame(summaries)
distribution_df = pd.DataFrame(distributions)

summary_df.to_csv(base / "qlen_summary_all.csv", index=False)
distribution_df.to_csv(
    base / "qlen_distribution_all.csv", index=False
)

print("\n===== ALL ALGORITHMS =====")
print(summary_df.to_string(index=False))

print("\nSaved:")
print(base / "qlen_summary_all.csv")
print(base / "qlen_distribution_all.csv")
