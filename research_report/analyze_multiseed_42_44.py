import pandas as pd
import numpy as np
from pathlib import Path
from math import sqrt
from scipy.stats import t

BASE = Path("/mnt/d/Research/Congestion_Control")
OUT = BASE / "analysis/multiseed_42_44"
OUT.mkdir(parents=True, exist_ok=True)

SEEDS = {42: 34861, 43: 34671, 44: 34225}
ALGORITHMS = ["hpcc", "dcqcn", "timely"]

COLS = [
    "source_ip", "destination_ip", "source_port",
    "destination_port", "flow_size_bytes",
    "start_time_ns", "actual_fct_ns", "standalone_fct_ns"
]

KEYS = [
    "source_ip", "destination_ip", "source_port",
    "destination_port", "flow_size_bytes", "start_time_ns"
]

per_seed = []
flow_size_results = []
paired_results = []
queue_results = []

# ---------- FCT ANALYSIS ----------

for seed, expected in SEEDS.items():
    seed_dir = BASE / f"results/multiseed/seed{seed}"
    frames = {}

    for alg in ALGORITHMS:
        path = seed_dir / alg / "fct.txt"
        df = pd.read_csv(path, sep=r"\s+", header=None, names=COLS)

        if len(df) != expected:
            raise ValueError(
                f"Seed {seed} {alg}: expected {expected}, got {len(df)}"
            )

        if df.isnull().any().any():
            raise ValueError(f"Missing values: seed {seed}, {alg}")

        if (df["actual_fct_ns"] <= 0).any():
            raise ValueError(f"Invalid FCT: seed {seed}, {alg}")

        if df.duplicated(KEYS).any():
            raise ValueError(f"Duplicate flow keys: seed {seed}, {alg}")

        df["fct_ms"] = df["actual_fct_ns"] / 1e6
        df["standalone_fct_ms"] = df["standalone_fct_ns"] / 1e6
        df["slowdown"] = (
            df["actual_fct_ns"] / df["standalone_fct_ns"]
        )

        frames[alg] = df

        per_seed.append({
            "seed": seed,
            "algorithm": alg.upper(),
            "flows": len(df),
            "avg_fct_ms": df["fct_ms"].mean(),
            "median_fct_ms": df["fct_ms"].median(),
            "p95_fct_ms": df["fct_ms"].quantile(.95),
            "p99_fct_ms": df["fct_ms"].quantile(.99),
            "max_fct_ms": df["fct_ms"].max(),
            "avg_slowdown": df["slowdown"].mean()
        })

        def category(size):
            if size < 100 * 1024:
                return "Short"
            elif size < 1024 * 1024:
                return "Medium"
            return "Large"

        df["flow_category"] = df["flow_size_bytes"].apply(category)

        grouped = df.groupby("flow_category").agg(
            flows=("fct_ms", "count"),
            avg_fct_ms=("fct_ms", "mean"),
            median_fct_ms=("fct_ms", "median"),
            p95_fct_ms=("fct_ms", lambda x: x.quantile(.95)),
            p99_fct_ms=("fct_ms", lambda x: x.quantile(.99))
        ).reset_index()

        grouped.insert(0, "algorithm", alg.upper())
        grouped.insert(0, "seed", seed)
        flow_size_results.append(grouped)

    # Paired flow-level comparison within each seed
    for a, b in [
        ("hpcc", "dcqcn"),
        ("hpcc", "timely"),
        ("dcqcn", "timely")
    ]:
        left = frames[a][KEYS + ["fct_ms"]].rename(
            columns={"fct_ms": "fct_a"}
        )
        right = frames[b][KEYS + ["fct_ms"]].rename(
            columns={"fct_ms": "fct_b"}
        )

        paired = left.merge(
            right, on=KEYS, how="inner", validate="one_to_one"
        )

        if len(paired) != expected:
            raise ValueError(
                f"Seed {seed}: unmatched flows for {a} vs {b}: "
                f"{len(paired)}"
            )

        delta = paired["fct_b"] - paired["fct_a"]

        paired_results.append({
            "seed": seed,
            "comparison": f"{a.upper()} vs {b.upper()}",
            "matched_flows": len(paired),
            "mean_delta_b_minus_a_ms": delta.mean(),
            "median_delta_ms": delta.median(),
            "a_faster_flows": int((delta > 0).sum()),
            "b_faster_flows": int((delta < 0).sum()),
            "equal_flows": int((delta == 0).sum())
        })

# ---------- ACROSS-SEED STATISTICS ----------

seed_df = pd.DataFrame(per_seed)
seed_df.to_csv(OUT / "fct_per_seed.csv", index=False)

metrics = [
    "avg_fct_ms", "median_fct_ms", "p95_fct_ms",
    "p99_fct_ms", "max_fct_ms", "avg_slowdown"
]

aggregate = []

for alg in ALGORITHMS:
    subset = seed_df[seed_df.algorithm == alg.upper()]

    for metric in metrics:
        values = subset[metric].to_numpy()
        n = len(values)
        mean = values.mean()
        sd = values.std(ddof=1)
        margin = t.ppf(.975, n - 1) * sd / sqrt(n)

        aggregate.append({
            "algorithm": alg.upper(),
            "metric": metric,
            "seeds": n,
            "mean_across_seeds": mean,
            "std_across_seeds": sd,
            "ci95_lower": mean - margin,
            "ci95_upper": mean + margin
        })

aggregate_df = pd.DataFrame(aggregate)
aggregate_df.to_csv(OUT / "fct_across_seed_statistics.csv", index=False)

pd.concat(flow_size_results).to_csv(
    OUT / "flow_size_per_seed.csv", index=False
)

pd.DataFrame(paired_results).to_csv(
    OUT / "paired_comparison_per_seed.csv", index=False
)

# ---------- QUEUE ANALYSIS ----------

def percentile_bucket(counts, percentile):
    target = int(np.ceil(sum(counts) * percentile))
    cumulative = 0
    for i, count in enumerate(counts):
        cumulative += count
        if cumulative >= target:
            return i
    return len(counts) - 1

for seed in SEEDS:
    for alg in ALGORITHMS:
        path = BASE / f"results/multiseed/seed{seed}/{alg}/qlen.txt"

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
                    snapshots[current_time].append(
                        list(map(int, line.split()))
                    )

        if not snapshots:
            raise ValueError(f"No QLEN snapshots: seed {seed}, {alg}")

        timestamp = max(snapshots)
        rows = snapshots[timestamp]

        if len(rows) != 960:
            raise ValueError(
                f"Seed {seed} {alg}: expected 960 interfaces, "
                f"found {len(rows)}"
            )

        bins = max(len(row) - 2 for row in rows)
        counts = [0] * bins

        for row in rows:
            for i, count in enumerate(row[2:]):
                counts[i] += count

        total = sum(counts)
        if total != 960000960:
            raise ValueError(
                f"Seed {seed} {alg}: unexpected QLEN samples {total}"
            )

        mean = sum(
            count * (i * 1000 + 499.5)
            for i, count in enumerate(counts)
        ) / total

        max_bucket = max(i for i, count in enumerate(counts) if count > 0)

        result = {
            "seed": seed,
            "algorithm": alg.upper(),
            "timestamp_ns": timestamp,
            "interfaces": len(rows),
            "total_samples": total,
            "estimated_mean_queue_bytes": mean,
            "median_bucket_lower_bytes":
                percentile_bucket(counts, .50) * 1000,
            "p95_bucket_lower_bytes":
                percentile_bucket(counts, .95) * 1000,
            "p99_bucket_lower_bytes":
                percentile_bucket(counts, .99) * 1000,
            "maximum_bucket_lower_bytes": max_bucket * 1000,
            "maximum_bucket_upper_bytes": max_bucket * 1000 + 999
        }

        queue_results.append(result)

queue_df = pd.DataFrame(queue_results)
queue_df.to_csv(OUT / "queue_per_seed.csv", index=False)

queue_aggregate = queue_df.groupby("algorithm").agg(
    seeds=("seed", "count"),
    mean_queue_across_seeds=("estimated_mean_queue_bytes", "mean"),
    sd_queue_across_seeds=("estimated_mean_queue_bytes", "std"),
    mean_max_queue_bucket=("maximum_bucket_lower_bytes", "mean")
).reset_index()

queue_aggregate.to_csv(
    OUT / "queue_across_seed_statistics.csv", index=False
)

# ---------- FINAL REPORT ----------

print("\n===== FCT PER SEED =====")
print(seed_df.round(6).to_string(index=False))

print("\n===== FCT ACROSS-SEED STATISTICS =====")
print(aggregate_df.round(6).to_string(index=False))

print("\n===== PAIRED FLOW COMPARISON =====")
print(pd.DataFrame(paired_results).round(6).to_string(index=False))

print("\n===== QUEUE PER SEED =====")
print(queue_df.round(2).to_string(index=False))

print("\n===== QUEUE ACROSS SEEDS =====")
print(queue_aggregate.round(2).to_string(index=False))

print("\nAnalysis completed successfully.")
print(f"Output directory: {OUT}")
