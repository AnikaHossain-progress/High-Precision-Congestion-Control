import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE = Path("analysis/multiseed_42_44")

df = pd.read_csv(BASE / "flow_size_across_seed_summary.csv")

categories = ["Short", "Medium", "Large"]
algorithms = ["HPCC", "DCQCN", "TIMELY"]

for category in categories:
    subset = df[df["flow_category"] == category].set_index("algorithm")
    subset = subset.reindex(algorithms)

    plt.figure(figsize=(8, 5))
    plt.bar(
        algorithms,
        subset["mean_fct_ms"],
        yerr=subset["std_fct_ms"],
        capsize=5
    )

    plt.title(f"{category} Flow Average FCT (3 Seeds)")
    plt.xlabel("Congestion Control Algorithm")
    plt.ylabel("Average FCT (ms)")
    plt.tight_layout()

    output = BASE / f"flow_size_{category.lower()}_fct.png"
    plt.savefig(output, dpi=300)
    plt.close()

    print(f"Saved: {output}")

print("\nAll flow-size plots generated.")
