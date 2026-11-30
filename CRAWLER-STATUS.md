# Live crawler checks

Checked: 2026-11-16T20:03:46.706154+00:00

one page, max six HTTP requests, 90s per source; working requires a body of at least 150 words. No database writes, AI calls or full archive crawls were performed.

Working means at least one sampled article body contained 150 words. Partial means metadata or an abstract was extracted. Blocked means HTTP 401/403/429; failed can also mean a network/TLS failure or empty extraction. These are point-in-time checks from this network, not uptime guarantees.

| Source | Latest check | Observed statuses | Sample body words | Notes |
|---|---|---|---|---|
| aei | failed | blocked, failed | ? | Optional Google News URL decoder is unavailable in the supported runtime; direct feed also returned 403. |
| americanprogress | working | working | 25, 2788 |  |
| atlantic-council | failed | failed, working | ? | Succeeded in earlier checks; later requests were blocked or failed. Treat as intermittent. |
| brookings | working | working | 1595, 6518 |  |
| carnegie | working | working | 622, 1467 | Fixed collection filtering; excludes people/media profiles. |
| carnegie-europe | working | working | 1479, 933 | Fixed Europe discovery; now uses the actual Europe listing. |
| cato | failed | blocked, failed | ? |  |
| cfr | working | working | 4248, 3000 |  |
| chatham-house | blocked | blocked | ? |  |
| cnas | working | working | 188, 349 |  |
| crisisgroup | blocked | blocked | ? |  |
| csis | blocked | blocked | ? |  |
| ecfr | working | working | 592, 535 |  |
| fdd | blocked | blocked | ? | Succeeded in earlier checks; later requests were blocked or failed. Treat as intermittent. |
| heritage | blocked | blocked | ? |  |
| hudson | working | working | 927, 1460 |  |
| icfr | failed | failed | ? | TLS connection failed for the configured source. |
| ict | working | working | 3123, 3004 |  |
| iiss | blocked | blocked | ? |  |
| jcpa | working | working | 1887, 641 |  |
| jiss | working | working | 2141, 3879 |  |
| mitvim | working | working | 1526, 1099 |  |
| piie | partial | partial | 119, 65 | Landing pages contain abstracts; full papers are linked PDFs. |
| rand | working | working | 743, 224 |  |
| stimson | blocked | blocked, failed | ? |  |
| wilson | working | working | 3069, 1215 |  |

## Recommended release configuration

Enable sources with a recent verified full-body check. Review PIIE as summary-only unless PDF text ingestion is added. Keep sources with persistent access/TLS failures disabled until an approved feed/API or network access is available. Do not treat an imported parser as a working crawler.

Recheck with `cd backend` then `python scripts/check_crawlers.py`. Detailed status codes and sampled URLs are in `CRAWLER-STATUS.json`.
