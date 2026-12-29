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

To publish: Settings, Pages, deploy from the `main` branch, root folder. The playback links point at https://mgm9000.github.io/WarMapper/playbacks/ and work once Pages is on for that repository.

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

**A red cross warns; it does not stop anything.** A change saved straight to `main` is published even when the check is red, so fix it promptly. To see the result before readers do, choose "Create a new branch for this commit and start a pull request" when you save on GitHub.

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

## Moving hosts (GitHub Pages to Cloudflare)

The site is plain files with no build step, so it can move to another host by connecting this same repo. Written 27 Nov 2026; check each service's current docs before you act.

**Keep it portable while you build**
- Plain HTML, CSS and JavaScript only. No Jekyll, and no deploy that depends on GitHub Actions.
- Relative paths for everything (`css/site.css`, not `/css/site.css` or a full address), so it works at a domain root and under `/WarMapperWebPage/`.
- Keep large files out of the repo (map scans, big images). Plan to put them in file storage (Cloudflare R2) and link to them.
- Put anything that needs a server (login, subscriptions, pricing) behind its own address, not inside these files.

**The move**
1. In Cloudflare, create a new project from this repo (branch `main`). Prefer Workers with static assets; Cloudflare now points new projects there, and Pages still works. No build command; publish the repo root.
2. Open the preview address Cloudflare gives you and click through: home page, the tour, a war, a map card, every menu page.
3. Point the domain at the project in Cloudflare (a DNS change). Allow a short gap while it takes effect.
4. After it works, update any links to the old address, and decide whether to turn GitHub Pages off.

**Check before and after**
- `data/maps.json`: the playback links point at `https://mgm9000.github.io/WarMapper/playbacks/<id>/`. They keep working while that site stays up; change them if the playbacks move.
- Cloudflare has a per-file size limit (about 25 MiB at last check, unverified). The biggest file here is a border snapshot in `data/hist/`, well under that.
- `.nojekyll` is only for GitHub Pages and is harmless elsewhere. Redirects and a custom 404 page are set up differently on Cloudflare.
- Licence: the border data under `data/hist/` comes from a GPL-3.0 project (see `NOTICE.md`). Settle that before the site is public on any host.

## Not built yet

Accounts, login, subscriptions and pricing; the content of the four menu pages; "Search a WarMap"; making this the public landing page; the domain www.war-mapper.com.

## Analytics (added 19 Dec 2026)

`js/analytics.js` (loaded by `js/shell.js` on every page) records: a page view for every page, "Map opened" (which map, and from where), "Map time" (seconds a map was on screen, and how many of those had activity, sent when the tab is hidden or closed), "Link click" (tile and map links) and "Book step" on the unlisted book test page. No cookies, no personal data, no third-party script; Do Not Track is honoured. The map player in the WarMapper repo carries an identical copy (`app/analytics.js`) so that time on a map is measured on the map's own page. **Keep the two copies identical.**

**One thing to do before it records anything:** create the site in the analytics service (Plausible: plausible.io, Add a site, domain `www.war-mapper.com`), or switch `CONFIG.provider` in `js/analytics.js` to `"umami"` and fill in its id and address. Until then events are dropped.

Checking it: open any page with `?wm_debug=1` and look in the browser console, or type `WM_ANALYTICS_LOG` there. Leave your own visits out: open any page once with `?wm_notrack=1` (`?wm_notrack=0` turns it back on).

## Unlisted preview pages

`preview/book-storyline/` is a test page for a book's maps in the order of its story. It is not in the menu and carries a no-index tag, but the repository is public, so **anyone with the address can open it**. For a page that is really private, put it behind a login on the host (Cloudflare Access, for example) when the site moves. To test a real book, edit `preview/book-storyline/book.json` (title, author, one step per story beat with its map id and book reference).
