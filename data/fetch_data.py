"""Download the public data the real-data experiments need.

Run from anywhere:   python data/fetch_data.py

It copies one public repository, at one fixed commit, into data/raw/ (never committed to git, about 1.5 GB):
  borestad/blocklist-abuseipdb   one list of the worst-offending IPs per day, 2 Nov 2022 onward,
                                 plus a cumulative list with country, ASN and organisation.

Nothing here is read as code. The files are plain text lists. If a copy is already there, the script
checks it and does not download again.
"""

import subprocess
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
REPO_URL = "https://github.com/borestad/blocklist-abuseipdb"
TARGET = RAW / "blocklist-abuseipdb"
# The data repository keeps changing, so the exact commit the results were made from is fixed here.
PINNED_COMMIT = "20cd412724e391b48502ee4611a3f0334a1a4592"


def check_download(target=TARGET):
    """Return (number of daily lists, first day, last day). Raises if the folder looks wrong."""
    db = target / "db"
    days = sorted(p.name for p in db.iterdir() if p.is_dir() and len(p.name) == 10 and p.name[:2] == "20")
    if not days:
        raise RuntimeError(f"No daily lists found in {db}")
    if not (target / "abuseipdb-s100-all.ipv4.gz").exists():
        raise RuntimeError("The cumulative list abuseipdb-s100-all.ipv4.gz is missing")
    return len(days), days[0], days[-1]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    git = lambda *args: subprocess.run(["git", "-C", str(TARGET), *args], check=True)
    if not TARGET.exists():
        print(f"Downloading {REPO_URL} at commit {PINNED_COMMIT[:7]} (about 1.5 GB, this can take several minutes)...")
        TARGET.mkdir(parents=True)
        git("init", "-q")
        git("remote", "add", "origin", REPO_URL)
        git("fetch", "-q", "--depth", "1", "origin", PINNED_COMMIT)
        git("checkout", "-q", "FETCH_HEAD")
    head = subprocess.run(["git", "-C", str(TARGET), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if head != PINNED_COMMIT:
        raise RuntimeError(f"data/raw holds commit {head[:7]}, not {PINNED_COMMIT[:7]}; delete data/raw/blocklist-abuseipdb and run again")
    n, first, last = check_download()
    print(f"OK: {n} daily lists, {first} to {last}, in {TARGET}")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # keep the message plain for people who are not used to tracebacks
        print(f"Could not finish: {err}", file=sys.stderr)
        sys.exit(1)
