/* Pariśiṣṭa: Sugrīva's World & Contemporary Ancient Maps
   Individually browsable 7-map atlas + side-by-side visual comparison with synchronized highlighting.
   Syncs live with Itihāsa's global script, pañcama (savarna), and light/dark/system theme settings. */
(function () {
  "use strict";
  var app = document.getElementById("atlas-app");
  if (!app) return;

  var DATA_URL = app.dataset.src;
  var ROOT = app.dataset.root || "../../";
  var T = window.Translit;
  var NS = "http://www.w3.org/2000/svg";
  var MAP_W = 1160, MAP_H = 940, MIN_W = 220;

  var CONS = "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL";
  var VOWELS = "aAiIuUfFxXeEoO";
  var CONS_RE = new RegExp("([" + CONS + "]) +(?=[" + CONS + VOWELS + "])", "g");
  var FINAL_M_RE = new RegExp("m +(?=[" + CONS + "])", "g");

  function curScript() {
    var s = document.documentElement.dataset.script || "knda";
    return (s === "deva" || s === "iast" || s === "knda") ? s : "knda";
  }
  function isSavarna() { return document.documentElement.dataset.savarna === "1"; }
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
  function el(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  var QMETA = {
    center: { color: "var(--w-fill)", name: "Center · Kiṣkindhā", deity: "Sugrīva", leader: "Sugrīva dispatches 4 armies (1-month limit)", sarga: 46, vb: [0, 0, MAP_W, MAP_H] },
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
  var ANC_KIND_LABELS = {
    center: "Key Axis / Hub", city: "Kingdom / Port", edict: "Royal Edict",
    mountain: "Mountain / Range", river: "River / Delta", island: "Island",
    region: "Ethnographic / Realm", limit: "World Boundary", shift: "Shifted Position vs. Sugrīva"
  };

  var PLACES = [], HIST = {}, ANCIENT_MAPS = [], HIST_CALLOUTS = [];
  var state = {
    activeMap: "sugriva",     /* 'sugriva' or one of the 6 ancient map ids */
    compareMode: false,
    compareMap: "ptolemy",    /* ancient map id shown on right in compare mode */
    q: "all", rg: "all", cat: "all", query: "",
    sel: "s10",               /* selected Sugrīva landmark id */
    ancSel: {},               /* selected node id per ancient map */
    tab: "inspect",
    showHist: true, histFilter: null,
    showRoutes: true, showRings: true, showSolar: true, showAllLabels: false
  };

  function getPlace(id) {
    for (var i = 0; i < PLACES.length; i++) if (PLACES[i].id === id) return PLACES[i];
    return PLACES[0];
  }
  function getAncientMap(id) {
    for (var i = 0; i < ANCIENT_MAPS.length; i++) if (ANCIENT_MAPS[i].id === id) return ANCIENT_MAPS[i];
    return null;
  }
  function getAncientNode(am, nid) {
    if (!am || !am.nodes || !am.nodes.length) return null;
    for (var i = 0; i < am.nodes.length; i++) if (am.nodes[i].id === nid) return am.nodes[i];
    return am.nodes[0];
  }
  function activeAncNode(mapId) {
    var am = getAncientMap(mapId);
    if (!am) return null;
    return getAncientNode(am, state.ancSel[mapId] || (am.nodes[0] && am.nodes[0].id));
  }
  function findMatchingNodes(am, sugId) {
    if (!am || !am.nodes) return [];
    return am.nodes.filter(function (n) { return n.sugriva_ids && n.sugriva_ids.indexOf(sugId) >= 0; });
  }

  /* =========================================================================
     Reusable Pinch-to-Zoom + Pan + Wheel + Safari Gesture SVG Viewport
     ========================================================================= */
  function createViewport(svgEl, onRedraw) {
    var vp = { vb: [0, 0, MAP_W, MAP_H], anim: null, redrawTimer: null };
    function clampX(x, w) { return Math.max(-90, Math.min(MAP_W - w + 90, x)); }
    function clampY(y, h) { return Math.max(-70, Math.min(MAP_H - h + 70, y)); }
    function viewRect(vb) {
      var r = svgEl.getBoundingClientRect();
      var k = Math.min(r.width / vb[2], r.height / vb[3]) || 1;
      var rw = vb[2] * k, rh = vb[3] * k;
      return { left: r.left + (r.width - rw) / 2, top: r.top + (r.height - rh) / 2, width: rw, height: rh, scale: k };
    }
    function setVB(vb) {
      vp.vb = vb.slice();
      svgEl.setAttribute("viewBox", vb.map(function (n) { return n.toFixed(1); }).join(" "));
    }
    function animVB(target, onDone) {
      if (vp.anim) cancelAnimationFrame(vp.anim);
      var start = vp.vb.slice(), t0 = performance.now(), dur = 280;
      function step(now) {
        var u = Math.min(1, (now - t0) / dur), ease = 1 - Math.pow(1 - u, 3);
        setVB(start.map(function (s, i) { return s + (target[i] - s) * ease; }));
        if (u < 1) vp.anim = requestAnimationFrame(step);
        else { vp.anim = null; if (onDone) onDone(); }
      }
      vp.anim = requestAnimationFrame(step);
    }
    function scheduleRedraw() {
      clearTimeout(vp.redrawTimer);
      vp.redrawTimer = setTimeout(onRedraw, 110);
    }
    function zoomAt(factor, clientX, clientY, animate) {
      var vb = vp.vb, nw = Math.max(MIN_W, Math.min(MAP_W, vb[2] * factor)), nh = nw * (MAP_H / MAP_W);
      var vr = viewRect(vb);
      var u = (clientX !== undefined) ? (clientX - vr.left) / vr.width : 0.5;
      var v = (clientY !== undefined) ? (clientY - vr.top) / vr.height : 0.5;
      var wx = vb[0] + u * vb[2], wy = vb[1] + v * vb[3];
      var target = [clampX(wx - u * nw, nw), clampY(wy - v * nh, nh), nw, nh];
      if (animate) animVB(target, onRedraw);
      else setVB(target);
    }
    function focusPoint(pt, zoomW) {
      var w = zoomW || Math.min(vp.vb[2], 560), h = w * (MAP_H / MAP_W);
      var nx = Math.max(-40, Math.min(MAP_W - w + 40, pt.x - w / 2));
      var ny = Math.max(-30, Math.min(MAP_H - h + 30, pt.y - h / 2));
      animVB([nx, ny, w, h], onRedraw);
    }
    function ensureVisible(pt) {
      var vb = vp.vb, padX = vb[2] * 0.08, padY = vb[3] * 0.08;
      if (pt.x < vb[0] + padX || pt.x > vb[0] + vb[2] - padX || pt.y < vb[1] + padY || pt.y > vb[1] + vb[3] - padY) {
        focusPoint(pt, vb[2]);
      }
    }

    var ptrs = new Map(), drag = null, pinch = null, suppressClick = false;
    function startPinch() {
      var arr = Array.from(ptrs.values());
      if (arr.length < 2) return;
      if (vp.anim) { cancelAnimationFrame(vp.anim); vp.anim = null; }
      var a = arr[0], b = arr[1];
      var d0 = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      var vr = viewRect(vp.vb);
      var u0 = (mx - vr.left) / vr.width, v0 = (my - vr.top) / vr.height;
      pinch = { d0: d0, vb0: vp.vb.slice(), wx: vp.vb[0] + u0 * vp.vb[2], wy: vp.vb[1] + v0 * vp.vb[3] };
      drag = null;
      suppressClick = true;
    }
    svgEl.addEventListener("pointerdown", function (e) {
      if (e.button > 0) return;
      ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (ptrs.size === 1) {
        drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, vb0: vp.vb.slice(), moved: false, captured: false };
      } else if (ptrs.size === 2) {
        ptrs.forEach(function (_, pid) { try { svgEl.setPointerCapture(pid); } catch (_) {} });
        startPinch();
      }
    });
    svgEl.addEventListener("pointermove", function (e) {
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
          if (vp.anim) { cancelAnimationFrame(vp.anim); vp.anim = null; }
          if (!drag.captured) { try { svgEl.setPointerCapture(e.pointerId); drag.captured = true; } catch (_) {} }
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
        drag = { id: rem[0], x0: rem[1].x, y0: rem[1].y, vb0: vp.vb.slice(), moved: true, captured: true };
      } else if (ptrs.size === 0) {
        drag = null;
        if (hadMove) { onRedraw(); setTimeout(function () { suppressClick = false; }, 60); }
        else suppressClick = false;
      }
    }
    svgEl.addEventListener("pointerup", endPointer);
    svgEl.addEventListener("pointercancel", endPointer);
    svgEl.addEventListener("click", function (e) { if (suppressClick) { e.stopPropagation(); e.preventDefault(); } }, true);

    svgEl.addEventListener("wheel", function (e) {
      e.preventDefault();
      if (vp.anim) { cancelAnimationFrame(vp.anim); vp.anim = null; }
      var d = e.deltaY;
      if (e.deltaMode === 1) d *= 24; else if (e.deltaMode === 2) d *= 300;
      var sens = e.ctrlKey ? 0.011 : 0.0022;
      zoomAt(Math.exp(Math.max(-180, Math.min(180, d)) * sens), e.clientX, e.clientY, false);
      scheduleRedraw();
    }, { passive: false });

    var gest = null;
    svgEl.addEventListener("gesturestart", function (e) {
      e.preventDefault();
      if (vp.anim) { cancelAnimationFrame(vp.anim); vp.anim = null; }
      var vr = viewRect(vp.vb);
      var u = (e.clientX - vr.left) / vr.width, v = (e.clientY - vr.top) / vr.height;
      gest = { vb0: vp.vb.slice(), wx: vp.vb[0] + u * vp.vb[2], wy: vp.vb[1] + v * vp.vb[3], u: u, v: v };
    }, { passive: false });
    svgEl.addEventListener("gesturechange", function (e) {
      e.preventDefault();
      if (!gest || !e.scale) return;
      var nw = Math.max(MIN_W, Math.min(MAP_W, gest.vb0[2] / e.scale)), nh = nw * (MAP_H / MAP_W);
      setVB([clampX(gest.wx - gest.u * nw, nw), clampY(gest.wy - gest.v * nh, nh), nw, nh]);
      scheduleRedraw();
    }, { passive: false });
    svgEl.addEventListener("gestureend", function (e) { e.preventDefault(); gest = null; onRedraw(); }, { passive: false });

    svgEl.addEventListener("dblclick", function (e) {
      if (e.target.closest(".at-pin")) return;
      if (vp.vb[2] <= MIN_W * 1.15) animVB([0, 0, MAP_W, MAP_H], onRedraw);
      else zoomAt(0.62, e.clientX, e.clientY, true);
    });

    vp.setVB = setVB;
    vp.animVB = animVB;
    vp.zoomAt = zoomAt;
    vp.focusPoint = focusPoint;
    vp.ensureVisible = ensureVisible;
    return vp;
  }

  /* =========================================================================
     Bespoke SVG Cartographic Base Layers for Each of the 6 Ancient Maps
     ========================================================================= */
  function renderAncientBase(mapId, g) {
    g.innerHTML = "";
    if (mapId === "babylon") {
      /* Sippar Clay Tablet (BM 92687): 8 outer triangular nagû + Bitter River Marratu + inner disk + Euphrates + Babylon bar */
      for (var i = 0; i < 8; i++) {
        var ang = -Math.PI / 2 + i * (Math.PI / 4);
        var a1 = ang - 0.19, a2 = ang + 0.19;
        var rIn = 334, rOut = (i % 2 === 0) ? 430 : 412;
        var p1 = (580 + Math.cos(a1) * rIn).toFixed(1) + "," + (470 + Math.sin(a1) * rIn).toFixed(1);
        var p2 = (580 + Math.cos(ang) * rOut).toFixed(1) + "," + (470 + Math.sin(ang) * rOut).toFixed(1);
        var p3 = (580 + Math.cos(a2) * rIn).toFixed(1) + "," + (470 + Math.sin(a2) * rIn).toFixed(1);
        g.appendChild(el("polygon", {
          points: p1 + " " + p2 + " " + p3,
          fill: "color-mix(in srgb, var(--at-hist) 16%, var(--card))",
          stroke: "var(--at-hist)", "stroke-width": 1.5, "stroke-opacity": 0.65
        }));
      }
      /* Outer Bitter River (Marratu) ring */
      g.appendChild(el("circle", { cx: 580, cy: 470, r: 336, fill: "color-mix(in srgb, var(--at-west) 18%, var(--paper))", stroke: "var(--at-west)", "stroke-width": 2, "stroke-opacity": 0.65 }));
      g.appendChild(el("circle", { cx: 580, cy: 470, r: 298, fill: "none", stroke: "var(--at-west)", "stroke-width": 1.2, "stroke-dasharray": "6 6", opacity: 0.45 }));
      /* Inner Habitable Earth Disk */
      g.appendChild(el("circle", { cx: 580, cy: 470, r: 256, fill: "color-mix(in srgb, var(--at-east) 18%, var(--card))", stroke: "var(--at-east)", "stroke-width": 2, "stroke-opacity": 0.72 }));
      /* Northern Mountain Arc */
      g.appendChild(el("path", { d: "M 464 314 Q 580 248 696 314 Q 580 284 464 314 Z", fill: "color-mix(in srgb, var(--at-north) 22%, var(--card))", stroke: "var(--at-north)", "stroke-width": 1.5 }));
      /* Euphrates vertical ribbon through Babylon */
      g.appendChild(el("path", { d: "M 572 296 Q 554 388 552 466 Q 546 560 564 626", fill: "none", stroke: "var(--at-west)", "stroke-width": 12, opacity: 0.35, "stroke-linecap": "round" }));
      g.appendChild(el("path", { d: "M 572 296 Q 554 388 552 466 Q 546 560 564 626", fill: "none", stroke: "var(--at-west)", "stroke-width": 2, opacity: 0.75 }));
      /* Iconic Rectangular Babylon Bar */
      g.appendChild(el("rect", { x: 506, y: 424, width: 148, height: 28, rx: 4, fill: "color-mix(in srgb, var(--w-fill) 22%, var(--card))", stroke: "var(--w-fill)", "stroke-width": 1.8 }));
      /* Southern Swamp Channel (Apparu) */
      g.appendChild(el("rect", { x: 478, y: 616, width: 226, height: 22, rx: 11, fill: "color-mix(in srgb, var(--at-west) 24%, var(--card))", stroke: "var(--at-west)", "stroke-width": 1.3 }));
      /* Decorative tablet labels */
      [
        { x: 580, y: 38, t: "BABYLONIAN IMAGO MUNDI · ~600 BCE (SIPPAR CLAY TABLET)", c: "var(--at-hist)", sz: 14 },
        { x: 320, y: 380, t: "BITTER RIVER (MARRATU)", c: "var(--at-west)", sz: 12.5 },
        { x: 840, y: 380, t: "ENCIRCLING COSMIC SEA", c: "var(--at-west)", sz: 12.5 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.85 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    } else if (mapId === "asoka") {
      /* Mauryan Empire footprint + Afghan NW + Independent Southern Neighbors */
      g.appendChild(el("path", {
        d: "M 188 228 Q 254 156 382 146 Q 528 158 688 238 Q 814 274 888 338 Q 856 426 780 518 Q 716 614 666 720 Q 618 812 562 856 Q 518 846 472 786 Q 426 708 402 588 Q 378 518 332 486 Q 288 450 320 390 Q 344 338 258 292 Z",
        fill: "color-mix(in srgb, var(--at-east) 16%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.8, "stroke-opacity": 0.65
      }));
      /* Mauryan Empire northern/central shaded interior down to Karnataka frontier */
      g.appendChild(el("path", {
        d: "M 188 228 Q 254 156 382 146 Q 528 158 688 238 Q 814 274 888 338 Q 856 426 780 518 Q 716 614 676 702 Q 560 718 424 702 Q 402 624 402 588 Q 378 518 332 486 Q 288 450 320 390 Q 344 338 258 292 Z",
        fill: "color-mix(in srgb, var(--w-b) 15%, transparent)", stroke: "none"
      }));
      /* Southern Frontier Dashed Line (Mauryan boundary ~258 BCE) */
      g.appendChild(el("path", { d: "M 408 712 Q 550 732 694 706", fill: "none", stroke: "var(--at-south)", "stroke-width": 2.2, "stroke-dasharray": "7 5", opacity: 0.85 }));
      /* Sri Lanka / Tambapaṇṇi */
      g.appendChild(el("ellipse", { cx: 642, cy: 858, rx: 32, ry: 22, fill: "color-mix(in srgb, var(--at-south) 22%, var(--card))", stroke: "var(--at-south)", "stroke-width": 1.6 }));
      /* Himalayan arc & Great Rivers */
      g.appendChild(el("path", { d: "M 380 156 Q 560 176 780 264", fill: "none", stroke: "var(--at-north)", "stroke-width": 3, opacity: 0.65 }));
      g.appendChild(el("path", { d: "M 518 222 Q 640 296 818 378 M 404 196 Q 360 288 326 392", fill: "none", stroke: "var(--at-west)", "stroke-width": 1.6, opacity: 0.5 }));
      [
        { x: 580, y: 40, t: "MAURYAN EMPIRE: AŚOKA’S EDICTS & ARTHAŚĀSTRA · ~300–250 BCE", c: "var(--w-on-t)", sz: 14 },
        { x: 556, y: 318, t: "MAURYAN IMPERIAL REALM", c: "var(--muted)", sz: 13 },
        { x: 834, y: 716, t: "← Southern Border (RE II & XIII Independent Realms)", c: "var(--at-south)", sz: 12.2 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.88 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    } else if (mapId === "eratosthenes") {
      /* Hellenistic Cartesian Grid + Diaphragma + Rhomboid Indikē */
      [140, 260, 376, 510, 640, 770].forEach(function (y) {
        g.appendChild(el("line", { x1: 60, y1: y, x2: 1100, y2: y, stroke: "var(--rule)", "stroke-width": (y === 376) ? 1.8 : 0.9, "stroke-dasharray": (y === 376) ? "none" : "4 5", opacity: (y === 376) ? 0.85 : 0.6 }));
      });
      [102, 274, 430, 584, 736, 890, 1040].forEach(function (x) {
        g.appendChild(el("line", { x1: x, y1: 80, x2: x, y2: 860, stroke: "var(--rule)", "stroke-width": (x === 274) ? 1.5 : 0.9, "stroke-dasharray": "4 5", opacity: 0.6 }));
      });
      /* Northern Scythian Ocean & Outer Frame */
      g.appendChild(el("ellipse", { cx: 580, cy: 470, rx: 526, ry: 400, fill: "color-mix(in srgb, var(--at-west) 8%, transparent)", stroke: "var(--at-west)", "stroke-width": 1.4, "stroke-dasharray": "6 5", opacity: 0.65 }));
      /* Western Eurasia / Mediterranean / Persia block */
      g.appendChild(el("path", {
        d: "M 92 330 Q 250 220 560 220 L 660 320 L 584 470 Q 430 464 290 450 Q 170 426 92 376 Z",
        fill: "color-mix(in srgb, var(--at-west) 14%, var(--card))", stroke: "var(--at-west)", "stroke-width": 1.4, "stroke-opacity": 0.55
      }));
      /* Iconic Eratosthenes Rhomboid Indikē */
      g.appendChild(el("polygon", {
        points: "584,344 892,318 936,522 722,684 584,516",
        fill: "color-mix(in srgb, var(--at-east) 20%, var(--card))", stroke: "var(--at-east)", "stroke-width": 2, "stroke-opacity": 0.78
      }));
      /* Imaus / Taurus wall */
      g.appendChild(el("path", { d: "M 380 356 Q 570 330 894 316", fill: "none", stroke: "var(--at-north)", "stroke-width": 3.4, opacity: 0.72 }));
      /* Huge Elongated Taprobane */
      g.appendChild(el("ellipse", { cx: 776, cy: 756, rx: 66, ry: 24, fill: "color-mix(in srgb, var(--at-south) 22%, var(--card))", stroke: "var(--at-south)", "stroke-width": 1.8 }));
      [
        { x: 580, y: 40, t: "ERATOSTHENES’ GRIDDED OIKOUMENE & MEGASTHENES’ INDIKĒ · ~300–200 BCE", c: "var(--at-west)", sz: 13.5 },
        { x: 758, y: 520, t: "RHOMBOID INDIKĒ", c: "var(--at-east)", sz: 13 },
        { x: 420, y: 744, t: "ERYTHRAEAN SEA (INDIAN OCEAN)", c: "var(--at-west)", sz: 12.5 },
        { x: 580, y: 892, t: "IMPASSABLE TORRID ZONE LIMIT", c: "var(--at-south)", sz: 12 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.85 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    } else if (mapId === "mbh") {
      /* Mahābhārata Jambūkhaṇḍa Four-Petal Lotus Centered on Golden Mount Meru */
      g.appendChild(el("ellipse", { cx: 580, cy: 470, rx: 520, ry: 424, fill: "color-mix(in srgb, var(--at-west) 10%, transparent)", stroke: "var(--at-west)", "stroke-width": 1.6, "stroke-dasharray": "7 5" }));
      g.appendChild(el("circle", { cx: 580, cy: 470, r: 374, fill: "color-mix(in srgb, var(--card) 92%, var(--w-b) 8%)", stroke: "var(--rule)", "stroke-width": 1.8 }));
      /* 4 Cardinal Petals radiating from Meru (580, 442) */
      /* North Petal: Uttarakuru */
      g.appendChild(el("ellipse", { cx: 580, cy: 230, rx: 146, ry: 136, fill: "color-mix(in srgb, var(--at-north) 18%, var(--card))", stroke: "var(--at-north)", "stroke-width": 1.6, "stroke-opacity": 0.65 }));
      /* South Petal: Bhāratavarṣa */
      g.appendChild(el("ellipse", { cx: 580, cy: 676, rx: 184, ry: 150, fill: "color-mix(in srgb, var(--at-east) 20%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.8, "stroke-opacity": 0.72 }));
      /* West Petal: Ketumāla */
      g.appendChild(el("ellipse", { cx: 344, cy: 442, rx: 136, ry: 88, fill: "color-mix(in srgb, var(--at-west) 14%, var(--card))", stroke: "var(--at-west)", "stroke-width": 1.4, "stroke-opacity": 0.55 }));
      /* East Petal: Bhadrāśva */
      g.appendChild(el("ellipse", { cx: 816, cy: 442, rx: 136, ry: 88, fill: "color-mix(in srgb, var(--at-east) 12%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.4, "stroke-opacity": 0.55 }));
      /* Central Ilāvṛta & Golden Meru Sunburst */
      g.appendChild(el("circle", { cx: 580, cy: 442, r: 66, fill: "color-mix(in srgb, var(--at-hist) 16%, var(--card))", stroke: "var(--at-hist)", "stroke-width": 1.8, "stroke-dasharray": "4 3" }));
      /* Transverse Mountain Ranges (Nīla / Himavat) */
      g.appendChild(el("path", { d: "M 420 356 Q 580 342 740 356", fill: "none", stroke: "var(--at-north)", "stroke-width": 2.4, opacity: 0.65 }));
      g.appendChild(el("path", { d: "M 412 560 Q 580 546 748 560", fill: "none", stroke: "var(--at-north)", "stroke-width": 3, opacity: 0.75 }));
      /* Visual Shift Indicator Arcs comparing against Sugrīva's archaic West placements */
      g.appendChild(el("path", { d: "M 226 442 Q 400 370 558 438", fill: "none", stroke: "var(--at-hist)", "stroke-width": 1.8, "stroke-dasharray": "4 4", opacity: 0.72 }));
      g.appendChild(el("path", { d: "M 244 530 Q 540 490 822 558", fill: "none", stroke: "var(--at-hist)", "stroke-width": 1.6, "stroke-dasharray": "4 4", opacity: 0.62 }));
      /* Tāmradvīpa */
      g.appendChild(el("ellipse", { cx: 580, cy: 806, rx: 28, ry: 16, fill: "color-mix(in srgb, var(--at-south) 22%, var(--card))", stroke: "var(--at-south)", "stroke-width": 1.5 }));
      [
        { x: 580, y: 34, t: "MAHĀBHĀRATA JAMBŪKHAṆḌA & DIGVIJAYA (MBH 2.23–28, 2.48, 6.7–10)", c: "var(--at-hist)", sz: 13.5 },
        { x: 312, y: 446, t: "Ketumāla", c: "var(--at-west)", sz: 12.5 },
        { x: 780, y: 446, t: "Bhadrāśva", c: "var(--at-east)", sz: 12.5 },
        { x: 404, y: 392, t: "Meru shifted: West → Center ⇄", c: "var(--at-hist)", sz: 11.8 },
        { x: 980, y: 310, t: "Lavaṇa & Kṣīroda Oceans", c: "var(--at-west)", sz: 12 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.86 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    } else if (mapId === "periplus") {
      /* Indian Ocean Sailing Chart: Red Sea → Arabia → Indus → Malabar → Sri Lanka → Ganges → Chryse */
      g.appendChild(el("rect", { x: 24, y: 66, width: 1112, height: 836, rx: 18, fill: "color-mix(in srgb, var(--at-west) 9%, var(--paper))", stroke: "var(--rule)", "stroke-width": 1.4 }));
      /* Egypt / Red Sea / Arabia Coast */
      g.appendChild(el("path", { d: "M 24 66 L 352 66 L 348 258 Q 272 288 232 344 Q 186 382 146 322 Q 112 246 84 294 L 24 416 Z", fill: "color-mix(in srgb, var(--at-east) 13%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.4, "stroke-opacity": 0.55 }));
      /* Indian Subcontinent & Bay of Bengal / Burma Coast */
      g.appendChild(el("path", { d: "M 348 66 L 1136 66 L 1136 476 Q 1034 452 968 488 Q 912 414 854 368 Q 814 398 760 456 Q 704 560 658 646 Q 604 716 534 748 Q 486 700 462 612 Q 434 504 418 416 Q 382 372 346 306 Z", fill: "color-mix(in srgb, var(--at-east) 18%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.8, "stroke-opacity": 0.7 }));
      /* Palaesimundu / Taprobane */
      g.appendChild(el("ellipse", { cx: 628, cy: 822, rx: 36, ry: 24, fill: "color-mix(in srgb, var(--at-south) 22%, var(--card))", stroke: "var(--at-south)", "stroke-width": 1.7 }));
      /* Chryse & Argyre Islands */
      g.appendChild(el("path", { d: "M 950 554 Q 988 538 1026 572 Q 1002 606 958 586 Z", fill: "color-mix(in srgb, var(--at-east) 24%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.6 }));
      g.appendChild(el("ellipse", { cx: 1054, cy: 618, rx: 24, ry: 14, fill: "color-mix(in srgb, var(--at-hist) 18%, var(--card))", stroke: "var(--at-hist)", "stroke-width": 1.3 }));
      [
        { x: 580, y: 40, t: "PERIPLUS OF THE ERYTHRAEAN SEA & PLINY · ~50–77 CE (MONSOON TRADE CHART)", c: "var(--at-hist)", sz: 13.5 },
        { x: 256, y: 694, t: "ERYTHRAEAN SEA (ARABIAN SEA)", c: "var(--at-west)", sz: 13 },
        { x: 836, y: 742, t: "BAY OF BENGAL · SEA OF CHRYSE", c: "var(--at-west)", sz: 12.5 },
        { x: 572, y: 318, t: "DACHINABADES (DECCAN)", c: "var(--muted)", sz: 12.5 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.85 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    } else if (mapId === "ptolemy") {
      /* Conic Projection Graticule (Ptolemy Books 6–7) + Tabula Peutingeriana Scroll Overlay */
      /* Latitude curves: 45°N, 30°N, 15°N, 0° Equator */
      [
        { y: 158, q: 120, lbl: "45°N" },
        { y: 342, q: 292, lbl: "30°N" },
        { y: 540, q: 486, lbl: "15°N" },
        { y: 744, q: 690, lbl: "0° Equator" }
      ].forEach(function (lat) {
        g.appendChild(el("path", { d: "M 54 " + lat.y + " Q 580 " + lat.q + " 1106 " + lat.y, fill: "none", stroke: "var(--rule)", "stroke-width": (lat.lbl[0] === "0") ? 1.6 : 1, "stroke-dasharray": (lat.lbl[0] === "0") ? "none" : "4 5", opacity: 0.72 }));
        var lt = el("text", { x: 64, y: lat.y - 6, "text-anchor": "start", "font-size": 11.5, "font-weight": "600", fill: "var(--muted)", class: "at-lbl-ui" });
        lt.textContent = lat.lbl;
        g.appendChild(lt);
      });
      /* Converging Meridians: 110°E to 170°E (Ptolemy longitude scale) */
      [
        { x1: 170, x2: 110, lbl: "110°E" },
        { x1: 356, x2: 316, lbl: "125°E" },
        { x1: 556, x2: 556, lbl: "140°E" },
        { x1: 756, x2: 796, lbl: "155°E" },
        { x1: 946, x2: 1036, lbl: "170°E" }
      ].forEach(function (lon) {
        g.appendChild(el("line", { x1: lon.x1, y1: 86, x2: lon.x2, y2: 882, stroke: "var(--rule)", "stroke-width": 0.9, "stroke-dasharray": "4 5", opacity: 0.65 }));
        var nt = el("text", { x: lon.x1, y: 104, "text-anchor": "middle", "font-size": 11.5, "font-weight": "600", fill: "var(--muted)", class: "at-lbl-ui" });
        nt.textContent = lon.lbl;
        g.appendChild(nt);
      });
      /* Ptolemy's Foreshortened India Intra Gangem + India Extra Gangem + Chryse Chersonesus + Serica */
      g.appendChild(el("path", {
        d: "M 124 128 L 1068 128 L 1096 534 Q 1032 528 968 486 Q 920 554 892 648 Q 842 666 826 574 Q 778 492 674 474 Q 584 566 492 646 Q 406 672 332 614 Q 290 546 254 476 Q 194 456 124 440 Z",
        fill: "color-mix(in srgb, var(--at-east) 16%, var(--card))", stroke: "var(--at-east)", "stroke-width": 1.7, "stroke-opacity": 0.68
      }));
      /* Mons Imaus Spine */
      g.appendChild(el("path", { d: "M 224 282 Q 496 312 720 278 M 546 134 L 546 334", fill: "none", stroke: "var(--at-north)", "stroke-width": 3.2, opacity: 0.7 }));
      /* Ptolemy's Famous Oversized Taprobane (Book 7.4) */
      g.appendChild(el("ellipse", { cx: 494, cy: 774, rx: 78, ry: 54, fill: "color-mix(in srgb, var(--at-south) 20%, var(--card))", stroke: "var(--at-south)", "stroke-width": 1.9 }));
      /* Iabadiou (Java · Book 7.2) */
      g.appendChild(el("path", { d: "M 920 752 Q 974 732 1024 762 Q 988 790 930 772 Z", fill: "color-mix(in srgb, var(--at-hist) 22%, var(--card))", stroke: "var(--at-hist)", "stroke-width": 1.8 }));
      [
        { x: 580, y: 40, t: "PTOLEMY’S GEOGRAPHIA (BOOKS 6–7) & TABULA PEUTINGERIANA · ~150–350 CE", c: "var(--at-hist)", sz: 13.5 },
        { x: 432, y: 386, t: "INDIA INTRA GANGEM", c: "var(--muted)", sz: 12.5 },
        { x: 834, y: 356, t: "INDIA EXTRA GANGEM", c: "var(--muted)", sz: 12.5 },
        { x: 840, y: 152, t: "SERICA (TARIM / NW CHINA)", c: "var(--at-north)", sz: 12.5 },
        { x: 242, y: 806, t: "INDICUM PELAGUS", c: "var(--at-west)", sz: 12.5 }
      ].forEach(function (lb) {
        var t = el("text", { x: lb.x, y: lb.y, "text-anchor": "middle", "font-size": lb.sz, "font-weight": "700", fill: lb.c, class: "at-lbl-ui", opacity: 0.86 });
        t.textContent = lb.t;
        g.appendChild(t);
      });
    }
  }

  /* =========================================================================
     Pin Drawing Helper (Shared across Sugrīva & All 6 Historical Maps)
     ========================================================================= */
  function drawAncientNodes(am, gRoutes, gPins, gLabels, opts) {
    gRoutes.innerHTML = ""; gPins.innerHTML = ""; gLabels.innerHTML = "";
    if (!am) return;
    /* Routes */
    (am.routes || []).forEach(function (rt) {
      gRoutes.appendChild(el("path", {
        d: rt.d, stroke: rt.c, "stroke-width": 2.2,
        class: "at-hist-route", opacity: 0.78
      }));
      if (rt.lbl) {
        var lt = el("text", { x: rt.lx, y: rt.ly, "text-anchor": "middle", "font-size": 12, "font-weight": "600", fill: rt.c, class: "at-lbl-ui at-hist-tag", opacity: 0.92 });
        lt.textContent = rt.lbl;
        gLabels.appendChild(lt);
      }
    });

    var selId = opts.selId;
    var hlSet = opts.hlIds || {};
    var showAll = opts.showAll;

    (am.nodes || []).forEach(function (n) {
      var isSel = (n.id === selId);
      var isHl = !!hlSet[n.id];
      var g = el("g", {
        class: "at-pin" + (isSel || isHl ? " selected" : ""),
        "data-node-id": n.id,
        role: "button", tabindex: "0",
        "aria-label": n.name + " (" + n.ref + ")"
      });
      g.appendChild(el("circle", { cx: n.x, cy: n.y, r: 17, fill: "transparent" }));
      if (isSel || isHl) {
        g.appendChild(el("circle", { cx: n.x, cy: n.y, r: 11, fill: "none", stroke: n.col, "stroke-width": 2.4, class: "at-pulse" }));
      }
      if (n.kind === "shift") {
        g.appendChild(el("circle", { cx: n.x, cy: n.y, r: 13.5, fill: "none", stroke: "var(--at-hist)", "stroke-width": 1.6, "stroke-dasharray": "3 2.5" }));
      }
      if (n.kind === "center") {
        var pts = [], R = 10.5, r = 4.6;
        for (var k = 0; k < 10; k++) {
          var a = -Math.PI / 2 + k * Math.PI / 5, rad = (k % 2) ? r : R;
          pts.push((n.x + Math.cos(a) * rad).toFixed(1) + "," + (n.y + Math.sin(a) * rad).toFixed(1));
        }
        g.appendChild(el("polygon", { points: pts.join(" "), fill: n.col, stroke: "var(--paper)", "stroke-width": 1.8, class: "dot" }));
      } else if (n.kind === "mountain" || n.kind === "shift") {
        var sz = 8.4;
        var tri = n.x + "," + (n.y - sz) + " " + (n.x + sz) + "," + (n.y + sz * 0.85) + " " + (n.x - sz) + "," + (n.y + sz * 0.85);
        g.appendChild(el("polygon", { points: tri, fill: n.col, stroke: "var(--paper)", "stroke-width": 1.7, class: "dot" }));
      } else if (n.kind === "limit") {
        var dm = 7.4;
        var dia = n.x + "," + (n.y - dm) + " " + (n.x + dm) + "," + n.y + " " + n.x + "," + (n.y + dm) + " " + (n.x - dm) + "," + n.y;
        g.appendChild(el("polygon", { points: dia, fill: n.col, stroke: "var(--paper)", "stroke-width": 1.7, class: "dot" }));
      } else if (n.kind === "edict") {
        g.appendChild(el("rect", { x: n.x - 6.5, y: n.y - 6.5, width: 13, height: 13, rx: 2.5, fill: n.col, stroke: "var(--paper)", "stroke-width": 1.7, class: "dot" }));
      } else {
        g.appendChild(el("circle", { cx: n.x, cy: n.y, r: 7.2, fill: n.col, stroke: "var(--paper)", "stroke-width": 1.7, class: "dot" }));
      }
      var ttl = el("title", {});
      ttl.textContent = n.name + " (" + n.ref + ")";
      g.appendChild(ttl);
      g.addEventListener("click", function (ev) { ev.stopPropagation(); opts.onSelect(n); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); opts.onSelect(n); } });
      gPins.appendChild(g);

      if (isSel || isHl || n.mj || showAll) {
        var dy = (n.dy !== undefined) ? n.dy : ((n.y > 835) ? -14 : (n.y < 105 ? 21 : -13));
        var dx = n.dx || 0;
        var anchor = n.a || (n.x > 960 ? "end" : (n.x < 190 ? "start" : "middle"));
        var fs = (isSel || isHl) ? 15.5 : 13.2;
        var tEl = el("text", {
          x: n.x + dx, y: n.y + dy, "text-anchor": anchor,
          "font-size": fs, "font-weight": (isSel || isHl) ? "700" : "600",
          fill: (isSel || isHl) ? n.col : "var(--ink)", class: "at-lbl-ui", opacity: 0.98
        });
        tEl.textContent = n.name;
        gLabels.appendChild(tEl);
      }
    });
  }

  /* =========================================================================
     DOM Refs & Viewports
     ========================================================================= */
  var svgMain = document.getElementById("at-map"),
      gSugBg = document.getElementById("at-sugriva-bg"),
      gAncBg = document.getElementById("at-ancient-bg"),
      gRoutes = document.getElementById("at-routes"),
      gPins = document.getElementById("at-pins"),
      gLabels = document.getElementById("at-labels"),
      gHist = document.getElementById("at-layer-hist"),
      gHistLabels = document.getElementById("at-hist-labels"),
      layerRings = document.getElementById("at-layer-rings"),
      layerSolar = document.getElementById("at-layer-solar");

  var svgCmpSug = document.getElementById("at-cmp-sug-svg"),
      svgCmpAnc = document.getElementById("at-cmp-anc-svg");

  var vpMain = createViewport(svgMain, drawSingleMap);
  var vpCmpSug = createViewport(svgCmpSug, drawCompareMaps);
  var vpCmpAnc = createViewport(svgCmpAnc, drawCompareMaps);

  /* Clone Sugrīva's static SVG base into the left Compare SVG once */
  function initCompareSvgs() {
    svgCmpSug.innerHTML = "";
    var defsClone = svgMain.querySelector("defs").cloneNode(true);
    defsClone.querySelectorAll("[id]").forEach(function (n) { n.id = n.id + "_cmp"; });
    svgCmpSug.appendChild(defsClone);
    var bgClone = gSugBg.cloneNode(true);
    bgClone.id = "at-cmp-sug-bg";
    bgClone.querySelectorAll("[id]").forEach(function (n) { n.id = n.id + "_cmp"; });
    bgClone.innerHTML = bgClone.innerHTML
      .replace(/url\(#atBhGrad\)/g, "url(#atBhGrad_cmp)")
      .replace(/url\(#atSeaGrad\)/g, "url(#atSeaGrad_cmp)")
      .replace(/url\(#atCosGrad\)/g, "url(#atCosGrad_cmp)");
    svgCmpSug.appendChild(bgClone);
    svgCmpSug.appendChild(el("g", { id: "at-cs-routes" }));
    svgCmpSug.appendChild(el("g", { id: "at-cs-pins" }));
    svgCmpSug.appendChild(el("g", { id: "at-cs-labels" }));

    svgCmpAnc.innerHTML = "";
    svgCmpAnc.appendChild(el("g", { id: "at-ca-bg" }));
    svgCmpAnc.appendChild(el("g", { id: "at-ca-routes" }));
    svgCmpAnc.appendChild(el("g", { id: "at-ca-pins" }));
    svgCmpAnc.appendChild(el("g", { id: "at-ca-labels" }));
  }

  /* =========================================================================
     Filtering & Search Helpers
     ========================================================================= */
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
    if (state.activeMap !== "sugriva") {
      var am = getAncientMap(state.activeMap);
      return (am ? am.nodes : []).filter(function (n) {
        if (q && n._search.indexOf(q) === -1) return false;
        return true;
      });
    }
    return PLACES.filter(function (p) {
      if (!isVisible(p)) return false;
      if (!matchCat(p, state.cat)) return false;
      if (q && p._search.indexOf(q) === -1) return false;
      return true;
    });
  }
  function tourList() {
    if (state.activeMap !== "sugriva") {
      var am = getAncientMap(state.activeMap);
      return am ? am.nodes : [];
    }
    return PLACES.filter(isVisible);
  }
  function updateHash(val) {
    if (!history.replaceState || !val) return;
    try { history.replaceState(history.state, "", "#" + val); } catch (_) {}
  }

  /* =========================================================================
     Shared Sugrīva Pins/Routes Renderer (used by both Single and Compare Mode)
     ========================================================================= */
  function renderSugrivaOverlay(targetRoutes, targetPins, targetLabels, opts) {
    targetRoutes.innerHTML = ""; targetPins.innerHTML = ""; targetLabels.innerHTML = "";
    var sc = curScript();
    var zoomedIn = opts.zoomedIn;
    var hlSet = opts.hlIds || {};
    var selId = opts.selId;

    if (opts.showRoutes) {
      ["east", "south", "west", "north"].forEach(function (dir) {
        var pts = [getPlace("c0")].concat(PLACES.filter(function (p) { return p.q === dir; }).sort(function (a, b) { return a.st - b.st; }));
        var d = pts.map(function (p, i) { return (i ? "L " : "M ") + p.x + " " + p.y; }).join(" ");
        var active = (opts.q === "all" || opts.q === dir);
        targetRoutes.appendChild(el("path", {
          d: d, stroke: QMETA[dir].color, "stroke-width": opts.q === dir ? 2.6 : 1.7,
          class: "at-route", opacity: active ? (opts.q === dir ? 0.84 : (opts.dimRoutes ? 0.22 : 0.44)) : 0.09
        }));
      });
    }

    var visibleCount = 0;
    PLACES.forEach(function (p) {
      var vis = opts.visFn(p);
      if (vis) visibleCount++;
      var isSel = (p.id === selId);
      var isHl = !!hlSet[p.id];
      var col = QMETA[p.q].color;
      var h = HIST[p.id];
      var g = el("g", {
        class: "at-pin" + (isSel || isHl ? " selected" : ""),
        "data-id": p.id, opacity: vis ? 1 : 0.14,
        role: "button", tabindex: vis ? "0" : "-1",
        "aria-label": p.en + " (" + p.rf + ")"
      });
      g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 16, fill: "transparent" }));
      if (opts.showHistHalos && vis && h && h.kind === "hist") {
        g.appendChild(el("circle", {
          cx: p.x, cy: p.y, r: (p.id === "c0" || p.id === "s10") ? 13.5 : 10.5,
          fill: "none", stroke: "var(--at-hist)", "stroke-width": 1.4,
          "stroke-dasharray": "3 2.5", opacity: opts.dimRoutes ? 0.95 : 0.78
        }));
      }
      if (isSel || isHl) {
        g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 10.5, fill: "none", stroke: col, "stroke-width": 2.3, class: "at-pulse" }));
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
      g.addEventListener("click", function (ev) { ev.stopPropagation(); opts.onSelect(p); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); opts.onSelect(p); } });
      targetPins.appendChild(g);

      var showLbl = isSel || isHl || (vis && (zoomedIn || p.mj || opts.forceVisibleLabels));
      if (showLbl) {
        var txt = (sc === "iast") ? p.en : tx(p.sa, sc);
        var dy = (p.id === "e12" || p.id === "w11" || (p.q === "north" && p.st >= 11)) ? -14 : (p.y > 860 ? -14 : 20);
        var anchor = "middle";
        if (p.x > 1040) anchor = "end"; else if (p.x < 120) anchor = "start";
        var fs = (isSel || isHl) ? 17 : (p.mj ? 15 : 13.2);
        var tEl = el("text", {
          x: p.x, y: p.y + dy, "text-anchor": anchor,
          "font-size": fs, "font-weight": (isSel || isHl) ? "700" : "600",
          fill: (isSel || isHl) ? col : "var(--ink)", class: "at-lbl", opacity: (isSel || isHl) ? 1 : 0.95
        });
        tEl.textContent = txt;
        targetLabels.appendChild(tEl);
      }
    });
    return visibleCount;
  }

  /* =========================================================================
     Single-Map Drawing (Sugrīva OR any of the 6 Ancient Maps)
     ========================================================================= */
  function renderLegend() {
    var box = document.getElementById("at-leg-items");
    box.innerHTML = "";
    if (state.activeMap === "sugriva") {
      box.innerHTML =
        '<span><i class="at-dot" style="background:var(--w-fill)"></i>Kiṣkindhā</span>' +
        '<span><b style="color:var(--at-south)">★</b>Laṅkā</span>' +
        '<span><b>▲</b>Mountain / Cosmic</span>' +
        '<span><b>◆</b>Hazard / Limit</span>' +
        '<span><i class="at-leg-halo"></i>Contemporary map / edict witness</span>';
    } else {
      var am = getAncientMap(state.activeMap);
      (am && am.legend ? am.legend : []).forEach(function (it) {
        var sp = document.createElement("span");
        var b = document.createElement("b");
        b.style.color = it.c;
        b.textContent = it.s;
        sp.appendChild(b);
        sp.appendChild(document.createTextNode(it.t));
        box.appendChild(sp);
      });
    }
  }

  function drawSingleMap() {
    if (!PLACES.length) return;
    var isSug = (state.activeMap === "sugriva");
    gSugBg.style.display = isSug ? "" : "none";
    gAncBg.style.display = isSug ? "none" : "";
    gHist.innerHTML = ""; gHistLabels.innerHTML = "";

    /* Toggle Sugrīva-specific controls cleanly */
    document.getElementById("at-filters").hidden = !isSug;
    document.getElementById("at-exp-grid").hidden = !isSug;
    document.getElementById("at-anc-note").hidden = isSug;
    document.getElementById("at-tog-hist").hidden = !isSug;
    document.getElementById("at-tog-routes").hidden = !isSug;
    document.getElementById("at-tog-rings").hidden = !isSug;
    document.getElementById("at-tog-solar").hidden = !isSug;
    document.getElementById("at-catbar").style.display = isSug ? "" : "none";
    if (!isSug) document.getElementById("at-spot").hidden = true;
    else document.getElementById("at-spot").hidden = !state.histFilter;

    renderLegend();

    if (isSug) {
      layerRings.style.display = state.showRings ? "" : "none";
      layerSolar.style.display = state.showSolar ? "" : "none";
      var zoomedIn = (vpMain.vb[2] < 760) || state.q !== "all" || state.rg !== "all" || state.showAllLabels;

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

      var visibleCount = renderSugrivaOverlay(gRoutes, gPins, gLabels, {
        q: state.q, selId: state.sel, zoomedIn: zoomedIn,
        showRoutes: state.showRoutes, showHistHalos: state.showHist,
        dimRoutes: !!state.histFilter, forceVisibleLabels: !!state.histFilter,
        visFn: isVisible,
        onSelect: function (p) { selectPlace(p.id, false); }
      });

      if (state.showHist) {
        HIST_CALLOUTS.forEach(function (c) {
          var p = getPlace(c.id);
          if (!isVisible(p)) return;
          if (!c.hero && !zoomedIn && p.id !== state.sel && !state.histFilter) return;
          var hl = el("text", {
            x: c.x, y: c.y, "text-anchor": c.a, "font-size": 12.2, "font-weight": "600",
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
    } else {
      /* Render bespoke ancient historical map */
      var am = getAncientMap(state.activeMap);
      renderAncientBase(am.id, gAncBg);
      var curNode = activeAncNode(am.id);
      drawAncientNodes(am, gRoutes, gPins, gLabels, {
        selId: curNode ? curNode.id : null,
        showAll: state.showAllLabels || vpMain.vb[2] < 760,
        onSelect: function (node) { selectAncientNode(am.id, node.id, false); }
      });
      document.getElementById("at-banner").textContent = am.title + " · " + am.nodes.length + " interactive sites · Pinch or scroll to zoom";
      var noteEl = document.getElementById("at-anc-note-text");
      noteEl.innerHTML = "";
      var s1 = document.createElement("strong");
      s1.textContent = am.era + " · ";
      noteEl.appendChild(s1);
      noteEl.appendChild(document.createTextNode(am.compare_note));
    }
  }

  /* =========================================================================
     Inspector Panel (Handles both Sugrīva Landmarks & Ancient Map Nodes)
     ========================================================================= */
  function renderInspector() {
    if (!PLACES.length) return;
    var sc = curScript();
    var isSug = (state.activeMap === "sugriva");
    document.getElementById("at-in-sug").hidden = !isSug;
    document.getElementById("at-in-anc").hidden = isSug;

    if (isSug) {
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
          ml.textContent = "Visual compare:";
          mRow.appendChild(ml);
          h.maps.forEach(function (mid) {
            var am = getAncientMap(mid);
            if (!am) return;
            var mb = document.createElement("button");
            mb.type = "button";
            mb.className = "at-btn";
            mb.style.minHeight = "26px";
            mb.style.fontSize = "0.73rem";
            mb.textContent = "⇄ " + am.title.split(" ")[0];
            mb.title = "Compare Sugrīva side by side with " + am.title;
            mb.addEventListener("click", function () { openCompare(mid, p.id); });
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
    } else {
      /* Render Ancient Map Node Inspector */
      var am = getAncientMap(state.activeMap);
      var node = activeAncNode(am.id);
      if (!node) return;
      var nIdx = am.nodes.indexOf(node);
      document.getElementById("at-in-dot").style.background = node.col;
      document.getElementById("at-in-step").textContent = am.short + " · Site " + (nIdx + 1) + "/" + am.nodes.length;

      var box = document.getElementById("at-in-anc");
      box.innerHTML = "";

      var head = document.createElement("div");
      head.className = "at-in-head";
      var t1 = document.createElement("div");
      t1.className = "at-cmp-col-anc-title";
      t1.style.fontSize = "1.12rem";
      t1.textContent = node.name;
      var t2 = document.createElement("div");
      t2.className = "at-in-en";
      t2.textContent = node.orig;
      var pills2 = document.createElement("div");
      pills2.className = "at-in-pills";
      var kPill = document.createElement("span");
      kPill.className = (node.kind === "shift") ? "at-shift-badge" : "at-tag";
      kPill.textContent = ANC_KIND_LABELS[node.kind] || node.kind;
      var refPill = document.createElement("span");
      refPill.className = "at-hist-era";
      refPill.textContent = node.ref;
      pills2.appendChild(kPill); pills2.appendChild(refPill);
      head.appendChild(t1); head.appendChild(t2); head.appendChild(pills2);
      box.appendChild(head);

      var dBox = document.createElement("div");
      dBox.className = "at-box";
      var dH = document.createElement("div");
      dH.className = "at-sec-h";
      dH.textContent = "On " + am.title;
      var dP = document.createElement("div");
      dP.textContent = node.desc;
      dBox.appendChild(dH); dBox.appendChild(dP);
      if (node.mbh) {
        var mRow2 = document.createElement("div");
        mRow2.style.marginTop = "0.45rem";
        var mA = document.createElement("a");
        mA.href = ROOT + "mbh/ce/" + node.mbh.k + "/" + node.mbh.s + "/#v" + node.mbh.v;
        mA.className = "at-link";
        mA.textContent = "Read " + node.mbh.l + " on Itihāsa ↗";
        mRow2.appendChild(mA);
        dBox.appendChild(mRow2);
      }
      box.appendChild(dBox);

      var cBox = document.createElement("div");
      cBox.className = "at-box";
      var cTop = document.createElement("div");
      cTop.className = "at-hist-top";
      var cH = document.createElement("span");
      cH.className = "at-hist-h";
      cH.textContent = "Comparison with Sugrīva’s World";
      cTop.appendChild(cH);
      cBox.appendChild(cTop);
      var cP = document.createElement("p");
      cP.className = "at-ref-body";
      cP.style.color = "var(--ink)";
      cP.textContent = node.cmp;
      cBox.appendChild(cP);

      /* Matching Sugrīva counterpart jump buttons + Compare Side-by-Side button */
      var actRow = document.createElement("div");
      actRow.className = "at-macts";
      actRow.style.marginTop = "0.55rem";
      var cmpBtn = document.createElement("button");
      cmpBtn.type = "button";
      cmpBtn.className = "at-mspot active";
      cmpBtn.textContent = "⇄ Compare Side-by-Side";
      cmpBtn.addEventListener("click", function () {
        openCompare(am.id, node.sugriva_ids[0], node.id);
      });
      actRow.appendChild(cmpBtn);

      (node.sugriva_ids || []).forEach(function (sid) {
        var sp = getPlace(sid);
        var b = document.createElement("button");
        b.type = "button";
        b.className = "at-mchip";
        b.textContent = "Sugrīva: " + ((sc === "iast") ? sp.en : (tx(sp.sa, sc) + " (" + sp.en + ")")) + " ▸";
        b.addEventListener("click", function () {
          setActiveMap("sugriva", false);
          selectPlace(sid, true);
          setTab("inspect");
        });
        actRow.appendChild(b);
      });
      cBox.appendChild(actRow);
      box.appendChild(cBox);

      /* Overview of this map's topology */
      var oBox = document.createElement("div");
      oBox.className = "at-box";
      var oH = document.createElement("div");
      oH.className = "at-sec-h";
      oH.textContent = "Cartographic Architecture";
      var oP = document.createElement("div");
      oP.style.color = "var(--muted)";
      oP.textContent = am.topology;
      oBox.appendChild(oH); oBox.appendChild(oP);
      box.appendChild(oBox);
    }
  }

  /* =========================================================================
     Browse Directory & Ancient Maps Tab
     ========================================================================= */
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
      empty.textContent = "No landmarks match this filter. Try clearing the search or filter.";
      box.appendChild(empty);
      return;
    }

    if (state.activeMap !== "sugriva") {
      var am = getAncientMap(state.activeMap);
      var curNode = activeAncNode(am.id);
      var hdr = document.createElement("div");
      hdr.className = "at-dir-grp";
      hdr.textContent = am.title + " · " + am.era;
      box.appendChild(hdr);
      items.forEach(function (n) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "at-dir-row" + (curNode && n.id === curNode.id ? " active" : "");
        var r1 = document.createElement("div");
        r1.className = "at-dir-r1";
        var nm = document.createElement("span");
        nm.className = "at-dir-name";
        nm.style.fontFamily = "var(--f-ui)";
        nm.textContent = n.name;
        var rf = document.createElement("span");
        rf.className = "at-dir-ref";
        rf.textContent = (n.sugriva_ids && n.sugriva_ids.length) ? getPlace(n.sugriva_ids[0]).en : "";
        r1.appendChild(nm); r1.appendChild(rf);
        var r2 = document.createElement("div");
        r2.className = "at-dir-sub";
        r2.textContent = n.orig + " · " + n.ref;
        btn.appendChild(r1); btn.appendChild(r2);
        btn.addEventListener("click", function () {
          selectAncientNode(am.id, n.id, true);
          setTab("inspect");
        });
        box.appendChild(btn);
      });
      return;
    }

    var curQ = null;
    items.forEach(function (p) {
      if (p.q !== curQ) {
        curQ = p.q;
        var hdr2 = document.createElement("div");
        hdr2.className = "at-dir-grp";
        var dot = document.createElement("span");
        dot.className = "at-dot";
        dot.style.background = QMETA[p.q].color;
        var sp = document.createElement("span");
        sp.textContent = QMETA[p.q].name + " · " + QMETA[p.q].deity;
        hdr2.appendChild(dot); hdr2.appendChild(sp);
        box.appendChild(hdr2);
      }
      var btn2 = document.createElement("button");
      btn2.type = "button";
      btn2.className = "at-dir-row" + (p.id === state.sel ? " active" : "");
      btn2.setAttribute("data-dir-id", p.id);
      var r1b = document.createElement("div");
      r1b.className = "at-dir-r1";
      var nm2 = document.createElement("span");
      nm2.className = "at-dir-name";
      nm2.textContent = (sc === "iast") ? p.en : (tx(p.sa, sc) + " · " + p.en);
      var rf2 = document.createElement("span");
      rf2.className = "at-dir-ref";
      rf2.textContent = txDigits(p.rf.split("·")[0].trim(), sc);
      r1b.appendChild(nm2); r1b.appendChild(rf2);
      var r2b = document.createElement("div");
      r2b.className = "at-dir-sub";
      var h = HIST[p.id];
      r2b.textContent = (h && h.kind === "hist" && h.ex.length) ? (h.ex[0] + " · " + p.sub) : p.sub;
      btn2.appendChild(r1b); btn2.appendChild(r2b);
      btn2.addEventListener("click", function () {
        selectPlace(p.id, true);
        setTab("inspect");
      });
      box.appendChild(btn2);
    });
  }

  function renderAncientMaps() {
    var box = document.getElementById("at-maps-list");
    box.innerHTML = "";
    ANCIENT_MAPS.forEach(function (am) {
      var isSpot = (state.histFilter === am.id && state.activeMap === "sugriva");
      var isBrowsing = (state.activeMap === am.id && !state.compareMode);
      var card = document.createElement("article");
      card.className = "at-mcard" + (isSpot || isBrowsing ? " active" : "");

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

      /* 1. Browse Individual Map */
      var browseBtn = document.createElement("button");
      browseBtn.type = "button";
      browseBtn.className = "at-mspot" + (isBrowsing ? " active" : "");
      browseBtn.textContent = isBrowsing ? ("Browsing (" + am.nodes.length + " sites) ✓") : ("Browse Map (" + am.nodes.length + ")");
      browseBtn.addEventListener("click", function () {
        setActiveMap(am.id, true);
        setTab("inspect");
      });
      acts.appendChild(browseBtn);

      /* 2. Side-by-Side Compare */
      var cmpBtn = document.createElement("button");
      cmpBtn.type = "button";
      cmpBtn.className = "at-mspot";
      cmpBtn.textContent = "⇄ Compare Split";
      cmpBtn.addEventListener("click", function () { openCompare(am.id); });
      acts.appendChild(cmpBtn);

      /* 3. Spotlight on Sugrīva */
      var spotBtn = document.createElement("button");
      spotBtn.type = "button";
      spotBtn.className = "at-mspot" + (isSpot ? " active" : "");
      spotBtn.textContent = isSpot ? ("Showing " + am.ids.length + " on Map ✓") : ("Highlight " + am.ids.length + " on Map");
      spotBtn.addEventListener("click", function () {
        if (state.activeMap !== "sugriva") setActiveMap("sugriva", false);
        setHistFilter(am.id);
      });
      acts.appendChild(spotBtn);

      am.chips.forEach(function (ch) {
        var cb = document.createElement("button");
        cb.type = "button";
        cb.className = "at-mchip";
        cb.textContent = ch.l;
        cb.addEventListener("click", function () {
          if (state.activeMap !== "sugriva") setActiveMap("sugriva", false);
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

  /* =========================================================================
     Side-by-Side Visual Comparison Mode
     ========================================================================= */
  function renderComparePicker() {
    var box = document.getElementById("at-cmp-picker");
    box.innerHTML = "";
    ANCIENT_MAPS.forEach(function (am) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "at-mpill at-mpill-anc" + (state.compareMap === am.id ? " active" : "");
      b.setAttribute("data-cmp-map", am.id);
      b.textContent = am.short;
      b.addEventListener("click", function () {
        state.compareMap = am.id;
        vpCmpAnc.animVB([0, 0, MAP_W, MAP_H], drawCompareMaps);
        syncCompareFromSugriva(state.sel);
        updateHash("compare:" + am.id);
        renderComparePicker();
        drawCompareMaps();
        renderCompareDetail();
      });
      box.appendChild(b);
    });
  }

  function syncCompareFromSugriva(sugId) {
    state.sel = sugId;
    var am = getAncientMap(state.compareMap);
    var hits = findMatchingNodes(am, sugId);
    if (hits.length) {
      state.ancSel[am.id] = hits[0].id;
      vpCmpAnc.ensureVisible(hits[0]);
    }
  }

  function syncCompareFromAncient(node) {
    var am = getAncientMap(state.compareMap);
    state.ancSel[am.id] = node.id;
    if (node.sugriva_ids && node.sugriva_ids.length) {
      state.sel = node.sugriva_ids[0];
      vpCmpSug.ensureVisible(getPlace(state.sel));
    }
  }

  function drawCompareMaps() {
    if (!state.compareMode || !PLACES.length) return;
    var am = getAncientMap(state.compareMap);
    if (!am) return;
    var curNode = activeAncNode(am.id);

    /* Highlight sets across both canvases */
    var sugHl = {};
    if (curNode && curNode.sugriva_ids) curNode.sugriva_ids.forEach(function (id) { sugHl[id] = true; });
    var ancHl = {};
    findMatchingNodes(am, state.sel).forEach(function (n) { ancHl[n.id] = true; });

    /* Left: Sugrīva's World (dim unrelated landmarks slightly so shared geography pops!) */
    var amSet = {};
    am.ids.forEach(function (id) { amSet[id] = true; });
    renderSugrivaOverlay(
      document.getElementById("at-cs-routes"),
      document.getElementById("at-cs-pins"),
      document.getElementById("at-cs-labels"),
      {
        q: "all", selId: state.sel, hlIds: sugHl,
        zoomedIn: vpCmpSug.vb[2] < 760,
        showRoutes: true, showHistHalos: true, dimRoutes: true, forceVisibleLabels: false,
        visFn: function (p) { return !!amSet[p.id] || p.id === state.sel || !!sugHl[p.id]; },
        onSelect: function (p) {
          syncCompareFromSugriva(p.id);
          drawCompareMaps();
          renderCompareDetail();
        }
      }
    );

    /* Right: Selected Contemporary Historical Map */
    document.getElementById("at-cmp-anc-banner").innerHTML = "<strong>" + am.title + "</strong> · " + am.era.split("·")[0].trim();
    renderAncientBase(am.id, document.getElementById("at-ca-bg"));
    drawAncientNodes(
      am,
      document.getElementById("at-ca-routes"),
      document.getElementById("at-ca-pins"),
      document.getElementById("at-ca-labels"),
      {
        selId: curNode ? curNode.id : null,
        hlIds: ancHl,
        showAll: true,
        onSelect: function (node) {
          syncCompareFromAncient(node);
          drawCompareMaps();
          renderCompareDetail();
        }
      }
    );
  }

  function renderCompareDetail() {
    if (!state.compareMode || !PLACES.length) return;
    var sc = curScript();
    var am = getAncientMap(state.compareMap);
    var p = getPlace(state.sel);
    var node = activeAncNode(am.id);
    var box = document.getElementById("at-cmp-detail");
    box.innerHTML = "";

    /* Quick-compare synchronized chips */
    var chipBar = document.createElement("div");
    chipBar.className = "at-cmp-chips";
    var lbl = document.createElement("span");
    lbl.className = "at-lbl-sm";
    lbl.textContent = "Tap to compare pair:";
    chipBar.appendChild(lbl);
    am.nodes.forEach(function (n) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "at-mchip" + (node && n.id === node.id ? " at-mspot active" : "");
      b.textContent = (n.kind === "shift" ? "⇄ " : "") + n.name.split(" (")[0];
      b.addEventListener("click", function () {
        syncCompareFromAncient(n);
        vpCmpSug.focusPoint(getPlace(state.sel), 620);
        vpCmpAnc.focusPoint(n, 620);
        drawCompareMaps();
        renderCompareDetail();
      });
      chipBar.appendChild(b);
    });
    box.appendChild(chipBar);

    /* Two-column side-by-side comparison readout */
    var cols = document.createElement("div");
    cols.className = "at-cmp-cols";

    /* Left Column: Sugrīva's World */
    var cL = document.createElement("div");
    cL.className = "at-cmp-col";
    var hL = document.createElement("div");
    hL.className = "at-hist-top";
    hL.style.marginBottom = "0";
    var tagL = document.createElement("span");
    tagL.className = "at-sec-h";
    tagL.style.margin = "0";
    tagL.textContent = "Sugrīva’s World · " + QMETA[p.q].name;
    var aL = document.createElement("a");
    aL.href = ROOT + "vu/4/" + p.sg + "/#v" + p.vs[0].v;
    aL.className = "at-link";
    aL.textContent = "VR " + txDigits(p.rf.split("·")[0].trim(), sc) + " ↗";
    hL.appendChild(tagL); hL.appendChild(aL);
    var tL = document.createElement("div");
    tL.className = "at-cmp-col-title";
    tL.textContent = (sc === "iast") ? p.ti : (tx(p.sa, sc) + " — " + p.en);
    var pL = document.createElement("div");
    pL.style.color = "var(--muted)";
    pL.textContent = (sc === "knda") ? p.sk : p.se;
    cL.appendChild(hL); cL.appendChild(tL); cL.appendChild(pL);
    cols.appendChild(cL);

    /* Right Column: Active Contemporary Map */
    var cR = document.createElement("div");
    cR.className = "at-cmp-col";
    if (node) {
      var hR = document.createElement("div");
      hR.className = "at-hist-top";
      hR.style.marginBottom = "0";
      var tagR = document.createElement("span");
      tagR.className = "at-hist-h";
      tagR.textContent = am.title;
      hR.appendChild(tagR);
      if (node.kind === "shift") {
        var sb = document.createElement("span");
        sb.className = "at-shift-badge";
        sb.textContent = "⇄ Shifted Position";
        hR.appendChild(sb);
      } else if (node.mbh) {
        var mA = document.createElement("a");
        mA.href = ROOT + "mbh/ce/" + node.mbh.k + "/" + node.mbh.s + "/#v" + node.mbh.v;
        mA.className = "at-link";
        mA.textContent = node.mbh.l + " ↗";
        hR.appendChild(mA);
      } else {
        var refS = document.createElement("span");
        refS.className = "at-hist-era";
        refS.textContent = node.ref;
        hR.appendChild(refS);
      }
      var tR = document.createElement("div");
      tR.className = "at-cmp-col-anc-title";
      tR.textContent = node.name + " · " + node.orig;
      var pR = document.createElement("div");
      pR.style.color = "var(--ink)";
      pR.textContent = node.cmp;
      var pR2 = document.createElement("div");
      pR2.style.color = "var(--muted)";
      pR2.textContent = node.desc;
      cR.appendChild(hR); cR.appendChild(tR); cR.appendChild(pR); cR.appendChild(pR2);
    }
    cols.appendChild(cR);
    box.appendChild(cols);
  }

  /* =========================================================================
     Mode Switching & Selection Actions
     ========================================================================= */
  function syncMapBarPills() {
    document.querySelectorAll("#at-mapbar button[data-map]").forEach(function (b) {
      var on = !state.compareMode && (b.dataset.map === state.activeMap);
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", String(on));
    });
    var ct = document.getElementById("at-cmp-toggle");
    ct.classList.toggle("on", state.compareMode);
    ct.setAttribute("aria-pressed", String(state.compareMode));
    document.getElementById("at-single-wrap").hidden = state.compareMode;
    document.getElementById("at-compare-wrap").hidden = !state.compareMode;
  }

  function setActiveMap(mapId, resetZoom) {
    state.compareMode = false;
    state.activeMap = mapId;
    if (mapId !== "sugriva") {
      state.compareMap = mapId;
      var am = getAncientMap(mapId);
      if (am && !state.ancSel[mapId] && am.nodes.length) state.ancSel[mapId] = am.nodes[0].id;
      updateHash("view:" + mapId);
    } else {
      updateHash(state.sel);
    }
    syncMapBarPills();
    if (resetZoom) vpMain.animVB([0, 0, MAP_W, MAP_H], drawSingleMap);
    drawSingleMap(); renderInspector(); renderDirectory(); renderAncientMaps();
  }

  function openCompare(mapId, sugId, nodeId) {
    state.compareMode = true;
    state.compareMap = mapId || ((state.activeMap !== "sugriva") ? state.activeMap : state.compareMap);
    var am = getAncientMap(state.compareMap);
    if (sugId) state.sel = sugId;
    if (nodeId) {
      state.ancSel[am.id] = nodeId;
    } else {
      var hits = findMatchingNodes(am, state.sel);
      if (hits.length) state.ancSel[am.id] = hits[0].id;
      else if (am.nodes.length) {
        state.ancSel[am.id] = am.nodes[0].id;
        if (am.nodes[0].sugriva_ids && am.nodes[0].sugriva_ids.length) state.sel = am.nodes[0].sugriva_ids[0];
      }
    }
    vpCmpSug.setVB([0, 0, MAP_W, MAP_H]);
    vpCmpAnc.setVB([0, 0, MAP_W, MAP_H]);
    updateHash("compare:" + state.compareMap);
    syncMapBarPills();
    renderComparePicker();
    drawCompareMaps();
    renderCompareDetail();
  }

  function setTab(name) {
    state.tab = name;
    [
      { k: "inspect", btn: "at-tab-inspect", pane: "at-pane-inspect" },
      { k: "browse",  btn: "at-tab-browse",  pane: "at-pane-browse" },
      { k: "maps",    btn: "at-tab-maps",    pane: "at-pane-maps" }
    ].forEach(function (t) {
      var on = (t.k === name);
      document.getElementById(t.pane).hidden = !on;
      document.getElementById(t.btn).setAttribute("aria-selected", String(on));
    });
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
      vpMain.animVB([0, 0, MAP_W, MAP_H], drawSingleMap);
      var list = tourList();
      if (list.length && !list.some(function (p) { return p.id === state.sel; })) state.sel = list[0].id;
      updateHash("map:" + state.histFilter);
    } else {
      ban.hidden = true;
    }
    drawSingleMap(); renderInspector(); renderDirectory(); renderAncientMaps();
  }

  function selectPlace(id, shouldCenter) {
    state.sel = id;
    var p = getPlace(id);
    if (shouldCenter) vpMain.focusPoint(p, 560);
    else vpMain.ensureVisible(p);
    updateHash(id);
    drawSingleMap(); renderInspector(); renderDirectory();
  }

  function selectAncientNode(mapId, nodeId, shouldCenter) {
    var am = getAncientMap(mapId);
    if (!am) return;
    state.ancSel[mapId] = nodeId;
    var node = getAncientNode(am, nodeId);
    if (shouldCenter) vpMain.focusPoint(node, 580);
    else vpMain.ensureVisible(node);
    drawSingleMap(); renderInspector(); renderDirectory();
  }

  function setQuarter(q) {
    state.q = q;
    document.querySelectorAll("#at-qbar button[data-q]").forEach(function (b) { b.classList.toggle("active", b.dataset.q === q); });
    vpMain.animVB((q === "all") ? [0, 0, MAP_W, MAP_H] : QMETA[q].vb, drawSingleMap);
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
    drawSingleMap(); renderInspector(); renderDirectory();
  }

  function stepPlace(delta) {
    if (state.compareMode) return;
    var list = tourList();
    if (!list.length) return;
    if (state.activeMap !== "sugriva") {
      var cur = activeAncNode(state.activeMap);
      var i0 = Math.max(0, list.indexOf(cur));
      selectAncientNode(state.activeMap, list[(i0 + delta + list.length) % list.length].id, false);
      return;
    }
    var idx = 0;
    for (var i = 0; i < list.length; i++) if (list[i].id === state.sel) { idx = i; break; }
    selectPlace(list[(idx + delta + list.length) % list.length].id, false);
  }

  /* =========================================================================
     Event Wiring
     ========================================================================= */
  document.getElementById("at-mapbar").addEventListener("click", function (e) {
    var b = e.target.closest("button[data-map]");
    if (b) setActiveMap(b.dataset.map, true);
  });
  document.getElementById("at-cmp-toggle").addEventListener("click", function () {
    if (state.compareMode) setActiveMap(state.activeMap, false);
    else openCompare(state.activeMap !== "sugriva" ? state.activeMap : state.compareMap);
  });
  document.getElementById("at-cmp-exit").addEventListener("click", function () { setActiveMap(state.activeMap, false); });
  document.getElementById("at-anc-cmp-btn").addEventListener("click", function () { openCompare(state.activeMap); });
  document.getElementById("at-cmp-sug-open").addEventListener("click", function () { setActiveMap("sugriva", true); });
  document.getElementById("at-cmp-anc-open").addEventListener("click", function () { setActiveMap(state.compareMap, true); });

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
    drawSingleMap(); renderInspector(); renderDirectory();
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
      drawSingleMap();
    });
  }
  wireToggle("at-tog-hist", "showHist");
  wireToggle("at-tog-routes", "showRoutes");
  wireToggle("at-tog-rings", "showRings");
  wireToggle("at-tog-solar", "showSolar");
  wireToggle("at-tog-labels", "showAllLabels");

  document.getElementById("at-prev").onclick = function () { stepPlace(-1); };
  document.getElementById("at-next").onclick = function () { stepPlace(1); };
  document.getElementById("at-center").onclick = function () {
    if (state.activeMap === "sugriva") vpMain.focusPoint(getPlace(state.sel), 520);
    else { var n = activeAncNode(state.activeMap); if (n) vpMain.focusPoint(n, 560); }
  };

  /* Zoom buttons for Main + Both Compare Canvases */
  document.getElementById("at-zin").onclick = function () { vpMain.zoomAt(0.72, undefined, undefined, true); };
  document.getElementById("at-zout").onclick = function () { vpMain.zoomAt(1.38, undefined, undefined, true); };
  document.getElementById("at-zfit").onclick = function () {
    vpMain.animVB((state.activeMap === "sugriva" && state.q !== "all") ? QMETA[state.q].vb : [0, 0, MAP_W, MAP_H], drawSingleMap);
  };
  document.getElementById("at-cs-zin").onclick = function () { vpCmpSug.zoomAt(0.72, undefined, undefined, true); };
  document.getElementById("at-cs-zout").onclick = function () { vpCmpSug.zoomAt(1.38, undefined, undefined, true); };
  document.getElementById("at-cs-zfit").onclick = function () { vpCmpSug.animVB([0, 0, MAP_W, MAP_H], drawCompareMaps); };
  document.getElementById("at-ca-zin").onclick = function () { vpCmpAnc.zoomAt(0.72, undefined, undefined, true); };
  document.getElementById("at-ca-zout").onclick = function () { vpCmpAnc.zoomAt(1.38, undefined, undefined, true); };
  document.getElementById("at-ca-zfit").onclick = function () { vpCmpAnc.animVB([0, 0, MAP_W, MAP_H], drawCompareMaps); };

  document.addEventListener("keydown", function (e) {
    if (document.activeElement && (document.activeElement.tagName === "INPUT" || document.activeElement.tagName === "TEXTAREA")) return;
    if (e.key === "ArrowLeft") stepPlace(-1);
    else if (e.key === "ArrowRight") stepPlace(1);
  });

  /* Live sync with Itihāsa global script, pañcama & theme preferences */
  document.addEventListener("prefs-changed", function () {
    if (state.compareMode) { drawCompareMaps(); renderCompareDetail(); }
    else { drawSingleMap(); renderInspector(); renderDirectory(); }
  });

  function applyHash() {
    var h = (location.hash || "").replace(/^#/, "");
    if (!h) return;
    if (h === "maps") { setTab("maps"); return; }
    if (h.indexOf("compare:") === 0) {
      var cm = h.slice(8);
      if (getAncientMap(cm)) openCompare(cm);
      return;
    }
    if (h.indexOf("view:") === 0) {
      var vm = h.slice(5);
      if (getAncientMap(vm)) setActiveMap(vm, true);
      return;
    }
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

  /* Load offline-cached atlas JSON and initialize */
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
      ANCIENT_MAPS.forEach(function (am) {
        (am.nodes || []).forEach(function (n) {
          n._search = (n.name + " " + n.orig + " " + n.ref + " " + n.desc + " " + n.cmp).toLowerCase();
        });
      });
      initCompareSvgs();
      syncMapBarPills();
      drawSingleMap();
      renderInspector();
      renderDirectory();
      renderAncientMaps();
      applyHash();
      window.addEventListener("hashchange", applyHash);
    })
    .catch(function (err) {
      document.getElementById("at-banner").textContent = "Could not load atlas data (" + err.message + ").";
    });
})();
