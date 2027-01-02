#!/usr/bin/env python3
"""Put the website and the finished maps into one folder, ready for www.war-mapper.com.

    python3 tools/build_public.py --maps ../WarMapper --out /tmp/public

--maps is a copy of the maps repository. The folder written holds the website at the top and the maps under maps/.
Only what is named below is copied (an allow-list), and only maps whose status in the maps catalog is "final".
It changes neither repository. It stops, and says why, if a course or chapter holds a map that is not final, if a link
to GitHub Pages is left in the copy, or if a page asks for a file that is not in the copy."""
import argparse, glob, hashlib, html, json, os, re, shutil, subprocess, sys
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- what is copied from the website (this repository)
SITE_FILES = ["index.html", "about.html", "search.html", "students.html", "wars.html", "war.html", "readers.html",
              "contact.html", "account.html", "login.html", "pricing.html", "LICENSE", "NOTICE.md",
              "data/maps.json", "data/wars.json", "data/wars-campaigns.json", "data/land.json",
              "preview/book-storyline/index.html", "preview/book-storyline/book.json"]
SITE_GLOBS = ["css/*.css", "js/*.js", "assets/*.jpg", "assets/*.png", "assets/*.svg", "assets/*.webp",
              "vendor/**/*", "data/hist/*.json"]

# ---- what is copied from the maps repository
MAP_FILES = ["LICENSE", "NOTICE.md", "app/core.css", "app/core.js", "app/player.js", "app/analytics.js"]
MAP_GLOBS = ["app/vendor/**/*"]
PICTURES = (".jpg", ".jpeg", ".png", ".webp", ".avif")
MARKS = ".marks.json"   # the fine marks of a reconstructed map, fetched close up
# Old addresses that moved (maps repository, tools/build.py, MOVED): a short page at each sends the reader on, so a link already shared still
# works; and the chapter file under its old name, for a map opened with the old ?chapter= in its address.
MOVED_FILES = ["courses/hist-340/index.html", "courses/us-military-history/index.html", "courses/punic-wars/index.html",
               "courses/punic-wars/names.html", "chapters/hist-340-greene/index.html", "chapters/hist-340-greene.json"]

# The website's links to the draft maps on GitHub Pages become links to maps/ in the public copy.
DRAFT_MAPS = "https://mgm9000.github.io/WarMapper/"
PUBLIC_MAPS = "/maps/"
# "Return to Campaign" on a map leads to a war's page on this website, by its full address, so that it works from the draft site too. In the
# public copy it is an address on the same site, so the preview copy stays in the preview.
LIVE_WAR = 'href="https://www.war-mapper.com/war?'
PUBLIC_WAR = 'href="/war.html?'
TEXT = (".html", ".js", ".json", ".css", ".csv", ".svg", ".md", ".txt", "")
# Every page on the draft site carries a "Draft" ribbon and a noindex tag, each between these two marks (maps repository,
# tools/draft_mark.py). The public copy has neither: they are cut out, and publishing stops if a mark is left anywhere.
DRAFT_MARK = "wm-draft"
DRAFT_BLOCK = re.compile(r"<!--wm-draft-->.*?<!--/wm-draft-->", re.S)
FORWARDS = re.compile(r"""http-equiv=["']?refresh""", re.I)
ANALYTICS = '<script src="/maps/app/analytics.js" async></script>'
LIMIT_BYTES, LIMIT_FILES = 25 * 1024 * 1024, 20000   # what Cloudflare Pages accepts

NOT_FOUND = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Page not found &middot; WarMapper</title>
<style>body{margin:0;background:#000;color:#e8e2d4;font:18px/1.6 system-ui,sans-serif;padding:3rem 1.5rem;text-align:center}
a{color:#d9a441}</style></head><body>
<h1>Page not found</h1><p><a href="/">Go to the WarMapper home page</a></p>
</body></html>
"""
FORWARD_HOME = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=../"><title>WarMapper</title></head>
<body><p><a href="../">WarMapper home</a></p></body></html>
"""
# "All battles" on a map points two folders up, at maps/. That address sends the reader to the website's home page.
REDIRECTS = "/maps / 302\n/maps/ / 302\n"


class Stop(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def load(path):
    return json.loads(read(path))


class Folder:
    """The folder being written."""
    def __init__(self, out):
        self.out = out
        self.files = set()

    def path(self, rel):
        return os.path.join(self.out, rel)

    def copy(self, source_root, rel, to=None, needed=True):
        source = os.path.join(source_root, rel)
        if not os.path.isfile(source) or os.path.islink(source):
            if needed:
                raise Stop("a file that should be copied is missing: %s" % rel)
            return
        to = to or rel
        os.makedirs(os.path.dirname(self.path(to)) or ".", exist_ok=True)
        shutil.copyfile(source, self.path(to))
        self.files.add(to)

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)) or ".", exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8") as f:
            f.write(text)
        self.files.add(rel)


def matches(root, pattern):
    return sorted(os.path.relpath(p, root).replace(os.sep, "/")
                  for p in glob.glob(os.path.join(root, pattern), recursive=True) if os.path.isfile(p))


def final_pages(catalog):
    """The maps to publish. Stops if a course or chapter holds a map that is not one of them."""
    status = {p["id"]: p["status"] for p in catalog["pages"]}
    final = [p for p in catalog["pages"] if p["status"] == "final"]
    wrong = []
    for kind in ("chapters", "courses"):
        for group in catalog[kind]:
            for pid in group["pages"]:
                if status.get(pid) != "final":
                    wrong.append('the %s "%s" holds the map "%s", which is %s, not final'
                                 % (kind[:-1], group["title"], pid, status.get(pid, "not in the catalog")))
    if wrong:
        raise Stop("nothing can be published while a course or chapter holds an unfinished map:\n  " + "\n  ".join(wrong))
    return final


def playback_files(battle):
    """The files a map's battle data names, as paths from the top of the maps repository (pictures, marks, relief)."""
    out, P = [], battle.get("playback") or {}
    for m in battle.get("maps") or []:
        out += [i["file"] for i in m.get("images") or [] if i.get("file")]
    for r in battle.get("reconstructions") or []:
        for feature in r.get("features") or []:
            if feature.get("file"):
                out.append(feature["file"])
            out += [f for group in feature.get("files") or [] for f in group if isinstance(f, str) and "." in f]
    for base in P.get("bases") or []:
        out += list(((base.get("terrain") or {}).get("picture") or {}).values())
    out += [q["file"] for q in P.get("shade_pictures") or []]
    return [f for f in out if isinstance(f, str) and not f.startswith(("data:", "http:", "https:"))]


def copy_maps(folder, maps):
    catalog = load(os.path.join(maps, "catalog.json"))
    if catalog.get("format") != "warmapper-catalog/1":
        raise Stop('the maps catalog has the format "%s", which this script does not read' % catalog.get("format"))
    pages = final_pages(catalog)

    def take(rel, needed=True):
        folder.copy(maps, rel, "maps/" + rel, needed)
        if rel.endswith(".html") and "maps/" + rel in folder.files:
            strip_draft(folder.path("maps/" + rel))

    for rel in MAP_FILES:
        take(rel)
    for pattern in MAP_GLOBS:
        for rel in matches(maps, pattern):
            take(rel)

    # chapters: the small file a map reads when it is opened as part of a chapter, and the chapter's start page if it has one
    regional = set()
    for rel in matches(maps, "chapters/*.json"):
        chapter = load(os.path.join(maps, rel))
        cid = os.path.basename(rel)[:-5]
        if cid not in {c["id"] for c in catalog["chapters"]}:
            continue
        take(rel)
        take("chapters/%s/index.html" % cid, needed=False)
        # a chapter may put another map's ground under one of its pages: that page then reads the other map's battle file
        regional |= {e["regional"]["page"] for e in chapter.get("playbacks", []) if e.get("regional")}
    for course in catalog["courses"]:
        take(course["path"] + "index.html")   # e.g. for-students/american-revolution/
        take(course["path"] + "names.html", needed=False)
        take(course["path"] + "names.csv", needed=False)
    for rel in MOVED_FILES:
        take(rel, needed=False)

    ids = {p["id"] for p in pages}
    if regional - ids:
        raise Stop("a chapter reads the battle file of a map that is not final: %s" % ", ".join(sorted(regional - ids)))
    for p in pages:
        base = "playbacks/%s/" % p["id"]
        take(base + "index.html")
        if p["id"] in regional:
            take(base + "battle.json")
        for name in sorted(os.listdir(os.path.join(maps, base))):
            if name.lower().endswith(PICTURES) or name.endswith(MARKS):
                take(base + name)
        battle = load(os.path.join(maps, base, "battle.json"))
        for f in playback_files(battle):
            take(os.path.normpath(os.path.join(base, f)).replace(os.sep, "/"))
        for link in battle.get("links") or []:
            if link.get("playback") and link["playback"] not in ids:
                raise Stop('the map "%s" links to "%s", which is not final' % (p["id"], link["playback"]))
    left_out = sorted(set(os.listdir(os.path.join(maps, "playbacks"))) - ids)
    status = {p["id"]: p["status"] for p in catalog["pages"]}
    return pages, [(x, status.get(x, "an old address that only forwards")) for x in left_out]


def strip_draft(path):
    """Cut the draft site's ribbon and noindex tag out of a copied page, and make its way back to a war's page an address on this site
    (LIVE_WAR). Every other byte stays as it was."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    public = DRAFT_BLOCK.sub("", text).replace(LIVE_WAR, PUBLIC_WAR)
    if public != text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(public)


def count_visits(folder):
    """The lists of maps and the chapters' start pages (under maps/) have no script that loads analytics, so their visits would not be counted.
    Give each the one line that does. A page that only forwards to another address is left alone, or one visit would count twice."""
    for rel in sorted(folder.files):
        if not (rel.startswith("maps/") and rel.endswith(".html")):
            continue
        with open(folder.path(rel), encoding="utf-8", newline="") as f:
            text = f.read()
        if "player.js" in text or "analytics.js" in text or FORWARDS.search(text):
            continue
        if text.count("</head>") != 1:
            raise Stop("%s has no single </head>, so analytics cannot be added to it" % rel)
        with open(folder.path(rel), "w", encoding="utf-8", newline="") as f:
            f.write(text.replace("</head>", ANALYTICS + "</head>"))


def copy_site(folder, site):
    for rel in SITE_FILES:
        folder.copy(site, rel)
    for pattern in SITE_GLOBS:
        for rel in matches(site, pattern):
            folder.copy(site, rel)
    for rel in sorted(folder.files):
        if os.path.splitext(rel)[1] in (".html", ".js", ".json") and not rel.startswith(("maps/", "vendor/", "data/hist/")):
            text = read(folder.path(rel))
            if DRAFT_MAPS in text:
                folder.write(rel, text.replace(DRAFT_MAPS, PUBLIC_MAPS))


# ---- checks on the finished folder

SCRIPTS = re.compile(r"(<script\b[^>]*>).*?(</script>)", re.S | re.I)
STYLES = re.compile(r"<style\b.*?</style>", re.S | re.I)
ADDRESS = re.compile(r"""<(?:a|link|script|img|iframe|source)\b[^>]*?\s(?:href|src)\s*=\s*("[^"]*"|'[^']*')""", re.I)


def check(folder):
    problems = []
    for rel in sorted(folder.files):
        if os.path.getsize(folder.path(rel)) > LIMIT_BYTES:
            problems.append("%s is bigger than Cloudflare accepts (25 MB)" % rel)
        if os.path.splitext(rel)[1].lower() in TEXT and "github.io" in read(folder.path(rel)):
            problems.append("%s still holds a github.io address" % rel)
        if os.path.splitext(rel)[1].lower() == ".html" and DRAFT_MARK in read(folder.path(rel)):
            problems.append("%s still carries the draft site's mark" % rel)
    if len(folder.files) > LIMIT_FILES:
        problems.append("%d files is more than Cloudflare accepts" % len(folder.files))

    def there(source, address):
        """Is what an address in `source` asks for in the folder?"""
        u = urlsplit(html.unescape(address))
        if u.scheme or u.netloc or not u.path:
            return
        path = unquote(u.path)
        joined = path.lstrip("/") if path.startswith("/") else os.path.join(os.path.dirname(source), path)
        target = os.path.normpath(joined).replace(os.sep, "/")
        if target == ".":
            target = ""
        if target.startswith(".."):
            problems.append("%s points outside the site: %s" % (source, address))
        elif target in folder.files:
            return
        elif (target + "/index.html").lstrip("/") not in folder.files:
            problems.append("%s asks for a file that is not there: %s" % (source, address))

    for rel in sorted(folder.files):
        if rel.endswith(".html"):
            text = STYLES.sub("", SCRIPTS.sub(r"\1\2", read(folder.path(rel))))
            for quoted in ADDRESS.findall(text):
                there(rel, quoted[1:-1])
    # the website's data files name pictures and maps
    for card in load(folder.path("data/maps.json")):
        for key in ("href", "img", "image", "picture", "thumb"):
            if isinstance(card.get(key), str):
                there("index.html", card[key])
    wars = load(folder.path("data/wars-campaigns.json"))
    known = {w["id"] for w in wars["wars"]}
    for rel in sorted(folder.files):
        if rel.startswith("maps/playbacks/") and rel.endswith("/index.html"):
            home = re.search(r'<a class="home" href="([^"]*)"', read(folder.path(rel)))
            u = urlsplit(html.unescape(home.group(1))) if home else None
            if not u:
                problems.append("%s has no way back to its campaign" % rel)
            elif u.path == "/war.html" and parse_qs(u.query).get("id", [""])[0] not in known:
                problems.append("%s leads back to a war the website does not have: %s" % (rel, u.query))
    for war in wars["wars"]:
        for thing in [war] + [m for g in war.get("groups", []) for m in g.get("maps", [])]:
            for key in ("img", "image", "picture"):
                if isinstance(thing.get(key), str):
                    there("war.html", thing[key])
            if war.get("status") == "soon":
                continue
            if thing is not war:
                at = thing.get("path") or ("courses/%s/" % thing["course"] if thing.get("course") else "playbacks/%s/" % thing.get("id"))
                there("war.html", wars["base"] + at)
    if problems:
        raise Stop("the public copy has faults:\n  " + "\n  ".join(problems))


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def commit(repo):
    try:
        return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build(site, maps, out):
    if os.path.exists(out) and os.listdir(out):
        raise Stop("the output folder is not empty: %s" % out)
    os.makedirs(out, exist_ok=True)
    folder = Folder(out)
    copy_site(folder, site)
    pages, left_out = copy_maps(folder, maps)
    count_visits(folder)
    folder.write("404.html", NOT_FOUND)
    folder.write("_redirects", REDIRECTS)
    folder.write("maps/index.html", FORWARD_HOME)
    check(folder)
    # the list the next publish compares itself with
    manifest = {"website_commit": commit(site), "maps_commit": commit(maps),
                "pages": {p["id"]: p["title"] for p in pages},
                "files": {rel: digest(folder.path(rel)) for rel in sorted(folder.files)}}
    folder.write("publish-manifest.json", json.dumps(manifest, indent=1) + "\n")
    return folder, pages, left_out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--maps", required=True, help="folder holding a copy of the maps repository")
    ap.add_argument("--out", required=True, help="folder to write (must be empty or not there)")
    a = ap.parse_args()
    try:
        folder, pages, left_out = build(ROOT, os.path.abspath(a.maps), os.path.abspath(a.out))
    except Stop as e:
        print("STOPPED: %s" % e)
        return 1
    size = sum(os.path.getsize(folder.path(f)) for f in folder.files)
    print("Public copy written: %d files, %d MB, %d maps." % (len(folder.files), round(size / 1e6), len(pages)))
    for name, why in left_out:
        print("Left out: %s (%s)" % (name, why))
    return 0


if __name__ == "__main__":
    sys.exit(main())
