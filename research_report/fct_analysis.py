import pandas as pd
import numpy as np
from pathlib import Path

# Input file
input_file = Path(
    "/home/anika/projects/congestion-control/"
    "High-Precision-Congestion-Control/simulation/mix/fct.txt"
)

# Output directory
output_dir = Path("/mnt/d/Research/Congestion_Control/analysis")
output_dir.mkdir(parents=True, exist_ok=True)

# Define column names
columns = [
    "source_ip",
    "destination_ip",
    "source_port",
    "destination_port",
    "flow_size_bytes",
    "start_time_ns",
    "fct_ns",
    "standalone_fct_ns"
]

# Read FCT data
df = pd.read_csv(
    input_file,
    sep=r"\s+",
    names=columns
)

if df.empty:
    raise ValueError("No flow records found in FCT file.")

if (df["standalone_fct_ns"] <= 0).any():
    raise ValueError("Invalid standalone FCT values found.")

# Convert nanoseconds to milliseconds
df["fct_ms"] = df["fct_ns"] / 1_000_000
df["standalone_fct_ms"] = df["standalone_fct_ns"] / 1_000_000

# Calculate slowdown for each flow
df["slowdown"] = df["fct_ns"] / df["standalone_fct_ns"]

# Calculate statistics
summary = {
    "total_flows": len(df),
    "average_fct_ms": df["fct_ms"].mean(),
    "median_fct_ms": df["fct_ms"].median(),
    "minimum_fct_ms": df["fct_ms"].min(),
    "maximum_fct_ms": df["fct_ms"].max(),
    "p95_fct_ms": df["fct_ms"].quantile(0.95),
    "average_standalone_fct_ms": df["standalone_fct_ms"].mean(),
    "average_slowdown": df["slowdown"].mean()
}

summary_df = pd.DataFrame([summary])

# Save results
df.to_csv(output_dir / "per_flow_fct.csv", index=False)
summary_df.to_csv(output_dir / "fct_summary.csv", index=False)

# Display results
print("\n========== FCT ANALYSIS ==========")

for metric, value in summary.items():
    if isinstance(value, (int, np.integer)):
        print(f"{metric}: {value}")
    else:
        print(f"{metric}: {value:.4f}")

print("\nAnalysis completed successfully!")
print(f"Results saved in: {output_dir}")
