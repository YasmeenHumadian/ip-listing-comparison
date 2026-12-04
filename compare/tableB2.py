"""Table B2: Part B values on our data next to the figures the papers report.

Our values are read from outputs/partB_values.csv, never typed in. Paper values and page numbers come from
outputs/reported_results.csv (checked against the PDFs in Part C). Writes outputs/tableB2.csv."""
import csv

from compare import config


def read_values():
    with open(config.OUT / "partB_values.csv") as f:
        return list(csv.DictReader(f))


def pick(rows, quantity, period, gap, field):
    for r in rows:
        if r["quantity"] == quantity and r["period"] == period and r["gap_tolerance_days"] == str(gap) and r[field] != "":
            return float(r[field])
    raise KeyError((quantity, period, gap, field))


def pick_gap_in_period(rows, quantity, gap, field):
    """For the rows whose period text carries the gap tolerance ('gap tolerance 1 d')."""
    for r in rows:
        if r["quantity"] == quantity and r["period"] == f"gap tolerance {gap} d":
            return float(r[field])
    raise KeyError((quantity, gap))


def pct(x):
    return f"{100 * x:.1f}%"


def triple(vals, fmt=pct):
    return " / ".join(fmt(v) for v in vals)


def main():
    rows = read_values()
    T = "Time on list (completed episodes, by start year)"
    R = "Re-listing after removal (by removal year)"
    F = "First-week addresses (1-7 Dec): persistence to 31 Jan"
    out = []

    def add(paper, measure, paper_value, ours, note):
        out.append(dict(paper=paper, measure=measure, paper_reports=paper_value, ours_gap0_gap1_gap2=ours, note=note))

    add("P01", "Share of listed addresses removed within 2 days", "42% (p.4, 6), 151 lists, 83 days",
        triple([pick(rows, T, "all", g, "share_within_2_days") for g in (0, 1, 2)]),
        "Ours: all completed episodes, one list family. At gap tolerance 1 the share is close to P01's; at 0 it is higher because of list flicker.")
    add("P01", "Mean days on list", "9 days on average (p.4, 6)",
        triple([pick(rows, T, "all", g, "mean_days") for g in (0, 1, 2)], lambda v: f"{v:.1f} d"),
        "Mean of completed episodes; P01 averages over many lists and its own removal definition.")
    add("P10", "Removed addresses listed again within about two months (60 days)",
        "40% re-indexed in the same list within the two months (p.7)",
        "; ".join(f"removed {y}: " + triple([pick(rows, R, y, g, "share_relisted_60d") for g in (0, 1, 2)])
                  for y in ("2024", "2025")),
        "Ours is higher than P10 at every tolerance; P10 crawls every 8 hours across 2,093 lists, ours is one daily list. Not a like-for-like rate.")
    add("P11", "Removed addresses listed again on the same list", "29.3% of listed addresses (p.3), Jan-Nov 2016",
        triple([pick(rows, "Addresses listed again after a first removal", "all", g, "share_relisted_ever") for g in (0, 1, 2)]),
        "Ours is per address over four years, so it is expected to be higher than a ten-month figure.")
    add("P11", "Share of re-listings that come within 30 days", "about 91% (p.3)",
        "; ".join(f"removed {y}: " + triple([pick(rows, R, y, g, "share_of_relistings_within_30d") for g in (0, 1, 2)])
                  for y in ("2023", "2024", "2025")),
        "Ours counts re-listings within 330 days of removal only.")
    add("P11", "Mean days to re-listing", "9 days on average (p.3)",
        "; ".join(f"removed {y}: " + triple([pick(rows, R, y, g, "mean_gap_days_within_330d") for g in (0, 1, 2)],
                                            lambda v: f"{v:.1f} d") for y in ("2023", "2024", "2025")),
        "Ours is the mean gap among re-listings within 330 days.")
    add("P08", "Addresses with 2 or more listing periods (repeat offenders)", "63.0% (p.6), 22 lists over ten years",
        triple([pick_gap_in_period(rows, "Addresses with 2 or more episodes", g, "share_repeat") for g in (0, 1, 2)]),
        "Different data (22 lists plus VirusTotal, 2007-2017) and period; P08 counts weekly life periods.")
    add("P08", "Repeat addresses whose mean time off the list exceeds 100 weeks",
        "most addresses (p.9)",
        pct(float([r for r in rows if r["quantity"].startswith("Churn model, weekly bins (addresses")][0]["share_mean_death_over_100_weeks"])),
        "Opposite pattern to P08, but our window is four years, so a gap over 100 weeks is rare by construction. Not comparable.")
    add("P10", "First-week addresses on the list in under half of the following 55 days",
        "43% of IPs stay on under half the crawls (p.5, 7)",
        "; ".join(f"{y}: " + pct(pick(rows, F, y, 0, "share_listed_under_half_of_days"))
                  for y in ("2022-23", "2023-24", "2024-25", "2025-26")),
        "P10's 43% is over all records; ours is the first-week group, as in P10's never-removed figure.")
    add("P10", "First-week addresses never removed in the following 55 days", "30% (p.7)",
        "; ".join(f"{y}: " + pct(pick(rows, F, y, 0, "share_never_removed"))
                  for y in ("2022-23", "2023-24", "2024-25", "2025-26")),
        "Never removed = listed on every day of the follow-up.")
    add("P09", "Unique addresses listed, 1 Dec to 20 Jul",
        "1,572 (PA Analyst) to 361,004 (DShield) per scan feed (p.5)",
        "; ".join(f"{y}: {int(pick(rows, 'Unique addresses listed, 1 Dec to 20 Jul', y, 0, 'unique_addresses')):,}"
                  for y in ("2022-23", "2023-24", "2024-25", "2025-26")),
        "Ours is one list on P09's window dates; the paper's range is across its scan feeds.")
    with open(config.OUT / "tableB2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    for r in out:
        print(r["paper"], "|", r["measure"], "|", r["ours_gap0_gap1_gap2"])


if __name__ == "__main__":
    main()
