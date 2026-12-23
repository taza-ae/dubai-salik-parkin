#!/usr/bin/env python3
"""See whether the addresses in data/sources.json still answer.

    python3 tools/check_sources.py [--report out.md]

Only the address is asked for; no text is read or kept. The sites of Salik and Parkin are left out, because their terms
do not allow programs: a person opens those pages (they are listed at the end of the report as a reminder).
It always exits 0: the monthly workflow turns the report into an issue for a person. Standard library only.
"""
import concurrent.futures
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; dubai-salik-parkin link check; +https://github.com/taza-ae/dubai-salik-parkin)"
BY_HAND = ("salik.ae", "parkin.ae")


def ask(item):
    sid, url = item
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25) as r:
            r.read(256)
            return sid, url, r.status, ""
    except urllib.error.HTTPError as e:
        return sid, url, e.code, ""
    except Exception as e:  # DNS, TLS, timeout
        return sid, url, 0, str(e)[:90]


def main():
    src = json.load(open(os.path.join(ROOT, "data", "sources.json"), encoding="utf-8"))
    hand, auto = [], []
    for sid, s in sorted(src.items()):
        url = s.get("archive") or s["url"]  # a page that is gone is cited through its dated copy
        host = url.split("/")[2]
        (hand if host.endswith(BY_HAND) else auto).append((sid, url))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        res = list(pool.map(ask, auto))
    gone = [r for r in res if r[2] in (404, 410)]
    odd = [r for r in res if r not in gone and not 200 <= r[2] < 400]
    print("%d addresses: %d answered, %d gone, %d gave no clear answer, %d to open by hand"
          % (len(src), len(res) - len(gone) - len(odd), len(gone), len(odd), len(hand)))
    for r in gone + odd:
        print(" ", *r)
    if "--report" in sys.argv:
        lines = []
        if gone or odd:
            lines = ["### Addresses to look at", ""] + ["- [ ] `%s` %s (%s %s)" % r for r in gone + odd]
            lines += ["", "### Pages a person should open (their terms do not allow programs)", ""] + ["- [ ] `%s` %s" % h for h in hand]
        open(sys.argv[sys.argv.index("--report") + 1], "w", encoding="utf-8").write("\n".join(lines))


main()
