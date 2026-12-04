"""Figure B1: how long episodes stay listed, by start year, at gap tolerance 0 and 1.

Reads the episode files built by build_episodes.py and writes outputs/figB1_time_on_list.png and a csv of the
plotted values. The black diamond is P01's reported share removed within 2 days (all its lists)."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from compare import config, partB

SERIES = {2023: ("#257de0", "o"), 2024: ("#f47230", "s"), 2025: ("#00b894", "^")}   # validated slots 1-3
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
DAYS = list(range(1, 31))
P01_SHARE_2D = 0.42


def curves(g):
    t, _ = partB.load(g)
    _, length, yr = partB.time_on_list(t)
    return {y: [float((length[yr == y] <= d).mean()) for d in DAYS] for y in SERIES}


def main():
    data = {g: curves(g) for g in (0, 1)}
    with open(config.OUT / "figB1_values.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gap_tolerance_days", "start_year", "days", "share_ended_within_days"])
        for g in data:
            for y in SERIES:
                for d, v in zip(DAYS, data[g][y]):
                    w.writerow([g, y, d, round(v, 5)])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    titles = {0: "Gap tolerance 0 days (every missed day ends an episode)",
              1: "Gap tolerance 1 day (one missed day is ignored)"}
    for ax, g in zip(axes, (0, 1)):
        for y, (col, mk) in SERIES.items():
            ax.plot(DAYS, data[g][y], color=col, lw=2, marker=mk, ms=4, markevery=[0, 1, 6, 13, 29], label=str(y))
        ax.plot([2], [P01_SHARE_2D], marker="D", color=INK, ms=7, ls="none", label="P01 (2 days)")
        ax.annotate("P01: 42% within 2 days", (2, P01_SHARE_2D), xytext=(6, 0.18), color=INK, fontsize=9,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))
        ax.set_title(titles[g], fontsize=10, color=INK, loc="left")
        ax.set_xlim(1, 30.5); ax.set_ylim(0, 1)
        ax.set_xlabel("Days on list (episode length)", color=MUTED)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(GRID); ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    axes[0].set_ylabel("Share of episodes ended within d days", color=MUTED)
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    h, l = axes[1].get_legend_handles_labels()
    axes[1].legend(h, l, title="Start year", frameon=False, loc="lower right", fontsize=9, title_fontsize=9)
    fig.text(0.01, 0.005, "Completed episodes only (episodes open on 2 Nov 2022 or on 1 Dec 2026 left out). "
             "AbuseIPDB worst-offender daily lists, 1 day resolution.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(config.OUT / "figB1_time_on_list.png", dpi=200)


if __name__ == "__main__":
    main()
