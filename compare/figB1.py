"""Figure B1: how long episodes stay listed, by start year, at gap tolerance 0 and 1.

Reads the episode files built by build_episodes.py and writes outputs/figB1_time_on_list.png and a csv of the
plotted values. The black diamond is P01's reported share removed within 2 days (all its lists)."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

matplotlib.rcParams.update({"font.size": 7.5})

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
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.5), sharey=True)
    titles = {0: "Gap tolerance 0 days", 1: "Gap tolerance 1 day"}
    for ax, g in zip(axes, (0, 1)):
        for y, (col, mk) in SERIES.items():
            ax.plot(DAYS, data[g][y], color=col, lw=1.6, marker=mk, ms=3.5, markevery=[0, 1, 6, 13, 29], label=str(y))
        ax.plot([2], [P01_SHARE_2D], marker="D", color=INK, ms=5.5, ls="none", label="Ramanathan et al. (2020a)")
        ax.annotate("42% within 2 days", (2, P01_SHARE_2D), xytext=(9, 0.22), color=INK, fontsize=7.5,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=1))
        ax.set_title(titles[g], fontsize=8.5, color=INK, loc="left")
        ax.set_xlim(1, 30.5); ax.set_ylim(0, 1)
        ax.set_xlabel("Days on list", color=MUTED)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(GRID); ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    axes[0].set_ylabel("Share of episodes ended", color=MUTED)
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    h, l = axes[1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=7, handlelength=1.6, columnspacing=1.2)
    fig.tight_layout(pad=0.4, rect=(0, 0.08, 1, 1))
    fig.savefig(config.OUT / "figB1_time_on_list.png", dpi=300)
    fig.savefig(config.OUT / "figB1_time_on_list.pdf")


if __name__ == "__main__":
    main()
