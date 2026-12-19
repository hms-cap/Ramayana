/* Pariśiṣṭa: Sugrīva's World Map (Kiṣkindhā Kāṇḍa 4.40–43 & 4.46)
   Syncs live with Itihāsa's global script, pañcama (savarna), and theme settings. */
(function () {
  "use strict";
  var app = document.getElementById("atlas-app");
  if (!app) return;

  var DATA_URL = app.dataset.src;
  var ROOT = app.dataset.root || "../../";
  var T = window.Translit;
  var NS = "http://www.w3.org/2000/svg";

  var CONS = "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL";
  var VOWELS = "aAiIuUfFxXeEoO";
  var CONS_RE = new RegExp("([" + CONS + "]) +(?=[" + CONS + VOWELS + "])", "g");
  var FINAL_M_RE = new RegExp("m +(?=[" + CONS + "])", "g");

  function curScript() {
    var s = document.documentElement.dataset.script || "knda";
    if (s === "deva" || s === "iast" || s === "knda") return s;
    return "knda";
  }
  function isSavarna() {
    return document.documentElement.dataset.savarna === "1";
  }
  function tx(iast, sc) {
    if (sc === "iast" || !T) return iast;
    var s = T.iastToSlp1(iast);
    s = s.replace(FINAL_M_RE, "M ");
    var sav = isSavarna() && sc === "knda";
    if (sc === "knda" && !sav) s = T.anusvaraBeforeStops(s);
    s = s.replace(CONS_RE, "$1").replace(/ +'/g, "'");
    if (sav) s = T.paraSavarna(s);
    return T.slp1ToBrahmic(s, sc).replace(/\|\|/g, "॥").replace(/\|/g, "।");
  }
  function txDigits(str, sc) {
    return (sc === "iast" || !T) ? String(str) : T.digits(String(str), sc);
  }

  var QMETA = {
    center: { color: "var(--w-fill)", name: "Center · Kiṣkindhā", deity: "Sugrīva", leader: "Sugrīva dispatches 4 armies (1-month limit)", sarga: 46, vb: [0, 0, 1160, 940] },
    east:   { color: "var(--at-east)", name: "East · Pūrva Dik", deity: "Indra", leader: "Vinata · 100,000 vānaras · Sarga 4.40", sarga: 40, vb: [530, 260, 625, 420] },
    south:  { color: "var(--at-south)", name: "South · Dakṣiṇa Dik", deity: "Yama", leader: "Aṅgada, Hanumān, Jāmbavān & Nīla · Sarga 4.41", sarga: 41, vb: [330, 425, 500, 510] },
    west:   { color: "var(--at-west)", name: "West · Paścima Dik", deity: "Varuṇa", leader: "Suṣeṇa & Arciṣmat · 200,000 vānaras · Sarga 4.42", sarga: 42, vb: [8, 260, 625, 420] },
    north:  { color: "var(--at-north)", name: "North · Uttara Dik", deity: "Kubera", leader: "Śatabali · 100,000 vānaras · Sarga 4.43", sarga: 43, vb: [325, 0, 510, 515] }
  };
  var RING_NAMES = ["Origin · Kiṣkindhā", "Ring 1 · Bhāratavarṣa", "Ring 2 · Seas & Borders", "Ring 3 · Cosmic Rim"];
  var CAT_LABELS = {
    origin: "Origin", mountain: "Mountain", river: "River", kingdom: "Kingdom / City",
    island: "Island", sea: "Ocean", hazard: "Hazard", limit: "World Limit",
    cosmic: "Cosmic Peak / Realm", marvel: "Marvel / Sage", people: "Border Peoples"
  };

  var PLACES = [], HIST = {}, ANCIENT_MAPS = [], HIST_CALLOUTS = [];
  var state = {
    q: "all", rg: "all", cat: "all", query: "",
    sel: "s10", tab: "inspect",
    showHist: true, histFilter: null,
    showRoutes: true, showRings: true, showSolar: true, showAllLabels: false,
    vb: [0, 0, 1160, 940], anim: null
  };

  var svg = document.getElementById("at-map"),
      gRoutes = document.getElementById("at-routes"),
      gPins = document.getElementById("at-pins"),
      gLabels = document.getElementById("at-labels"),
      gHist = document.getElementById("at-layer-hist"),
      gHistLabels = document.getElementById("at-hist-labels"),
      layerRings = document.getElementById("at-layer-rings"),
      layerSolar = document.getElementById("at-layer-solar");

  function el(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }
  function getPlace(id) {
    for (var i = 0; i < PLACES.length; i++) if (PLACES[i].id === id) return PLACES[i];
    return PLACES[0];
  }
  function getAncientMap(id) {
    for (var i = 0; i < ANCIENT_MAPS.length; i++) if (ANCIENT_MAPS[i].id === id) return ANCIENT_MAPS[i];
    return null;
  }

  function matchCat(p, cat) {
    if (cat === "all") return true;
    if (cat === "island_sea") return p.cat === "island" || p.cat === "sea";
    if (cat === "hazard_limit") return p.cat === "hazard" || p.cat === "limit";
    if (cat === "cosmic_marvel") return p.cat === "cosmic" || p.cat === "marvel" || p.cat === "people";
    return p.cat === cat;
  }
  function isVisible(p) {
    if (state.q !== "all" && p.q !== state.q && p.q !== "center") return false;
    if (state.rg !== "all" && p.rg !== Number(state.rg) && p.rg !== 0) return false;
    if (state.histFilter) {
      var am = getAncientMap(state.histFilter);
      if (am && am.ids.indexOf(p.id) === -1) return false;
    }
    return true;
  }
  function filteredDirectory() {
    var q = state.query.trim().toLowerCase();
    return PLACES.filter(function (p) {
      if (!isVisible(p)) return false;
      if (!matchCat(p, state.cat)) return false;
      if (q && p._search.indexOf(q) === -1) return false;
      return true;
    });
  }
  function tourList() {
    return PLACES.filter(isVisible);
  }

  function setVB(vb) {
    state.vb = vb.slice();
    svg.setAttribute("viewBox", vb.map(function (n) { return n.toFixed(1); }).join(" "));
  }
  function animVB(target, onDone) {
    if (state.anim) cancelAnimationFrame(state.anim);
    var start = state.vb.slice(), t0 = performance.now(), dur = 280;
    function step(now) {
      var u = Math.min(1, (now - t0) / dur), ease = 1 - Math.pow(1 - u, 3);
      setVB(start.map(function (s, i) { return s + (target[i] - s) * ease; }));
      if (u < 1) state.anim = requestAnimationFrame(step);
      else { state.anim = null; if (onDone) onDone(); }
    }
    state.anim = requestAnimationFrame(step);
  }
  function focusPoint(p, zoomW) {
    var w = zoomW || Math.min(state.vb[2], 560), h = w * (940 / 1160);
    var nx = Math.max(-40, Math.min(1160 - w + 40, p.x - w / 2));
    var ny = Math.max(-30, Math.min(940 - h + 30, p.y - h / 2));
    animVB([nx, ny, w, h], drawMap);
  }

  function updateHash(val) {
    if (!history.replaceState || !val) return;
    try { history.replaceState(history.state, "", "#" + val); } catch (_) {}
  }

  function setHistFilter(mapId) {
    state.histFilter = (state.histFilter === mapId) ? null : mapId;
    if (state.histFilter && !state.showHist) {
      state.showHist = true;
      document.getElementById("at-tog-hist").classList.add("on");
    }
    var ban = document.getElementById("at-spot");
    if (state.histFilter) {
      var am = getAncientMap(state.histFilter);
      document.getElementById("at-spot-text").textContent = "Spotlight: " + am.title + " (" + am.ids.length + " matching landmarks)";
      ban.hidden = false;
      if (state.q !== "all") {
        state.q = "all";
        document.querySelectorAll("#at-qbar button[data-q]").forEach(function (b) { b.classList.toggle("active", b.dataset.q === "all"); });
      }
      animVB([0, 0, 1160, 940], drawMap);
      var list = tourList();
      if (list.length && !list.some(function (p) { return p.id === state.sel; })) state.sel = list[0].id;
      updateHash("map:" + state.histFilter);
    } else {
      ban.hidden = true;
    }
    drawMap(); renderInspector(); renderDirectory(); renderAncientMaps();
  }

  function drawMap() {
    if (!PLACES.length) return;
    var sc = curScript();
    layerRings.style.display = state.showRings ? "" : "none";
    layerSolar.style.display = state.showSolar ? "" : "none";
    gRoutes.innerHTML = ""; gPins.innerHTML = ""; gLabels.innerHTML = "";
    gHist.innerHTML = ""; gHistLabels.innerHTML = "";

    var zoomedIn = (state.vb[2] < 760) || state.q !== "all" || state.rg !== "all" || state.showAllLabels;

    /* Classical Maps & Ancient Trade Corridors Overlay */
    if (state.showHist) {
      var opSea = (state.histFilter === "babylon") ? 0.18 : 0.62;
      var opSilk = (state.histFilter === "babylon") ? 0.18 : 0.56;
      gHist.appendChild(el("path", {
        d: "M 346 392 Q 392 406 420 412 Q 468 446 446 496 Q 430 600 506 692 Q 548 738 580 728 Q 642 700 668 622 Q 716 534 746 468 Q 778 494 804 514 Q 842 536 868 564",
        stroke: "var(--at-hist)", "stroke-width": 2.1, class: "at-hist-route", opacity: opSea
      }));
      gHist.appendChild(el("path", {
        d: "M 318 342 Q 442 362 540 382 Q 618 402 698 432 M 540 382 Q 576 312 618 276 Q 656 212 656 150 Q 604 128 540 126",
        stroke: "var(--at-silk)", "stroke-width": 1.9, class: "at-hist-route", opacity: opSilk
      }));
      var seaCap = el("text", { x: 428, y: 634, "text-anchor": "end", "font-size": 12.2, "font-weight": "600", fill: "var(--at-hist)", class: "at-lbl-ui at-hist-tag", opacity: opSea + 0.22 });
      seaCap.textContent = "Monsoon Trade Route (Periplus)";
      gHist.appendChild(seaCap);
      var silkCap = el("text", { x: 416, y: 320, "text-anchor": "end", "font-size": 12.2, "font-weight": "600", fill: "var(--at-silk)", class: "at-lbl-ui at-hist-tag", opacity: opSilk + 0.24 });
      silkCap.textContent = "Silk Road & Uttarāpatha";
      gHist.appendChild(silkCap);
    }

    /* Routes */
    if (state.showRoutes) {
      ["east", "south", "west", "north"].forEach(function (dir) {
        var pts = [getPlace("c0")].concat(PLACES.filter(function (p) { return p.q === dir; }).sort(function (a, b) { return a.st - b.st; }));
        var d = pts.map(function (p, i) { return (i ? "L " : "M ") + p.x + " " + p.y; }).join(" ");
        var active = (state.q === "all" || state.q === dir);
        gRoutes.appendChild(el("path", {
          d: d, stroke: QMETA[dir].color, "stroke-width": state.q === dir ? 2.6 : 1.7,
          class: "at-route", opacity: active ? (state.q === dir ? 0.84 : (state.histFilter ? 0.22 : 0.44)) : 0.09
        }));
      });
    }

    var visibleCount = 0;
    PLACES.forEach(function (p) {
      var vis = isVisible(p);
      if (vis) visibleCount++;
      var isSel = (p.id === state.sel);
      var col = QMETA[p.q].color;
      var h = HIST[p.id];
      var g = el("g", {
        class: "at-pin" + (isSel ? " selected" : ""),
        "data-id": p.id, opacity: vis ? 1 : 0.14,
        role: "button", tabindex: vis ? "0" : "-1",
        "aria-label": p.en + " (" + p.rf + ")"
      });
      g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 16, fill: "transparent" }));
      if (state.showHist && vis && h && h.kind === "hist") {
        g.appendChild(el("circle", {
          cx: p.x, cy: p.y, r: (p.id === "c0" || p.id === "s10") ? 13.5 : 10.5,
          fill: "none", stroke: "var(--at-hist)", "stroke-width": 1.4,
          "stroke-dasharray": "3 2.5", opacity: state.histFilter ? 0.95 : 0.78
        }));
      }
      if (isSel) {
        g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 10, fill: "none", stroke: col, "stroke-width": 2.2, class: "at-pulse" }));
      }
      if (p.id === "c0") {
        g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 10, fill: col, stroke: "var(--paper)", "stroke-width": 2.2, class: "dot" }));
        g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 3.5, fill: "#FFFFFF" }));
      } else if (p.id === "s10") {
        var pts = [], R = 10.5, r = 4.6;
        for (var k = 0; k < 10; k++) {
          var a = -Math.PI / 2 + k * Math.PI / 5, rad = (k % 2) ? r : R;
          pts.push((p.x + Math.cos(a) * rad).toFixed(1) + "," + (p.y + Math.sin(a) * rad).toFixed(1));
        }
        g.appendChild(el("polygon", { points: pts.join(" "), fill: col, stroke: "var(--paper)", "stroke-width": 1.8, class: "dot" }));
      } else if (p.cat === "mountain" || p.cat === "cosmic") {
        var sz = p.mj ? 8 : 6.4;
        var tri = p.x + "," + (p.y - sz) + " " + (p.x + sz) + "," + (p.y + sz * 0.85) + " " + (p.x - sz) + "," + (p.y + sz * 0.85);
        g.appendChild(el("polygon", { points: tri, fill: col, stroke: "var(--paper)", "stroke-width": 1.6, class: "dot" }));
      } else if (p.cat === "limit" || p.cat === "hazard") {
        var dm = 6.8;
        var dia = p.x + "," + (p.y - dm) + " " + (p.x + dm) + "," + p.y + " " + p.x + "," + (p.y + dm) + " " + (p.x - dm) + "," + p.y;
        g.appendChild(el("polygon", { points: dia, fill: col, stroke: "var(--paper)", "stroke-width": 1.6, class: "dot" }));
      } else {
        g.appendChild(el("circle", { cx: p.x, cy: p.y, r: p.mj ? 7 : 5.5, fill: col, stroke: "var(--paper)", "stroke-width": 1.6, class: "dot" }));
      }
      var ttl = el("title", {});
      ttl.textContent = p.ti + " (" + p.rf + ")" + (h && h.ex.length ? " — " + h.ex[0] : "");
      g.appendChild(ttl);
      g.addEventListener("click", function (ev) { ev.stopPropagation(); selectPlace(p.id, false); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); selectPlace(p.id, false); } });
      gPins.appendChild(g);

      var showLbl = isSel || (vis && (zoomedIn || p.mj || !!state.histFilter));
      if (showLbl) {
        var txt = (sc === "iast") ? p.en : tx(p.sa, sc);
        var dy = (p.id === "e12" || p.id === "w11" || (p.q === "north" && p.st >= 11)) ? -14 : (p.y > 860 ? -14 : 20);
        var anchor = "middle";
        if (p.x > 1040) anchor = "end"; else if (p.x < 120) anchor = "start";
        var fs = isSel ? 17 : (p.mj ? 15 : 13.2);
        var tEl = el("text", {
          x: p.x, y: p.y + dy, "text-anchor": anchor,
          "font-size": fs, "font-weight": isSel ? "700" : "600",
          fill: isSel ? col : "var(--ink)", class: "at-lbl", opacity: isSel ? 1 : 0.95
        });
        tEl.textContent = txt;
        gLabels.appendChild(tEl);
      }
    });

    /* Classical Map Exonym Callouts */
    if (state.showHist) {
      HIST_CALLOUTS.forEach(function (c) {
        var p = getPlace(c.id);
        if (!isVisible(p)) return;
        if (!c.hero && !zoomedIn && p.id !== state.sel && !state.histFilter) return;
        var hl = el("text", {
          x: c.x, y: c.y, "text-anchor": c.a,
          "font-size": 12.2, "font-weight": "600",
          fill: "var(--at-hist)", class: "at-lbl-ui at-hist-tag", opacity: 0.96
        });
        hl.textContent = c.t;
        gHistLabels.appendChild(hl);
      });
    }

    var pb = document.getElementById("at-banner");
    if (state.q === "all") {
      pb.textContent = (state.rg === "all" ? "All 4 quarters" : RING_NAMES[Number(state.rg)]) + " · " + visibleCount + " landmarks · Pinch or scroll to zoom · Drag to pan";
    } else {
      pb.textContent = QMETA[state.q].name + " (" + QMETA[state.q].deity + ") — " + QMETA[state.q].leader;
    }
  }

  function renderInspector() {
    if (!PLACES.length) return;
    var sc = curScript();
    var p = getPlace(state.sel);
    var m = QMETA[p.q];
    var list = tourList();
    var idx = -1;
    for (var i = 0; i < list.length; i++) if (list[i].id === p.id) { idx = i; break; }

    document.getElementById("at-in-dot").style.background = m.color;
    document.getElementById("at-in-step").textContent =
      (p.q === "center" ? "Origin · Kiṣkindhā" : m.name + " · Stop " + p.st) +
      (idx >= 0 ? " (" + (idx + 1) + "/" + list.length + ")" : "");

    document.getElementById("at-in-script").textContent = (sc === "iast") ? p.ti : tx(p.sa, sc);
    var enEl = document.getElementById("at-in-en");
    if (sc === "iast") { enEl.textContent = ""; enEl.hidden = true; }
    else { enEl.textContent = p.ti; enEl.hidden = false; }
    document.getElementById("at-in-sub").textContent = p.sub;

    var pills = document.getElementById("at-in-pills");
    pills.innerHTML = "";
    [
      { t: RING_NAMES[p.rg], c: "var(--ink)" },
      { t: CAT_LABELS[p.cat] || p.cat, c: "var(--muted)" },
      { t: "Guardian: " + m.deity, c: m.color }
    ].forEach(function (item) {
      var sp = document.createElement("span");
      sp.className = "at-tag";
      sp.style.color = item.c;
      sp.textContent = item.t;
      pills.appendChild(sp);
    });

    document.getElementById("at-in-exp").textContent = m.leader;
    var sLink = document.getElementById("at-in-sarga");
    sLink.href = ROOT + "vu/4/" + p.sg + "/";
    sLink.textContent = "Sarga " + txDigits("4." + p.sg, sc) + " ↗";

    /* Contemporary Maps & Historical Sources */
    var hBox = document.getElementById("at-in-hist");
    var h = HIST[p.id];
    hBox.innerHTML = "";
    if (h) {
      var hTop = document.createElement("div");
      hTop.className = "at-hist-top";
      var hTitle = document.createElement("span");
      hTitle.className = "at-hist-h";
      hTitle.textContent = (h.kind === "hist") ? "Contemporary Maps & Sources" : "Cosmological Map Parallels";
      var hEra = document.createElement("span");
      hEra.className = "at-hist-era";
      hEra.textContent = h.era;
      hTop.appendChild(hTitle); hTop.appendChild(hEra);
      hBox.appendChild(hTop);

      if (h.ex && h.ex.length) {
        var exRow = document.createElement("div");
        exRow.className = "at-ex-row";
        h.ex.forEach(function (name) {
          var chip = document.createElement("span");
          chip.className = "at-ex-chip";
          chip.textContent = name;
          exRow.appendChild(chip);
        });
        hBox.appendChild(exRow);
      }

      var rList = document.createElement("div");
      rList.className = "at-ref-list";
      h.refs.forEach(function (ref) {
        var item = document.createElement("div");
        var head = document.createElement("div");
        head.className = "at-ref-head";
        var src = document.createElement("strong");
        src.textContent = ref.s;
        head.appendChild(src);
        if (ref.mbh) {
          var lnk = document.createElement("a");
          lnk.href = ROOT + "mbh/ce/" + ref.mbh.k + "/" + ref.mbh.s + "/#v" + ref.mbh.v;
          lnk.className = "at-link";
          lnk.textContent = ref.mbh.l + " ↗";
          head.appendChild(lnk);
        }
        var body = document.createElement("p");
        body.className = "at-ref-body";
        body.textContent = ref.t;
        item.appendChild(head); item.appendChild(body);
        rList.appendChild(item);
      });
      hBox.appendChild(rList);

      if (h.maps && h.maps.length) {
        var mRow = document.createElement("div");
        mRow.className = "at-cmp-row";
        var ml = document.createElement("span");
        ml.textContent = "Compare map:";
        mRow.appendChild(ml);
        h.maps.forEach(function (mid) {
          var am = getAncientMap(mid);
          if (!am) return;
          var mb = document.createElement("button");
          mb.type = "button";
          mb.className = "at-btn";
          mb.style.minHeight = "26px";
          mb.style.fontSize = "0.73rem";
          mb.textContent = am.title.split(" ")[0] + " ▸";
          mb.title = "Compare with " + am.title;
          mb.addEventListener("click", function () { setTab("maps"); });
          mRow.appendChild(mb);
        });
        hBox.appendChild(mRow);
      }
    }

    var dp = document.getElementById("at-in-desc-p");
    var ds = document.getElementById("at-in-desc-s");
    if (sc === "knda") { dp.textContent = p.sk; ds.textContent = p.se; }
    else { dp.textContent = p.se; ds.textContent = p.sk; }

    document.getElementById("at-in-modern").textContent = p.md;
    document.getElementById("at-in-vref").textContent = txDigits(p.rf, sc);

    var vBox = document.getElementById("at-in-verses");
    vBox.innerHTML = "";
    p.vs.forEach(function (v) {
      var card = document.createElement("article");
      card.className = "at-vcard";

      var top = document.createElement("div");
      top.className = "at-vcard-top";
      var ref = document.createElement("span");
      ref.className = "at-vcard-num";
      ref.textContent = "VR " + txDigits(v.r, sc);
      var a = document.createElement("a");
      a.href = ROOT + "vu/4/" + v.s + "/#v" + v.v;
      a.className = "at-link";
      a.textContent = "Read verse ↗";
      top.appendChild(ref); top.appendChild(a);
      card.appendChild(top);

      var sh = document.createElement("div");
      sh.className = "at-shloka";
      sh.textContent = tx(v.i, sc);
      card.appendChild(sh);

      var mn = document.createElement("div");
      mn.className = "at-vmean";
      var p1 = document.createElement("p");
      p1.className = "at-vmean-p";
      p1.textContent = (sc === "knda") ? v.tk : v.te;
      var p2 = document.createElement("p");
      p2.className = "at-vmean-s";
      p2.textContent = (sc === "knda") ? v.te : v.tk;
      mn.appendChild(p1); mn.appendChild(p2);
      card.appendChild(mn);

      vBox.appendChild(card);
    });
  }

  function renderDirectory() {
    if (!PLACES.length) return;
    var sc = curScript();
    var items = filteredDirectory();
    document.getElementById("at-browse-cnt").textContent = String(items.length);
    var box = document.getElementById("at-dir-list");
    box.innerHTML = "";
    if (!items.length) {
      var empty = document.createElement("div");
      empty.className = "at-empty";
      empty.textContent = "No landmarks match this filter. Try clearing the search, spotlight, or ring filter.";
      box.appendChild(empty);
      return;
    }
    var curQ = null;
    items.forEach(function (p) {
      if (p.q !== curQ) {
        curQ = p.q;
        var hdr = document.createElement("div");
        hdr.className = "at-dir-grp";
        var dot = document.createElement("span");
        dot.className = "at-dot";
        dot.style.background = QMETA[p.q].color;
        var sp = document.createElement("span");
        sp.textContent = QMETA[p.q].name + " · " + QMETA[p.q].deity;
        hdr.appendChild(dot); hdr.appendChild(sp);
        box.appendChild(hdr);
      }
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "at-dir-row" + (p.id === state.sel ? " active" : "");
      btn.setAttribute("data-dir-id", p.id);

      var r1 = document.createElement("div");
      r1.className = "at-dir-r1";
      var nm = document.createElement("span");
      nm.className = "at-dir-name";
      nm.textContent = (sc === "iast") ? p.en : (tx(p.sa, sc) + " · " + p.en);
      var rf = document.createElement("span");
      rf.className = "at-dir-ref";
      rf.textContent = txDigits(p.rf.split("·")[0].trim(), sc);
      r1.appendChild(nm); r1.appendChild(rf);

      var r2 = document.createElement("div");
      r2.className = "at-dir-sub";
      var h = HIST[p.id];
      r2.textContent = (h && h.kind === "hist" && h.ex.length) ? (h.ex[0] + " · " + p.sub) : p.sub;

      btn.appendChild(r1); btn.appendChild(r2);
      btn.addEventListener("click", function () {
        selectPlace(p.id, true);
        setTab("inspect");
      });
      box.appendChild(btn);
    });
  }

  function renderAncientMaps() {
    var box = document.getElementById("at-maps-list");
    box.innerHTML = "";
    ANCIENT_MAPS.forEach(function (am) {
      var isAct = (state.histFilter === am.id);
      var card = document.createElement("article");
      card.className = "at-mcard" + (isAct ? " active" : "");

      var top = document.createElement("div");
      top.className = "at-mcard-top";
      var thumb = document.createElement("div");
      thumb.className = "at-mthumb";
      thumb.innerHTML = am.svg;

      var meta = document.createElement("div");
      meta.className = "at-mcard-meta";
      var h3 = document.createElement("div");
      h3.className = "at-mcard-title";
      h3.textContent = am.title;
      var era = document.createElement("div");
      era.className = "at-mcard-era";
      era.textContent = am.era;
      meta.appendChild(h3); meta.appendChild(era);
      top.appendChild(thumb); top.appendChild(meta);
      card.appendChild(top);

      var desc = document.createElement("p");
      desc.textContent = am.desc;
      card.appendChild(desc);

      var par = document.createElement("p");
      par.className = "at-mpar";
      par.textContent = "Overlap: " + am.parallel;
      card.appendChild(par);

      var acts = document.createElement("div");
      acts.className = "at-macts";
      var spotBtn = document.createElement("button");
      spotBtn.type = "button";
      spotBtn.className = "at-mspot" + (isAct ? " active" : "");
      spotBtn.textContent = isAct ? ("Showing " + am.ids.length + " on Map ✓") : ("Highlight " + am.ids.length + " on Map");
      spotBtn.addEventListener("click", function () { setHistFilter(am.id); });
      acts.appendChild(spotBtn);

      am.chips.forEach(function (ch) {
        var cb = document.createElement("button");
        cb.type = "button";
        cb.className = "at-mchip";
        cb.textContent = ch.l;
        cb.addEventListener("click", function () {
          if (state.histFilter && state.histFilter !== am.id) setHistFilter(null);
          if (!state.showHist) {
            state.showHist = true;
            document.getElementById("at-tog-hist").classList.add("on");
          }
          selectPlace(ch.id, true);
          setTab("inspect");
        });
        acts.appendChild(cb);
      });
      card.appendChild(acts);
      box.appendChild(card);
    });
  }

  function setTab(name) {
    state.tab = name;
    var tabs = [
      { k: "inspect", btn: "at-tab-inspect", pane: "at-pane-inspect" },
      { k: "browse",  btn: "at-tab-browse",  pane: "at-pane-browse" },
      { k: "maps",    btn: "at-tab-maps",    pane: "at-pane-maps" }
    ];
    tabs.forEach(function (t) {
      var on = (t.k === name);
      document.getElementById(t.pane).hidden = !on;
      document.getElementById(t.btn).setAttribute("aria-selected", String(on));
    });
  }

  function selectPlace(id, shouldCenter) {
    state.sel = id;
    var p = getPlace(id);
    if (shouldCenter) {
      focusPoint(p, 560);
    } else {
      var vb = state.vb, padX = vb[2] * 0.08, padY = vb[3] * 0.08;
      if (p.x < vb[0] + padX || p.x > vb[0] + vb[2] - padX || p.y < vb[1] + padY || p.y > vb[1] + vb[3] - padY) {
        focusPoint(p, vb[2]);
      }
    }
    updateHash(id);
    drawMap(); renderInspector(); renderDirectory();
  }

  function setQuarter(q) {
    state.q = q;
    document.querySelectorAll("#at-qbar button[data-q]").forEach(function (b) {
      b.classList.toggle("active", b.dataset.q === q);
    });
    var target = (q === "all") ? [0, 0, 1160, 940] : QMETA[q].vb;
    animVB(target, drawMap);
    if (q !== "all") {
      var cur = getPlace(state.sel);
      if (cur.q !== q) {
        if (q === "south") state.sel = "s10";
        else {
          for (var i = 0; i < PLACES.length; i++) if (PLACES[i].q === q && PLACES[i].st === 1) { state.sel = PLACES[i].id; break; }
        }
      }
      updateHash(q);
    }
    drawMap(); renderInspector(); renderDirectory();
  }

  function stepPlace(delta) {
    var list = tourList();
    if (!list.length) return;
    var idx = 0;
    for (var i = 0; i < list.length; i++) if (list[i].id === state.sel) { idx = i; break; }
    selectPlace(list[(idx + delta + list.length) % list.length].id, false);
  }

  /* Controls Wiring */
  document.getElementById("at-qbar").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-q]");
    if (b) setQuarter(b.dataset.q);
  });
  document.querySelectorAll("[data-jumpq]").forEach(function (b) {
    b.addEventListener("click", function () { setQuarter(b.dataset.jumpq); });
  });
  document.getElementById("at-rbar").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-rg]");
    if (!b) return;
    state.rg = b.dataset.rg;
    document.querySelectorAll("#at-rbar button[data-rg]").forEach(function (x) { x.classList.toggle("active", x === b); });
    var list = tourList();
    if (list.length && !list.some(function (p) { return p.id === state.sel; })) state.sel = list[0].id;
    drawMap(); renderInspector(); renderDirectory();
  });

  document.getElementById("at-tab-inspect").onclick = function () { setTab("inspect"); };
  document.getElementById("at-tab-browse").onclick = function () { setTab("browse"); };
  document.getElementById("at-tab-maps").onclick = function () { setTab("maps"); updateHash("maps"); };
  document.getElementById("at-spot-clear").onclick = function () { setHistFilter(null); };

  document.getElementById("at-search").addEventListener("input", function (e) {
    state.query = e.target.value;
    renderDirectory();
  });
  document.getElementById("at-catbar").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-cat]");
    if (!b) return;
    state.cat = b.dataset.cat;
    document.querySelectorAll("#at-catbar button[data-cat]").forEach(function (x) { x.classList.toggle("active", x === b); });
    renderDirectory();
  });

  function wireToggle(id, prop) {
    var btn = document.getElementById(id);
    btn.addEventListener("click", function () {
      state[prop] = !state[prop];
      btn.classList.toggle("on", state[prop]);
      drawMap();
    });
  }
  wireToggle("at-tog-hist", "showHist");
  wireToggle("at-tog-routes", "showRoutes");
  wireToggle("at-tog-rings", "showRings");
  wireToggle("at-tog-solar", "showSolar");
  wireToggle("at-tog-labels", "showAllLabels");

  document.getElementById("at-prev").onclick = function () { stepPlace(-1); };
  document.getElementById("at-next").onclick = function () { stepPlace(1); };
  document.getElementById("at-center").onclick = function () { focusPoint(getPlace(state.sel), 520); };

  document.addEventListener("keydown", function (e) {
    if (document.activeElement && (document.activeElement.tagName === "INPUT" || document.activeElement.tagName === "TEXTAREA")) return;
    if (e.key === "ArrowLeft") stepPlace(-1);
    else if (e.key === "ArrowRight") stepPlace(1);
  });

  /* Live sync with Itihāsa global script, pañcama & theme preferences */
  document.addEventListener("prefs-changed", function () {
    drawMap(); renderInspector(); renderDirectory();
  });

  /* Zoom, Pan & Pinch-to-Zoom (Touch multi-pointer + Trackpad Ctrl+wheel + Safari Gesture) */
  var MAP_W = 1160, MAP_H = 940, MIN_W = 220, redrawTimer = null;
  function clampX(x, w) { return Math.max(-90, Math.min(MAP_W - w + 90, x)); }
  function clampY(y, h) { return Math.max(-70, Math.min(MAP_H - h + 70, y)); }
  function viewRect(vb) {
    var r = svg.getBoundingClientRect();
    var k = Math.min(r.width / vb[2], r.height / vb[3]) || 1;
    var rw = vb[2] * k, rh = vb[3] * k;
    return { left: r.left + (r.width - rw) / 2, top: r.top + (r.height - rh) / 2, width: rw, height: rh, scale: k };
  }
  function scheduleRedraw() {
    clearTimeout(redrawTimer);
    redrawTimer = setTimeout(drawMap, 110);
  }
  function zoomAt(factor, clientX, clientY, animate) {
    var vb = state.vb, nw = Math.max(MIN_W, Math.min(MAP_W, vb[2] * factor)), nh = nw * (MAP_H / MAP_W);
    var vr = viewRect(vb);
    var u = (clientX !== undefined) ? (clientX - vr.left) / vr.width : 0.5;
    var v = (clientY !== undefined) ? (clientY - vr.top) / vr.height : 0.5;
    var wx = vb[0] + u * vb[2], wy = vb[1] + v * vb[3];
    var target = [clampX(wx - u * nw, nw), clampY(wy - v * nh, nh), nw, nh];
    if (animate) animVB(target, drawMap);
    else setVB(target);
  }
  document.getElementById("at-zin").onclick = function () { zoomAt(0.72, undefined, undefined, true); };
  document.getElementById("at-zout").onclick = function () { zoomAt(1.38, undefined, undefined, true); };
  document.getElementById("at-zfit").onclick = function () {
    animVB(state.q === "all" ? [0, 0, MAP_W, MAP_H] : QMETA[state.q].vb, drawMap);
  };

  var ptrs = new Map(), drag = null, pinch = null, suppressClick = false;
  function startPinch() {
    var arr = Array.from(ptrs.values());
    if (arr.length < 2) return;
    if (state.anim) { cancelAnimationFrame(state.anim); state.anim = null; }
    var a = arr[0], b = arr[1];
    var d0 = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    var vr = viewRect(state.vb);
    var u0 = (mx - vr.left) / vr.width, v0 = (my - vr.top) / vr.height;
    pinch = { d0: d0, vb0: state.vb.slice(), wx: state.vb[0] + u0 * state.vb[2], wy: state.vb[1] + v0 * state.vb[3] };
    drag = null;
    suppressClick = true;
  }
  svg.addEventListener("pointerdown", function (e) {
    if (e.button > 0) return;
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size === 1) {
      drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, vb0: state.vb.slice(), moved: false, captured: false };
    } else if (ptrs.size === 2) {
      ptrs.forEach(function (_, pid) { try { svg.setPointerCapture(pid); } catch (_) {} });
      startPinch();
    }
  });
  svg.addEventListener("pointermove", function (e) {
    if (!ptrs.has(e.pointerId)) return;
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size >= 2 && pinch) {
      var arr = Array.from(ptrs.values());
      var a = arr[0], b = arr[1];
      var dist = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      var nw = Math.max(MIN_W, Math.min(MAP_W, pinch.vb0[2] * (pinch.d0 / dist)));
      var nh = nw * (MAP_H / MAP_W);
      var vr = viewRect(pinch.vb0);
      var u1 = (mx - vr.left) / vr.width, v1 = (my - vr.top) / vr.height;
      setVB([clampX(pinch.wx - u1 * nw, nw), clampY(pinch.wy - v1 * nh, nh), nw, nh]);
      return;
    }
    if (drag && drag.id === e.pointerId) {
      var dxPx = e.clientX - drag.x0, dyPx = e.clientY - drag.y0;
      if (!drag.moved && Math.hypot(dxPx, dyPx) > 5) {
        drag.moved = true;
        suppressClick = true;
        if (state.anim) { cancelAnimationFrame(state.anim); state.anim = null; }
        if (!drag.captured) { try { svg.setPointerCapture(e.pointerId); drag.captured = true; } catch (_) {} }
      }
      if (drag.moved) {
        var vr2 = viewRect(drag.vb0);
        setVB([clampX(drag.vb0[0] - dxPx / vr2.scale, drag.vb0[2]), clampY(drag.vb0[1] - dyPx / vr2.scale, drag.vb0[3]), drag.vb0[2], drag.vb0[3]]);
      }
    }
  });
  function endPointer(e) {
    if (!ptrs.has(e.pointerId)) return;
    ptrs.delete(e.pointerId);
    var hadMove = !!pinch || (drag && drag.moved);
    if (ptrs.size < 2) pinch = null;
    if (ptrs.size === 1) {
      var rem = ptrs.entries().next().value;
      drag = { id: rem[0], x0: rem[1].x, y0: rem[1].y, vb0: state.vb.slice(), moved: true, captured: true };
    } else if (ptrs.size === 0) {
      drag = null;
      if (hadMove) { drawMap(); setTimeout(function () { suppressClick = false; }, 60); }
      else suppressClick = false;
    }
  }
  svg.addEventListener("pointerup", endPointer);
  svg.addEventListener("pointercancel", endPointer);
  svg.addEventListener("click", function (e) { if (suppressClick) { e.stopPropagation(); e.preventDefault(); } }, true);

  svg.addEventListener("wheel", function (e) {
    e.preventDefault();
    if (state.anim) { cancelAnimationFrame(state.anim); state.anim = null; }
    var d = e.deltaY;
    if (e.deltaMode === 1) d *= 24; else if (e.deltaMode === 2) d *= 300;
    var sens = e.ctrlKey ? 0.011 : 0.0022;
    zoomAt(Math.exp(Math.max(-180, Math.min(180, d)) * sens), e.clientX, e.clientY, false);
    scheduleRedraw();
  }, { passive: false });

  var gest = null;
  svg.addEventListener("gesturestart", function (e) {
    e.preventDefault();
    if (state.anim) { cancelAnimationFrame(state.anim); state.anim = null; }
    var vr = viewRect(state.vb);
    var u = (e.clientX - vr.left) / vr.width, v = (e.clientY - vr.top) / vr.height;
    gest = { vb0: state.vb.slice(), wx: state.vb[0] + u * state.vb[2], wy: state.vb[1] + v * state.vb[3], u: u, v: v };
  }, { passive: false });
  svg.addEventListener("gesturechange", function (e) {
    e.preventDefault();
    if (!gest || !e.scale) return;
    var nw = Math.max(MIN_W, Math.min(MAP_W, gest.vb0[2] / e.scale)), nh = nw * (MAP_H / MAP_W);
    setVB([clampX(gest.wx - gest.u * nw, nw), clampY(gest.wy - gest.v * nh, nh), nw, nh]);
    scheduleRedraw();
  }, { passive: false });
  svg.addEventListener("gestureend", function (e) { e.preventDefault(); gest = null; drawMap(); }, { passive: false });

  svg.addEventListener("dblclick", function (e) {
    if (e.target.closest(".at-pin")) return;
    if (state.vb[2] <= MIN_W * 1.15) animVB(state.q === "all" ? [0, 0, MAP_W, MAP_H] : QMETA[state.q].vb, drawMap);
    else zoomAt(0.62, e.clientX, e.clientY, true);
  });

  function applyHash() {
    var h = (location.hash || "").replace(/^#/, "");
    if (!h) return;
    if (h === "maps") { setTab("maps"); return; }
    if (h.indexOf("map:") === 0) {
      var mid = h.slice(4);
      if (getAncientMap(mid)) { setTab("maps"); setHistFilter(mid); }
      return;
    }
    if (h === "east" || h === "south" || h === "west" || h === "north") {
      setQuarter(h);
      return;
    }
    for (var i = 0; i < PLACES.length; i++) {
      if (PLACES[i].id === h) { selectPlace(h, true); setTab("inspect"); return; }
    }
  }

  /* Fetch compact offline-cached atlas JSON and initialize */
  fetch(DATA_URL)
    .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(function (data) {
      PLACES = data.places || [];
      HIST = data.hist || {};
      ANCIENT_MAPS = data.ancient_maps || [];
      HIST_CALLOUTS = data.callouts || [];
      PLACES.forEach(function (p) {
        var knda = tx(p.sa, "knda"), deva = tx(p.sa, "deva");
        var h = HIST[p.id];
        var hTxt = h ? (h.era + " " + h.ex.join(" ") + " " + h.refs.map(function (r) { return r.s + " " + r.t; }).join(" ")) : "";
        p._search = (p.en + " " + p.sa + " " + p.ti + " " + p.sub + " " + p.se + " " + p.sk + " " + p.md + " " + p.rf + " " + knda + " " + deva + " " + hTxt).toLowerCase();
      });
      drawMap();
      renderInspector();
      renderDirectory();
      renderAncientMaps();
      applyHash();
    })
    .catch(function (err) {
      document.getElementById("at-banner").textContent = "Could not load atlas data (" + err.message + ").";
    });
})();
