import csv

from compare import config


def test_tableB2_rows_cite_a_page_and_have_values():
    rows = list(csv.DictReader(open(config.OUT / "tableB2.csv")))
    assert len(rows) == 11
    for r in rows:
        assert r["ours_gap0_gap1_gap2"].strip() and r["paper_reports"].strip()
        assert "(p." in r["paper_reports"]
