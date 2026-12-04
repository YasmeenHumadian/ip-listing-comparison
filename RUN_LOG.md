# Run log

| Date | What was run | Result |
| --- | --- | --- |
| 2026-12-04 | Part C table built from the 19 paper notes; arithmetic checks recomputed in tests | 19 rows, 10 tests pass |
| 2026-12-04 | `python -m compare.build_episodes` on data repo commit 20cd412 (window 2022-11-02 to 2026-12-01) | 2,509,130 distinct addresses; episodes built at gap tolerance 0, 1, 2 (83 s) |
| 2026-12-04 | `python -m compare.partB`, `compare.figB1`, `compare.tableB2` | outputs/partB_values.csv, figB1_time_on_list.png, tableB2.csv; daily counts match raw files on 5 spot-checked days; episodes match an independent rebuild on 3,000 random addresses (12,868 of 12,868) |
| 2026-12-04 | `python -m compare.partA` (9 windows x 7 method families, 2 test sets), `tableA1`, `figA2`, `make_results` | outputs/partA_runs.csv, partA_summary.csv, partA_aic.csv, tableA1.csv, figA2_decay_sweep.png, RESULTS.md; 31 tests pass |
| 2026-12-04 | Fresh clone of the repository, `python data/fetch_data.py` then `python -m compare.run_all` then `pytest` | every output csv and png identical to the committed ones; 31 tests pass |
