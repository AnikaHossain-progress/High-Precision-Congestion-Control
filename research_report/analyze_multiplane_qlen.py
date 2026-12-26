import os
import numpy as np

root = "/mnt/d/Research/Congestion_Control/results/multiplane_320/incast"

for alg in ["hpcc", "dcqcn", "timely"]:
    path = os.path.join(root, alg, "qlen.txt")

    hist = np.zeros(1, dtype=np.int64)
    snapshots = 0
    interfaces = set()
    last_time = None

    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue

            if p[0] == "time:":
                # New snapshot: discard previous aggregate
                hist = np.zeros(1, dtype=np.int64)
                snapshots += 1
                last_time = p[1]
                continue

            node, iface = map(int, p[:2])
            counts = np.asarray(p[2:], dtype=np.int64)
            interfaces.add((node, iface))

            if len(counts) > len(hist):
                hist = np.pad(hist, (0, len(counts)-len(hist)))

            hist[:len(counts)] += counts

    total = hist.sum()
    buckets = np.arange(len(hist))
    mean = np.dot(buckets * 1000 + 499.5, hist) / total
    cumulative = np.cumsum(hist)

    def percentile(p):
        idx = np.searchsorted(cumulative, total * p / 100)
        return f"{idx*1000:,}–{(idx+1)*1000-1:,} bytes"

    max_idx = np.where(hist > 0)[0][-1]

    print(f"\n===== {alg.upper()} =====")
    print("Snapshots:", snapshots)
    print("Last snapshot:", last_time)
    print("Interfaces:", len(interfaces))
    print("Total samples:", f"{total:,}")
    print(f"Mean queue: {mean:,.2f} bytes")
    print("Median:", percentile(50))
    print("P95:", percentile(95))
    print("P99:", percentile(99))
    print(f"Maximum: {max_idx*1000:,}–{(max_idx+1)*1000-1:,} bytes")
