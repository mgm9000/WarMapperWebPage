#!/usr/bin/env python3
"""Check every map, course and chapter link on the website against data/catalog.json.

    python3 tools/check_links.py

It fails when a link names something the catalog does not have, or leads to a page whose status is not "final"
(retired, draft, preview). It also lists final pages that nothing on the website leads to; that list is not a failure.
It changes nothing."""
import json, os, re, sys
from urllib.parse import parse_qs, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Where the maps are published. A full link on the website must start with one of these.
SITES = ("https://mgm9000.github.io/WarMapper/",)

problems, notes = [], []   # (file, entry, what is wrong)
reached = set()            # ids of the pages the website leads to
unread = set()             # files that could not be read through
count = 0                  # links looked at


def fail(file, entry, what):
    if (file, entry, what) not in problems:
        problems.append((file, entry, what))


def load(file):
    """The file's contents, or None (with the reason noted) when it cannot be read."""
    try:
        with open(os.path.join(ROOT, file), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        fail(file, "the whole file", "the file is not there")
    except json.JSONDecodeError as e:
        fail(file, "line %d" % e.lineno, "the file is not valid JSON (often a missing or extra comma or quotation mark at or "
             "just above this line): %s" % e.msg)
    except UnicodeDecodeError:
        fail(file, "the whole file", "the file is not saved as UTF-8 text")
    return None


class Catalog:
    def __init__(self, doc):
        self.pages = {p["id"]: p for p in doc["pages"]}
        self.chapters = {c["id"]: c for c in doc["chapters"]}
        self.courses = {c["id"]: c for c in doc["courses"]}
        self.course_at = {c["path"]: c["id"] for c in doc["courses"]}   # a course page's address, e.g. for-students/american-revolution/

    # Each of these records a failure if need be, and returns the ids of the pages the link leads to.
    def page(self, pid, file, entry):
        p = self.pages.get(pid)
        if not p:
            fail(file, entry, 'there is no map "%s" in the catalog' % pid)
        elif p["status"] != "final":
            extra = ""
            if p.get("retired"):
                extra = "; it was replaced by %s" % p["retired"]["to_name"]
            fail(file, entry, 'the map "%s" is %s, not final%s' % (pid, p["status"], extra))
        else:
            return [pid]
        return []

    def group(self, kind, gid, file, entry):
        """A course or a chapter: it must exist and hold at least one final page."""
        g = (self.courses if kind == "course" else self.chapters).get(gid)
        if not g:
            fail(file, entry, 'there is no %s "%s" in the catalog' % (kind, gid))
            return []
        final = [i for i in g["pages"] if self.pages.get(i, {}).get("status") == "final"]
        if not final:
            fail(file, entry, 'the %s "%s" has no final page' % (kind, gid))
        other = [i for i in g["pages"] if i not in final]
        if other and final:
            notes.append((file, entry, 'the %s "%s" also holds pages that are not final: %s' % (kind, gid, ", ".join(other))))
        return final

    def address(self, address, file, entry):
        """An address inside the maps site, such as playbacks/ypres/ or wars-and-campaigns/punic-wars/#chapter-punic-1."""
        u = urlsplit(address)
        if u.path in self.course_at:
            folder, name = "courses", self.course_at[u.path]
            m = True
        else:
            m = re.fullmatch(r"(playbacks|chapters)/([^/]+)/", u.path)
        if not m or u.scheme or u.netloc:
            fail(file, entry, '"%s" is not the address of a map, course or chapter (it should look like playbacks/ypres/, '
                 "with the closing /)" % address)
            return []
        if m is not True:
            folder, name = m.groups()
        if folder == "chapters":
            return self.group("chapter", name, file, entry)
        if folder == "courses":
            found = self.group("course", name, file, entry)
            if u.fragment.startswith("chapter-"):
                chapter = u.fragment[len("chapter-"):]
                if name in self.courses and chapter not in self.courses[name]["chapters"]:
                    fail(file, entry, 'the course "%s" has no chapter "%s"' % (name, chapter))
                    return []
                return self.group("chapter", chapter, file, entry)
            return found
        found = self.page(name, file, entry)
        for chapter in parse_qs(u.query).get("chapter", []):   # opened as part of a chapter: Next leads through the rest
            inside = self.group("chapter", chapter, file, entry)
            if chapter in self.chapters and name not in self.chapters[chapter]["pages"]:
                fail(file, entry, 'the map "%s" is not in the chapter "%s"' % (name, chapter))
            else:
                found = found + inside
        return found

    def url(self, url, file, entry):
        """A full link."""
        for site in SITES:
            if url.startswith(site):
                return self.address(url[len(site):], file, entry)
        fail(file, entry, '"%s" does not start with %s' % (url, " or ".join(SITES)))
        return []


# ---- one function for each file of the website that names maps

def home_cards(cat, doc):
    """data/maps.json. Returns the ids listed."""
    global count
    file, ids = "data/maps.json", set()
    for n, m in enumerate(doc, 1):
        entry = 'entry "%s"' % m.get("id") if m.get("id") else "entry number %d" % n
        count += 1
        if m.get("id"):
            ids.add(m["id"])
            cat.page(m["id"], file, entry)
        else:
            fail(file, entry, 'it has no "id"')
        if m.get("href"):
            reached.update(cat.url(m["href"], file, entry))
        else:
            fail(file, entry, 'it has no link ("href")')
    return ids


def home_wars(cat, doc, card_ids):
    """data/wars.json: each war's "maps" are ids from data/maps.json."""
    global count
    file = "data/wars.json"
    for n, w in enumerate(doc, 1):
        entry = 'war "%s"' % w.get("name", "number %d" % n)
        for pid in w.get("maps", []):
            count += 1
            if cat.page(pid, file, entry) and card_ids is not None and pid not in card_ids:
                fail(file, entry, 'the map "%s" has no card in data/maps.json, so the home page cannot show it' % pid)


def war_pages(cat, doc):
    """data/wars-campaigns.json: the war tiles and war pages. A link is made as js/library.js makes it."""
    global count
    file = "data/wars-campaigns.json"
    base = doc.get("base")
    if base not in SITES:
        fail(file, '"base"', '"%s" is not where the maps are published (%s)' % (base, " or ".join(SITES)))
    for w in doc["wars"]:
        for g in w.get("groups", []):
            for n, m in enumerate(g.get("maps", []), 1):
                name = m.get("title") or m.get("id") or m.get("course") or "number %d" % n
                entry = 'war "%s", entry "%s"' % (w.get("id"), name)
                count += 1
                found = []
                if m.get("path"):
                    found = cat.address(m["path"], file, entry)
                elif m.get("course"):
                    found = cat.group("course", m["course"], file, entry)
                elif m.get("id"):
                    found = cat.page(m["id"], file, entry)
                else:
                    fail(file, entry, 'it names no map: it needs "id", "course" or "path"')
                # a name that is given but not used for the link must still be right
                if m.get("id") and (m.get("path") or m.get("course")):
                    cat.page(m["id"], file, entry)
                if m.get("course") and m.get("path"):
                    cat.group("course", m["course"], file, entry)
                if w.get("status") != "soon":   # a "Coming soon" war shows no links
                    reached.update(found)


def book_test(cat, doc):
    """preview/book-storyline/book.json: the unlisted test page. It does not count as leading readers anywhere."""
    global count
    file = "preview/book-storyline/book.json"
    if doc.get("base") not in [s + "playbacks/" for s in SITES]:
        fail(file, '"base"', '"%s" is not where the maps are published' % doc.get("base"))
    for n, s in enumerate(doc["steps"], 1):
        count += 1
        entry = "step %d" % n
        if s.get("map"):
            cat.page(s["map"], file, entry)
        else:
            fail(file, entry, 'it has no "map"')


def run(file, check, *args):
    """Read one file and check it. A file laid out in an unexpected way is a failure, not a crash."""
    doc = load(file)
    if doc is None:
        unread.add(file)
        return None
    try:
        return check(*args[:1], doc, *args[1:])
    except (KeyError, TypeError, AttributeError) as e:
        unread.add(file)
        fail(file, "the whole file", "it is not laid out as the website expects (%s: %s)" % (type(e).__name__, e))
        return None


def report():
    actions = os.environ.get("GITHUB_ACTIONS") == "true"   # also pin each failure to its file on GitHub
    for file, entry, what in notes:
        print("Note  %s, %s: %s" % (file, entry, what))
    for file, entry, what in problems:
        print("FAIL  %s, %s: %s" % (file, entry, what))
        if actions:
            text = ("%s: %s" % (entry, what)).replace("%", "%25").replace("\n", "%0A")
            print("::error file=%s::%s" % (file, text))


def main():
    doc = load("data/catalog.json")
    if doc is not None:
        try:
            if doc["format"] != "warmapper-catalog/1":
                fail("data/catalog.json", "the whole file", 'its format is "%s", which this check does not read' % doc["format"])
                doc = None
            else:
                cat = Catalog(doc)
        except (KeyError, TypeError):
            fail("data/catalog.json", "the whole file", "it is not a catalog; run python3 tools/sync_catalog.py")
            doc = None
    if doc is None:
        report()
        print("\nThe links were not checked: the catalog could not be read.")
        return 1

    card_ids = run("data/maps.json", home_cards, cat)
    run("data/wars.json", home_wars, cat, card_ids)
    run("data/wars-campaigns.json", war_pages, cat)
    run("preview/book-storyline/book.json", book_test, cat)

    report()
    missed = [p for p in cat.pages.values() if p["status"] == "final" and p["id"] not in reached]
    if unread:
        print("\nThe list of pages nothing leads to is left out until every file can be read.")
    elif missed:
        print("\nFinal pages that nothing on the website leads to (not a failure):")
        for p in missed:
            print("  %s (%s)" % (p["id"], p["title"]))
    else:
        print("\nFinal pages that nothing on the website leads to: none.")
    if problems:
        print("\n%d problem(s) in %d links checked." % (len(problems), count))
        return 1
    print("\nAll %d links checked are good." % count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
