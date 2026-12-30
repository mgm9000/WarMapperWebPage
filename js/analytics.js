/* WarMapper analytics. One small file, no cookies, no personal data, no third-party script.
   It records four things:
     1. a page view for every page (so visits and which pages are read);
     2. "Map opened" when a map is opened (which map, and from which page);
     3. "Map time": how long a visitor stays on a map (seconds the tab was visible, and seconds of those with
        some activity), sent whenever the tab is hidden or closed;
     4. "Link click": which tile or map link was clicked on the site, and where it led.
   The same file is used by the website (js/analytics.js) and by the map player (app/analytics.js in the WarMapper repo).
   Keep the two copies identical; only CONFIG below ever needs editing.

   TURNING IT ON (one time): create the site in the analytics service and put its name in CONFIG below.
     Plausible: sign up at plausible.io, "Add a site", domain www.war-mapper.com. Nothing else to change.
     Umami: set provider to "umami", websiteId to the id Umami shows, and endpoint to your Umami address + /api/send.
   Until then every event is dropped silently, and nothing is stored anywhere.

   Privacy: no cookies and no local identifier. The service counts a "visit" from a daily-rotating hash, so it
   cannot follow a person from one day to the next. Do Not Track is honoured. Your own visits can be left out:
   open any page once with ?wm_notrack=1 (and ?wm_notrack=0 to turn it back on). */
(function () {
  "use strict";
  var CONFIG = {
    provider: "plausible",                       /* "plausible" | "umami" | "none" */
    plausibleDomain: "www.war-mapper.com",       /* the site name registered in Plausible (the production address) */
    plausibleEndpoint: "https://plausible.io/api/event",
    umamiWebsiteId: "",
    umamiEndpoint: "",                           /* e.g. https://cloud.umami.is/api/send */
    sendFromLocal: false,                        /* true = also send from localhost / file: (for testing only) */
    idleSeconds: 60,                             /* no click, key, scroll or touch for this long = not "active" */
    maxSeconds: 4 * 3600                         /* cap one view at four hours (a tab left open overnight) */
  };

  var w = window, d = document, loc = w.location, nav = w.navigator;
  if (w.WMAnalytics) return;
  if (w.WM_ANALYTICS_CONFIG) for (var ck in w.WM_ANALYTICS_CONFIG) CONFIG[ck] = w.WM_ANALYTICS_CONFIG[ck];   /* optional: a page may set its own values first */

  /* ---------- switches: opt-out, Do Not Track, local files ---------- */
  var q = new URLSearchParams(loc.search);
  try {
    if (q.get("wm_notrack") === "1") localStorage.setItem("wm_notrack", "1");
    if (q.get("wm_notrack") === "0") localStorage.removeItem("wm_notrack");
  } catch (e) {}
  var optedOut = false;
  try { optedOut = localStorage.getItem("wm_notrack") === "1"; } catch (e) {}
  var dnt = nav.doNotTrack === "1" || w.doNotTrack === "1" || nav.msDoNotTrack === "1";
  var local = /^(localhost|127\.0\.0\.1|\[::1\]|)$/.test(loc.hostname) || loc.protocol === "file:";
  var debug = q.get("wm_debug") === "1";
  var ours = /^(www\.)?war-mapper\.com$/.test(loc.hostname);   /* only the public site is counted: not the GitHub draft, not a preview address */
  var live = CONFIG.provider !== "none" && !optedOut && !dnt && (ours || (local && CONFIG.sendFromLocal));
  w.WM_ANALYTICS_LOG = w.WM_ANALYTICS_LOG || [];   /* every event is also kept here, so it can be checked in the browser console */

  /* ---------- what page and what map is this? ---------- */
  var KEEP = ["id", "war", "book", "map"];                       /* the only query words kept in a page address */
  function cleanUrl() {
    var u = new URL(loc.href), keep = new URLSearchParams();
    KEEP.forEach(function (k) { if (u.searchParams.has(k)) keep.set(k, u.searchParams.get(k)); });
    var s = keep.toString();
    return u.origin + u.pathname + (s ? "?" + s : "");           /* no #hash, no other words */
  }
  /* A map page is playbacks/<id>/ ; the id is the map. Anything else is not a map page. */
  function mapId() {
    var m = loc.pathname.match(/\/playbacks\/([^\/]+)\/?/);
    if (m) return m[1];
    var meta = d.querySelector('meta[name="wm-map"]');
    return meta ? meta.getAttribute("content") : null;
  }
  function pageName() {
    var p = loc.pathname.replace(/\/index\.html$/, "/").replace(/\.html$/, "");
    return p || "/";
  }
  /* where did the visitor come from: our own page (a tile, a card) or ?from= on a link, else the referrer's host */
  function fromWhere() {
    var f = q.get("from");
    if (f) return f.slice(0, 40);
    try {
      if (d.referrer) { var r = new URL(d.referrer); return r.hostname.replace(/^www\./, "") + (r.pathname.length > 1 && /war-?mapper|github\.io/.test(r.hostname) ? r.pathname.replace(/\/index\.html$/, "").slice(0, 40) : ""); }
    } catch (e) {}
    return "direct";
  }

  /* ---------- sending ---------- */
  function send(name, props) {
    var rec = { name: name, props: props || {}, url: cleanUrl(), t: Date.now() };
    w.WM_ANALYTICS_LOG.push(rec);
    if (debug) try { console.log("[wm-analytics]", name, rec.props, live ? "(sent)" : "(not sent: " + (optedOut ? "opted out" : dnt ? "Do Not Track" : local ? "local page" : !ours ? "not war-mapper.com" : "provider off") + ")"); } catch (e) {}
    if (!live) return;
    var url, body;
    if (CONFIG.provider === "plausible") {
      url = CONFIG.plausibleEndpoint;
      body = { name: name, url: rec.url, domain: CONFIG.plausibleDomain, referrer: d.referrer || null, props: rec.props, w: w.innerWidth };
    } else if (CONFIG.provider === "umami" && CONFIG.umamiEndpoint && CONFIG.umamiWebsiteId) {
      url = CONFIG.umamiEndpoint;
      var pl = { website: CONFIG.umamiWebsiteId, url: new URL(rec.url).pathname + new URL(rec.url).search, hostname: loc.hostname, referrer: d.referrer || "", language: nav.language, screen: w.screen.width + "x" + w.screen.height, title: d.title };
      if (name !== "pageview") { pl.name = name; pl.data = rec.props; }
      body = { type: "event", payload: pl };
    } else return;
    var text = JSON.stringify(body);
    try {
      if (nav.sendBeacon && nav.sendBeacon(url, new Blob([text], { type: "text/plain" }))) return;
    } catch (e) {}
    try { fetch(url, { method: "POST", headers: { "Content-Type": "text/plain" }, body: text, keepalive: true, mode: "no-cors" }).catch(function () {}); } catch (e) {}
  }
  function track(name, props) { try { send(name, props); } catch (e) {} }

  /* ---------- page view ---------- */
  var MAP = mapId();
  var STARTED = false;
  function start() {
    if (STARTED) return; STARTED = true;
    track("pageview", { page: pageName() });
    if (MAP) track("Map opened", { map: MAP, from: fromWhere() });
  }

  /* ---------- time on a map (and on any page) ---------- */
  var visible = 0, active = 0, lastTick = Date.now(), lastAct = Date.now(), sentVisible = 0, sentActive = 0, segments = 0;
  function activity() { lastAct = Date.now(); }
  ["pointerdown", "keydown", "wheel", "touchstart", "pointermove"].forEach(function (ev) { d.addEventListener(ev, activity, { passive: true, capture: true }); });
  function tick() {
    var now = Date.now(), dt = Math.min((now - lastTick) / 1000, 2);   /* a sleeping laptop does not count */
    lastTick = now;
    if (d.visibilityState === "visible") {
      visible += dt;
      if (now - lastAct < CONFIG.idleSeconds * 1000) active += dt;
    }
    if (visible > CONFIG.maxSeconds) visible = CONFIG.maxSeconds;
  }
  setInterval(tick, 1000);
  function bucket(s) { return s < 10 ? "0-10 s" : s < 30 ? "10-30 s" : s < 60 ? "30-60 s" : s < 180 ? "1-3 min" : s < 600 ? "3-10 min" : s < 1800 ? "10-30 min" : "30+ min"; }
  function flush(why) {
    tick();
    var dv = Math.round(visible - sentVisible), da = Math.round(active - sentActive);
    if (dv < 3 && why !== "end") return;           /* ignore a flick of the tab */
    if (dv < 1) return;
    sentVisible += dv; sentActive += da; segments++;
    var props = { seconds: dv, active_seconds: da, total_seconds: Math.round(visible), bucket: bucket(visible), page: pageName() };
    if (MAP) { props.map = MAP; track("Map time", props); } else { track("Page time", props); }
  }
  d.addEventListener("visibilitychange", function () { if (d.visibilityState === "hidden") flush("hide"); else { lastTick = Date.now(); } });
  w.addEventListener("pagehide", function () { flush("end"); });

  /* ---------- clicks on the website: tiles and map links ---------- */
  d.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var tile = a.closest("[data-track]"), href = a.getAttribute("href") || "";
    var label = tile ? tile.getAttribute("data-track") : null;
    var isMap = /\/(playbacks|for-students|wars-and-campaigns)\//.test(href);
    if (!label && !isMap) return;
    var m = href.match(/playbacks\/([^\/?#]+)/);
    track("Link click", { link: label || (m ? m[1] : href.slice(0, 80)), to: m ? "map:" + m[1] : (/^https?:/.test(href) ? "external" : "page"), page: pageName() });
  }, true);

  w.WMAnalytics = { track: track, config: CONFIG, log: w.WM_ANALYTICS_LOG, live: live };
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", start); else start();
})();
