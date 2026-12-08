# GLF website report

A one-page report on gracelifefellowship.org traffic for Grace Life Fellowship elders and staff, with published baselines beside each number.

Live: https://maquechoux-also.github.io/glf-traffic-dashboard/

## Files
| File | What it is |
|---|---|
| `index.html` | The page. It only draws what the two data files hold. |
| `data.js` | Grace Life's numbers for one period. Written by `scripts/pull_data.py`. |
| `benchmarks.js` | The published baselines, each with its source and the group it describes. Edited by hand. |
| `scripts/pull_data.py` | Read-only pull from Google Analytics (GA4) and Search Console. |
| `scripts/clarity_pull.py` | Read-only daily pull from Microsoft Clarity (whole site, by page, by device). |
| `scripts/clarity_month.py` | Adds up a month of Clarity days and writes the suggestions. Called by `pull_data.py`. |
| `scripts/test_clarity.py` | Checks the Clarity scripts on made-up numbers. |
| `.github/workflows/clarity-daily.yml` | Runs the Clarity pull every day and saves it to the `clarity-data` branch. |
| `.github/workflows/monthly-update.yml` | Runs the pull on the 4th of each month and commits `data.js`. |
| `.github/workflows/deploy.yml` | Publishes the page and its two data files to GitHub Pages on every push to `main`. |

## Monthly update
The scheduled job needs two repository secrets (Settings → Secrets and variables → Actions):
- `GA4_PROPERTY_ID`: the property's ID, digits only.
- `GOOGLE_SERVICE_ACCOUNT_JSON`: the full contents of a Google service-account key that has Viewer access on the GA4 property and Restricted access on the Search Console property.

Creating the service account is a one-time job done by a person signed in to Google; Echo Tango keeps the steps privately. Until the secrets exist the job fails with a message starting `STOP:` and the page keeps its last numbers.

GitHub switches off scheduled jobs in a public repo after 60 days with no activity. If a month is missed, re-enable the workflow under Actions and run it by hand.

Search terms are listed on the page only when every word is on the safe list in `scripts/pull_data.py`, so a search that names a person is never published.

To run it by hand: Actions → Monthly update → Run workflow.

If the numbers were committed but the publish (`deploy`) job failed, do not re-run the failed job: a re-run leaves two page bundles in one run and fails again. Start a new run instead: Actions → Deploy site → Run workflow.

Locally:
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
GA4_PROPERTY_ID=... GOOGLE_SERVICE_ACCOUNT_JSON="$(cat /path/to/key.json)" .venv/bin/python scripts/pull_data.py --check
```

## Clarity
Microsoft Clarity (project `z91vu2ulcx`) shows how people scroll and click. Its export API returns only the last 1 to 3 days and allows 10 calls a day, so:
- `Clarity daily` runs at 06:00 UTC, makes 3 calls for the last 24 hours and saves `clarity/YYYY-MM-DD.json` on the `clarity-data` branch. That branch is never published as the site, but like every branch here it is public. Addresses are cut to their path (other websites to their host) before saving, so no query string is kept.
- `Monthly update` reads that month's files, adds them up (percentages weighted by visits) and writes `clarity` and `suggestions` into `data.js`. The page shows how many days were collected. A missed day is simply missing; it cannot be pulled later.
- Suggestions come from fixed rules and thresholds in `scripts/clarity_month.py`. The thresholds are Echo Tango's starting points, not benchmarks; change them there.
- Heatmaps and recordings cannot be exported and never go on the page. Look at them in Clarity.

Setup, once: a Clarity project admin makes a token (Clarity → Settings → Data Export → Generate new API token) and saves it as the repository secret `CLARITY_API_TOKEN`. Then run Actions → Clarity daily → Run workflow with "Only test the token" ticked: it lists Clarity's metric and field names without saving anything. If they differ from the names in `clarity_month.py`, adjust that file.

## Baselines
No published study measures ordinary-week traffic for local church websites. Each row in `benchmarks.js` therefore names the nearest group with real data (small nonprofits, churches on Easter weekend, all industries). Add a figure only with a source you opened, the year, the sample and the group it describes. Unsourced "church statistics" from vendor blogs stay out.

## Checks
```
node -e "global.window={};require('./data.js');require('./benchmarks.js')"
python3 -m py_compile scripts/*.py
python3 scripts/test_clarity.py
```
Then open `index.html` in a browser.
