#!/usr/bin/env python3
"""Check that each Llefelys Welsh address serves Welsh text, not the English page (card c3086).

The fault this guards: mkdocs-static-i18n serves the English page at /cy/... when a page has no .cy.md,
with <html lang="cy"> and HTTP 200. So neither the status code nor the lang attribute can tell a Welsh
page from the fallback. This check reads the TEXT.

For each of the three communities:
  - the Welsh page must hold both Welsh sentences below and must not hold the English one;
  - the English page must hold the English sentence, must not hold the first Welsh one, and must carry
    its own 'The Welsh version of this page' link (the theme's language switcher links /cy/... on every
    page, so the address alone proves nothing).

The sentences, from the built pages (catalogue 17762323, Huw's corrected Welsh, sha256 86ee976d...):
  WELSH[0]  "Ni enwir unrhyw gyflenwr yma"  his line 2's last sentence (and line 5's)
  WELSH[1]  "GwerthwchiGymru (Sell2Wales)"  his line 1, the first mention
  ENGLISH   "No supplier is named"          the English pages' supply lines

Usage:
  python scripts/check_welsh_pages.py --site site        # a built site folder (CI, after mkdocs build)
  python scripts/check_welsh_pages.py --url https://awenweave.com   # the served site, after a deploy

It prints one line per address with its sha256, and exits 1 if any address fails.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

SLUGS = ("dolgellau", "tywyn", "ffestiniog")
WELSH = ("Ni enwir unrhyw gyflenwr yma", "GwerthwchiGymru (Sell2Wales)")
ENGLISH = "No supplier is named"


def _get(args, path: str) -> bytes:
    if args.site:
        return (Path(args.site) / path / "index.html").read_bytes()
    url = args.url.rstrip("/") + "/" + path + "/"
    req = urllib.request.Request(url, headers={"User-Agent": "awenweave-site-check/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def check(args) -> int:
    bad = 0
    for slug in SLUGS:
        for lang in ("cy", "en"):
            path = f"{'cy/' if lang == 'cy' else ''}instances/llefelys/{slug}"
            try:
                body = _get(args, path)
            except Exception as e:  # a missing page or a refused GET is a failure, with its cause
                print(f"FAIL /{path}/: {type(e).__name__}: {e}")
                bad += 1
                continue
            text = body.decode("utf-8", "replace")
            if lang == "cy":
                faults = [f"no '{w}'" for w in WELSH if w not in text]
                if ENGLISH in text:
                    faults.append(f"holds the English '{ENGLISH}'")
            else:
                faults = [] if ENGLISH in text else [f"no '{ENGLISH}'"]
                if WELSH[0] in text:
                    faults.append(f"holds the Welsh '{WELSH[0]}'")
                # the page's own link, by its words: the theme's language switcher links /cy/... on every page
                if f'href="/cy/instances/llefelys/{slug}/">The Welsh version of this page</a>' not in text:
                    faults.append("no link to its Welsh page")
            sha = hashlib.sha256(body).hexdigest()
            print(f"{'ok  ' if not faults else 'FAIL'} /{path}/ {len(body)} B sha256 {sha}"
                  + ("" if not faults else ": " + "; ".join(faults)))
            bad += bool(faults)
    print(f"WELSH PAGES: {'GO' if not bad else 'STOP'} ({6 - bad} of 6 addresses as they should be)")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--site", help="a built site folder")
    where.add_argument("--url", help="the served site's base address")
    return check(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
