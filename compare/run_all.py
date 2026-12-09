"""Run everything in order, after `python data/fetch_data.py`:   python -m compare.run_all

About 25 minutes on a 2-core machine (the Part A runs take most of it)."""
import time

from compare import build_episodes, build_reported, figA1, figA2, figB1, make_results, partA, partB, tableA1, tableB2


def main():
    steps = [("Part C table", build_reported.main), ("episode tables", build_episodes.main), ("Part B", partB.main),
             ("figure B1", figB1.main), ("table B2", tableB2.main), ("Part A (27 runs)", partA.main),
             ("table A1", tableA1.main), ("figure A1", figA1.main), ("figure A2", figA2.main), ("results page", make_results.main)]
    for name, fn in steps:
        t0 = time.time()
        print(f"== {name}", flush=True)
        fn()
        print(f"   done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
