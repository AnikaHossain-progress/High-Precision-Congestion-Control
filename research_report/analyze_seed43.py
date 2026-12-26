import pandas as pd
import numpy as np
from pathlib import Path

BASE = Path(
    "/mnt/d/Research/Congestion_Control/results/multiseed/seed43"
)

EXPECTED_FLOWS = 34671
ALGORITHMS = ["hpcc", "dcqcn", "timely"]

columns = [
    "source_ip", "destination_ip", "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns", "actual_fct_ns",
    "standalone_fct_ns"
]

summaries = []
flow_size_summaries = []
category_counts = {}

for algorithm in ALGORITHMS:
    result_dir = BASE / algorithm
    input_file = result_dir / "fct.txt"

    df = pd.read_csv(
        input_file,
        sep=r"\s+",
        header=None,
        names=columns
    )

    if len(df) != EXPECTED_FLOWS:
        raise ValueError(
            f"{algorithm}: expected {EXPECTED_FLOWS}, found {len(df)}"
        )

    if df.isnull().any().any():
        raise ValueError(f"{algorithm}: missing values detected")

    if (df["actual_fct_ns"] <= 0).any():
        raise ValueError(f"{algorithm}: invalid actual FCT")

    if (df["standalone_fct_ns"] <= 0).any():
        raise ValueError(f"{algorithm}: invalid standalone FCT")

    df["actual_fct_ms"] = df["actual_fct_ns"] / 1e6
    df["standalone_fct_ms"] = df["standalone_fct_ns"] / 1e6
    df["slowdown"] = (
        df["actual_fct_ns"] / df["standalone_fct_ns"]
    )

    summary = {
        "algorithm": algorithm.upper(),
        "total_flows": len(df),
        "average_fct_ms": df["actual_fct_ms"].mean(),
        "median_fct_ms": df["actual_fct_ms"].median(),
        "p95_fct_ms": df["actual_fct_ms"].quantile(0.95),
        "p99_fct_ms": df["actual_fct_ms"].quantile(0.99),
        "maximum_fct_ms": df["actual_fct_ms"].max(),
        "average_standalone_fct_ms": df["standalone_fct_ms"].mean(),
        "average_slowdown": df["slowdown"].mean(),
        "median_slowdown": df["slowdown"].median(),
        "minimum_flow_size_bytes": df["flow_size_bytes"].min(),
        "maximum_flow_size_bytes": df["flow_size_bytes"].max()
    }

    pd.DataFrame([summary]).to_csv(
        result_dir / "fct_summary.csv", index=False
    )

    df.to_csv(result_dir / "per_flow_fct.csv", index=False)
    summaries.append(summary)

    def classify(size):
        if size < 100 * 1024:
            return "Short (<100 KiB)"
        elif size < 1024 * 1024:
            return "Medium (100 KiB-1 MiB)"
        return "Large (>=1 MiB)"

    df["flow_category"] = df["flow_size_bytes"].apply(classify)

    grouped = (
        df.groupby("flow_category", sort=False)
        .agg(
            flow_count=("actual_fct_ms", "count"),
            average_fct_ms=("actual_fct_ms", "mean"),
            median_fct_ms=("actual_fct_ms", "median"),
            p95_fct_ms=("actual_fct_ms",
                        lambda x: x.quantile(0.95)),
            p99_fct_ms=("actual_fct_ms",
                        lambda x: x.quantile(0.99)),
            average_slowdown=("slowdown", "mean")
        )
        .reset_index()
    )

    grouped.insert(0, "algorithm", algorithm.upper())

    category_counts[algorithm] = dict(
        zip(grouped["flow_category"], grouped["flow_count"])
    )

    grouped.to_csv(
        result_dir / "flow_size_analysis.csv", index=False
    )

    flow_size_summaries.append(grouped)

    print(f"\n===== {algorithm.upper()} =====")
    for key, value in summary.items():
        if isinstance(value, (float, np.floating)):
            print(f"{key}: {value:.6f}")
        else:
            print(f"{key}: {value}")

if not all(
    category_counts[a] == category_counts["hpcc"]
    for a in ALGORITHMS
):
    raise ValueError("Flow-size category counts differ")

comparison = pd.DataFrame(summaries)
comparison.to_csv(BASE / "comparison_seed43.csv", index=False)

flow_comparison = pd.concat(
    flow_size_summaries, ignore_index=True
)
flow_comparison.to_csv(
    BASE / "flow_size_comparison_seed43.csv", index=False
)

print("\n===== SEED43 ALGORITHM COMPARISON =====")
print(comparison.to_string(index=False))

print("\n===== SEED43 FLOW-SIZE COMPARISON =====")
print(flow_comparison.to_string(index=False))

print("\nAnalysis completed successfully.")
print(f"Saved: {BASE / 'comparison_seed43.csv'}")
print(f"Saved: {BASE / 'flow_size_comparison_seed43.csv'}")
