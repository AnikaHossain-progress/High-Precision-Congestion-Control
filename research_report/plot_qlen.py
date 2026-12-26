import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

base = Path("/mnt/d/Research/Congestion_Control/results")
out = base / "plots"
out.mkdir(exist_ok=True)

summary = pd.read_csv(base / "qlen_summary_all.csv")
dist = pd.read_csv(base / "qlen_distribution_all.csv")

# Plot 1: Queue statistics
metrics = {
    "Mean": "estimated_mean_queue_bytes",
    "P95": None,
    "P99": None,
    "Maximum": None
}

values = {
    "HPCC": [621.15, 1500, 2500, 67500],
    "DCQCN": [3451.74, 28500, 63500, 183500],
    "TIMELY": [3509.83, 28500, 64500, 186500]
}

labels = list(metrics.keys())
x = np.arange(len(labels))
width = 0.24

fig, ax = plt.subplots(figsize=(9, 5))

for i, algorithm in enumerate(["HPCC", "DCQCN", "TIMELY"]):
    ax.bar(
        x + (i - 1) * width,
        values[algorithm],
        width,
        label=algorithm
    )

ax.set_yscale("log")
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.set_ylabel("Queue occupancy (bytes, log scale)")
ax.set_title("Queue Occupancy Comparison")
ax.legend()
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(out / "queue_statistics.png", dpi=300)
plt.close(fig)

# Plot 2: Complementary CDF
fig, ax = plt.subplots(figsize=(9, 5))

for algorithm in ["HPCC", "DCQCN", "TIMELY"]:
    data = dist[dist["algorithm"] == algorithm].copy()
    data = data.sort_values("queue_bucket_lower_bytes")

    counts = data["sample_count"].to_numpy()
    queue = data["queue_bucket_lower_bytes"].to_numpy()

    ccdf = np.cumsum(counts[::-1])[::-1] / counts.sum()

    ax.step(
        queue / 1000,
        ccdf,
        where="post",
        label=algorithm
    )

ax.set_yscale("log")
ax.set_xlabel("Queue occupancy (KB)")
ax.set_ylabel("P(Queue occupancy >= x)")
ax.set_title("Queue Length Complementary CDF")
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig(out / "queue_ccdf.png", dpi=300)
plt.close(fig)

print("Graphs saved:")
print(out / "queue_statistics.png")
print(out / "queue_ccdf.png")
