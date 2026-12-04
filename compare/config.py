"""Settings shared by every part. Change them here, not in the code."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "blocklist-abuseipdb"
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "outputs"

# The data repository keeps growing, so the window is pinned.
FIRST_DAY = "2022-11-02"
LAST_DAY = "2026-12-01"
