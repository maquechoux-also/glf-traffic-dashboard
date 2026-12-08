#!/usr/bin/env python3
"""Checks for the Clarity scripts on made-up numbers. No network, no token.

    python3 scripts/test_clarity.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clarity_month import suggest, summarize  # noqa: E402
from clarity_pull import clean, clean_url  # noqa: E402

# Addresses lose query strings and fragments; other websites keep only their host.
assert clean_url("https://www.gracelifefellowship.org/media/main?email=a@b.c#x") == "/media/main"
assert clean_url("https://gracelifefellowship.org") == "/"
assert clean_url("https://l.facebook.com/l.php?u=xyz&fbclid=123") == "l.facebook.com"
assert clean_url("/give?name=someone") == "/give"
assert clean_url("Mobile") == "Mobile"
assert clean({"a": ["https://mail.google.com/mail/u/0/#inbox/abc"]}) == {"a": ["mail.google.com"]}


def metric(name, rows):
    return {"metricName": name, "information": rows}


def day(main_visits, main_scroll, main_rage, main_quickback):
    url = lambda p: f"https://www.gracelifefellowship.org{p}?utm=x"  # noqa: E731
    return {
        "site": [metric("Traffic", [{"totalSessionCount": str(main_visits + 100)}]),
                 metric("Rage Click Count", [{"sessionsCount": str(main_visits + 100), "sessionsWithMetricPercentage": 1.0}])],
        "url": [
            metric("Traffic", [{"Url": url("/media/main"), "totalSessionCount": str(main_visits)},
                               {"Url": url("/"), "totalSessionCount": "100"},
                               {"Url": url("/tiny"), "totalSessionCount": "2"}]),
            metric("Scroll Depth", [{"Url": url("/media/main"), "averageScrollDepth": main_scroll},
                                    {"Url": url("/"), "averageScrollDepth": 70}]),
            metric("Rage Click Count", [{"Url": url("/media/main"), "sessionsWithMetricPercentage": main_rage},
                                        {"Url": url("/"), "sessionsWithMetricPercentage": 0}]),
            metric("Quickback Click", [{"Url": url("/media/main"), "sessionsWithMetricPercentage": main_quickback},
                                       {"Url": url("/"), "sessionsWithMetricPercentage": 2}]),
        ],
        "device": [metric("Traffic", [{"Device": "Mobile", "totalSessionCount": "150"},
                                      {"Device": "PC", "totalSessionCount": "50"}])],
    }


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    # Two days in December, one outside it.
    for name, args in [("2026-12-01", (50, 20, 10, 30)), ("2026-12-02", (150, 40, 2, 10)), ("2027-01-01", (999, 0, 0, 0))]:
        clean_day = {"day": name, **{k: clean(v) for k, v in day(*args).items()}}
        (d / f"{name}.json").write_text(json.dumps(clean_day))
    c = summarize(d, "2026-12-01", "2026-12-31")
    assert c["days"] == 2 and c["days_in_period"] == 31, c
    pages = {p["page"]: p for p in c["pages"]}
    assert set(pages) == {"/media/main", "/"}, pages  # /tiny is under the visit floor
    m = pages["/media/main"]
    assert m["visits"] == 200
    assert m["scroll_pct"] == 35.0, m  # (50*20 + 150*40) / 200
    assert m["rage_pct"] == 4.0, m  # (50*10 + 150*2) / 200
    assert m["quickback_pct"] == 15.0, m
    assert c["site"]["visits"] == 400 and c["site"]["rage_pct"] == 1.0
    assert c["devices"][0] == {"device": "Mobile", "visits": 300, "share_pct": 75.0}, c["devices"]
    assert c["pages"][0]["page"] == "/media/main"  # most visits first

    s = suggest(c)
    faster = " ".join(x["text"] for x in s["faster"])
    working = " ".join(x["text"] for x in s["working"])
    assert "/media/main went straight back" in faster and "top of /media/main" in faster, s
    assert "75% of visits are on phones" in faster, s
    assert "People who open the home page read most" in working and "rage click" in working, s
    assert s["change"] == [], s  # 4% rage is under the 5% line
    assert all(len(v) <= 3 for k, v in s.items() if k != "thresholds")

    assert summarize(d, "2026-11-01", "2026-11-30") is None
    assert suggest(None) is None
    assert summarize(d / "missing", "2026-12-01", "2026-12-31") is None

print("clarity tests ok")
