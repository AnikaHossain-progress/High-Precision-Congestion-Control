import pandas as pd
from pathlib import Path

cols = ["src", "dst", "sport", "dport", "size",
        "start", "fct", "standalone"]

paths = {
    "Baseline": "results/experiment_02_websearch_dcqcn/fct.txt",
    "Low_ECN": "results/parameter_tuning/dcqcn_low_ecn/fct.txt",
    "High_ECN": "results/parameter_tuning/dcqcn_high_ecn/fct.txt"
}

keys = ["src", "dst", "sport", "dport", "size", "start"]
frames = {}

for name, path in paths.items():
    df = pd.read_csv(path, sep=r"\s+", header=None, names=cols)
    df["fct_ms"] = df["fct"] / 1e6
    df["slowdown"] = df["fct"] / df["standalone"]
    frames[name] = df

    print(f"{name}: {len(df)} flows")

# Overall FCT summary
summary = []

for name, df in frames.items():
    summary.append({
        "Configuration": name,
        "Average_FCT_ms": df["fct_ms"].mean(),
        "Median_FCT_ms": df["fct_ms"].median(),
        "P95_FCT_ms": df["fct_ms"].quantile(0.95),
        "P99_FCT_ms": df["fct_ms"].quantile(0.99),
        "Max_FCT_ms": df["fct_ms"].max(),
        "Average_Slowdown": df["slowdown"].mean()
    })

summary_df = pd.DataFrame(summary)
summary_df.to_csv("results/parameter_tuning/ecn_fct_summary.csv", index=False)

print("\n===== OVERALL FCT SUMMARY =====")
print(summary_df.round(6).to_string(index=False))

# Match identical flows before calculating paired differences
merged = frames["Baseline"][keys + ["fct_ms"]].rename(
    columns={"fct_ms": "Baseline_FCT_ms"}
)

for name in ["Low_ECN", "High_ECN"]:
    part = frames[name][keys + ["fct_ms"]].rename(
        columns={"fct_ms": f"{name}_FCT_ms"}
    )
    merged = merged.merge(part, on=keys, validate="one_to_one")

merged["Low_ECN_change_%"] = (
    (merged["Low_ECN_FCT_ms"] / merged["Baseline_FCT_ms"]) - 1
) * 100

merged["High_ECN_change_%"] = (
    (merged["High_ECN_FCT_ms"] / merged["Baseline_FCT_ms"]) - 1
) * 100

merged.to_csv("results/parameter_tuning/ecn_paired_fct.csv", index=False)

print("\n===== PAIRED FCT CHANGE =====")
print("Low ECN mean change (%):", merged["Low_ECN_change_%"].mean())
print("High ECN mean change (%):", merged["High_ECN_change_%"].mean())

print("\nSaved:")
print("results/parameter_tuning/ecn_fct_summary.csv")
print("results/parameter_tuning/ecn_paired_fct.csv")
