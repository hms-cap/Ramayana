(function () {
  "use strict";
  var T = window.Translit;
  var q = document.getElementById("q"), edSel = document.getElementById("ed"), kf = document.getElementById("kf");
  var status = document.getElementById("status"), list = document.getElementById("results");
  var refBox = document.getElementById("ref-hit"), chBox = document.getElementById("ch-hits"), stBox = document.getElementById("st-hits");
  var moreWrap = document.getElementById("more-wrap"), moreBtn = document.getElementById("more-btn");
  var cache = {}, timer = null, PAGE = 100, WROOT = document.body.dataset.wroot || "../";
  var ROOT = document.body.dataset.root || WROOT;
  var WORK = document.body.dataset.work || "ram";
  var GITA = WORK === "gita";   // one unit: refs are adhyāya.verse and the filter picks an adhyāya
  var currentHits = [], shownCount = 0, currentEd = "", currentHlKeys = [];

  function loadIndex(ed) {
    if (cache[ed]) return cache[ed];
    status.textContent = "Loading the search index…";
    cache[ed] = fetch(WROOT + "data/search-" + ed + ".json").then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (rows) {
      return rows.map(function (r) { return { k: r[0], s: r[1], v: r[2], slp1: r[3], key: T.looseForIndex(r[3]) }; });
    });
    cache[ed].catch(function () { delete cache[ed]; });
    return cache[ed];
  }

  function activeScripts() {
    var s = document.documentElement.dataset.script || (window.VRPrefs && window.VRPrefs.get().script) || "knda";
    if (s === "knda-deva") return [["knda", "sa-Knda"], ["deva", "sa-Deva"]];
    if (s === "all") return [["knda", "sa-Knda"], ["deva", "sa-Deva"], ["iast", "sa-Latn"]];
    if (s === "deva") return [["deva", "sa-Deva"]];
    if (s === "iast") return [["iast", "sa-Latn"]];
    return [["knda", "sa-Knda"]];
  }

  function spacedLoose(slp1) {
    return slp1.split(/[\s/]+/).map(function (w) { return T.looseForIndex(w); }).filter(Boolean).join(" ");
  }

  function lineParts(slp1, script, ref) {
    var savarna = !!(window.VRPrefs && window.VRPrefs.get().savarna);
    var parts = slp1.split(" / ");
    return parts.map(function (p, i) {
      var t = T.render(p, script, savarna);
      var nb = "\u00a0";
      var suffix = script === "iast"
        ? (i === parts.length - 1 ? nb + "||" + nb + ref + nb + "||" : nb + "|")
        : (i === parts.length - 1 ? nb + "॥" + nb + T.digits(ref, script) + nb + "॥" : nb + "।");
      return { text: t, suffix: suffix };
    });
  }

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  // Highlight matching words without ever splitting an Indic grapheme cluster
  function appendHighlighted(parent, text, script, keys) {
    if (!keys || !keys.length) { parent.appendChild(document.createTextNode(text)); return; }
    var words = text.split(" ");
    var wordKeys = words.map(function (w) {
      return T.looseForIndex(script === "iast" ? T.iastToSlp1(w) : T.brahmicToSlp1(w));
    });
    var marks = new Array(words.length);
    for (var i = 0; i < words.length; i++) {
      var wk = wordKeys[i];
      if (!wk) continue;
      for (var j = 0; j < keys.length; j++) {
        if (keys[j].length >= 2 && wk.indexOf(keys[j]) >= 0) { marks[i] = true; break; }
      }
      if (!marks[i] && i + 1 < words.length) {
        var pair = wk + wordKeys[i + 1];
        for (var j2 = 0; j2 < keys.length; j2++) {
          if (keys[j2].length >= 3 && pair.indexOf(keys[j2]) >= 0 && wk.indexOf(keys[j2]) < 0 && wordKeys[i + 1].indexOf(keys[j2]) < 0) {
            marks[i] = true; marks[i + 1] = true; break;
          }
        }
      }
    }
    for (var idx = 0; idx < words.length; idx++) {
      if (idx > 0) parent.appendChild(document.createTextNode(" "));
      if (marks[idx]) parent.appendChild(el("mark", "s-hl", words[idx]));
      else parent.appendChild(document.createTextNode(words[idx]));
    }
  }

  function renderSlice(start, end) {
    var scs = activeScripts();
    var frag = document.createDocumentFragment();
    for (var i = start; i < end && i < currentHits.length; i++) {
      var h = currentHits[i];
      var ref = GITA ? (h.s === 0 ? String(h.v) : h.s + "." + h.v) : h.k + "." + h.s + "." + h.v;
      var li = el("li"), a = el("a", "ref", ref);
      a.href = WROOT + currentEd + "/" + h.k + "/" + h.s + "/#v" + h.v;
      li.appendChild(a);
      scs.forEach(function (sc) {
        var d = el("div", "t t-" + sc[0]); d.lang = sc[1];
        var p = el("p");
        lineParts(h.slp1, sc[0], ref).forEach(function (lp) {
          var sp = el("span", "ln");
          appendHighlighted(sp, lp.text, sc[0], currentHlKeys);
          sp.appendChild(document.createTextNode(lp.suffix));
          p.appendChild(sp);
        });
        d.appendChild(p); li.appendChild(d);
      });
      frag.appendChild(li);
    }
    list.appendChild(frag);
    shownCount = Math.min(end, currentHits.length);
    if (moreWrap && moreBtn) {
      var rem = currentHits.length - shownCount;
      moreWrap.hidden = rem <= 0;
      if (rem > 0) moreBtn.textContent = "Show " + Math.min(PAGE, rem) + " more (" + rem.toLocaleString() + " remaining)";
    }
    status.textContent = currentHits.length === 0 ? "No verses match. Try fewer letters, or a different spelling." :
      currentHits.length > shownCount ? currentHits.length.toLocaleString() + " verses match; showing the first " + shownCount + "." :
      currentHits.length.toLocaleString() + (currentHits.length === 1 ? " verse matches." : " verses match.");
  }

  function show(hits, ed, hlKeys) {
    list.textContent = "";
    currentHits = hits;
    currentEd = ed;
    currentHlKeys = hlKeys || [];
    shownCount = 0;
    renderSlice(0, PAGE);
  }

  // Parse direct verse or chapter reference (e.g. "2.47", "1.1.1", "12.1")
  function parseRef(raw) {
    var m = raw.match(/^(\d+)\.(\d+)(?:\.(\d+))?$/);
    if (!m) return null;
    if (GITA) {
      if (m[3]) return null;
      return { k: 1, s: +m[1], v: +m[2], ref: m[1] + "." + m[2], isVerse: true };
    }
    if (m[3]) return { k: +m[1], s: +m[2], v: +m[3], ref: m[1] + "." + m[2] + "." + m[3], isVerse: true };
    return { k: +m[1], s: +m[2], v: 0, ref: m[1] + "." + m[2], isVerse: false };
  }

  function showRefJump(raw, ed) {
    if (!refBox) return false;
    var r = parseRef(raw);
    if (!r) { refBox.hidden = true; refBox.textContent = ""; return false; }
    refBox.textContent = "";
    refBox.hidden = false;
    refBox.appendChild(el("p", "st-hits-t", r.isVerse ? "Go to verse" : "Go to chapter"));
    var a = el("a", "st-hit");
    a.href = WROOT + ed + "/" + r.k + "/" + r.s + "/" + (r.isVerse ? "#v" + r.v : "");
    a.appendChild(el("b", null, (r.isVerse ? "Verse " : "Chapter ") + r.ref));
    a.appendChild(el("small", null, edSel.options[edSel.selectedIndex].textContent + " → Open directly"));
    refBox.appendChild(a);
    // Also show matching verse preview from the index if it's a verse ref
    loadIndex(ed).then(function (rows) {
      if (q.value.trim() !== raw) return;
      var hits = rows.filter(function (row) {
        return row.k === r.k && row.s === r.s && (!r.isVerse || row.v === r.v);
      });
      if (hits.length) show(hits, ed, []);
      else { list.textContent = ""; if (moreWrap) moreWrap.hidden = true; status.textContent = "Reference " + r.ref + " was not found in this edition."; }
    }, function () { status.textContent = ""; });
    return true;
  }

  // Build exact SLP1 token for diacritic/Brahmic exact-match boosting
  function exactSlp1(tok) {
    var t = tok.normalize("NFC").trim();
    if (/[ऀ-ॿಀ-೿]/.test(t)) return T.brahmicToSlp1(t).replace(/[^A-Za-z]/g, "");
    if (/[^\x00-\x7F]/.test(t)) return T.iastToSlp1(t).replace(/[^A-Za-z]/g, "");
    return "";
  }

  function run() {
    var raw = q.value.trim(), ed = edSel.value, k = kf.value ? +kf.value : 0;
    var params = new URLSearchParams();
    if (raw) params.set("q", raw);
    if (ed !== edSel.options[0].value) params.set("ed", ed);
    if (k) params.set("k", k);
    history.replaceState(null, "", params.toString() ? "?" + params : location.pathname);
    stotras(raw);
    characters(raw);
    if (!raw) {
      if (refBox) refBox.hidden = true;
      if (moreWrap) moreWrap.hidden = true;
      list.textContent = ""; status.textContent = ""; return;
    }
    if (showRefJump(raw, ed)) return;

    var rawTokens = raw.split(/\s+/).filter(Boolean);
    var joinedVariants = T.queryVariants(raw);
    var tokenSpecs = rawTokens.map(function (tok) {
      return { raw: tok, vars: T.queryVariants(tok), exact: exactSlp1(tok) };
    }).filter(function (ts) { return ts.vars.length && ts.vars[0].length >= 2; });

    var primaryJoined = joinedVariants[0] || "";
    if (primaryJoined.length < 2 && !tokenSpecs.length) {
      if (moreWrap) moreWrap.hidden = true;
      list.textContent = ""; status.textContent = "Type at least two letters."; return;
    }

    var hlKeys = [];
    tokenSpecs.forEach(function (ts) { ts.vars.forEach(function (v) { if (hlKeys.indexOf(v) < 0) hlKeys.push(v); }); });
    joinedVariants.forEach(function (v) { if (hlKeys.indexOf(v) < 0) hlKeys.push(v); });

    loadIndex(ed).then(function (rows) {
      if (q.value.trim() !== raw) return;
      // 5 tiers: 4=exact diacritic/script, 3=primary word-start, 2v=variant word-start, 2=primary substring, 1=variant substring
      var b4 = [], b3 = [], b2v = [], b2 = [], b1 = [];
      var multi = tokenSpecs.length > 1;
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        if (k && (GITA ? r.s : r.k) !== k) continue;
        var rk = r.key;
        var matched = false, usedVariant = false;

        // 1. Check spaceless joined match (catches sandhi-joined phrases like "karma yoga" -> "karmayoga")
        if (primaryJoined.length >= 2 && rk.indexOf(primaryJoined) >= 0) {
          matched = true;
        } else if (multi) {
          // 2. Multi-word AND: every token must match somewhere in the verse
          var allOk = true, anyVar = false;
          for (var t = 0; t < tokenSpecs.length; t++) {
            var vs = tokenSpecs[t].vars;
            if (rk.indexOf(vs[0]) >= 0) continue;
            var vHit = false;
            for (var vi = 1; vi < vs.length; vi++) {
              if (rk.indexOf(vs[vi]) >= 0) { vHit = true; anyVar = true; break; }
            }
            if (!vHit) { allOk = false; break; }
          }
          if (allOk) { matched = true; usedVariant = anyVar; }
        } else {
          // 3. Single token phonetic variants (e.g. krushna -> krisna, gnana -> jnana, aum -> om)
          for (var jv = 1; jv < joinedVariants.length; jv++) {
            if (joinedVariants[jv].length >= 2 && rk.indexOf(joinedVariants[jv]) >= 0) {
              matched = true; usedVariant = true; break;
            }
          }
        }
        if (!matched) continue;

        if (usedVariant) {
          var spv = " " + spacedLoose(r.slp1) + " ";
          var wbv = tokenSpecs.length
            ? tokenSpecs.every(function (ts) { return ts.vars.some(function (v) { return spv.indexOf(" " + v) >= 0; }); })
            : joinedVariants.some(function (v) { return v.length >= 2 && spv.indexOf(" " + v) >= 0; });
          (wbv ? b2v : b1).push(r);
          continue;
        }

        // Rank primary hits: check exact SLP1 (if non-ASCII query) and word-boundary match
        var tier = 2;
        var hasExact = tokenSpecs.length > 0 && tokenSpecs.every(function (ts) { return ts.exact.length >= 2; });
        if (hasExact) {
          var slpPad = " " + r.slp1.replace(/\//g, " ") + " ";
          var allExact = tokenSpecs.every(function (ts) { return slpPad.indexOf(ts.exact) >= 0; });
          if (allExact) tier = 4;
        }
        if (tier < 4) {
          var sp = " " + spacedLoose(r.slp1) + " ";
          var wb = false;
          if (tokenSpecs.length) {
            wb = tokenSpecs.every(function (ts) { return sp.indexOf(" " + ts.vars[0]) >= 0; });
          } else if (primaryJoined.length >= 2) {
            wb = sp.indexOf(" " + primaryJoined) >= 0;
          }
          if (wb) tier = 3;
        }
        if (tier === 4) b4.push(r);
        else if (tier === 3) b3.push(r);
        else b2.push(r);
      }
      var hits = b4.concat(b3, b2v, b2, b1);
      show(hits, ed, hlKeys);
    }, function () { status.textContent = "The search index could not be loaded. Check your connection and search again."; });
  }

  // Characters whose name or epithets match: uses names.json already built by build_characters()
  var charWork = WORK === "ram" ? "ram" : "mbh", charsCache = null;
  function characters(raw) {
    if (!chBox) return;
    var vars = T.queryVariants(raw);
    if (!raw || !vars.length || vars[0].length < 3 || /^\d/.test(raw)) { chBox.hidden = true; return; }
    if (!charsCache) {
      charsCache = fetch(ROOT + "appendix/characters/" + charWork + "/names.json")
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) {
          if (!d || !d.c || !d.s) return [];
          return d.s.map(function (entry) {
            var id = entry[0], names = d.c[id];
            if (!names) return null;
            var sp = " " + spacedLoose(entry[1]) + " ";
            return { id: id, names: names, key: T.looseForIndex(entry[1]), sp: sp };
          }).filter(Boolean);
        })
        .catch(function () { charsCache = null; return []; });
    }
    charsCache.then(function (rows) {
      if (q.value.trim() !== raw) return;
      var sc = (window.VRPrefs && window.VRPrefs.get().script) || "knda";
      if (sc === "all") sc = "knda"; else if (sc.indexOf("-") > 0) sc = sc.split("-")[0];
      var scIdx = sc === "knda" ? 1 : sc === "deva" ? 2 : 0;
      var exact = [], sub = [];
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i], hit = 0;
        for (var vi = 0; vi < vars.length; vi++) {
          if (r.sp.indexOf(" " + vars[vi] + " ") >= 0 || r.sp.indexOf(" " + vars[vi]) >= 0) { hit = 2; break; }
          if (r.key.indexOf(vars[vi]) >= 0) hit = 1;
        }
        if (hit === 2) exact.push(r);
        else if (hit === 1) sub.push(r);
      }
      var hits = exact.concat(sub).slice(0, 4);
      chBox.textContent = ""; chBox.hidden = !hits.length;
      if (!hits.length) return;
      chBox.appendChild(el("p", "st-hits-t", "Characters"));
      hits.forEach(function (r) {
        var a = el("a", "st-hit"); a.href = ROOT + "appendix/characters/" + charWork + "/" + r.id + "/";
        a.appendChild(el("b", null, r.names[scIdx] || r.names[0]));
        a.appendChild(el("small", null, r.names[0] + " · " + (charWork === "ram" ? "Rāmāyaṇa" : "Mahābhārata")));
        chBox.appendChild(a);
      });
    });
  }

  // Stotras whose name, English title, singer or deity match: keys precomputed once on fetch.
  var stot = null;
  function stotras(raw) {
    if (!stBox) return;
    var vars = T.queryVariants(raw), low = raw.toLowerCase();
    if (!raw || !vars.length || vars[0].length < 3 || /^\d/.test(raw)) { stBox.hidden = true; return; }
    if (!stot) {
      stot = fetch(ROOT + "data/stotras.json")
        .then(function (r) { return r.json(); })
        .then(function (rows) {
          return rows.map(function (r) {
            return { r: r, k: T.looseForIndex(T.iastToSlp1([r.n, r.by, r.to].join(" ").toLowerCase())), elow: r.e.toLowerCase() };
          });
        })
        .catch(function () { stot = null; return []; });
    }
    stot.then(function (rows) {
      if (q.value.trim() !== raw) return;
      var sc = (window.VRPrefs && window.VRPrefs.get().script) || "knda";
      if (sc === "all") sc = "knda"; else if (sc.indexOf("-") > 0) sc = sc.split("-")[0];
      var hits = rows.filter(function (item) {
        if (item.elow.indexOf(low) >= 0) return true;
        for (var vi = 0; vi < vars.length; vi++) {
          if (item.k.indexOf(vars[vi]) >= 0) return true;
        }
        return false;
      }).slice(0, 6);
      stBox.textContent = ""; stBox.hidden = !hits.length;
      if (!hits.length) return;
      stBox.appendChild(el("p", "st-hits-t", "Stotras, gītās and tales"));
      hits.forEach(function (item) {
        var r = item.r;
        var a = el("a", "st-hit"); a.href = ROOT + (r.l || "appendix/stotras/") + "#" + r.id;
        a.appendChild(el("b", null, T.render(T.iastToSlp1(r.n), sc, false)));
        a.appendChild(el("small", null, r.e + " · " + (r.t === "g" ? "Gītā · " : r.t === "u" ? "Upākhyāna · " : "") + (r.w === "mbh" ? "Mahābhārata" : "Rāmāyaṇa")));
        stBox.appendChild(a);
      });
    });
  }

  function schedule() { clearTimeout(timer); timer = setTimeout(run, 180); }
  q.addEventListener("input", schedule);
  edSel.addEventListener("change", run);
  kf.addEventListener("change", run);
  if (moreBtn) moreBtn.addEventListener("click", function () { renderSlice(shownCount, shownCount + PAGE); });
  document.addEventListener("prefs-changed", function () { if (q.value.trim()) run(); });

  var p = new URLSearchParams(location.search);
  if (p.get("ed")) edSel.value = p.get("ed");
  if (p.get("k")) kf.value = p.get("k");
  if (p.get("q")) { q.value = p.get("q"); run(); }
})();
