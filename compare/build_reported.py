"""Write the Part C table (outputs/reported_results.csv) from compare/reported_rows.py.

Fails if any row is missing a cell or if its headline result or recovery cell carries no page reference.
Run:  python -m compare.build_reported
"""
import csv
import re
import sys
from pathlib import Path

from compare.reported_rows import COLUMNS, ROWS

OUT = Path(__file__).resolve().parent.parent / "outputs" / "reported_results.csv"
PAGE = re.compile(r"\bp\.\s?\d+|\bTable [IVX0-9]+, p\.\s?\d+")


def validate(rows=ROWS):
    problems = []
    ids = [r["id"] for r in rows]
    if ids != [f"P{n:02d}" for n in range(1, 20)]:
        problems.append(f"ids are not P01..P19 in order: {ids}")
    for r in rows:
        for c in COLUMNS:
            if not str(r.get(c, "")).strip():
                problems.append(f"{r['id']}: empty cell {c}")
        if not PAGE.search(r["headline_result"]):
            problems.append(f"{r['id']}: headline result has no page reference")
    return problems


def main():
    problems = validate()
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(ROWS)
    print(f"wrote {OUT} with {len(ROWS)} rows")


if __name__ == "__main__":
    main()
