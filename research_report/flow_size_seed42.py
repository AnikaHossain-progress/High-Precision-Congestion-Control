import pandas as pd
from pathlib import Path

base = Path(
    "/mnt/d/Research/Congestion_Control/results/multiseed/seed42"
)

algorithms = ["hpcc", "dcqcn", "timely"]

all_summaries = []
category_counts = {}

for algorithm in algorithms:
    path = base / algorithm / "per_flow_fct.csv"
    df = pd.read_csv(path)

    # Normalize column names
    if algorithm == "dcqcn":
        df = df.rename(columns={
            "size_bytes": "flow_size_bytes",
            "fct_ms": "actual_fct_ms"
        })

    required = [
        "flow_size_bytes",
        "actual_fct_ms",
        "slowdown"
    ]

    if not all(col in df.columns for col in required):
        raise ValueError(f"Missing columns in {algorithm}")

    if len(df) != 34861:
        raise ValueError(
            f"{algorithm}: expected 34861 flows, found {len(df)}"
        )

    if df[required].isnull().any().any():
        raise ValueError(f"Missing values in {algorithm}")

    if (df["actual_fct_ms"] <= 0).any():
        raise ValueError(f"Invalid FCT values in {algorithm}")

    def classify(size):
        if size < 100 * 1024:
            return "Short (<100 KiB)"
        elif size < 1024 * 1024:
            return "Medium (100 KiB-1 MiB)"
        return "Large (>=1 MiB)"

    df["flow_category"] = df["flow_size_bytes"].apply(classify)

    summary = (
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

    summary.insert(0, "algorithm", algorithm.upper())

    counts = dict(zip(
        summary["flow_category"],
        summary["flow_count"]
    ))
    category_counts[algorithm] = counts

    summary.to_csv(
        base / algorithm / "flow_size_analysis.csv",
        index=False
    )

    all_summaries.append(summary)

    print(f"\n===== {algorithm.upper()} =====")
    print(summary.to_string(index=False))

# Ensure all algorithms used the same flow categories
if not all(
    category_counts[a] == category_counts["hpcc"]
    for a in algorithms
):
    raise ValueError("Flow category counts differ between algorithms")

comparison = pd.concat(all_summaries, ignore_index=True)

output = base / "flow_size_comparison_seed42.csv"
comparison.to_csv(output, index=False)

print("\n===== FLOW-SIZE COMPARISON =====")
print(comparison.to_string(index=False))
print(f"\nSaved: {output}")
