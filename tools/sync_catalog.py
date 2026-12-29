#!/usr/bin/env python3
"""Copy the maps repo's catalog.json (the list of every map page and its status) into data/catalog.json.

    python3 tools/sync_catalog.py                  from GitHub, the maps repo's main branch (works while that repo is public)
    python3 tools/sync_catalog.py ../WarMapper     from a copy of the maps repo on this computer

The website's pages never read data/catalog.json. tools/check_links.py compares the website's links with it."""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = "https://raw.githubusercontent.com/mgm9000/WarMapper/main/catalog.json"
TARGET = os.path.join(ROOT, "data", "catalog.json")


def statuses(doc):
    return {p["id"]: p["status"] for p in doc["pages"]}


def main(args):
    try:
        if args:
            path = os.path.join(args[0], "catalog.json") if os.path.isdir(args[0]) else args[0]
            with open(path, "rb") as f:
                raw = f.read()
        else:
            with urllib.request.urlopen(SOURCE, timeout=60) as r:
                raw = r.read()
        doc = json.loads(raw.decode("utf-8"))
        if doc.get("format") != "warmapper-catalog/1" or not statuses(doc):
            raise ValueError("this is not a warmapper-catalog/1 file with pages in it")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit("Not copied; data/catalog.json is unchanged. The catalog could not be read: %s" % e)

    old = b""
    if os.path.exists(TARGET):
        with open(TARGET, "rb") as f:
            old = f.read()
    if old == raw:
        print("data/catalog.json already matches: %d pages." % len(doc["pages"]))
        return
    with open(TARGET, "wb") as f:
        f.write(raw)
    print("data/catalog.json written: %d pages." % len(doc["pages"]))
    if old:
        before, after = statuses(json.loads(old.decode("utf-8"))), statuses(doc)
        for pid in sorted(set(before) | set(after)):
            if before.get(pid) != after.get(pid):
                print("  %s: %s -> %s" % (pid, before.get(pid, "not listed"), after.get(pid, "not listed")))
    print("Now run: python3 tools/check_links.py")


if __name__ == "__main__":
    main(sys.argv[1:])
