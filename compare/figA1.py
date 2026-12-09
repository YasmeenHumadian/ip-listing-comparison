"""Figure A1: Part A on our data next to P07's reported accuracy, and the share of new addresses each method caught.

Left: accuracy, P07 reported (black diamond) and ours (blue dot). P07 reports the bit-string SVM per address class, so it
is drawn as the range of its three class values. Right: share of the addresses that were new in the test days that the
method flagged (ours only). Reads outputs/tableA1.csv; writes outputs/figA1_methods.png and figA1_values.csv."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from compare import config

matplotlib.rcParams.update({"font.size": 7.5})
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
ROWS = [("Octet SVM", "Octet-SVM", "linear"), ("Ex-Octet SVM", "Ex-Octet-SVM", "linear"),
        ("Bits SVM", "Bits-SVM (A/B/C)", "linear"), ("GMM-50", "GMM-50", "alpha = mean density over training addresses"),
        ("GMM-150", "GMM-150", "alpha = mean density over training addresses"), ("/24 rule, N = 1", "Rule BL", "/24 with at least 1 listed"),
        ("Historical, full history", "Historical", "full history to train end"), ("Historical, 7 days only", "Historical", "7-day slice")]
BITS_PAPER_RANGE = (0.754, 0.901)     # P07 Table II, per address class (cC lowest, cB highest)


def main():
    t = {(r["method"], r["setting"]): r for r in csv.DictReader(open(config.OUT / "tableA1.csv"))}
    rows = [(label, t[(m, s)]) for label, m, s in ROWS]
    with open(config.OUT / "figA1_values.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "paper_accuracy", "our_accuracy", "share_of_new_addresses_caught"])
        for label, r in rows:
            w.writerow([label, r["paper_accuracy"][:5] if r["paper_accuracy"] and "/" not in r["paper_accuracy"] else r["paper_accuracy"],
                        r["ours_accuracy"], r["new_only_share_of_new_addresses_caught"]])
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.3, 2.9), sharey=True, gridspec_kw={"width_ratios": [1.15, 1]})
    ys = list(range(len(rows)))[::-1]
    for y, (label, r) in zip(ys, rows):
        if label == "Bits SVM":
            a.plot(BITS_PAPER_RANGE, [y, y], color=INK, lw=1.6, solid_capstyle="round")
            a.plot(BITS_PAPER_RANGE, [y, y], color=INK, marker="D", ms=4, ls="none")
        elif r["paper_accuracy"]:
            a.plot([float(r["paper_accuracy"])], [y], marker="D", color=INK, ms=4.5, ls="none")
        a.plot([float(r["ours_accuracy"])], [y], marker="o", color=BLUE, ms=5.5, ls="none")
        b.barh(y, float(r["new_only_share_of_new_addresses_caught"]), color=BLUE, height=0.55)
        v = float(r["new_only_share_of_new_addresses_caught"])
        b.text(v + 0.015, y, "0.00" if v == 0 else ("<0.01" if v < 0.005 else f"{v:.2f}"), va="center", fontsize=7, color=INK)
    a.plot([], [], marker="D", color=INK, ms=4.5, ls="none", label="Likhomanov and Poliukh (2020)")
    a.plot([], [], marker="o", color=BLUE, ms=5.5, ls="none", label="Our data")
    a.legend(frameon=False, fontsize=6.8, loc="lower left", bbox_to_anchor=(0.0, -0.02))
    a.set_yticks(ys); a.set_yticklabels([l for l, _ in rows], color=INK)
    a.set_xlim(0.45, 1.0); a.set_xlabel("Accuracy", color=MUTED)
    b.set_xlim(0, 0.9); b.set_xlabel("Share of new addresses caught", color=MUTED)
    a.set_title("Accuracy", fontsize=8.5, color=INK, loc="left"); b.set_title("New addresses caught (our data)", fontsize=8.5, color=INK, loc="left")
    for ax in (a, b):
        ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(GRID); ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED, length=0)
    fig.tight_layout(pad=0.4, w_pad=1.6)
    fig.savefig(config.OUT / "figA1_methods.png", dpi=300)


if __name__ == "__main__":
    main()
