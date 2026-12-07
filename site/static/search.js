(function () {
  "use strict";
  var T = window.Translit;
  var U = window.SearchUtil;

  var q = document.getElementById("q");
  var wf = document.getElementById("wf"), edSel = document.getElementById("ed"), kf = document.getElementById("kf");
  var mf = document.getElementById("mf"), spf = document.getElementById("spf");
  var broadEl = document.getElementById("broad"), broadWrap = document.getElementById("broad-wrap"), fReset = document.getElementById("f-reset");
  var modeSeg = document.getElementById("mode-seg"), hint = document.getElementById("s-hint");
  var tipsBox = document.getElementById("s-tips"), refBox = document.getElementById("ref-hit"), altBox = document.getElementById("alt-hit");
  var chBox = document.getElementById("ch-hits"), stBox = document.getElementById("st-hits");
  var status = document.getElementById("status"), list = document.getElementById("results");
  var moreWrap = document.getElementById("more-wrap"), moreBtn = document.getElementById("more-btn");

  var WROOT = document.body.dataset.wroot || "../";
  var ROOT = document.body.dataset.root || WROOT;
  var WORK = document.body.dataset.work || "ram";
  var ROOT_ABS = new URL(ROOT, location.href).href;

  var WORKS = {
    gita: { id: "gita", label: "Gītā", pre: "gita/", baseUrl: ROOT_ABS + "gita/" },
    ram:  { id: "ram",  label: "Rāmāyaṇa", pre: "", baseUrl: ROOT_ABS },
    mbh:  { id: "mbh",  label: "Mahābhārata", pre: "mbh/", baseUrl: ROOT_ABS + "mbh/" }
  };

  var QUICK_TIPS = {
    ram: [
      { label: "sītā", q: "sita", m: "sanskrit" },
      { label: "rāma lakṣmaṇa", q: "rama lakshmana", m: "sanskrit" },
      { label: "1.1.1", q: "1.1.1", m: "sanskrit" },
      { label: "golden deer", q: "golden deer", m: "meaning" },
      { label: "ಸೇತುವೆ (bridge)", q: "ಸೇತುವೆ", m: "meaning" }
    ],
    mbh: [
      { label: "dharmakṣetre", q: "dharmaksetre", m: "sanskrit" },
      { label: "bhīṣma dharma", q: "bhishma dharma", m: "sanskrit" },
      { label: "6.25.1", q: "6.25.1", m: "sanskrit" },
      { label: "dice game", q: "dice", m: "meaning" },
      { label: "ಧರ್ಮ (meaning)", q: "ಧರ್ಮ", m: "meaning" }
    ],
    gita: [
      { label: "karmaṇy eva", q: "karmany eva", m: "sanskrit" },
      { label: "sthitaprajña", q: "sthitaprajna", m: "sanskrit" },
      { label: "2.47", q: "2.47", m: "sanskrit" },
      { label: "detachment", q: "detachment", m: "meaning" },
      { label: "ವೈರಾಗ್ಯ", q: "ವೈರಾಗ್ಯ", m: "meaning" }
    ]
  };

  var RECENT_KEY = "vr.search.recent";
  var SLP_CONS = /[kKgGNcCjJYwWqQRtTdDnpPbBmyrlvzSshL]$/;
  var SLP_VOWEL = /^[aAiIuUfFxXeEoO]/;
  var mode = "sanskrit";
  var timer = null, reqSeq = 0, activeRunId = 0;
  var shownCount = 0, totalCount = 0, currentEd = "", currentMode = "sanskrit";
  var currentHlKeys = [], currentLooseKeys = [], currentAllowPhrase = false, currentBroad = false;
  var currentEnToks = [], currentKnToks = [], currentAllWorks = false;
  var anvCache = {};

  // ---------- Worker RPC ----------
  var worker = null, rpcId = 0, rpcPending = {};
  function getWorker() {
    if (worker) return worker;
    worker = new Worker(ROOT_ABS + "static/search-worker.js");
    worker.onmessage = function (ev) {
      var d = ev.data || {}, cb = rpcPending[d.id];
      if (!cb) return;
      delete rpcPending[d.id];
      if (d.ok) cb.res(d); else cb.rej(new Error(d.error || "Worker error"));
    };
    worker.onerror = function (err) {
      Object.keys(rpcPending).forEach(function (k) { rpcPending[k].rej(err); delete rpcPending[k]; });
    };
    return worker;
  }

  function callWorker(payload) {
    return new Promise(function (res, rej) {
      var id = ++rpcId;
      rpcPending[id] = { res: res, rej: rej };
      payload.id = id;
      getWorker().postMessage(payload);
    });
  }

  function selectedWorks() {
    if (wf && wf.value === "all") return [WORKS.gita, WORKS.ram, WORKS.mbh];
    return [WORKS[WORK]];
  }

  function workHref(workId) { return ROOT + WORKS[workId].pre; }
  function pageSize() { return mode === "meaning" ? 30 : 100; }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function activeScripts() {
    var s = document.documentElement.dataset.script || (window.VRPrefs && window.VRPrefs.get().script) || "knda";
    if (s === "knda-deva") return [["knda", "sa-Knda"], ["deva", "sa-Deva"]];
    if (s === "all") return [["knda", "sa-Knda"], ["deva", "sa-Deva"], ["iast", "sa-Latn"]];
    if (s === "deva") return [["deva", "sa-Deva"]];
    if (s === "iast") return [["iast", "sa-Latn"]];
    return [["knda", "sa-Knda"]];
  }

  function endSuffix(script, ref, isLast) {
    var nb = "\u00a0";
    if (script === "iast") return isLast ? nb + "||" + nb + ref + nb + "||" : nb + "|";
    return isLast ? nb + "॥" + nb + T.digits(ref, script) + nb + "॥" : nb + "।";
  }

  // Match SLP1 words against search keys with precision word-start (or loose substring in broad mode).
  // Renders Kannada/Devanāgarī without over-highlighting consonant-final preceding words (e.g. ವೃತ್ತಮ್<mark>ಸೀತಾಯಾಃ</mark>).
  function renderHighlightedSlpLine(parent, slpLine, script, savarna, isBroadHit, prose) {
    var slpWords = slpLine.trim().split(/\s+/).filter(Boolean);
    var keys = isBroadHit ? currentLooseKeys : currentHlKeys;
    var useSub = isBroadHit || currentAllowPhrase;
    var marks = new Array(slpWords.length);

    if (keys && keys.length) {
      var wKeys = slpWords.map(function (w) { return isBroadHit ? T.looseForIndex(w) : T.searchKey(w); });
      for (var i = 0; i < slpWords.length; i++) {
        var wk = wKeys[i];
        if (!wk) continue;
        for (var j = 0; j < keys.length; j++) {
          var k = keys[j];
          if (k.length < 2) continue;
          if (!useSub) {
            if (wk.indexOf(k) === 0) { marks[i] = true; break; }
          } else if (wk.indexOf(k) >= 0) {
            marks[i] = true; break;
          }
        }
        // Adjacent-word pair highlight ONLY for multi-word / long phrase / broad queries — never single words!
        if (useSub && !marks[i] && i + 1 < slpWords.length) {
          var pair = wk + wKeys[i + 1];
          for (var j2 = 0; j2 < keys.length; j2++) {
            var k2 = keys[j2];
            if (k2.length >= 4 && pair.indexOf(k2) >= 0 && wk.indexOf(k2) < 0 && wKeys[i + 1].indexOf(k2) < 0) {
              marks[i] = true; marks[i + 1] = true; break;
            }
          }
        }
      }
    }

    var renderFn = prose ? T.renderProse : T.render;
    if (script === "iast" || prose) {
      for (var w = 0; w < slpWords.length; w++) {
        if (w > 0) parent.appendChild(document.createTextNode(" "));
        var txt = renderFn(slpWords[w], script, savarna);
        if (marks[w]) parent.appendChild(el("mark", "s-hl", txt));
        else parent.appendChild(document.createTextNode(txt));
      }
      return;
    }

    // Brahmic verse rendering: keep vowel-fused akṣaras (C + V) together, and join C + C natively
    // when highlight states match; split cleanly at C | C when only one side is highlighted!
    var i2 = 0;
    while (i2 < slpWords.length) {
      var grp = [slpWords[i2]];
      var grpMark = !!marks[i2];
      var sepBefore = i2 > 0 && !(SLP_CONS.test(slpWords[i2 - 1]) || slpWords[i2].charAt(0) === "'");
      while (i2 + 1 < slpWords.length) {
        var cur = slpWords[i2], nxt = slpWords[i2 + 1];
        var consJoin = SLP_CONS.test(cur);
        var avagJoin = nxt.charAt(0) === "'";
        if (!consJoin && !avagJoin) break;
        var vowelFuse = consJoin && SLP_VOWEL.test(nxt);
        // Must fuse C+V or avagraha to preserve valid Brahmic akṣara; fuse C+C when highlight states match
        if (vowelFuse || avagJoin || (!!marks[i2 + 1] === grpMark)) {
          i2++;
          grp.push(nxt);
          if (marks[i2]) grpMark = true;
        } else {
          break;
        }
      }
      if (sepBefore) parent.appendChild(document.createTextNode(" "));
      var rendered = T.render(grp.join(" "), script, savarna);
      if (grpMark) parent.appendChild(el("mark", "s-hl", rendered));
      else parent.appendChild(document.createTextNode(rendered));
      i2++;
    }
  }

  // Highlight English or Kannada meaning text at word level
  function appendHighlightedMeaning(parent, text, lang, toks) {
    if (!toks || !toks.length || !text) { parent.appendChild(document.createTextNode(text || "")); return; }
    var parts = text.split(/(\s+)/);
    for (var i = 0; i < parts.length; i++) {
      var tok = parts[i];
      if (!tok || /^\s+$/.test(tok)) { parent.appendChild(document.createTextNode(tok)); continue; }
      var hit = false;
      if (lang === "en") {
        var norm = U.stripDiacritics(tok).replace(/[^a-z]/g, "");
        var st = U.enStem(norm);
        for (var j = 0; j < toks.length; j++) {
          if (st === toks[j] || norm.indexOf(toks[j]) === 0 || (toks[j].length >= 4 && st.indexOf(toks[j]) === 0)) { hit = true; break; }
        }
      } else {
        var kclean = tok.normalize("NFC").replace(/[^\u0C80-\u0CFF]/g, "");
        var kst = U.knStem(kclean);
        for (var k = 0; k < toks.length; k++) {
          if (kst === toks[k] || kst.indexOf(toks[k]) === 0 || kclean.indexOf(toks[k]) === 0) { hit = true; break; }
        }
      }
      if (hit) parent.appendChild(el("mark", "s-hl", tok));
      else parent.appendChild(document.createTextNode(tok));
    }
  }

  function fetchAnvaya(url) {
    if (anvCache[url]) return anvCache[url];
    anvCache[url] = fetch(url).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    return anvCache[url];
  }

  function fillSnippets(items, runId) {
    if (!items.length) return;
    var byUrl = {};
    items.forEach(function (it) {
      if (!byUrl[it.url]) byUrl[it.url] = [];
      byUrl[it.url].push(it);
    });
    var savarna = !!(window.VRPrefs && window.VRPrefs.get().savarna);
    var sc = activeScripts()[0][0];
    Object.keys(byUrl).forEach(function (url) {
      fetchAnvaya(url).then(function (data) {
        if (runId !== activeRunId || !data || !data.verses) return;
        byUrl[url].forEach(function (it) {
          var entry = data.verses[String(it.vn)];
          if (!entry) return;
          it.box.textContent = "";
          if (it.kind === "meaning") {
            if (entry.kn) {
              var pk = el("p", "s-m-kn"); pk.lang = "kn";
              appendHighlightedMeaning(pk, entry.kn, "kn", currentKnToks);
              it.box.appendChild(pk);
            }
            if (entry.en) {
              var pe = el("p", "s-m-en"); pe.lang = "en";
              appendHighlightedMeaning(pe, entry.en, "en", currentEnToks);
              it.box.appendChild(pe);
            }
          } else if (it.kind === "anv" && entry.a) {
            var pa = el("p", "s-anv-line");
            pa.appendChild(el("span", "s-anv-lbl", "Anvaya: "));
            renderHighlightedSlpLine(pa, entry.a, sc, savarna, false, true);
            it.box.appendChild(pa);
          }
          it.box.hidden = !it.box.childNodes.length;
        });
      });
    });
  }

  function renderHits(hits, append, runId) {
    if (!append) { list.textContent = ""; shownCount = 0; }
    var scs = activeScripts();
    var savarna = !!(window.VRPrefs && window.VRPrefs.get().savarna);
    var frag = document.createDocumentFragment();
    var snippetQueue = [];

    for (var i = 0; i < hits.length; i++) {
      var h = hits[i];
      var isGita = h.w === "gita";
      var ref = isGita ? (h.s === 0 ? String(h.v) : h.s + "." + h.v) : h.k + "." + h.s + "." + h.v;
      var li = el("li");
      var head = el("div", "s-head");
      var a = el("a", "ref", ref);
      a.href = workHref(h.w) + currentEd + "/" + h.k + "/" + h.s + "/#v" + h.v;
      head.appendChild(a);
      if (currentAllWorks) head.appendChild(el("span", "s-badge s-badge-w", WORKS[h.w].label));
      if (h.sp) head.appendChild(el("span", "s-meta", h.sp));
      if (h.m && h.m !== "Anuṣṭubh") head.appendChild(el("span", "s-meta", h.m));
      if (h.anv) head.appendChild(el("span", "s-badge s-badge-anv", "Anvaya / root"));
      if (h.broad) head.appendChild(el("span", "s-badge", "Broad"));
      li.appendChild(head);

      var slpLines = h.slp1.split(" / ");
      scs.forEach(function (sc) {
        var d = el("div", "t t-" + sc[0]); d.lang = sc[1];
        var p = el("p");
        slpLines.forEach(function (slpLine, liIdx) {
          var sp = el("span", "ln");
          if (currentMode === "sanskrit") renderHighlightedSlpLine(sp, slpLine, sc[0], savarna, !!h.broad, false);
          else sp.appendChild(document.createTextNode(T.render(slpLine, sc[0], savarna)));
          sp.appendChild(document.createTextNode(endSuffix(sc[0], ref, liIdx === slpLines.length - 1)));
          p.appendChild(sp);
        });
        d.appendChild(p); li.appendChild(d);
      });

      if (currentMode === "meaning" || h.anv) {
        var box = el("div", currentMode === "meaning" ? "s-meaning" : "s-anv");
        box.hidden = true;
        li.appendChild(box);
        var url, vn;
        if (h.anvRef) {
          url = workHref(h.w) + "vu/" + h.anvRef[0] + "/" + h.anvRef[1] + "/anvaya.json";
          vn = h.anvRef[2];
        } else {
          url = workHref(h.w) + currentEd + "/" + h.k + "/" + h.s + "/anvaya.json";
          vn = h.v;
        }
        snippetQueue.push({ url: url, vn: vn, box: box, kind: currentMode === "meaning" ? "meaning" : "anv" });
      }

      frag.appendChild(li);
    }
    list.appendChild(frag);
    shownCount += hits.length;
    fillSnippets(snippetQueue, runId);

    if (moreWrap && moreBtn) {
      var rem = totalCount - shownCount;
      moreWrap.hidden = rem <= 0;
      if (rem > 0) moreBtn.textContent = "Show " + Math.min(pageSize(), rem) + " more (" + rem.toLocaleString() + " remaining)";
    }
  }

  var lastByWork = null, lastAnvCount = 0;
  function updateStatus(anvCount, byWork) {
    if (anvCount !== undefined) lastAnvCount = anvCount;
    if (byWork !== undefined) lastByWork = byWork;
    if (totalCount === 0) {
      status.textContent = currentMode === "meaning"
        ? "No translations match. Try another English or Kannada word, or switch to Sanskrit search."
        : "No exact Sanskrit word matches. Try Broad match (for s/ś/ṣ or substrings) or Meaning search.";
      return;
    }
    var base = totalCount > shownCount
      ? totalCount.toLocaleString() + " verses match; showing the first " + shownCount + "."
      : totalCount.toLocaleString() + (totalCount === 1 ? " verse matches." : " verses match.");
    if (currentAllWorks && lastByWork) {
      var parts = ["gita", "ram", "mbh"].filter(function (w) { return lastByWork[w] > 0; })
        .map(function (w) { return WORKS[w].label + ": " + lastByWork[w].toLocaleString(); });
      if (parts.length) base += " (" + parts.join(" · ") + ")";
    } else if (currentMode === "sanskrit" && lastAnvCount > 0) {
      base += " (Includes " + lastAnvCount.toLocaleString() + " via sandhi-split Anvaya / grammatical root.)";
    }
    status.textContent = base;
  }

  // ---------- Recent searches & quick-try chips ----------
  function getRecent() {
    try { return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]") || []; }
    catch (_) { return []; }
  }
  function saveRecent(raw, m) {
    if (!raw || raw.length < 2) return;
    var arr = getRecent().filter(function (x) { return !(x.q === raw && x.m === m); });
    arr.unshift({ q: raw, m: m });
    try { localStorage.setItem(RECENT_KEY, JSON.stringify(arr.slice(0, 5))); } catch (_) {}
  }
  function renderTips() {
    if (!tipsBox) return;
    if (q.value.trim()) { tipsBox.hidden = true; return; }
    tipsBox.textContent = "";
    tipsBox.hidden = false;
    var rec = getRecent();
    if (rec.length) {
      var rRow = el("div", "s-tip-row");
      rRow.appendChild(el("span", "s-tip-lbl", "Recent:"));
      rec.forEach(function (item) {
        var b = el("button", "s-chip", item.q + (item.m === "meaning" ? " · meaning" : ""));
        b.type = "button";
        b.addEventListener("click", function () { setMode(item.m || "sanskrit", false); q.value = item.q; run(); });
        rRow.appendChild(b);
      });
      var clr = el("button", "s-tip-clr", "Clear");
      clr.type = "button";
      clr.addEventListener("click", function () { try { localStorage.removeItem(RECENT_KEY); } catch (_) {} renderTips(); });
      rRow.appendChild(clr);
      tipsBox.appendChild(rRow);
    }
    var qRow = el("div", "s-tip-row");
    qRow.appendChild(el("span", "s-tip-lbl", "Try:"));
    (QUICK_TIPS[WORK] || QUICK_TIPS.ram).forEach(function (item) {
      var b = el("button", "s-chip", item.label);
      b.type = "button";
      b.addEventListener("click", function () { setMode(item.m, false); q.value = item.q; run(); });
      qRow.appendChild(b);
    });
    tipsBox.appendChild(qRow);
  }

  // ---------- Mode & facet metadata ----------
  function setMode(m, triggerRun) {
    mode = m === "meaning" ? "meaning" : "sanskrit";
    if (modeSeg) {
      Array.prototype.forEach.call(modeSeg.querySelectorAll("button[data-mode]"), function (b) {
        b.setAttribute("aria-pressed", b.dataset.mode === mode ? "true" : "false");
      });
    }
    if (broadWrap) broadWrap.hidden = mode !== "sanskrit";
    if (hint) {
      hint.innerHTML = mode === "meaning"
        ? "Meaning mode searches English and Kannada translations (<em>tātparya</em>) across all verses — try <em>detachment</em>, <em>golden deer</em>, <em>ವೈರಾಗ್ಯ</em>, or <em>ಧರ್ಮ</em>."
        : "Sanskrit mode matches whole words, word starts, sandhi-split Anvaya, and grammatical roots while keeping <em>s</em> vs <em>ś/ṣ</em> and <em>kṣ</em> distinct. Check <b>Broad match</b> for loose substring search, or switch to <b>Meaning</b> for English and Kannada translations.";
    }
    if (triggerRun && q.value.trim()) run();
  }

  function updateResetBtn() {
    if (!fReset) return;
    var active = (kf && !kf.hidden && kf.value) || (mf && !mf.hidden && mf.value) ||
      (spf && !spf.hidden && spf.value) || (broadEl && mode === "sanskrit" && broadEl.checked);
    fReset.hidden = !active;
  }

  function populateSelect(sel, defaultLabel, items) {
    if (!sel) return;
    var prev = sel.value;
    sel.textContent = "";
    sel.appendChild(el("option", null, defaultLabel)).value = "";
    items.forEach(function (name) {
      var o = el("option", null, name);
      o.value = name;
      sel.appendChild(o);
    });
    sel.hidden = items.length === 0;
    if (prev && items.indexOf(prev) >= 0) sel.value = prev;
    else sel.value = "";
  }

  function refreshMeta() {
    var works = selectedWorks();
    if (kf) kf.hidden = works.length > 1;
    updateResetBtn();
    return callWorker({ type: "meta", works: works, ed: edSel.value }).then(function (res) {
      populateSelect(mf, "All metres", res.meters || []);
      populateSelect(spf, "All speakers", res.speakers || []);
      updateResetBtn();
    }).catch(function () {});
  }

  // ---------- Direct verse / chapter reference jump ----------
  function parseRef(raw) {
    var m = raw.match(/^(\d+)\.(\d+)(?:\.(\d+(?:\.\d+)?))?$/);
    if (!m) return null;
    if (WORK === "gita") {
      if (m[3]) return null;
      return { k: 1, s: +m[1], v: +m[2], ref: m[1] + "." + m[2], isVerse: true };
    }
    if (m[3]) {
      var v = m[3].indexOf(".") >= 0 ? m[3] : +m[3];
      return { k: +m[1], s: +m[2], v: v, ref: m[1] + "." + m[2] + "." + m[3], isVerse: true };
    }
    return { k: +m[1], s: +m[2], v: 0, ref: m[1] + "." + m[2], isVerse: false };
  }

  function showRefJump(raw, ed, runId) {
    if (!refBox) return false;
    var r = parseRef(raw);
    if (!r) { refBox.hidden = true; refBox.textContent = ""; return false; }
    if (altBox) { altBox.hidden = true; altBox.textContent = ""; }
    refBox.textContent = "";
    refBox.hidden = false;
    refBox.appendChild(el("p", "st-hits-t", r.isVerse ? "Go to verse" : "Go to chapter"));
    var a = el("a", "st-hit");
    a.href = WROOT + ed + "/" + r.k + "/" + r.s + "/" + (r.isVerse ? "#v" + r.v : "");
    a.appendChild(el("b", null, (r.isVerse ? "Verse " : "Chapter ") + r.ref));
    a.appendChild(el("small", null, edSel.options[edSel.selectedIndex].textContent + " → Open directly"));
    refBox.appendChild(a);
    status.textContent = "Loading verse…";
    callWorker({ type: "ref", work: WORKS[WORK], ed: ed, ref: r, page: 100 }).then(function (res) {
      if (runId !== activeRunId) return;
      currentEd = ed; currentMode = "ref"; currentHlKeys = []; currentAllWorks = false;
      totalCount = res.total;
      if (res.total) {
        renderHits(res.slice, false, runId);
        updateStatus(0, null);
      } else {
        list.textContent = ""; if (moreWrap) moreWrap.hidden = true;
        status.textContent = "Reference " + r.ref + " was not found in this edition.";
      }
    }, function () { if (runId === activeRunId) status.textContent = ""; });
    return true;
  }

  // ---------- Cross-mode & Broad suggestion banners ----------
  function showAltBanner(raw, altCount, broadCount) {
    if (!altBox) return;
    altBox.textContent = "";
    var added = false;
    if (mode === "sanskrit" && broadCount > 0 && broadEl && !broadEl.checked) {
      var bBtn = el("button", "s-alt-btn", broadCount.toLocaleString() + (broadCount === 1 ? " verse matches" : " verses match") + " with Broad / loose spelling (s/ś/ṣ or substring) — Enable Broad match →");
      bBtn.type = "button";
      bBtn.addEventListener("click", function () { broadEl.checked = true; run(); });
      altBox.appendChild(bBtn);
      added = true;
    }
    if (mode === "sanskrit" && altCount > 0) {
      var mBtn = el("button", "s-alt-btn", altCount.toLocaleString() + (altCount === 1 ? " verse matches" : " verses match") + " in Meaning search — View meaning results →");
      mBtn.type = "button";
      mBtn.addEventListener("click", function () { setMode("meaning", true); });
      altBox.appendChild(mBtn);
      added = true;
    } else if (mode === "meaning" && totalCount === 0 && raw.length >= 2) {
      var sBtn = el("button", "s-alt-btn", "Try searching “" + raw + "” in Sanskrit text instead →");
      sBtn.type = "button";
      sBtn.addEventListener("click", function () { setMode("sanskrit", true); });
      altBox.appendChild(sBtn);
      added = true;
    }
    altBox.hidden = !added;
  }

  // ---------- Main search dispatch ----------
  function syncUrl(raw, ed, k) {
    var params = new URLSearchParams();
    if (raw) params.set("q", raw);
    if (mode !== "sanskrit") params.set("m", mode);
    if (wf && wf.value === "all") params.set("w", "all");
    if (ed !== edSel.options[0].value) params.set("ed", ed);
    if (k && !(wf && wf.value === "all")) params.set("k", k);
    if (mf && mf.value) params.set("mt", mf.value);
    if (spf && spf.value) params.set("sp", spf.value);
    if (broadEl && mode === "sanskrit" && broadEl.checked) params.set("b", "1");
    history.replaceState(null, "", params.toString() ? "?" + params : location.pathname);
  }

  function run() {
    var raw = q.value.trim(), ed = edSel.value, k = (kf && !kf.hidden && kf.value) ? +kf.value : 0;
    var meterName = (mf && !mf.hidden && mf.value) || "";
    var speakerName = (spf && !spf.hidden && spf.value) || "";
    var allWorks = !!(wf && wf.value === "all");
    var broad = !!(broadEl && mode === "sanskrit" && broadEl.checked);
    var runId = ++reqSeq;
    activeRunId = runId;

    syncUrl(raw, ed, k);
    updateResetBtn();
    renderTips();
    stotras(raw);
    characters(raw, allWorks);

    if (!raw) {
      if (refBox) refBox.hidden = true;
      if (altBox) altBox.hidden = true;
      if (moreWrap) moreWrap.hidden = true;
      list.textContent = ""; status.textContent = ""; return;
    }
    if (showRefJump(raw, ed, runId)) return;

    if (mode === "meaning") {
      var enToks = U.enTokens(raw), knToks = U.knTokens(raw);
      if (!enToks.length && !knToks.length) {
        if (moreWrap) moreWrap.hidden = true;
        if (altBox) altBox.hidden = true;
        list.textContent = "";
        status.textContent = "Type a content word in English (3+ letters) or Kannada (2+ letters).";
        return;
      }
      currentEnToks = enToks;
      currentKnToks = knToks;
      currentHlKeys = [];
      currentLooseKeys = [];
    } else {
      var rawTokens = raw.split(/\s+/).filter(Boolean);
      var joinedVars = T.searchQueryVariants(raw);
      var tokenSpecs = rawTokens.map(function (tok) { return T.searchQueryVariants(tok); })
        .filter(function (vs) { return vs.length && vs[0].length >= 2; });
      if ((!joinedVars[0] || joinedVars[0].length < 2) && !tokenSpecs.length) {
        if (moreWrap) moreWrap.hidden = true;
        if (altBox) altBox.hidden = true;
        list.textContent = ""; status.textContent = "Type at least two letters."; return;
      }
      var hlKeys = [], looseKeys = [];
      tokenSpecs.forEach(function (vs) { vs.forEach(function (v) { if (hlKeys.indexOf(v) < 0) hlKeys.push(v); }); });
      joinedVars.forEach(function (v) { if (hlKeys.indexOf(v) < 0) hlKeys.push(v); });
      rawTokens.forEach(function (tok) {
        T.queryVariants(tok).forEach(function (v) { if (looseKeys.indexOf(v) < 0) looseKeys.push(v); });
      });
      T.queryVariants(raw).forEach(function (v) { if (looseKeys.indexOf(v) < 0) looseKeys.push(v); });

      currentHlKeys = hlKeys;
      currentLooseKeys = looseKeys;
      currentAllowPhrase = tokenSpecs.length > 1 || (joinedVars[0] && joinedVars[0].length >= 8);
      currentBroad = broad;
      currentEnToks = [];
      currentKnToks = [];
    }

    if (altBox) { altBox.hidden = true; altBox.textContent = ""; }
    status.textContent = allWorks ? "Searching across all works…" : "Searching…";

    callWorker({
      type: "search",
      works: selectedWorks(),
      ed: ed,
      mode: mode,
      raw: raw,
      k: k,
      meter: meterName,
      speaker: speakerName,
      broad: broad,
      page: pageSize()
    }).then(function (res) {
      if (runId !== activeRunId) return;
      currentEd = res.ed;
      currentMode = res.mode;
      currentAllWorks = allWorks;
      totalCount = res.total;
      renderHits(res.slice, false, runId);
      updateStatus(res.anvCount || 0, res.byWork || null);
      showAltBanner(raw, res.altCount || 0, res.broadCount || 0);
      if (res.total > 0) saveRecent(raw, mode);
    }, function () {
      if (runId === activeRunId) status.textContent = "The search index could not be loaded. Check your connection and search again.";
    });
  }

  // ---------- Characters (supports single work or All works) ----------
  var charsCache = {};
  function spacedSearch(slp1) {
    return slp1.split(/[\s/]+/).map(function (w) { return T.searchKey(w); }).filter(Boolean).join(" ");
  }
  function loadCharWork(cw) {
    if (charsCache[cw]) return charsCache[cw];
    charsCache[cw] = fetch(ROOT + "appendix/characters/" + cw + "/names.json")
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.c || !d.s) return [];
        return d.s.map(function (entry) {
          var id = entry[0], names = d.c[id];
          if (!names) return null;
          return { w: cw, id: id, names: names, sp: " " + spacedSearch(entry[1]) + " ", lkey: T.looseForIndex(entry[1]) };
        }).filter(Boolean);
      }).catch(function () { delete charsCache[cw]; return []; });
    return charsCache[cw];
  }
  function characters(raw, allWorks) {
    if (!chBox) return;
    var vars = T.searchQueryVariants(raw), lvars = T.queryVariants(raw);
    if (!raw || !vars.length || vars[0].length < 3 || /^\d/.test(raw)) { chBox.hidden = true; return; }
    var cws = allWorks ? ["ram", "mbh"] : [WORK === "ram" ? "ram" : "mbh"];
    Promise.all(cws.map(loadCharWork)).then(function (groups) {
      if (q.value.trim() !== raw) return;
      var sc = (window.VRPrefs && window.VRPrefs.get().script) || "knda";
      if (sc === "all") sc = "knda"; else if (sc.indexOf("-") > 0) sc = sc.split("-")[0];
      var scIdx = sc === "knda" ? 1 : sc === "deva" ? 2 : 0;
      var exact = [], sub = [];
      groups.forEach(function (rows) {
        for (var i = 0; i < rows.length; i++) {
          var r = rows[i], hit = 0;
          for (var vi = 0; vi < vars.length; vi++) {
            if (r.sp.indexOf(" " + vars[vi] + " ") >= 0 || r.sp.indexOf(" " + vars[vi]) >= 0) { hit = 2; break; }
          }
          if (!hit) {
            for (var li = 0; li < lvars.length; li++) {
              if (r.lkey.indexOf(lvars[li]) >= 0) { hit = 1; break; }
            }
          }
          if (hit === 2) exact.push(r);
          else if (hit === 1) sub.push(r);
        }
      });
      var hits = exact.concat(sub).slice(0, allWorks ? 6 : 4);
      chBox.textContent = ""; chBox.hidden = !hits.length;
      if (!hits.length) return;
      chBox.appendChild(el("p", "st-hits-t", "Characters"));
      hits.forEach(function (r) {
        var a = el("a", "st-hit"); a.href = ROOT + "appendix/characters/" + r.w + "/" + r.id + "/";
        a.appendChild(el("b", null, r.names[scIdx] || r.names[0]));
        a.appendChild(el("small", null, r.names[0] + " · " + (r.w === "ram" ? "Rāmāyaṇa" : "Mahābhārata")));
        chBox.appendChild(a);
      });
    });
  }

  // ---------- Stotras, Gītās and Upākhyānas ----------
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
        }).catch(function () { stot = null; return []; });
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

  // ---------- Event wiring ----------
  function schedule() { clearTimeout(timer); timer = setTimeout(run, 180); }
  q.addEventListener("input", schedule);
  if (modeSeg) {
    modeSeg.addEventListener("click", function (ev) {
      var b = ev.target.closest("button[data-mode]");
      if (b && b.dataset.mode !== mode) setMode(b.dataset.mode, true);
    });
  }
  if (wf) wf.addEventListener("change", function () { refreshMeta().then(function () { if (q.value.trim()) run(); }); });
  edSel.addEventListener("change", function () { refreshMeta().then(function () { if (q.value.trim()) run(); }); });
  kf.addEventListener("change", run);
  if (mf) mf.addEventListener("change", run);
  if (spf) spf.addEventListener("change", run);
  if (broadEl) broadEl.addEventListener("change", run);
  if (fReset) {
    fReset.addEventListener("click", function () {
      if (kf) kf.value = "";
      if (mf) mf.value = "";
      if (spf) spf.value = "";
      if (broadEl) broadEl.checked = false;
      updateResetBtn();
      if (q.value.trim()) run();
    });
  }
  if (moreBtn) {
    moreBtn.addEventListener("click", function () {
      var runId = activeRunId;
      callWorker({ type: "slice", start: shownCount, end: shownCount + pageSize() }).then(function (res) {
        if (runId !== activeRunId) return;
        renderHits(res.slice, true, runId);
        updateStatus();
      });
    });
  }
  document.addEventListener("prefs-changed", function () { if (q.value.trim()) run(); });

  // ---------- Initialize from URL ----------
  var p = new URLSearchParams(location.search);
  if (p.get("m") === "meaning") setMode("meaning", false);
  if (p.get("w") === "all" && wf) wf.value = "all";
  if (p.get("ed")) edSel.value = p.get("ed");
  if (p.get("k")) kf.value = p.get("k");
  if (p.get("b") === "1" && broadEl) broadEl.checked = true;
  renderTips();
  refreshMeta().then(function () {
    if (p.get("mt") && mf) mf.value = p.get("mt");
    if (p.get("sp") && spf) spf.value = p.get("sp");
    updateResetBtn();
    if (p.get("q")) { q.value = p.get("q"); run(); }
  });
})();
