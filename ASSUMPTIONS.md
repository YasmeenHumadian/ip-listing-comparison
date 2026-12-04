# Assumptions

Settings the papers do not state, and what this repository does instead. Each is reported next to the result it affects.

1. **Analysis window.** The data repository keeps growing. Everything is pinned to 2 Nov 2022 to 1 Dec 2026 (1,491 daily lists, one missing day carried forward) so results can be reproduced.
2. **Part C page numbers** are PDF page numbers (page 1 is the first page of the PDF we hold), not the printed page numbers.
3. **Data version.** Daily lists come from borestad/blocklist-abuseipdb at commit 20cd412 (AbuseIPDB-based worst-offender IPv4 lists). A fresh build gives 2,509,130 distinct addresses, not the 2,508,785 in an earlier build, because the data repository was updated in between. One list family only; there are no labels for innocent users.
4. **Missing day.** 2022-11-10 has no list; the previous day's list is carried forward.
5. **Episode and gap tolerance.** An episode is a run of consecutive listed days. A gap tolerance of 1 or 2 joins episodes separated by up to that many unlisted days. The papers do not say how they join listings, and one-day gaps in this data are largely list flicker (an address missing from one daily list and back the next), so every Part B result is reported at tolerance 0, 1 and 2.
6. **Censoring.** Episodes starting on the first day of the window (start unknown) and episodes still open on the last day (end unknown) are left out of time-on-list.
7. **P10 first-week protocol.** Addresses first listed 1-7 December; follow-up is 8 December to 31 January (55 days). "Under half the crawls" = listed on fewer than half of the follow-up days. "Never removed" = listed on every follow-up day.
8. **Re-listing.** Shares are by calendar year of the removal, with follow-up limits of 30, 60 and 330 days; removals without a full follow-up inside the window are left out of that share (an undefined share is empty, not 0).
9. **Not like-for-like.** Our resolution is 1 day (P01 and P10 crawl every 8 hours to weekly), we use one list family (the papers use 22 to 2,093 lists), and the windows differ (P08 ten years, P11 ten months). Table B2 states this beside each pair; P05's association durations are context only.
