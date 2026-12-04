"""Build abuse-episode tables from the daily lists (gap tolerance 0, 1 and 2 days).

An episode is one unbroken run of days on which an address is in the daily list. It is not a block.
Run:  python -m compare.build_episodes
"""
import datetime as dt
import json
import time

from compare import config
from compare.episodes import build_episodes, save_episodes


def main():
    t0 = time.time()
    first = dt.date.fromisoformat(config.FIRST_DAY)
    last = dt.date.fromisoformat(config.LAST_DAY)
    result, info = build_episodes(config.RAW / "db", gaps=(0, 1, 2), first=first, last=last,
                                  progress=lambda k, n: print(f"day {k}/{n}", flush=True))
    config.DERIVED.mkdir(parents=True, exist_ok=True)
    for g, table in result.items():
        save_episodes(config.DERIVED / f"episodes_g{g}.npz", table, info)
    with open(config.DERIVED / "episodes_info.json", "w") as f:
        json.dump({**info, "seconds": round(time.time() - t0)}, f, indent=1)
    print("done", info["n_days"], "days,", info["n_addresses"], "addresses,", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
