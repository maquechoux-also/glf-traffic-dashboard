# Handoff

## Date and branch
12/8/2026. PR 2 (Clarity section) merged 12/8 with Erick's OK; the deploy passed and the live page looks the same (Clarity sections hidden until there is data). This file is updated on `clarity/fields` (PR 3). `main` holds the November report (Nov 5 to 30) from the 12/4 monthly run.

## Done 12/8 (Clarity section and monthly suggestions)
- Erick asked for Microsoft Clarity on the report plus a monthly list of plain-language suggestions: what is working, what to change, what would help people find things faster.
- Clarity's Data Export API (read 12/8 from Microsoft's page, updated 2025-12-05): returns only the last 1 to 3 days, 10 calls a project per day, 1,000 rows, dimensions include URL and Device. It does not export heatmap images or click positions.
- So: `Clarity daily` workflow pulls the last 24 hours each day at 06:00 UTC (2 calls since PR 3) and saves one file per day on the `clarity-data` branch; `Monthly update` adds the month up into `data.js` (`clarity`, `suggestions`). New page sections: "How people use the site" and "Suggestions for this month". Until there is Clarity data both stay hidden behind a one-line note.
- Suggestions come from fixed rules in `scripts/clarity_month.py`; the thresholds are Echo Tango's starting guesses, not benchmarks.
- Erick considered making the repo private (GitHub Pro, or GitLab) and decided 12/8 to keep it public with its limits. So the `clarity-data` branch is public too: it holds page and device totals only, with addresses cut to their path.
- Checked: `scripts/test_clarity.py` on made-up numbers, the page in a browser at phone and desktop width with sample data and with today's `data.js` (sections hidden), the workflows' git steps in a local dry run.
- Token: Erick saved `CLARITY_API_TOKEN` 12/8. The token check (run 48101216518) answered with 16 metrics, whole site, no dimension. Fields: the six click metrics carry `sessionsCount`, `sessionsWithMetricPercentage`, `sessionsWithoutMetricPercentage`, `pagesViews`, `subTotal`; `ScrollDepth` `averageScrollDepth`; `Traffic` `totalSessionCount`, `totalBotSessionCount`, `distinctUserCount`, `pagesPerSessionPercentage`; `EngagementTime` `activeTime`, `totalTime`; `Browser`, `Device`, `OS`, `Country`, `PageTitle`, `ReferrerUrl` as `name` + `sessionsCount`; `PopularPages` as `url` + `visitsCount`. These match the roll-up.
- PR 3: the device split now comes from the whole-site reply's `Device` metric, so the separate device call is gone (2 calls a day, 8 left for checks).

## Next
1. Merge PR 3 (Erick's OK; a merge is a live deploy, with no visible change).
2. 12/9, after 06:00 UTC: open the first file on the `clarity-data` branch and check the per-page (`url`) reply. It has not been seen yet; the roll-up expects each row to carry the page address in a field named like `Url`. If it differs, fix `clarity_month.py`; the saved days are kept as they came, so nothing is lost.
3. Run `python3 scripts/clarity_month.py <folder> 2026-12-01 2026-12-31` on a few saved days to see the first real suggestions.
4. The 1/4/2027 run covers December: only the days after the token, so the page will say "a sample". January 2027 is the first full Clarity month.
5. After two or three months, look at whether the thresholds give useful suggestions and tune them.

## Open
- The per-page reply (`dimension1=URL`) has not been seen; the parser matches field names loosely and shows a dash for anything missing.
- A day the job misses cannot be pulled later (the API's window is 72 hours at most and cannot be split by day).
- GitHub switches off scheduled jobs after 60 days without repo activity; the daily commits to `clarity-data` should keep the repo active, but this is not confirmed.
- Optional, not built: a hand-written "From the heatmaps" note for the page, filled in after a monthly look in Clarity.
