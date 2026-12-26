import pandas as pd
from pathlib import Path
from math import ceil

BASE = Path("/mnt/d/Research/Congestion_Control")
BASELINE = BASE / "results/nsu_cluster/background/dcqcn"
TEST = BASE / "results/nsu_cluster/parameter_tuning/background/dcqcn_fast_decrease"
OUT = BASE / "analysis/nsu_cluster"

cols = [
    "source_ip", "destination_ip", "source_port", "destination_port",
    "flow_size_bytes", "start_time_ns", "fct_ns", "standalone_fct_ns"
]
keys = cols[:6]

def load(folder):
    df = pd.read_csv(folder / "fct.txt", sep=r"\s+", names=cols)
    if df.duplicated(keys).any():
        raise ValueError("Duplicate flow keys")
    return df.set_index(keys).sort_index()

a, b = load(BASELINE), load(TEST)

if not a.index.equals(b.index):
    raise ValueError("Flow keys do not match!")

a["fct_ms"] = a.fct_ns / 1e6
b["fct_ms"] = b.fct_ns / 1e6
a["slowdown"] = a.fct_ns / a.standalone_fct_ns
b["slowdown"] = b.fct_ns / b.standalone_fct_ns

print("===== FLOW VALIDATION =====")
print("Baseline:", len(a), "| Fast decrease:", len(b))
print("All flow keys matched:", a.index.equals(b.index))

print("\n===== OVERALL FCT =====")
for name, df in [("Baseline", a), ("Fast decrease", b)]:
    print(
        f"{name:14s} Avg={df.fct_ms.mean():.6f} ms | "
        f"Median={df.fct_ms.median():.6f} | "
        f"P95={df.fct_ms.quantile(.95):.6f} | "
        f"P99={df.fct_ms.quantile(.99):.6f} | "
        f"Slowdown={df.slowdown.mean():.6f}"
    )

delta = b.fct_ms - a.fct_ms
print("\n===== PAIRED COMPARISON =====")
print("Improved:", int((delta < 0).sum()))
print("Worsened:", int((delta > 0).sum()))
print("Unchanged:", int((delta == 0).sum()))
print(f"Mean delta: {delta.mean():.9f} ms")
print(f"Median delta: {delta.median():.9f} ms")
print(f"Mean paired change: {((delta/a.fct_ms)*100).mean():.6f}%")

print("\n===== FLOW SIZE GROUPS =====")
groups = {
    "Short (<100KiB)": a.index.get_level_values("flow_size_bytes") < 100*1024,
    "Medium (100KiB-1MiB)": (
        (a.index.get_level_values("flow_size_bytes") >= 100*1024) &
        (a.index.get_level_values("flow_size_bytes") < 1024*1024)
    ),
    "Large (>=1MiB)": a.index.get_level_values("flow_size_bytes") >= 1024*1024
}

for name, mask in groups.items():
    x, y = a.loc[mask], b.loc[mask]
    if len(x) == 0:
        continue
    d = y.fct_ms - x.fct_ms
    print(
        f"{name:23s} n={len(x):3d} | "
        f"Baseline={x.fct_ms.mean():.6f} ms | "
        f"Fast={y.fct_ms.mean():.6f} ms | "
        f"Mean paired change={(d/x.fct_ms*100).mean():.4f}%"
    )

def queue(folder):
    snapshots = {}
    with (folder / "qlen.txt").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("time:"):
                timestamp = int(line.split(":")[1])
                snapshots[timestamp] = []
            else:
                snapshots[timestamp].append(list(map(int, line.split())))

    rows = snapshots[max(snapshots)]
    if len(rows) != 40:
        raise ValueError("Expected 40 interfaces")

    counts = [0] * max(len(r)-2 for r in rows)
    for row in rows:
        for i, c in enumerate(row[2:]):
            counts[i] += c

    total = sum(counts)
    if total != 40000040:
        raise ValueError(f"Unexpected samples: {total}")

    mean = sum(c*(i*1000+499.5) for i,c in enumerate(counts))/total

    def pct(p):
        target = ceil(total*p)
        cumulative = 0
        for i,c in enumerate(counts):
            cumulative += c
            if cumulative >= target:
                return f"{i*1000}-{i*1000+999} B"

    maxbin = max(i for i,c in enumerate(counts) if c)

    return {
        "mean": mean,
        "median": pct(.5),
        "p95": pct(.95),
        "p99": pct(.99),
        "max": f"{maxbin*1000}-{maxbin*1000+999} B"
    }

qa, qb = queue(BASELINE), queue(TEST)

print("\n===== QUEUE =====")
print("Baseline:", qa)
print("Fast decrease:", qb)
print(f"Mean queue change: {(qb['mean']/qa['mean']-1)*100:.4f}%")

pd.DataFrame({
    "baseline_fct_ms": a.fct_ms,
    "fast_decrease_fct_ms": b.fct_ms,
    "delta_ms": delta
}).to_csv(OUT/"background_recovery_paired.csv")

pd.DataFrame([
    {"configuration":"Baseline",**qa},
    {"configuration":"Fast decrease",**qb}
]).to_csv(OUT/"background_recovery_queue.csv",index=False)

print("\nAnalysis saved in:", OUT)
