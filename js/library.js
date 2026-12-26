/* Tiles and war pages, drawn from data/wars-campaigns.json. To add a war or a map, edit that file; no page changes. */
(function () {
  "use strict";
  var DATA = null;
  function load() {
    if (DATA) return Promise.resolve(DATA);
    return fetch("data/wars-campaigns.json").then(function (r) { return r.json(); }).then(function (d) { DATA = d; return d; });
  }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function warById(d, id) { return d.wars.filter(function (w) { return w.id === id; })[0]; }

  /* the picture for a tile with no map screenshot yet: a schematic route, drawn the same way as the first draft */
  var ART = {
    georgia: '<svg viewBox="0 0 480 300" role="img" aria-label="Schematic map of Georgia with a long marching route from the interior to the coast"><defs><linearGradient id="seaG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#101a2a"/><stop offset="1" stop-color="#0a111b"/></linearGradient><pattern id="gridG" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#1d2b40" stroke-width="1"/></pattern></defs><rect width="480" height="300" fill="url(#seaG)"/><rect width="480" height="300" fill="url(#gridG)" opacity=".6"/><path d="M30 0H400C410 50 400 80 420 118C440 150 470 170 480 190V300H30Z" fill="#1f2d40" stroke="#c9d3e0" stroke-width="1.6" stroke-linejoin="round"/><g fill="none" stroke="#3b5272" stroke-width="2.4"><path d="M70 60L150 90L200 140L260 160"/><path d="M150 90L240 60L330 80"/><path d="M200 140L190 210L240 250"/></g><path d="M110 70C170 100 215 130 260 160C310 192 360 190 410 196" fill="none" stroke="#d2a24a" stroke-width="3.2" stroke-dasharray="9 6"/><path d="M100 100C150 130 200 150 260 190" fill="none" stroke="#d2a24a" stroke-width="3.2" stroke-dasharray="9 6" opacity=".7"/><g fill="#f0c874" stroke="#161006" stroke-width="2.5"><path d="M110 70l9 9-9 9-9-9z"/><path d="M260 160l8 8-8 8-8-8z"/></g><g fill="#0a111b" stroke="#c9d3e0" stroke-width="2"><circle cx="150" cy="90" r="5"/><circle cx="200" cy="140" r="5"/><circle cx="330" cy="170" r="5"/></g></svg>'
  };

  function tile(w, from) {
    var soon = w.status === "soon";
    var t = soon ? el("div", "tile soon") : el("a", "tile");
    if (!soon) { t.href = "war.html?id=" + encodeURIComponent(w.id) + "&from=" + from; t.setAttribute("data-track", "tile:" + w.id); }
    else { t.setAttribute("aria-disabled", "true"); }
    var pic = el("div", "pic");
    if (w.image) { var img = el("img"); img.src = w.image; img.alt = soon ? "" : (w.alt || ""); img.loading = "lazy"; img.width = 960; img.height = 600; pic.append(img); }
    else if (ART[w.art]) { pic.innerHTML = ART[w.art]; }
    if (soon) pic.append(el("span", "ribbon", "Coming soon"));
    var cap = el("div", "tcap"); cap.append(el("h2", null, w.title));
    if (!soon && w.blurb) cap.append(el("p", null, w.blurb));
    t.append(pic, cap);
    return t;
  }
  function tiles(containerId, ids, from, cls) {
    var host = document.getElementById(containerId); if (!host) return;
    load().then(function (d) {
      host.textContent = "";
      if (cls) host.classList.add(cls);
      ids.forEach(function (id) { var w = warById(d, id); if (w) host.append(tile(w, from)); });
    }).catch(function () { host.textContent = "The maps could not be loaded. Please try again."; });
  }

  function mapHref(d, m, war) {
    var q = "?from=war-" + war.id;
    // "path": a map that opens at its own address, such as the first view of a chapter. from= goes before any #.
    if (m.path) { var at = m.path.split("#"); return d.base + at[0] + (at[0].indexOf("?") < 0 ? q : "&" + q.slice(1)) + (at[1] ? "#" + at[1] : ""); }
    return d.base + (m.course ? "courses/" + m.course + "/" : "playbacks/" + m.id + "/") + q;
  }
  function warPage() {
    var host = document.getElementById("war"); if (!host) return;
    var p = new URLSearchParams(location.search), id = p.get("id"), from = p.get("from") === "students" ? "students" : "wars";
    load().then(function (d) {
      var w = warById(d, id);
      var back = el("a", "back", from === "students" ? "\u2190 For Students" : "\u2190 Wars and Campaigns");
      back.href = from === "students" ? "students.html" : "wars.html";
      host.textContent = "";
      host.append(back);
      if (!w || w.status === "soon") {
        host.append(el("h1", null, w ? w.title : "Not found"), el("p", "lead", w ? "Coming soon." : "That war is not on WarMapper yet."));
        document.title = (w ? w.title : "Not found") + " \u00b7 WarMapper"; return;
      }
      document.title = w.title + " \u00b7 WarMapper";
      host.append(el("h1", null, w.title), el("p", "lead", w.blurb));
      w.groups.forEach(function (g) {
        host.append(el("h2", null, g.title));
        if (g.note) host.append(el("p", "gnote", g.note));
        g.maps.forEach(function (m, i) {
          var a = el("a", "card" + (m.start ? " start" : "")); a.href = mapHref(d, m, w);
          a.setAttribute("data-track", "map:" + (m.id || m.course));
          if (m.img) { var im = el("img"); im.src = m.img; im.alt = ""; im.loading = "lazy"; a.append(im); }
          else if (g.maps.length > 1 && !g.maps[0].course) a.append(el("span", "n", String(i + 1)));
          var box = el("div"); var t = el("div", "t", m.title);
          if (m.badge) t.append(el("span", "badge", m.badge));
          box.append(t, el("div", "d", m.when));
          if (m.blurb) box.append(el("div", "b", m.blurb));
          a.append(box, el("span", "go", m.start ? "Start \u2192" : "Open \u2192"));
          host.append(a);
        });
      });
      host.append(el("p", "note", "Maps open on their own pages. Draft: nothing here has been checked by a historian."));
    }).catch(function () { host.append(el("p", null, "The maps could not be loaded. Please try again.")); });
  }
  window.WMLibrary = { tiles: tiles, warPage: warPage };
})();
