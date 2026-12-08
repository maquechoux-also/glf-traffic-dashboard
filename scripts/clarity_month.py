#!/usr/bin/env python3
"""Add up a month of daily Clarity files (from clarity_pull.py) and write plain-language suggestions.

Counts are added; percentages and averages are weighted by the visits they describe.
Field names are matched loosely (case and spacing ignored). The whole-site names were read
from a live reply on 12/8/2026; the per-page reply was not yet seen then. Anything Clarity
does not send stays None and is shown as a dash.

    python scripts/clarity_month.py <folder> 2026-12-01 2026-12-31   # prints the summary and suggestions
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

# Pages with fewer visits than this in the period are not judged: too few to tell.
MIN_PAGE_VISITS = 30
MAX_PAGES = 10
MAX_PER_LIST = 3

# Starting thresholds chosen by Echo Tango, not published benchmarks. Tune as months build up.
T = {
    "good_scroll": 60, "good_quickback": 5, "good_rage": 2,
    "bad_rage": 5, "bad_dead": 15, "bad_script": 3,
    "quickback": 15, "low_scroll": 40, "hunting": 10, "phones": 60,
}

# our name -> Clarity metric name with case, spaces and punctuation removed
PCT_METRICS = {
    "rage_pct": "rageclickcount", "dead_pct": "deadclickcount", "quickback_pct": "quickbackclick",
    "excessive_scroll_pct": "excessivescroll", "script_error_pct": "scripterrorcount", "error_click_pct": "errorclickcount",
}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def field(row, *names):
    """A number from row under any of names (case and punctuation ignored), else None."""
    want = {norm(n) for n in names}
    for k, v in row.items():
        if norm(k) in want:
            try:
                return float(v)
            except (TypeError, ValueError):
                return None
    return None


def text_field(row, name):
    for k, v in row.items():
        if norm(k) == norm(name):
            return v
    return None


def page_key(p):
    p = (p or "").strip().lower()
    if not p.startswith("/"):
        return None  # another website, or no address
    return p.rstrip("/") or "/"


class Acc:
    """Weighted sums for one page, one device or the whole site."""

    def __init__(self):
        self.visits = 0.0
        self.sums = {}

    def add(self, name, value, weight):
        if value is None or not weight:
            return
        s = self.sums.setdefault(name, [0.0, 0.0])
        s[0] += value * weight
        s[1] += weight

    def get(self, name):
        s = self.sums.get(name)
        return round(s[0] / s[1], 1) if s and s[1] else None


def add_call(metrics, key_of, accs):
    """Fold one call's reply into accs (key -> Acc). key_of(row) names the page, device or 'all'."""
    by_name = {norm(m.get("metricName", "")): m.get("information") or [] for m in metrics if isinstance(m, dict)}
    visits = {}
    for row in by_name.get("traffic", []):
        k = key_of(row)
        n = field(row, "totalSessionCount", "sessionsCount")
        if k is None or n is None:
            continue
        visits[k] = visits.get(k, 0) + n
    for k, n in visits.items():
        accs.setdefault(k, Acc()).visits += n

    def weight(row, k):
        return field(row, "sessionsCount", "totalSessionCount") or visits.get(k, 0)

    for row in by_name.get("scrolldepth", []):
        k = key_of(row)
        if k is not None:
            accs.setdefault(k, Acc()).add("scroll_pct", field(row, "averageScrollDepth", "scrollDepth"), weight(row, k))
    for row in by_name.get("engagementtime", []):
        k = key_of(row)
        if k is not None:
            accs.setdefault(k, Acc()).add("active_seconds", field(row, "activeTime"), weight(row, k))
    for ours, theirs in PCT_METRICS.items():
        for row in by_name.get(theirs, []):
            k = key_of(row)
            if k is not None:
                accs.setdefault(k, Acc()).add(ours, field(row, "sessionsWithMetricPercentage"), weight(row, k))


def stats(acc, names):
    return {n: acc.get(n) for n in names}


def summarize(folder, start, end):
    """Summary of the daily files in folder dated start..end (inclusive), or None if there are none."""
    folder = Path(folder)
    files = sorted(p for p in folder.glob("*.json") if start <= p.stem <= end) if folder.is_dir() else []
    if not files:
        return None
    site, pages, devices = {}, {}, {}
    for p in files:
        day = json.loads(p.read_text())
        add_call(day.get("site", []), lambda r: "all", site)
        add_call(day.get("url", []), lambda r: page_key(text_field(r, "url")), pages)
        # The whole-site reply lists devices as metric "Device", rows {name, sessionsCount} (seen 12/8/2026).
        for m in day.get("site", []):
            if isinstance(m, dict) and norm(m.get("metricName", "")) == "device":
                for row in m.get("information") or []:
                    name, count = text_field(row, "name"), field(row, "sessionsCount")
                    if name and count:
                        devices.setdefault(name, Acc()).visits += count
    names = ["scroll_pct", "active_seconds", *PCT_METRICS]
    s = site.get("all", Acc())
    total_dev = sum(a.visits for a in devices.values())
    days_in = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days + 1
    top = sorted(((k, a) for k, a in pages.items() if a.visits >= MIN_PAGE_VISITS), key=lambda x: -x[1].visits)
    return {
        "days": len(files), "days_in_period": days_in, "first_day": files[0].stem, "last_day": files[-1].stem,
        "site": {"visits": int(s.visits), **stats(s, names)},
        "devices": [{"device": k, "visits": int(a.visits), "share_pct": round(a.visits / total_dev * 100, 1)}
                    for k, a in sorted(devices.items(), key=lambda x: -x[1].visits) if total_dev and a.visits],
        "pages": [{"page": k, "visits": int(a.visits), **stats(a, ["scroll_pct", "rage_pct", "dead_pct", "quickback_pct", "excessive_scroll_pct"])}
                  for k, a in top[:MAX_PAGES]],
        "min_page_visits": MIN_PAGE_VISITS,
    }


def n(v):
    return f"{v:.0f}" if v is not None else "?"


def suggest(c):
    """Three short lists of plain-language suggestions, each resting on a number shown with it."""
    if not c:
        return None
    working, change, faster = [], [], []
    site = c["site"]
    for p in c["pages"]:
        pg, v = ("the home page" if p["page"] == "/" else p["page"]), p["visits"]
        sc, qb, rg, dd, ex = p["scroll_pct"], p["quickback_pct"], p["rage_pct"], p["dead_pct"], p["excessive_scroll_pct"]
        if sc is not None and qb is not None and sc >= T["good_scroll"] and qb <= T["good_quickback"]:
            working.append((v, p["page"], f"People who open {pg} read most of it: they scroll {n(sc)}% of the way down on average, and only {n(qb)}% go straight back."))
        if rg is not None and rg >= T["bad_rage"]:
            change.append((v, p["page"], f"On {pg}, {n(rg)}% of visits had rage clicks. Check the heatmap for the spot people keep clicking: it may look like a button and not be one, or be slow to respond."))
        if dd is not None and dd >= T["bad_dead"]:
            change.append((v, p["page"], f"On {pg}, {n(dd)}% of visits clicked something that did nothing. Make that thing a link, or make it look less like one."))
        if qb is not None and qb >= T["quickback"]:
            faster.append((v, p["page"], f"{n(qb)}% of visits to {pg} went straight back to the page before. People expected something else here, so check the links and wording that lead to it."))
        if sc is not None and sc < T["low_scroll"]:
            faster.append((v, p["page"], f"Most visitors see only the top of {pg} (they scroll {n(sc)}% of the way down on average). Put what people come for near the top."))
        if ex is not None and ex >= T["hunting"]:
            faster.append((v, p["page"], f"On {pg}, {n(ex)}% of visits scrolled up and down as if hunting for something. Clear headings or a few links at the top would help."))
    if site.get("rage_pct") is not None and site["rage_pct"] < T["good_rage"]:
        working.append((0, None, f"Frustrated clicking is rare: {n(site['rage_pct'])}% of all visits had a rage click."))
    if site.get("script_error_pct") is not None and site["script_error_pct"] >= T["bad_script"]:
        change.append((site["visits"], None, f"{n(site['script_error_pct'])}% of visits hit a page error. Echo Tango should look at which pages and fix them."))
    phones = next((d for d in c["devices"] if norm(d["device"]) in ("mobile", "phone")), None)
    if phones and phones["share_pct"] >= T["phones"]:
        faster.append((0, None, f"{n(phones['share_pct'])}% of visits are on phones. Check every change on a phone first, and keep the main buttons large and near the top."))

    def top(items):
        items.sort(key=lambda x: -x[0])
        return [{"page": pg, "text": t} for _, pg, t in items[:MAX_PER_LIST]]

    return {"working": top(working), "change": top(change), "faster": top(faster), "thresholds": T}


def main():
    folder, start, end = sys.argv[1:4]
    c = summarize(folder, start, end)
    print(json.dumps({"clarity": c, "suggestions": suggest(c)}, indent=2))


if __name__ == "__main__":
    main()
