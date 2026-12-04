"""Recompute every arithmetic check quoted in compare/reported_rows.py from the papers' own numbers."""
import math

from compare.build_reported import validate


def f1(p, r):
    return 2 * p * r / (p + r)


def test_table_is_complete_and_has_pages():
    assert validate() == []


def test_p12_human_f1():
    assert round(f1(0.898, 0.251), 2) == 0.39


def test_p14_f1_does_not_match():
    assert round(f1(0.8890, 0.5803), 2) == 0.70      # paper reports .9022


def test_p17_mbk_f_about_80():
    assert round(f1(0.77, 0.84) * 100) == 80          # paper reports 78


def test_p19_implied_fpr():
    mal, ben = 127_000, 2_170_000
    p, r = 0.965, 0.972
    tp = r * mal
    fp = tp * (1 - p) / p
    assert math.isclose(fp / ben, 0.0021, abs_tol=0.0002)   # about 0.21%, paper reports 1.8%


def test_p13_sample_count():
    assert 40_347 + 17_147 == 57_494 != 61_262


def test_p07_list_size_ratio():
    assert 44_196_608 / 270_200 > 150                 # N=1 list over 150 times the real one
    assert 279_589 / 270_200 < 1.04


def test_p09_ratios():
    assert round(363_799 / 20_674_149 * 100, 1) == 1.8 or round(363_799 / 20_674_149 * 100, 2) == 1.76
    assert round(363_799 / 425_286 * 100, 1) == 85.5


def test_p02_sums():
    assert 2_618 + 330 == 2_948
    assert round(2_948 / 10_918 * 100, 1) == 27.0
    assert 10_766 + 152 == 10_918
    assert round(152 / 10_918 * 100, 1) == 1.4


def test_p01_list_shares():
    assert round((151 - 61) / 151 * 100) == 60
    assert round((151 - 72) / 151 * 100) == 52
