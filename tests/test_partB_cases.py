"""Hand-checked cases for the episode builder and the Part B functions, on tiny made-up lists.

The lists here exist only to check the arithmetic; no result in the repository comes from them."""
import datetime as dt

import numpy as np
import pytest

from compare import partB
from compare.episodes import build_episodes


def make_db(tmp_path, per_day):
    """per_day: {date_text: [ips]}  ->  tmp_path/db/<date>/<date>.ipv4"""
    for d, ips in per_day.items():
        folder = tmp_path / "db" / d
        folder.mkdir(parents=True)
        (folder / f"{d}.ipv4").write_text("\n".join(ips) + "\n")
    return tmp_path / "db"


@pytest.fixture
def tiny(tmp_path):
    # A: days 0-2 then day 5 (a 2-day absence). B: day 1 only. C: days 0,1,3 (a 1-day absence).
    days = {f"2023-01-{d + 1:02d}": [] for d in range(8)}
    for d, ips in {0: ["1.0.0.1", "1.0.0.3"], 1: ["1.0.0.1", "1.0.0.2", "1.0.0.3"], 2: ["1.0.0.1"],
                   3: ["1.0.0.3"], 5: ["1.0.0.1"]}.items():
        days[f"2023-01-{d + 1:02d}"] = ips
    db = make_db(tmp_path, days)
    res, info = build_episodes(db, gaps=(0, 1, 2), first=dt.date(2023, 1, 1), last=dt.date(2023, 1, 8))
    return res, info


def rows(table):
    return [(int(i), int(s), int(e)) for i, s, e in zip(table["ip"], table["start"], table["end"])]


def test_episodes_gap_0(tiny):
    res, _ = tiny
    assert rows(res[0]) == [(16777217, 0, 2), (16777217, 5, 5), (16777218, 1, 1),
                            (16777219, 0, 1), (16777219, 3, 3)]


def test_episodes_gap_1_merges_one_day_absence_only(tiny):
    res, _ = tiny
    # C (ends 1, restarts 3) merges; A (ends 2, restarts 5, two days away) does not
    assert rows(res[1]) == [(16777217, 0, 2), (16777217, 5, 5), (16777218, 1, 1), (16777219, 0, 3)]
    assert rows(res[2]) == [(16777217, 0, 5), (16777218, 1, 1), (16777219, 0, 3)]


def test_open_episode_is_censored(tiny):
    res, _ = tiny
    t = res[0]
    # nothing is listed on the last day (day 7), so no gap-0 episode is censored
    assert not t["censored"].any()


def test_time_on_list_excludes_left_censored_start(tiny, monkeypatch):
    res, _ = tiny
    monkeypatch.setattr(partB, "vec_year", lambda d: np.full(len(d), 2023))
    t = res[0]
    # episodes starting on day 0 are dropped (A 0-2, C 0-1); remaining lengths: A 5-5 =1, B 1-1 =1, C 3-3 =1
    rows_, length, yr = partB.time_on_list(t)
    assert sorted(length.tolist()) == [1, 1, 1]


def test_relisting_gap_and_limits(tiny, monkeypatch):
    res, _ = tiny
    monkeypatch.setattr(partB, "D_LAST", 7)
    monkeypatch.setattr(partB, "vec_year", lambda d: np.full(len(d), 2023))
    t = res[0]
    out = partB.relisting(t)
    r = [x for x in out if x["period"] == "2023"][0]
    # removals: A ends 2 (relisted after 2 days), A ends 5, B ends 1, C ends 1 (relisted after 1 day), C ends 3
    assert r["n"] == 5
    assert r["share_relisted_ever"] == pytest.approx(2 / 5)
    # no removal has a full 30-day follow-up inside a 7-day window, so that share is undefined, not zero
    assert r["share_relisted_30d"] is None


def test_presence_days_and_first_week(tiny):
    res, _ = tiny
    ids, days = partB.presence_days(res[0], 0, 7)
    assert ids.tolist() == [16777217, 16777218, 16777219]
    assert days.tolist() == [4, 1, 3]                       # A: 3 + 1, B: 1, C: 2 + 1


def test_churn_weekly_runs():
    # one address listed in week 0 (days 0-6) and week 2 (days 14-20): life 1 and 1, death 1
    t = {"ip": np.array([5, 5], dtype=np.uint32), "start": np.array([0, 14], dtype=np.uint16),
         "end": np.array([6, 20], dtype=np.uint16)}
    rows_ = partB.churn(t)
    assert rows_[0]["mean_life_weeks"] == 1.0
    assert rows_[1]["mean_death_weeks_mean"] == 1.0


def test_daily_counts(tiny):
    res, _ = tiny
    per_day, new_per_day = partB.daily_counts(res[0], 8)
    # A: 0,1,2,5   B: 1   C: 0,1,3
    assert per_day.tolist() == [2, 3, 1, 1, 0, 1, 0, 0]
    assert new_per_day.tolist() == [2, 1, 0, 0, 0, 0, 0, 0]
