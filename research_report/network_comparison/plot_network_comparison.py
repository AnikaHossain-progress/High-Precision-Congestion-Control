import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

base = Path("analysis/network_comparison")
df = pd.read_csv(base / "normalized_fct_comparison.csv")

networks = ["NSU_16_hosts", "Multiplane_320_hosts"]
workloads = ["background", "allreduce", "incast"]
algorithms = ["HPCC", "DCQCN", "TIMELY"]

def plot_metric(metric, title, ylabel, filename):
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))

    for i, network in enumerate(networks):
        for j, workload in enumerate(workloads):
            ax = axes[i, j]
            subset = df[
                (df.network == network) &
                (df.workload.str.lower() == workload)
            ].set_index("algorithm").reindex(algorithms)

            ax.bar(algorithms, subset[metric])
            ax.set_title(f"{network} | {workload}")
            ax.set_ylabel(ylabel)
            ax.grid(axis="y", alpha=0.3)

    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(base / filename, dpi=300, bbox_inches="tight")
    plt.close(fig)

plot_metric(
    "avg_fct_penalty_pct",
    "Average FCT Penalty by Network and Workload",
    "Penalty (%)",
    "avg_fct_penalty.png"
)

plot_metric(
    "p99_fct_penalty_pct",
    "P99 FCT Penalty by Network and Workload",
    "Penalty (%)",
    "p99_fct_penalty.png"
)

plot_metric(
    "mean_queue_bytes",
    "Mean Queue Occupancy by Network and Workload",
    "Mean queue (bytes)",
    "mean_queue.png"
)

plot_metric(
    "pfc_records",
    "PFC Records by Network and Workload",
    "PFC records",
    "pfc_records.png"
)

print("Four comparison charts generated:")
for f in ["avg_fct_penalty.png", "p99_fct_penalty.png",
          "mean_queue.png", "pfc_records.png"]:
    print(base / f)
