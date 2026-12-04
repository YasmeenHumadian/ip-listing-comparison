"""Table A1: Part A results on our data beside what P07 reports (its Tables II to IV, PDF pages 5 and 6).

Our values come from outputs/partA_summary.csv (mean over 9 runs: March 2023, 2024, 2025 x 3 iterations).
Writes outputs/tableA1.csv."""
import csv

from compare import config

# P07 Table II (p.5), Table III (p.5), Table IV (p.6): accuracy, precision, recall, F1, predicted list size
P07 = {
    ("Octet-SVM", "linear"): ("0.879", "0.860", "0.880", "0.860", "4,160,619,776"),
    ("Ex-Octet-SVM", "linear"): ("0.879", "0.866", "0.876", "0.846", "4,261,412,864"),
    ("Bits-SVM (A/B/C)", "linear"): ("0.891 / 0.901 / 0.754 (cA / cB / cC)", "0.880 / 0.896 / 0.780", "0.890 / 0.896 / 0.753",
                                     "0.866 / 0.860 / 0.766", "3,363,706,368 (ensemble)"),
    ("GMM-50", "alpha = mean density over training addresses"): ("0.902", "0.910", "0.903", "0.903", "829,802"),
    ("GMM-150", "alpha = mean density over training addresses"): ("0.908", "0.943", "0.906", "0.916", "279,589"),
}
BL = {1: ("0.979", "0.979", "0.979", "0.979", "44,196,608"), 2: ("0.651", "0.816", "0.651", "0.651", "7,754,496"),
      3: ("0.563", "0.797", "0.563", "0.530", "2,880,256"), 5: ("0.508", "0.787", "0.508", "0.450", "990,976"),
      7: ("0.489", "0.784", "0.489", "0.420", "557,056"), 10: ("0.475", "0.782", "0.475", "0.398", "331,008"),
      15: ("0.464", "0.781", "0.464", "0.379", "200,448"), 25: ("0.453", "0.779", "0.453", "0.361", "133,120"),
      50: ("0.437", "0.777", "0.437", "0.333", "58,624")}
for n, v in BL.items():
    P07[("Rule BL", f"/24 with at least {n} listed")] = v
DECAY_SHOWN = (0.1, 0.3, 0.5, 0.7, 0.9, 1.0)


def load():
    with open(config.OUT / "partA_summary.csv") as f:
        rows = list(csv.DictReader(f))
    return {(r["method"], r["params"], r["test_set"]): r for r in rows if r["window"] == "all 9 runs"}


def fmt_size(x):
    return f"{int(x):,}" if x not in ("", None) else "not computed"


def main():
    s = load()
    keys = []
    for m, p in P07:
        keys.append((m, p, "P07"))
    keys.insert(3, ("Octet-SVM", "rbf, 10,000 training addresses", ""))
    keys.insert(4, ("Bits-SVM (A/B/C)", "rbf, 10,000 training addresses", ""))
    for label in ("full history to train end", "7-day slice"):
        keys.append(("Historical", label, "P11 (no like-for-like figure)"))
        for thr in DECAY_SHOWN:
            keys.append(("Relevance decay", f"{label}, threshold {thr}", "P11 (no like-for-like figure)"))
    out = []
    for m, p, src in keys:
        a, n = s[(m, p, "all")], s[(m, p, "new")]
        paper = P07.get((m, p), ("", "", "", "", ""))
        out.append(dict(
            method=m, setting=p, paper_source=("P07" if (m, p) in P07 else src),
            paper_accuracy=paper[0], paper_precision=paper[1], paper_recall=paper[2], paper_f1=paper[3], paper_list_size=paper[4],
            ours_accuracy=a["accuracy"], ours_precision=a["precision"], ours_recall=a["recall"], ours_f1=a["f1"],
            ours_list_size=fmt_size(a["predicted_list_size_mean"]),
            new_only_accuracy=n["accuracy"], new_only_share_of_new_addresses_caught=n["recall_pos"]))
    with open(config.OUT / "tableA1.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    for r in out:
        print(f"{r['method']:16s} {r['setting'][:45]:45s} paper {r['paper_accuracy'][:5]:5s} | ours acc {r['ours_accuracy']} f1 {r['ours_f1']} size {r['ours_list_size']:>14s} | new acc {r['new_only_accuracy']} caught {r['new_only_share_of_new_addresses_caught']}")


if __name__ == "__main__":
    main()
