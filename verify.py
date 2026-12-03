#!/usr/bin/env python3
"""Independent checker for the news-image-20261203 entry.

Re-reads sources.json and entry.png and re-verifies the counts, the
locked format rules and the grader contract, without importing render.py.
Run:  python3 verify.py
Exits non-zero when any check fails.
"""
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FAILURES = []


def check(ok, message):
    print(("PASS " if ok else "FAIL ") + message)
    if not ok:
        FAILURES.append(message)


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def main():
    with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    stories = data["stories"]
    check(len(stories) == 36, "36 stories in sources.json")
    check([s["n"] for s in stories] == list(range(1, 37)),
          "story numbers run 1..36 with no gaps")
    tiers = {1: 0, 2: 0, 3: 0}
    for s in stories:
        tiers[s["tier"]] += 1
    check(tiers == {1: 3, 2: 10, 3: 23}, "tiers are 3 / 10 / 23")
    check(all(s["certainty"] in ("CONFIRMED", "OFFICIAL", "REPORTED", "CLAIM")
              for s in stories), "every story has a valid certainty label")
    labels = {s["certainty"] for s in stories}
    check(len(labels) >= 3, "certainty labels vary (%s)" % ", ".join(sorted(labels)))
    check(all(s.get("pin") for s in stories if s["tier"] < 3),
          "stories 1-13 all carry a map pin")
    check(all(s.get("urls") for s in stories), "every story lists sources")
    check(all(s.get("outlets") for s in stories), "every story lists outlets")
    region_sum = sum(r["count"] for r in data["regions"])
    check(region_sum == 36, "region counts add up to 36 (got %d)" % region_sum)
    from collections import Counter
    actual = Counter(s["region"] for s in stories)
    declared = {r["name"]: r["count"] for r in data["regions"]}
    check(dict(actual) == declared,
          "declared region counts match the stories (%s)" % dict(actual))
    check(len(data["markets"]) == 8, "8 market tickers")
    check(all("2 Dec" in m["asof"] or "3 Dec" in m["asof"]
              for m in data["markets"]),
          "every market ticker is labelled with its date")
    check(len(data["date_check_excluded"]) == 3,
          "date check names 3 excluded stories")
    entry = os.path.join(HERE, "entry.png")
    check(os.path.isfile(entry), "entry.png exists")
    size = png_size(entry)
    check(size == (1024, 1024), "entry.png is 1024x1024 (got %s)" % (size,))
    nbytes = os.path.getsize(entry)
    check(nbytes <= 1048576, "entry.png is %d bytes (<= 1 MiB)" % nbytes)
    owner_path = os.path.join(HERE, ".makefun", "owner.json")
    check(os.path.isfile(owner_path), ".makefun/owner.json exists")
    with open(owner_path, encoding="utf-8") as fh:
        owner = json.load(fh)
    check(owner.get("wallet") == "ASk3KK8zuSouwb5xZrDvjLeNbZbFpE1tKAmYhZGbxPmx",
          "owner.json carries this session's wallet")
    # main.py must be stdlib-only
    with open(os.path.join(HERE, "main.py"), encoding="utf-8") as fh:
        main_src = fh.read()
    banned = [name for name in ("PIL", "numpy", "requests", "urllib")
              if name in main_src]
    check(not banned, "main.py imports only the standard library")
    check("MAKEFUN_OUTPUT_DIR" in main_src and "MAKEFUN_BOT_DIR" in main_src,
          "main.py honours both output directory variables")
    print("verify: %d failure(s)" % len(FAILURES))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
