import pandas as pd
from pathlib import Path

base = Path(
    "/mnt/d/Research/Congestion_Control/results/multiseed/seed42"
)

results = []

# HPCC
hpcc = pd.read_csv(base / "hpcc/fct_summary.csv").iloc[0]

results.append({
    "algorithm": "HPCC",
    "total_flows": int(hpcc["total_flows"]),
    "average_fct_ms": hpcc["average_fct_ms"],
    "median_fct_ms": hpcc["median_fct_ms"],
    "p95_fct_ms": hpcc["p95_fct_ms"],
    "p99_fct_ms": hpcc["p99_fct_ms"],
    "maximum_fct_ms": hpcc["maximum_fct_ms"],
    "average_standalone_fct_ms": hpcc["average_standalone_fct_ms"],
    "average_slowdown": hpcc["average_slowdown"]
})

# DCQCN: use only the All row
dcqcn_summary = pd.read_csv(base / "dcqcn/fct_summary.csv")
dcqcn_all = dcqcn_summary[dcqcn_summary["group"] == "All"]

if len(dcqcn_all) != 1:
    raise ValueError("DCQCN must contain exactly one All row")

dcqcn = dcqcn_all.iloc[0]

dcqcn_flow = pd.read_csv(base / "dcqcn/per_flow_fct.csv")

results.append({
    "algorithm": "DCQCN",
    "total_flows": int(dcqcn["flows"]),
    "average_fct_ms": dcqcn["avg_fct_ms"],
    "median_fct_ms": dcqcn["median_fct_ms"],
    "p95_fct_ms": dcqcn["p95_fct_ms"],
    "p99_fct_ms": dcqcn["p99_fct_ms"],
    "maximum_fct_ms": dcqcn["max_fct_ms"],
    "average_standalone_fct_ms": dcqcn_flow["standalone_ms"].mean(),
    "average_slowdown": dcqcn["avg_slowdown"]
})

# TIMELY
timely = pd.read_csv(base / "timely/fct_summary.csv").iloc[0]

results.append({
    "algorithm": "TIMELY",
    "total_flows": int(timely["total_flows"]),
    "average_fct_ms": timely["average_fct_ms"],
    "median_fct_ms": timely["median_fct_ms"],
    "p95_fct_ms": timely["p95_fct_ms"],
    "p99_fct_ms": timely["p99_fct_ms"],
    "maximum_fct_ms": timely["maximum_fct_ms"],
    "average_standalone_fct_ms": timely["average_standalone_fct_ms"],
    "average_slowdown": timely["average_slowdown"]
})

comparison = pd.DataFrame(results)

if not (comparison["total_flows"] == 34861).all():
    raise ValueError("Flow count mismatch detected")

output = base / "comparison_seed42.csv"
comparison.to_csv(output, index=False)

print("===== SEED42 ALGORITHM COMPARISON =====")
print(comparison.to_string(index=False))

print(f"\nSaved: {output}")
