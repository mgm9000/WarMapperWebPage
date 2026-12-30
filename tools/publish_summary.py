#!/usr/bin/env python3
"""Write what a Publish would change: the pages added, changed and removed since the last live publish, and how last
night's full check of the maps came out. It prints Markdown (GitHub shows it as the run's summary).

    python3 tools/publish_summary.py --out /tmp/public

It reads two things from the internet and changes nothing: the list left by the last live publish, and the maps
repository's nightly check. If either cannot be read it says so; it never guesses."""
import argparse, json, os, sys, urllib.error, urllib.request

# The live site's own Cloudflare address. It serves the same files as www.war-mapper.com and is not behind the
# domain's bot protection, which would turn away a request from GitHub.
LIVE_LIST = "https://war-mapper.pages.dev/publish-manifest.json"
NIGHTLY = "https://api.github.com/repos/mgm9000/WarMapper/actions/workflows/full-checks.yml/runs?branch=main&event=schedule&per_page=1"


def fetch(url, token=None):
    headers = {"User-Agent": "warmapper-publish"}
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def last_publish(address):
    """(list, None), or (None, why not)."""
    try:
        if os.path.exists(address):
            with open(address, encoding="utf-8") as f:
                text = f.read()
        else:
            text = fetch(address)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, "first"
        return None, "the live site answered %d" % e.code
    except (urllib.error.URLError, OSError, UnicodeDecodeError) as e:
        return None, "the live site could not be read (%s)" % e
    try:
        doc = json.loads(text)
        doc["files"], doc["pages"]
        return doc, None
    except (ValueError, KeyError, TypeError):
        return None, "first"   # before the first publish this address gives a web page, not a list


def page_of(rel):
    parts = rel.split("/")
    if parts[:2] == ["maps", "playbacks"] and len(parts) > 3:
        return parts[2]
    return None


def shown(rel):
    """What a file outside the single maps is, in Morgan's words."""
    if rel.startswith("maps/app/"):
        return "The map player (shared by every map)"
    if rel.startswith("maps/assets/relief/"):
        return "Terrain pictures"
    if rel.startswith(("maps/for-students/", "maps/wars-and-campaigns/", "maps/courses/")):
        return "Course page: " + rel.split("/")[2]
    if rel.startswith("maps/chapters/"):
        return "Chapter: " + rel.split("/")[2].replace(".json", "")
    if rel.startswith("data/hist/"):
        return "Home page border data"
    return "Website file: " + rel


def changes(new, old):
    pages_new, pages_old = new["pages"], old["pages"]
    touched, other = set(), set()
    for rel in set(new["files"]) | set(old["files"]):
        if new["files"].get(rel) == old["files"].get(rel) or rel == "publish-manifest.json":
            continue
        pid = page_of(rel)
        if pid:
            touched.add(pid)
        else:
            other.add(shown(rel))
    added = [pages_new[p] for p in pages_new if p not in pages_old]
    removed = [pages_old[p] for p in pages_old if p not in pages_new]
    changed = [pages_new[p] for p in pages_new if p in pages_old and (p in touched or pages_new[p] != pages_old[p])]
    return sorted(added), sorted(changed), sorted(removed), sorted(other)


def listing(title, items):
    return ["**%s (%d)**" % (title, len(items)), ""] + (["- " + i for i in items] if items else ["- none"]) + [""]


def nightly(token):
    try:
        runs = json.loads(fetch(NIGHTLY, token))["workflow_runs"]
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        return "> **WARNING: last night's full check could not be read** (%s). Look at it before publishing." % e
    if not runs:
        return "> **WARNING: no nightly full check has run yet.** The maps have not had the full check overnight."
    run = runs[0]
    when, sha, link = run.get("created_at", "")[:10], run.get("head_sha", "")[:7], run.get("html_url", "")
    if run.get("status") != "completed":
        return "Last night's full check (%s, maps %s) is still running: [open it](%s)." % (when, sha, link)
    if run.get("conclusion") == "success":
        return "Last night's full check **passed** (%s UTC, maps %s): [open it](%s)." % (when, sha, link)
    return ("> **WARNING: last night's full check FAILED** (%s UTC, maps %s, result: %s). [Open it](%s) before you publish."
            % (when, sha, run.get("conclusion"), link))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="the folder build_public.py wrote")
    ap.add_argument("--previous", default=LIVE_LIST, help="address or file of the last publish's list")
    a = ap.parse_args()
    with open(os.path.join(a.out, "publish-manifest.json"), encoding="utf-8") as f:
        new = json.load(f)
    lines = ["## Full check of the maps", "", nightly(os.environ.get("GITHUB_TOKEN")), "",
             "The night's check covers the maps as they were then. This copy is built from maps `%s`, website `%s`."
             % (new["maps_commit"][:7], new["website_commit"][:7]), "", "## What changes since the last live publish", ""]
    old, why = last_publish(a.previous)
    if old is None and why == "first":
        lines += ["There has been no publish with this button yet, so there is nothing to compare with. "
                  "All %d maps in this copy count as new." % len(new["pages"]), ""]
        lines += listing("Maps in this copy", sorted(new["pages"].values()))
    elif old is None:
        lines += ["> **WARNING: the changes could not be listed:** %s." % why, ""]
    else:
        added, changed, removed, other = changes(new, old)
        if not (added or changed or removed or other):
            lines += ["Nothing. This copy is the same as what is live.", ""]
        else:
            lines += listing("Maps added", added) + listing("Maps changed", changed) + listing("Maps removed", removed)
            lines += listing("Other changes", other)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
