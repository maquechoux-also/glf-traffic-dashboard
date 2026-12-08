#!/usr/bin/env python3
"""Pull one day of Microsoft Clarity totals and save them for the monthly roll-up.

Clarity's Data Export API returns only the last 1 to 3 days and allows 10 calls a project
per day, so a month has to be built from daily pulls. This script makes three calls
(whole site, by page, by device) for the last 24 hours and writes one file per day.

Read-only against Clarity. Totals only: Clarity's export holds no recordings or per-visitor data.
Every web address is cut to its path (or, for other websites, to the host) before saving,
so query strings such as ?email=... never reach the public repo.

    python scripts/clarity_pull.py --out clarity        # save today's pull as clarity/YYYY-MM-DD.json
    python scripts/clarity_pull.py --check              # one call; prints metric and field names only

Environment:
    CLARITY_API_TOKEN   project API token (Clarity > Settings > Data Export). Never printed.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

API = "https://www.clarity.ms/export-data/api/v1/project-live-insights"
SITE_HOSTS = {"gracelifefellowship.org", "www.gracelifefellowship.org"}
# name in the saved file -> extra query parameters
CALLS = [("site", {}), ("url", {"dimension1": "URL"}), ("device", {"dimension1": "Device"})]


def fail(msg):
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(2)


def get(token, params):
    import requests

    r = requests.get(API, params={"numOfDays": 1, **params},
                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, timeout=60)
    if r.status_code != 200:
        # Actions logs in a public repo are public: the status code only, never the reply.
        hint = {401: " (token wrong or expired)", 403: " (token lacks access)", 429: " (10 calls a day used up)"}
        fail(f"Clarity returned {r.status_code}{hint.get(r.status_code, '')}")
    try:
        data = r.json()
    except ValueError:
        fail("Clarity's reply was not JSON.")
    if not isinstance(data, list):
        fail("Clarity's reply was not a list of metrics.")
    return data


def clean_url(value):
    """A GLF address keeps its path; any other address keeps its host. Query and fragment are dropped."""
    v = value.strip()
    if "://" in v:
        parts = urlsplit(v)
        host = (parts.hostname or "").lower()
        if host in SITE_HOSTS:
            return parts.path or "/"
        return host
    if v.startswith("/"):
        return urlsplit(v).path or "/"
    return v


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    if isinstance(obj, str):
        return clean_url(obj)[:300]
    return obj


def main():
    args = sys.argv[1:]
    token = os.environ.get("CLARITY_API_TOKEN", "").strip()
    if not token:
        fail("CLARITY_API_TOKEN is not set. See README.md, 'Clarity'.")

    if "--check" in args:
        data = get(token, {})
        print(f"Clarity ok: {len(data)} metrics")
        for m in data:
            info = m.get("information") or []
            keys = sorted({k for row in info if isinstance(row, dict) for k in row})
            print(f"  {m.get('metricName')!r}: {len(info)} rows, fields {keys}")
        return

    out = Path(args[args.index("--out") + 1]) if "--out" in args else Path("clarity")
    now = dt.datetime.now(dt.timezone.utc)
    day = (now - dt.timedelta(hours=12)).date().isoformat()  # the day most of the last 24 hours fall on
    path = out / f"{day}.json"
    if path.exists():
        print(f"{path} already exists; nothing pulled.")
        return
    saved = {"day": day, "pulled_at": now.strftime("%Y-%m-%dT%H:%MZ"), "hours": 24}
    for name, params in CALLS:
        saved[name] = clean(get(token, params))
    out.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=1) + "\n")
    print(f"Wrote {path}: {', '.join(f'{n} {len(saved[n])} metrics' for n, _ in CALLS)}")


if __name__ == "__main__":
    main()
