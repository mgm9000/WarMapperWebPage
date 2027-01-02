# WarMapper web page (draft v0.1)

The public face of WarMapper: a dark world map over a timeline from 2500 BCE to today that plays one century at a time, marks where widely known wars were fought, and opens the WarMapper battle playbacks. The playbacks themselves live in https://github.com/mgm9000/WarMapper and are linked, not copied.

**Status: draft. Nothing here has been checked by a historian.** The licence of the border data is an open question (see NOTICE.md and PRD item H-10). The code in this repository has no licence file yet.

A static site: no build step, no server code. Plain HTML, CSS and JavaScript, with the MapLibre library in `vendor/`.

## Look at it

From the top of the repository:

```
python3 -m http.server 8000
```

then open http://localhost:8000/ . (Opening `index.html` directly does not work: the browser blocks the data files.)

The website has no draft copy on GitHub Pages: mgm9000.github.io/WarMapperWebPage forwards to www.war-mapper.com. To see a change before readers do, use a **preview** publish (see "Publishing" below).

## How it is put together

| File | What it does |
| --- | --- |
| `index.html`, `js/home.js` | The home page: map, timeline, the tour, the panel that opens on a click |
| `js/shell.js` | The header and navigation shared by every page. **Edit the menu here.** |
| `about.html`, `search.html` | Blank pages (menu items) |
| `students.html`, `wars.html`, `war.html`, `js/library.js`, `data/wars-campaigns.json` | The For Students and Wars and Campaigns pages (two or three picture tiles each) and a page for one war. Add a war or a map by editing the JSON file only. |
| `readers.html` | For Readers: "Coming soon" |
| `preview/book-storyline/` | Unlisted test page: one book's maps in the order of its story (see below) |
| `js/analytics.js` | Visits, pages, maps opened and time on a map (see "Analytics" below) |
| `login.html`, `account.html`, `pricing.html` | Reserved for accounts; blank |
| `js/auth.js` | Accounts seam. Nobody is signed in. A real provider replaces the inside of this file only. |
| `js/entitlements.js` | What a visitor may do. Everyone is "free" and everything is allowed. Called when a map card is built (the gating hook). |
| `data/hist/` | Border snapshots, one file per snapshot year, loaded as the tour reaches them |
| `data/wars.json` | The wars shown in each century (written by `tools/build_wars.py`) |
| `data/maps.json` | The WarMapper playbacks that appear on the map and in panels (edit by hand) |
| `data/land.json` | Coastline under the borders |
| `vendor/` | MapLibre GL JS (BSD-3-Clause) |
| `assets/` | Preview pictures of the playbacks, copied from the WarMapper repository |
| `tools/` | Scripts that make the data files, copy the catalog and check the links |
| `data/catalog.json` | A copy of the maps repository's list of every map and its status. No page reads it |
| `.github/workflows/check-links.yml` | Runs the link check on GitHub |

The tour has 47 stops (`STOPS` in `js/home.js`). Each stop shows the nearest border snapshot and says which year that is.

## Changing words, and the link check

### Which file holds which words

| What you want to change | File | Watch out for |
| --- | --- | --- |
| Map cards on the home page: title, dates, blurb, picture | `data/maps.json` | |
| For Students and Wars and Campaigns: the war tiles, and each war's page (headings, notes, map titles and blurbs, grouping) | `data/wars-campaigns.json` | |
| Which tiles those two pages show, and their headings | `students.html`, `wars.html` | |
| Wars named on the home page's timeline map | `tools/build_wars.py`, then run it | It writes `data/wars.json`; a hand edit to `data/wars.json` is lost the next time it runs |
| The unlisted book test page | `preview/book-storyline/book.json` | |
| Menu | `js/shell.js` | |
| Words on a map itself, or on a course page | Not in this repository: see `docs/page-index.md` in the maps repository | |

`data/catalog.json` is the list of every map and its status. It is a copy from the maps repository: **do not edit it by hand.**

### The check

Every pull request and every change to `main` runs `tools/check_links.py` on GitHub ("check links"). To run it yourself: `python3 tools/check_links.py`.

**Green tick:** every map, course and chapter link leads to something the catalog has, and every single map linked is `final`.

**Red cross:** something is wrong with a link. Open the run and read the lines that start with `FAIL`: each names the file, the entry and the fault. The usual causes:

- **There is no map "..." in the catalog.** A spelling mistake in the map's name, or a new map and the copy of the catalog is old (see below).
- **The map is retired, draft or preview.** Point the link at a final map, or take the entry out.
- **The file is not valid JSON.** A comma or quotation mark is missing or extra, at or just above the line named.

**A red cross warns; it does not stop anything.** A change saved straight to `main` reaches the draft copy even when the check is red, so fix it promptly; Publish refuses to run while it is red. To see the result before readers do, choose "Create a new branch for this commit and start a pull request" when you save on GitHub.

A list headed "Final pages that nothing on the website leads to" is information, not a fault. A course or chapter link counts as leading to its pages; the unlisted book test page does not count. A line starting `Note` means a linked course or chapter also holds a page that is not final.

The check does not read the text of titles and blurbs, and it does not check pictures.

### When to run the sync

The check only knows what is in `data/catalog.json`. Run the sync **after a map is added, retired or renamed, or its status changes**, in the maps repository (after that change is merged there):

```
python3 tools/sync_catalog.py
python3 tools/check_links.py
```

Then commit `data/catalog.json`. Until you do, the website's check still believes the old list, so it can pass a link to a map that has since been retired. If the maps repository becomes private, give the sync the folder of your copy of it: `python3 tools/sync_catalog.py ../WarMapper`.

## Add a war or a playback

- A war: add a row to `tools/build_wars.py` and run `python3 tools/build_wars.py`. Give it the stop (the century it appears in), where, how big the highlight is, a page to check it against, and optionally the ids of WarMapper maps.
- A playback on the map: add it to `data/maps.json` (id, title, dates, position, link, picture), and add its id to the war it belongs to.
- A map that is new in the maps repository: run the sync first (above), or the check will not know it.

## Rebuild the border data

`tools/build_hist.py` (needs `shapely`) shrinks the snapshots from a clone of https://github.com/aourednik/historical-basemaps . `tools/build_land.py` makes the coastline (see its header). Their output is checked in, so you only need these to change the data.

## Publishing

www.war-mapper.com is served by Cloudflare (Pages project `war-mapper`). It holds the website at the top and the finished maps under `/maps/`. **It changes only when you press Publish.** Automatic production deployments are turned off in that project's settings; leave them off, or every merge to `main` goes live by itself.

### Press Publish

1. Open https://github.com/mgm9000/WarMapperWebPage/actions/workflows/publish.yml
2. Click **Run workflow** (right side). Leave "Use workflow from" on `main`.
3. Choose **preview** and click the green **Run workflow**. After a few minutes open the run: its summary says whether last night's full check passed and lists the maps added, changed and removed since the last live publish.
4. Look at https://preview.war-mapper.pages.dev
5. To put it live, do steps 2 and 3 again with **live**.

A red run publishes nothing. Open it and read the line marked with the red cross: a broken website link, a course or chapter holding a map that is not final, or a missing file.

### Go back to the version before

In Cloudflare: **Workers & Pages**, **war-mapper**, **Deployments**. Find the earlier production deployment, click the three dots beside it and choose **Rollback to this deployment**.

### What goes into the public copy

`tools/build_public.py` copies only what it names: the website's pages and their files, and for each map whose status is `final` its page, pictures and terrain, with the licence files. No data tables, tools, tests, notes or catalog. Retired maps and old forwarding addresses are left out. **A new website page or folder must be added to the lists at the top of that script**, or it will not be published. The script turns the links to the draft maps on GitHub Pages into links to `/maps/`, so the website's own files keep pointing at the drafts. Each draft map page carries a "Draft" ribbon and a no-index tag between `<!--wm-draft-->` and `<!--/wm-draft-->`; the script cuts both out, and stops if a mark is left.

To try it on your own computer: `python3 tools/build_public.py --maps ../WarMapper --out /tmp/public`

The button needs one secret, `CLOUDFLARE_API_TOKEN` (GitHub: Settings, Secrets and variables, Actions): a Cloudflare token with the single permission Account, Cloudflare Pages, Edit.

## Not built yet

Accounts, login, subscriptions and pricing; the content of the four menu pages; "Search a WarMap".

## Analytics (added 19 Dec 2026; sent to PostHog since January 2027)

`js/analytics.js` (loaded by `js/shell.js` on every page) records: a page view for every page, "Map opened" (which map, and from where), "Map time" (seconds a map was on screen, and how many of those had activity, sent when the tab is hidden or closed), "Page time" (the same for a page that is not a map), "Link click" (tile and map links) and "Book step" on the unlisted book test page. No cookies, no profiles of people, no third-party script; Do Not Track is honoured, and robots are left out. Only visits to war-mapper.com are counted, not the GitHub drafts or preview addresses. The map player in the WarMapper repo carries an identical copy (`app/analytics.js`) so that time on a map is measured on the map's own page. **Keep the two copies identical.** The lists of maps and the chapters' start pages have no script of their own that loads it, so `tools/build_public.py` adds the line when the site is published.

**Where the numbers are:** PostHog, US account (us.posthog.com). The file sends the events itself, in PostHog's cookieless form: PostHog counts visitors by a hash that changes every day, and deletes the address and browser string it was made from. **One setting has to stay on:** PostHog, Settings, Project, Web analytics, "Enable cookieless tracking". While it is off, PostHog throws every event away. The project token in `CONFIG` is meant to be public. Never put a personal key (`phx_...`) in the file.

**What cookieless counting cannot tell:** whether a visitor today also came yesterday (each day counts afresh), and which country a visitor is in. Readers whose ad blocker stops PostHog are not counted.

Checking it: open any page with `?wm_debug=1` and look in the browser console, or type `WM_ANALYTICS_LOG` there. Leave your own visits out: open any page once with `?wm_notrack=1` (`?wm_notrack=0` turns it back on).

## Unlisted preview pages

`preview/book-storyline/` is a test page for a book's maps in the order of its story. It is not in the menu and carries a no-index tag, but the repository is public, so **anyone with the address can open it**. For a page that is really private, put it behind a login on the host (Cloudflare Access, for example) when the site moves. To test a real book, edit `preview/book-storyline/book.json` (title, author, one step per story beat with its map id and book reference).
