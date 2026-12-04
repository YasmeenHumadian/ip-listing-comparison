"""Figure A2: the P11 relevance-decay threshold sweep, with full history and with only the 7 training days.

Left: accuracy against the threshold (test set = every address listed in the test days). Right: size of the blocklist.
Reads outputs/partA_summary.csv (mean of 9 runs); writes outputs/figA2_decay_sweep.png and figA2_values.csv."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from compare import config
from compare.partA import THRESHOLDS

SERIES = {"full history to train end": ("#257de0", "o", "Full history"), "7-day slice": ("#f47230", "s", "7-day slice only")}
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def main():
    with open(config.OUT / "partA_summary.csv") as f:
        rows = {(r["method"], r["params"], r["test_set"]): r for r in csv.DictReader(f) if r["window"] == "all 9 runs"}
    vals = {}
    for label in SERIES:
        vals[label] = [(thr, rows[("Relevance decay", f"{label}, threshold {thr}", "all")]) for thr in THRESHOLDS]
    with open(config.OUT / "figA2_values.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["history", "threshold", "accuracy", "recall_of_listed", "blocklist_size"])
        for label, v in vals.items():
            for thr, r in v:
                w.writerow([label, thr, r["accuracy"], r["recall_pos"], r["predicted_list_size_mean"]])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0))
    for label, (col, mk, name) in SERIES.items():
        x = [t for t, _ in vals[label]]
        axes[0].plot(x, [float(r["accuracy"]) for _, r in vals[label]], color=col, lw=2, marker=mk, ms=5, label=name)
        axes[1].plot(x, [float(r["predicted_list_size_mean"]) for _, r in vals[label]], color=col, lw=2, marker=mk, ms=5, label=name)
    axes[0].set_ylabel("Accuracy (mean of 9 runs)", color=MUTED)
    axes[0].set_ylim(0.5, 1.0)
    axes[1].set_ylabel("Addresses on the blocklist", color=MUTED)
    axes[1].set_yscale("log")
    axes[0].set_title("Accuracy by threshold", fontsize=10, color=INK, loc="left")
    axes[1].set_title("Blocklist size by threshold", fontsize=10, color=INK, loc="left")
    for ax in axes:
        ax.set_xlabel("Relevance threshold (listed on the last training day = 1)", color=MUTED)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(GRID); ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    fig.text(0.01, 0.005, "Relevance = 2^-(days since last listed / 30), as in P11. Test: addresses listed in the 3 days after training "
             "plus the same number of never-listed random addresses.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(config.OUT / "figA2_decay_sweep.png", dpi=200)


if __name__ == "__main__":
    main()
