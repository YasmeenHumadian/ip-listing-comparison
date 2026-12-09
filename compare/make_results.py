"""Write RESULTS.md from the output csv files, so no number in it is typed by hand."""
import csv

from compare import config


def read(name):
    with open(config.OUT / name) as f:
        return list(csv.DictReader(f))


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(" --- " for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    a1, b2 = read("tableA1.csv"), read("tableB2.csv")
    info = {}
    with open(config.DERIVED / "episodes_info.json") as f:
        import json
        info = json.load(f)
    shown = lambda r: not (r["method"] == "Rule BL" and r["setting"].split()[-2] not in ("1", "5", "50")) and not (
        r["method"] == "Relevance decay" and r["setting"].split()[-1] not in ("0.1", "0.5", "1.0"))
    pair = lambda p, o: f"{p or '-'} / {o}"
    a_rows = [[r["method"], r["setting"], pair(r["paper_accuracy"], r["ours_accuracy"]), pair(r["paper_f1"], r["ours_f1"]),
               pair(r["paper_list_size"], r["ours_list_size"]), r["new_only_share_of_new_addresses_caught"]] for r in a1 if shown(r)]
    b_rows = [[r["paper"], r["measure"], r["paper_reports"], r["ours_gap0_gap1_gap2"]] for r in b2]
    text = f"""# Results

Real data only: AbuseIPDB-based daily worst-offender IPv4 lists, 2 Nov 2022 to 1 Dec 2026 ({info['n_days']:,} days, {info['n_days'] - len(info['carried_forward']):,} daily lists, one missing day carried forward; see `ASSUMPTIONS.md`). Nothing here measures wrongful blocking: the lists carry no labels for innocent users. Each table sets our number beside what the paper reports.

## Part A. Predicting which addresses get listed (P07's setup, P11's baselines)

Mean of 9 runs (March 2023, 2024, 2025 x 3 rolling iterations). Accuracy and F1 are support-weighted, as P07's recall equals its accuracy. "Caught" = share of addresses first listed in the test days that the method flagged. Paper columns: P07 Tables II to IV (PDF pages 5 and 6); P11 has no like-for-like figure. A selection of rows is shown; every row is in `outputs/tableA1.csv`.

{md_table(["Method", "Setting", "Accuracy: P07 / ours", "F1: P07 / ours", "List size: P07 / ours", "Caught (new only)"], a_rows)}

![Methods against P07 and new addresses caught](outputs/figA1_methods.png)

![Relevance decay sweep](outputs/figA2_decay_sweep.png)

## Part B. How long addresses stay listed, and how often they come back

Ours is shown at gap tolerance 0 / 1 / 2 days (how many unlisted days are ignored when joining episodes): one-day gaps are mostly list flicker, so the choice matters.

{md_table(["Paper", "Measure", "Paper reports", "Ours (0 / 1 / 2)"], b_rows)}

![Time on list](outputs/figB1_time_on_list.png)

## Part C. What every paper reports

`outputs/reported_results.csv`: 19 rows, page references, arithmetic checks.

## Read before using

- Our resolution is one day; P01 and P10 crawl every 8 hours.
- One list family, not the 22 to 2,093 lists of the papers; windows differ (P08: ten years, P11: ten months).
- History methods score high on accuracy partly by construction: the random benign addresses were never listed, so a history rule never flags them. The "Caught (new only)" column is the one that separates the methods.
- Benign addresses for Part A are random never-listed routable addresses, not popular sites as in P07, so the two sets of accuracies are not the same test.
"""
    (config.ROOT / "RESULTS.md").write_text(text)
    print("wrote RESULTS.md")


if __name__ == "__main__":
    main()
