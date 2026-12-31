# WarMapper website style rules

Read this before changing any page. Keep it short. When Morgan gives design feedback on one page, ask "every page or just this one?" and record the answer here.

**Status key.** *Decided* = Morgan said so. *Default* = a sensible starting point set by Claude, not yet confirmed by Morgan; change it freely when he says so.

## Decided by Morgan
| Rule | Applies to | Date |
|---|---|---|
| Every page keeps the black background. | All pages | 19 Dec 2026 |
| Text pages have side margins of at least 2 inches on a wide screen. | Text pages (About first) | 21 Dec 2026 |
| Text is justified on both left and right. | Text pages (About first) | 21 Dec 2026 |
| A subdued static map sits behind text, so it never interferes with reading. | Trial on About; Morgan to confirm for other text pages | 21 Dec 2026 |
| No page says that nothing has been checked by a historian. | All pages, map pages too | 28 Dec 2026 |
| "Search a WarMap" stays off the menu until there are enough maps to search; add it back then. | Menu | 28 Dec 2026 |
| The Trenton card has no picture and looks like the Greene card. | For Students, American Revolution | 28 Dec 2026 |
| The home map's region box carries no "Draft, unreviewed" note. The "About the map" box does not repeat that early borders are approximate. | Home page | 29 Dec 2026 |
| Cards on a war's own page have no picture and look like the Greene card. The tiles on the Wars and Campaigns page keep theirs. (Replaces the rule of 29 Dec.) | A war's page | 31 Dec 2026 |
| No line on a war's page says "Maps open on their own pages", and no card says "Data pilot". | A war's page, home map cards | 31 Dec 2026 |
| Every map is dark, like the website, whatever the reader's device is set to. | All maps, every war | 31 Dec 2026 |
| A map's top-left link reads "Return to Campaign" and goes one level up: the war's page, or the Punic Wars chapter. | All maps, every war | 31 Dec 2026 |

## Defaults (Claude's, unconfirmed)
- **Reading column:** about 800 px wide, which makes side margins larger than 2 inches on screens wider than about 1,200 px. Lines above about 80 characters are hard to read.
- **Hyphenation:** on for justified text, to keep word gaps even. Morgan can switch it off.
- **Phones (under 760 px):** side margins 22 px, text left-aligned, no hyphenation (justified lines are too short).
- **Body text:** 16 px minimum, about 18 px on desktop; line spacing about 1.7; paragraph gap 16 px.
- **Headings:** Zilla Slab for headings, Inter for body, both already loaded in `css/site.css`. Section headings in brass (`--brass2`), body text in `--ink`. No other fonts.
- **Contrast:** body text well above the 4.5:1 accessibility minimum. No pure white on pure black.
- **Background map:** `assets/about-map.svg`, drawn from `data/land.json` and `data/hist/2010.json`, fixed behind the page at 50% opacity with a darker centre. Any page that uses it must stay readable on a phone.
- **Headings structure:** one H1 per page, H2 for sections, nothing deeper unless needed.

## Where things live
- Shared look: `css/site.css`. The About page rules are under the "About page" comment. A new text page should reuse the `.about` class rather than copy it.
- Navigation: `js/shell.js` (one place for every page).
- Full project record: the WarMapper Project doc `claude/website-style-rules.md` (same content).

## Before publishing a text page
1. View it at desktop width (about 1440 px) and phone width (about 390 px).
2. Check no line runs to the screen edge and the background does not fight the text.
3. Update this file if a new rule was set.
