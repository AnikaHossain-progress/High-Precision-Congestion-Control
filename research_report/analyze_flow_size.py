import pandas as pd
from pathlib import Path

base_dir = Path("/mnt/d/Research/Congestion_Control/results")

experiments = {
    "HPCC": base_dir / "experiment_01_websearch_hpcc",
    "DCQCN": base_dir / "experiment_02_websearch_dcqcn",
    "TIMELY": base_dir / "experiment_03_websearch_timely"
}

columns = [
    "source_ip", "destination_ip", "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns", "actual_fct_ns",
    "standalone_fct_ns"
]

all_results = []

for algorithm, result_dir in experiments.items():

    print(f"\n===== {algorithm} FLOW-SIZE ANALYSIS =====")

    input_file = result_dir / "fct.txt"
    df = pd.read_csv(
        input_file, sep=r"\s+", header=None, names=columns
    )

    if len(df) != 35255:
        raise ValueError(
            f"{algorithm}: Expected 35255 flows, found {len(df)}"
        )

    if df.isnull().any().any():
        raise ValueError(f"{algorithm}: Missing values detected")

    if (df["actual_fct_ns"] <= 0).any():
        raise ValueError(f"{algorithm}: Invalid FCT values")

    df["actual_fct_ms"] = df["actual_fct_ns"] / 1e6
    df["slowdown"] = (
        df["actual_fct_ns"] / df["standalone_fct_ns"]
    )

    def classify(size):
        if size < 100 * 1024:
            return "Short (<100 KB)"
        elif size < 1024 * 1024:
            return "Medium (100 KB-1 MB)"
        else:
            return "Large (>=1 MB)"

    df["flow_category"] = df["flow_size_bytes"].apply(classify)

    summary = (
        df.groupby("flow_category", sort=False)
        .agg(
            flow_count=("actual_fct_ms", "count"),
            average_fct_ms=("actual_fct_ms", "mean"),
            median_fct_ms=("actual_fct_ms", "median"),
            p95_fct_ms=("actual_fct_ms",
                        lambda x: x.quantile(0.95)),
            average_slowdown=("slowdown", "mean")
        )
        .reset_index()
    )

    summary.insert(0, "algorithm", algorithm)

    summary.to_csv(
        result_dir / "flow_size_analysis.csv", index=False
    )

    all_results.append(summary)

    print(summary.to_string(index=False))

comparison = pd.concat(all_results, ignore_index=True)

comparison.to_csv(
    base_dir / "flow_size_comparison_all.csv", index=False
)

print("\n===== ALL ALGORITHMS COMPARISON =====")
print(comparison.to_string(index=False))

print("\nSaved: results/flow_size_comparison_all.csv")
print("Flow-size analysis completed successfully.")
