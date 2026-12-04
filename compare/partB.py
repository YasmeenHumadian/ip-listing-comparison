"""Part B: recompute, on our one dataset, the listing-duration quantities that several papers report.

Everything is computed from the abuse-episode tables (compare/build_episodes.py). An episode is a run of
consecutive days an address is in the daily list; at gap tolerance 0 a one-day absence ends it, which is
the papers' definition of a removal (absent from the next list). Time resolution is one day.

Run:  python -m compare.partB
Writes outputs/partB_values.csv and outputs/partB_lengths.csv.
"""
import csv
import datetime as dt

import numpy as np

from compare import config
from compare.episodes import load_episodes

D0 = dt.date.fromisoformat(config.FIRST_DAY)
D_LAST = (dt.date.fromisoformat(config.LAST_DAY) - D0).days          # last day number in the window


def ratio(a, b, digits=4):
    """a / b rounded, or None when b is 0 (for example no removal has a full follow-up in the window)."""
    return None if b == 0 else round(a / b, digits)


def day(date_text):
    return (dt.date.fromisoformat(date_text) - D0).days


def year_bounds(y):
    return day(f"{y}-01-01"), day(f"{y}-12-31")


def year_of(d):
    return (D0 + dt.timedelta(days=int(d))).year


def vec_year(days):
    """Calendar year of each day number."""
    edges = np.array([day(f"{y}-01-01") for y in range(2022, 2028)])
    return 2021 + np.searchsorted(edges, days, side="right")


# ---------------------------------------------------------------- loading
def load(g=0):
    table, info = load_episodes(config.DERIVED / f"episodes_g{g}.npz")
    return table, info


# ---------------------------------------------------------------- 1. time on list
def time_on_list(t):
    """Length in days of completed episodes, by calendar year of the episode's first day.

    Episodes that start on the first day of the data are left out (they began earlier, length unknown) and
    episodes still open on the last day are left out (right-censored)."""
    start, end = t["start"].astype(np.int64), t["end"].astype(np.int64)
    keep = (start > 0) & (~t["censored"])
    length = end - start + 1
    yr = vec_year(start)
    rows = []
    for y in (2023, 2024, 2025):
        L = length[keep & (yr == y)]
        rows.append(dict(
            quantity="Time on list (completed episodes, by start year)", period=str(y), n=len(L),
            mean_days=round(float(L.mean()), 2), median_days=float(np.median(L)),
            share_1_day=round(float((L <= 1).mean()), 4), share_within_2_days=round(float((L <= 2).mean()), 4),
            share_within_7_days=round(float((L <= 7).mean()), 4), share_30_days_or_more=round(float((L >= 30).mean()), 4)))
    L = length[keep]
    rows.append(dict(
        quantity="Time on list (completed episodes, by start year)", period="all", n=len(L),
        mean_days=round(float(L.mean()), 2), median_days=float(np.median(L)),
        share_1_day=round(float((L <= 1).mean()), 4), share_within_2_days=round(float((L <= 2).mean()), 4),
        share_within_7_days=round(float((L <= 7).mean()), 4), share_30_days_or_more=round(float((L >= 30).mean()), 4)))
    return rows, length[keep], yr[keep]


# ---------------------------------------------------------------- 2. re-listing
def relisting(t):
    """After a removal (episode end), is the same address listed again, and how soon?

    Per removal, by calendar year of the removal. A removal is only counted for a time limit if the whole
    follow-up (the limit) fits inside the window, so late removals do not look like non-repeat."""
    ip = t["ip"]
    end = t["end"].astype(np.int64)
    start = t["start"].astype(np.int64)
    n = len(ip)
    removal = ~t["censored"]                                            # episode ended inside the window
    has_next = np.zeros(n, dtype=bool)
    has_next[:-1] = ip[:-1] == ip[1:]
    next_start = np.full(n, -1, dtype=np.int64)
    next_start[:-1] = start[1:]
    gap = np.where(has_next, next_start - end - 1, -1)                  # unlisted days before the next episode
    yr = vec_year(end + 1)                                              # year in which the address left the list
    rows = []
    for y in (2023, 2024, 2025):
        sel = removal & (yr == y)
        r = {}
        for limit in (30, 60, 330):
            full = sel & (end + 1 + limit <= D_LAST)
            again = full & has_next & (gap <= limit)
            r[limit] = (int(full.sum()), int(again.sum()))
        g_all = gap[sel & has_next]
        g330 = gap[sel & has_next & (end + 1 + 330 <= D_LAST) & (gap <= 330)]
        rows.append(dict(
            quantity="Re-listing after removal (by removal year)", period=str(y), n=int(sel.sum()),
            share_relisted_30d=ratio(r[30][1], r[30][0]), share_relisted_60d=ratio(r[60][1], r[60][0]),
            share_relisted_330d=ratio(r[330][1], r[330][0]),
            share_relisted_ever=ratio(int((sel & has_next).sum()), int(sel.sum())),
            mean_gap_days_within_330d=round(float(g330.mean()), 2) if len(g330) else None,
            share_of_relistings_within_30d=ratio(int((g330 <= 30).sum()), len(g330))))
    # per address: of addresses with at least one completed episode, share listed again afterwards
    ids, first_idx = np.unique(ip, return_index=True)
    last_row = np.append(first_idx[1:], n) - 1
    n_ep = last_row - first_idx + 1
    completed_first = removal[first_idx]                                  # address's first episode ended inside window
    again_ip = completed_first & (n_ep >= 2)
    rows.append(dict(
        quantity="Addresses listed again after a first removal", period="all", n=int(completed_first.sum()),
        share_relisted_ever=round(float(again_ip.sum() / completed_first.sum()), 4)))
    return rows


# ---------------------------------------------------------------- 3. repeat share (P08) at three gap tolerances
def repeat_share():
    rows = []
    for g in (0, 1, 2):
        t, _ = load(g)
        ids, first_idx, counts = np.unique(t["ip"], return_index=True, return_counts=True)
        rows.append(dict(quantity="Addresses with 2 or more episodes", period=f"gap tolerance {g} d", n=len(ids),
                         share_repeat=round(float((counts >= 2).mean()), 4)))
    return rows


# ---------------------------------------------------------------- 4. liveness and first-week persistence (P10)
def presence_days(t, lo, hi):
    """Days listed inside [lo, hi] per address that has any listing there. Returns (ips, days)."""
    start, end, ip = t["start"].astype(np.int64), t["end"].astype(np.int64), t["ip"]
    sel = (end >= lo) & (start <= hi)
    overlap = np.minimum(end[sel], hi) - np.maximum(start[sel], lo) + 1
    ids, inv = np.unique(ip[sel], return_inverse=True)
    days = np.zeros(len(ids), dtype=np.int64)
    np.add.at(days, inv, overlap)
    return ids, days


def first_week(t):
    """P10 protocol: addresses listed 1-7 Dec; days listed 8 Dec-31 Jan out of 55."""
    rows = []
    for w in (2022, 2023, 2024, 2025):
        a, b = day(f"{w}-12-01"), day(f"{w}-12-07")
        lo, hi = day(f"{w}-12-08"), day(f"{w + 1}-01-31")
        fw_ids, _ = presence_days(t, a, b)
        ids, days = presence_days(t, lo, hi)
        live = np.zeros(len(fw_ids), dtype=np.int64)
        pos = np.searchsorted(ids, fw_ids)
        pos = np.clip(pos, 0, max(len(ids) - 1, 0))
        ok = ids[pos] == fw_ids
        live[ok] = days[pos[ok]]
        n_days = hi - lo + 1
        rows.append(dict(
            quantity="First-week addresses (1-7 Dec): persistence to 31 Jan", period=f"{w}-{str(w + 1)[2:]}", n=len(fw_ids),
            share_listed_under_half_of_days=round(float((live < 0.5 * n_days).mean()), 4),
            share_never_removed=round(float((live == n_days).mean()), 4)))
    return rows


# ---------------------------------------------------------------- 5. churn model (P08)
def churn(t):
    """Weekly alive/dead periods per address (P08's life and death time), over the whole window."""
    ip = t["ip"]
    ws = t["start"].astype(np.int64) // 7
    we = t["end"].astype(np.int64) // 7
    n = len(ip)
    new_run = np.ones(n, dtype=bool)
    same = ip[1:] == ip[:-1]
    new_run[1:] = ~same | (ws[1:] > we[:-1] + 1)
    run_id = np.cumsum(new_run) - 1
    first_row = np.flatnonzero(new_run)
    last_row = np.append(first_row[1:], n) - 1
    run_ip, run_ws, run_we = ip[first_row], ws[first_row], we[last_row]
    life = run_we - run_ws + 1
    n_runs = len(run_ip)
    same_ip = run_ip[1:] == run_ip[:-1]
    death = (run_ws[1:] - run_we[:-1] - 1)[same_ip]
    death_ip = run_ip[1:][same_ip]
    ids, inv = np.unique(run_ip, return_inverse=True)
    mean_life = np.bincount(inv, weights=life) / np.bincount(inv)
    d_ids, d_inv = np.unique(death_ip, return_inverse=True)
    mean_death = np.bincount(d_inv, weights=death) / np.bincount(d_inv)
    runs_per_ip = np.bincount(inv)
    rows = [dict(quantity="Churn model, weekly bins (all addresses)", period="whole window", n=len(ids),
                 mean_life_weeks=round(float(mean_life.mean()), 2),
                 share_with_2_or_more_life_periods=round(float((runs_per_ip >= 2).mean()), 4)),
            dict(quantity="Churn model, weekly bins (addresses with 2 or more life periods)", period="whole window",
                 n=len(d_ids), mean_death_weeks_median=round(float(np.median(mean_death)), 2),
                 mean_death_weeks_mean=round(float(mean_death.mean()), 2),
                 share_mean_death_over_100_weeks=round(float((mean_death > 100).mean()), 4),
                 median_arrival_rate_per_week=round(float(np.median(1 / mean_death)), 4))]
    return rows


# ---------------------------------------------------------------- 6. volume
def daily_counts(t, n_days):
    """Addresses listed on each day, and addresses listed for the first time on each day."""
    start, end = t["start"].astype(np.int64), t["end"].astype(np.int64)
    diff = np.zeros(n_days + 1, dtype=np.int64)
    np.add.at(diff, start, 1)
    np.add.at(diff, end + 1, -1)
    per_day = np.cumsum(diff)[:n_days]
    new_per_day = np.bincount(start[t["idx"] == 1], minlength=n_days)
    return per_day, new_per_day


def volume(t):
    """Listed addresses per day, new addresses per day, and unique addresses in an 8-month window like P09's."""
    per_day, new_per_day = daily_counts(t, D_LAST + 1)
    rows = []
    for y in (2023, 2024, 2025):
        a, b = year_bounds(y)
        rows.append(dict(quantity="Volume per day (listed addresses)", period=str(y), n=b - a + 1,
                         median_listed_per_day=int(np.median(per_day[a:b + 1])), min_listed_per_day=int(per_day[a:b + 1].min()),
                         max_listed_per_day=int(per_day[a:b + 1].max()),
                         median_new_per_day=int(np.median(new_per_day[a:b + 1])),
                         share_of_listings_new=round(float(new_per_day[a:b + 1].sum() / per_day[a:b + 1].sum()), 4)))
    for w in (2022, 2023, 2024, 2025):
        a, b = day(f"{w}-12-01"), day(f"{w + 1}-07-20")
        ids, _ = presence_days(t, a, b)
        rows.append(dict(quantity="Unique addresses listed, 1 Dec to 20 Jul", period=f"{w}-{str(w + 1)[2:]}",
                         n=b - a + 1, unique_addresses=len(ids)))
    return rows, per_day, new_per_day


def main():
    t0, info = load(0)
    rows = []
    r, length, yr = time_on_list(t0)
    rows += r
    rows += relisting(t0)
    rows += repeat_share()
    rows += first_week(t0)
    rows += churn(t0)
    v, per_day, new_per_day = volume(t0)
    rows += v
    for r in rows:
        r["gap_tolerance_days"] = 0
    # Sensitivity: a one-day absence can be list flicker rather than a real removal, so repeat the two
    # duration measures with an absence of 1 and of 2 days treated as part of the same episode.
    for g in (1, 2):
        tg, _ = load(g)
        extra = time_on_list(tg)[0] + relisting(tg)
        for r in extra:
            r["gap_tolerance_days"] = g
        rows += extra
    config.OUT.mkdir(exist_ok=True)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(config.OUT / "partB_values.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    # length distribution per year for the figure: share of completed episodes lasting at most d days
    with open(config.OUT / "partB_lengths.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "days", "share_ending_within_days"])
        for y in (2023, 2024, 2025):
            L = length[yr == y]
            for d in list(range(1, 31)) + [45, 60, 90, 120, 180]:
                w.writerow([y, d, round(float((L <= d).mean()), 5)])
    np.savez_compressed(config.OUT / "partB_daily.npz", listed=per_day, new=new_per_day)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
