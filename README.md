# IP listing comparison

Code, tables and figures for the COMP516 Group 4 scoping review, *Wrongly Blocked IP Addresses and Reputation Recovery*.

This repository compares the methods used in the 19 included papers. It invents nothing: no made-up users, policies or detectors. It has three parts.

| Part | What it does | Data |
| --- | --- | --- |
| A | Re-runs the address-only prediction methods of P07, plus P11's two listing-memory baselines, with P07's own test setup | One real public dataset |
| B | Recomputes time on list, re-listing, churn and volume and sets them beside the papers' reported values | The same dataset |
| C | One table of what every paper reports, with page references and arithmetic checks | The papers |

## Data

Real data only: the public daily AbuseIPDB-based lists in [borestad/blocklist-abuseipdb](https://github.com/borestad/blocklist-abuseipdb), one list of the worst-offending IPv4 addresses per day. The analysis window is pinned to 2 Nov 2022 to 1 Dec 2026. The dataset has no labels for innocent users, so nothing here measures wrongful blocking.

```
pip install -r requirements.txt
python data/fetch_data.py        # about 1.5 GB at a fixed commit, not stored in git
python -m compare.run_all        # builds every table and figure, about 25 minutes
python -m pytest                 # 31 tests
```

After a rerun `git status` may list changed files even though nothing is wrong. On another operating system or numpy version the png files differ byte for byte (fonts), `partB_daily.npz` differs, and the linear-SVM list sizes in Part A move by a few hundred addresses out of about a billion (a handful of /24 blocks sit exactly on the decision boundary). Accuracy, precision, recall and F1 are the same to four decimals, and the Part B csv files are identical. Run `git restore .` to go back to the committed outputs.

The results are in [RESULTS.md](RESULTS.md); the underlying csv files and figures are in `outputs/`.

`paper_notes/` holds the notes taken from each of the 19 papers. `ASSUMPTIONS.md` lists every setting a paper left out and the choice made. `RUN_LOG.md` records what was run and when.
