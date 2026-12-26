import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

root = Path("analysis/multiplane_320")
df = pd.read_csv(root / "combined_summary.csv")

metrics = [
    ("Avg_FCT_ms", "Average FCT (ms)", "avg_fct"),
    ("P99_FCT_ms", "P99 FCT (ms)", "p99_fct"),
    ("Mean_Queue_bytes", "Mean Queue Occupancy (bytes)", "mean_queue"),
]

for metric, ylabel, filename in metrics:
    pivot = df.pivot(index="Workload", columns="Algorithm", values=metric)
    ax = pivot.plot(kind="bar", figsize=(9, 5), width=0.75)
    ax.set_ylabel(ylabel)
    ax.set_xlabel("Workload")
    ax.set_title(f"320-Host Network: {ylabel}")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(title="Algorithm")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(root / f"{filename}.png", dpi=300)
    plt.close()

print("Plots saved:")
for _, _, filename in metrics:
    print(root / f"{filename}.png")
