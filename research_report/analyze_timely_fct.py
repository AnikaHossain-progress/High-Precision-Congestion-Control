import pandas as pd
import numpy as np
from pathlib import Path

result_dir = Path(
    "/mnt/d/Research/Congestion_Control/results/experiment_03_websearch_timely"
)

input_file = result_dir / "fct.txt"

columns = [
    "source_ip", "destination_ip", "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns", "actual_fct_ns",
    "standalone_fct_ns"
]

df = pd.read_csv(input_file, sep=r"\s+", header=None, names=columns)

# Validate the input
if len(df) != 35255:
    raise ValueError(f"Expected 35255 flows, found {len(df)}")

if df.isnull().any().any():
    raise ValueError("Missing values detected in FCT data")

if (df["actual_fct_ns"] <= 0).any() or (df["standalone_fct_ns"] <= 0).any():
    raise ValueError("Non-positive FCT values detected")

# Convert nanoseconds to milliseconds
df["actual_fct_ms"] = df["actual_fct_ns"] / 1e6
df["standalone_fct_ms"] = df["standalone_fct_ns"] / 1e6

# Calculate slowdown
df["slowdown"] = df["actual_fct_ns"] / df["standalone_fct_ns"]

# Calculate summary metrics
summary = {
    "algorithm": "TIMELY",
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

summary_df = pd.DataFrame([summary])

# Save detailed and summary results
df.to_csv(result_dir / "per_flow_fct.csv", index=False)
summary_df.to_csv(result_dir / "fct_summary.csv", index=False)

print("\n===== TIMELY FCT ANALYSIS =====")
for key, value in summary.items():
    if isinstance(value, (float, np.floating)):
        print(f"{key}: {value:.6f}")
    else:
        print(f"{key}: {value}")

print("\nAnalysis completed successfully.")
print("Saved: per_flow_fct.csv")
print("Saved: fct_summary.csv")
