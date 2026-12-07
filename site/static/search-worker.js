/* Off-main-thread search engine for Itihāsa:
   - Precision-first Sanskrit search (word-boundary + s vs ś/ṣ + kṣ preservation + Anvaya/DCS lemma shards)
   - Optional Broad match (loose phonetic + substring fallback)
   - Sharded English & Kannada Meaning search, cross-work search, and Speaker/Metre facet filters. */
"use strict";

importScripts("translit.js", "search-util.js");

var T = self.Translit;
var U = self.SearchUtil;

var metaCache = {};    // key -> Promise<meta>
var indexCache = {};   // key -> Promise<{rows, meta}>
var shardCache = {};   // url -> Promise<dict>
var ceAnvCache = {};   // key -> Promise<dict>

var lastHits = [];
var lastEd = "";
var lastMode = "sanskrit";

function fetchJson(url) {
  return fetch(url).then(function (r) {
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  });
}

function loadMeta(workId, baseUrl, ed) {
  var key = workId + ":" + ed;
  if (metaCache[key]) return metaCache[key];
  metaCache[key] = fetchJson(baseUrl + "data/search-" + ed + "-meta.json").catch(function () {
    return { meters: ["Anuṣṭubh"], speakers: [""], shards: { en: 0, kn: 0, sa: 0 }, hasCeAnv: false };
  });
  return metaCache[key];
}

function loadIndex(workId, baseUrl, ed) {
  var key = workId + ":" + ed;
  if (indexCache[key]) return indexCache[key];
  indexCache[key] = Promise.all([
    fetchJson(baseUrl + "data/search-" + ed + ".json"),
    loadMeta(workId, baseUrl, ed)
  ]).then(function (pair) {
    var rawRows = pair[0], meta = pair[1];
    var rows = new Array(rawRows.length);
    for (var i = 0; i < rawRows.length; i++) {
      var r = rawRows[i];
      var slp = r[3];
      var parts = slp.split(/[\s/]+/);
      var words = [];
      for (var j = 0; j < parts.length; j++) {
        if (!parts[j]) continue;
        var sk = T.searchKey(parts[j]);
        if (sk) words.push(sk);
      }
      rows[i] = {
        idx: i,
        k: r[0],
        s: r[1],
        v: r[2],
        slp1: slp,
        words: words,
        skey: words.join(""),
        lkey: null, // lazily computed only when Broad match runs
        m: r.length > 4 ? r[4] : 0,
        sp: r.length > 5 ? r[5] : 0
      };
    }
    return { rows: rows, meta: meta };
  });
  indexCache[key].catch(function () { delete indexCache[key]; });
  return indexCache[key];
}

function getLooseKey(row) {
  if (row.lkey === null) row.lkey = T.looseForIndex(row.slp1);
  return row.lkey;
}

function loadCeAnv(workId, baseUrl, ed, meta) {
  if (!meta || !meta.hasCeAnv) return Promise.resolve(null);
  var key = workId + ":" + ed;
  if (ceAnvCache[key]) return ceAnvCache[key];
  ceAnvCache[key] = fetchJson(baseUrl + "data/search-" + ed + "-anv.json").catch(function () { return null; });
  return ceAnvCache[key];
}

function loadShard(baseUrl, ed, kind, bucket) {
  var url = baseUrl + "data/idx/" + ed + "/" + kind + "-" + bucket + ".json";
  if (shardCache[url]) return shardCache[url];
  shardCache[url] = fetchJson(url).catch(function () { return {}; });
  return shardCache[url];
}

function exactSlp1(tok) {
  var t = tok.normalize("NFC").trim();
  if (/[ऀ-ॿಀ-೿]/.test(t)) return T.brahmicToSlp1(t).replace(/[^A-Za-z]/g, "");
  if (/[^\x00-\x7F]/.test(t)) return T.iastToSlp1(t).replace(/[^A-Za-z]/g, "");
  return "";
}

function matchFacet(row, meta, k, singleWork, isGita, meterName, speakerName) {
  if (singleWork && k && (isGita ? row.s : row.k) !== k) return false;
  if (meterName && (meta.meters[row.m] || "") !== meterName) return false;
  if (speakerName && (meta.speakers[row.sp] || "") !== speakerName) return false;
  return true;
}

// Check word list for exact match (2) or word-start prefix match (1), else 0
function matchWords(words, key) {
  var best = 0;
  for (var i = 0; i < words.length; i++) {
    var w = words[i];
    if (w === key) return 2;
    if (best < 1 && w.indexOf(key) === 0) best = 1;
  }
  return best;
}

function slpWordStarts(slp1, exactTok) {
  var pad = " " + slp1.replace(/\//g, " ");
  return pad.indexOf(" " + exactTok) >= 0;
}

function queryShards(baseUrl, ed, kind, nb, termGroups, minPrefixLen) {
  if (!nb || !termGroups.length) return Promise.resolve({ exact: [], prefix: [] });
  var needed = {};
  termGroups.forEach(function (grp) {
    grp.forEach(function (term) {
      if (!term) return;
      needed[U.bucketFor(term, kind, nb)] = true;
    });
  });
  var buckets = Object.keys(needed);
  return Promise.all(buckets.map(function (b) {
    return loadShard(baseUrl, ed, kind, b).then(function (dict) { return [b, dict]; });
  })).then(function (pairs) {
    var byBucket = {};
    pairs.forEach(function (p) { byBucket[p[0]] = p[1]; });
    var exactGroups = [], allGroups = [];
    for (var g = 0; g < termGroups.length; g++) {
      var grp = termGroups[g];
      var gExact = [], gAll = [];
      for (var ti = 0; ti < grp.length; ti++) {
        var term = grp[ti];
        if (!term) continue;
        var b = U.bucketFor(term, kind, nb);
        var dict = byBucket[b] || {};
        if (dict[term]) {
          var dec = U.decodeDeltas(dict[term]);
          gExact.push(dec);
          gAll.push(dec);
        }
        if (term.length >= minPrefixLen) {
          var keys = Object.keys(dict);
          for (var ki = 0; ki < keys.length; ki++) {
            var dk = keys[ki];
            if (dk !== term && dk.indexOf(term) === 0) {
              gAll.push(U.decodeDeltas(dict[dk]));
            }
          }
        }
      }
      var uAll = U.unionSorted(gAll);
      if (!uAll.length) return { exact: [], prefix: [] };
      allGroups.push(uAll);
      exactGroups.push(U.unionSorted(gExact));
    }
    var exactInter = exactGroups.every(function (l) { return l.length > 0; }) ? U.intersectSorted(exactGroups) : [];
    var allInter = U.intersectSorted(allGroups);
    if (!exactInter.length) return { exact: [], prefix: allInter };
    var exactSet = {};
    for (var i = 0; i < exactInter.length; i++) exactSet[exactInter[i]] = 1;
    var prefixOnly = allInter.filter(function (id) { return !exactSet[id]; });
    return { exact: exactInter, prefix: prefixOnly };
  });
}

function packHit(workId, row, meta, extra) {
  var h = {
    w: workId,
    idx: row.idx,
    k: row.k,
    s: row.s,
    v: row.v,
    slp1: row.slp1,
    m: meta.meters[row.m] || "",
    sp: meta.speakers[row.sp] || ""
  };
  if (extra) {
    if (extra.anv) h.anv = true;
    if (extra.broad) h.broad = true;
    if (extra.anvRef) h.anvRef = extra.anvRef;
  }
  return h;
}

function runSanskritOne(work, ed, raw, k, singleWork, meterName, speakerName, broad) {
  var rawTokens = raw.split(/\s+/).filter(Boolean);
  var joinedVars = T.searchQueryVariants(raw);
  var tokenSpecs = rawTokens.map(function (tok) {
    return { raw: tok, vars: T.searchQueryVariants(tok), exact: exactSlp1(tok) };
  }).filter(function (ts) { return ts.vars.length && ts.vars[0].length >= 2; });
  var primaryJoined = joinedVars[0] || "";
  var multi = tokenSpecs.length > 1;
  var allowJoined = multi || primaryJoined.length >= 8;
  var hasExact = tokenSpecs.length > 0 && tokenSpecs.every(function (ts) { return ts.exact.length >= 2; });
  var exactJoined = hasExact ? tokenSpecs.map(function (ts) { return ts.exact; }).join("") : "";
  var isGita = work.id === "gita";

  // Loose specs for optional Broad match
  var looseJoinedVars = broad ? T.queryVariants(raw) : [];
  var looseTokSpecs = broad ? rawTokens.map(function (tok) { return T.queryVariants(tok); })
    .filter(function (vs) { return vs.length && vs[0].length >= 2; }) : [];

  return loadIndex(work.id, work.baseUrl, ed).then(function (data) {
    var rows = data.rows, meta = data.meta;
    var saNb = (meta.shards && meta.shards.sa) || 0;
    var saGroups = tokenSpecs.map(function (ts) { return ts.vars; });

    var saTask = (saNb && saGroups.length)
      ? Promise.all([
          queryShards(work.baseUrl, ed, "sa", saNb, saGroups, 4),
          loadCeAnv(work.id, work.baseUrl, ed, meta)
        ])
      : Promise.resolve([{ exact: [], prefix: [] }, null]);

    return saTask.then(function (pair) {
      var saRes = pair[0], ceAnv = pair[1];
      var saExactSet = {}, saPrefixSet = {};
      for (var e = 0; e < saRes.exact.length; e++) saExactSet[saRes.exact[e]] = 1;
      for (var p = 0; p < saRes.prefix.length; p++) saPrefixSet[saRes.prefix[p]] = 1;

      // Precision tiers:
      // b5: exact script/diacritic match on word start (non-ASCII query, e.g. ಸೀತಾ / sītā)
      // b4: exact word match in verse (sītā, rāmaḥ) or joined multi-word phrase (karmany eva)
      // b3: primary word-start in verse (sītām, sītāyāḥ, sītayā)
      // b3a: exact DCS lemma / Anvaya word match (sīte, rāmo, rāmeṇa, śrīrāma, gam -> jagāma)
      // b2: variant word-start (krushna, gnana, dharmaksetre) or Anvaya prefix match
      // b1: Broad loose-phonetic / substring match (only when broad=true)
      var b5 = [], b4 = [], b3 = [], b3a = [], b2 = [], b1 = [];
      var seen = {};

      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        if (!matchFacet(r, meta, k, singleWork, isGita, meterName, speakerName)) continue;

        var tier = 0;
        var isAnv = false;
        var words = r.words;

        if (!multi && tokenSpecs.length === 1) {
          var vs = tokenSpecs[0].vars;
          var wm = matchWords(words, vs[0]);
          if (wm === 2) tier = 4;
          else if (wm === 1) tier = 3;
          else {
            // Check phonetic variants (krushna, gnana, dharmaksetre, sansara) at word start
            for (var vi = 1; vi < vs.length; vi++) {
              if (matchWords(words, vs[vi]) > 0) { tier = 2; break; }
            }
            // Long sandhi-joined single string (>= 8 chars, e.g. karmanyevadhikaraste)
            if (!tier && allowJoined) {
              if (r.skey.indexOf(primaryJoined) >= 0) tier = 4;
              else {
                for (var jv = 1; jv < joinedVars.length; jv++) {
                  if (joinedVars[jv].length >= 8 && r.skey.indexOf(joinedVars[jv]) >= 0) { tier = 2; break; }
                }
              }
            }
          }
        } else if (multi) {
          // 1. Joined phrase match (e.g. "karmany eva" -> "karmaṇyevādhikāraste")
          if (primaryJoined.length >= 2 && r.skey.indexOf(primaryJoined) >= 0) {
            tier = 4;
          } else {
            // 2. Multi-word AND: every token matches a word-start in verse
            var allPrim = true, allAny = true;
            for (var t = 0; t < tokenSpecs.length; t++) {
              var tvs = tokenSpecs[t].vars;
              if (matchWords(words, tvs[0]) > 0) continue;
              allPrim = false;
              var vOk = false;
              for (var tvi = 1; tvi < tvs.length; tvi++) {
                if (matchWords(words, tvs[tvi]) > 0) { vOk = true; break; }
              }
              if (!vOk) { allAny = false; break; }
            }
            if (allAny) tier = allPrim ? 3 : 2;
          }
        } else if (allowJoined && r.skey.indexOf(primaryJoined) >= 0) {
          tier = 4;
        }

        // Exact script/diacritic boost (e.g. ಸೀತಾ / sītā -> exact sItA word-start beats short sita)
        if (tier >= 3 && hasExact) {
          var exactOk = tokenSpecs.every(function (ts) { return slpWordStarts(r.slp1, ts.exact); });
          if (!exactOk && allowJoined && exactJoined.length >= 4) {
            exactOk = r.slp1.replace(/[^A-Za-z]/g, "").indexOf(exactJoined) >= 0;
          }
          if (exactOk) tier = 5;
        }

        // Promote DCS lemma / sandhi-split Anvaya matches (sīte, rāmo, rāmeṇa, śrīrāma, gam)
        if (!tier) {
          if (saExactSet[r.idx]) { tier = 31; isAnv = true; }
          else if (saPrefixSet[r.idx]) { tier = 2; isAnv = true; }
        }

        if (tier) {
          seen[r.idx] = 1;
          var extra = isAnv ? { anv: true, anvRef: ceAnv ? ceAnv[String(r.idx)] : null } : null;
          var packed = packHit(work.id, r, meta, extra);
          if (tier === 5) b5.push(packed);
          else if (tier === 4) b4.push(packed);
          else if (tier === 3) b3.push(packed);
          else if (tier === 31) b3a.push(packed);
          else b2.push(packed);
          continue;
        }

        // Optional Broad mode (loose phonetic + substring fallback)
        if (broad) {
          var lk = getLooseKey(r);
          var bHit = false;
          if (looseJoinedVars[0] && looseJoinedVars[0].length >= 2 && lk.indexOf(looseJoinedVars[0]) >= 0) {
            bHit = true;
          } else if (looseTokSpecs.length > 1) {
            bHit = looseTokSpecs.every(function (vs) {
              return vs.some(function (v) { return v.length >= 2 && lk.indexOf(v) >= 0; });
            });
          } else {
            for (var lj = 1; lj < looseJoinedVars.length; lj++) {
              if (looseJoinedVars[lj].length >= 2 && lk.indexOf(looseJoinedVars[lj]) >= 0) { bHit = true; break; }
            }
          }
          if (bHit) {
            seen[r.idx] = 1;
            b1.push(packHit(work.id, r, meta, { broad: true }));
          }
        }
      }

      return { b5: b5, b4: b4, b3: b3, b3a: b3a, b2: b2, b1: b1 };
    });
  });
}

function countBroadOne(work, ed, raw, k, singleWork, meterName, speakerName) {
  var isGita = work.id === "gita";
  var looseJoinedVars = T.queryVariants(raw);
  var rawTokens = raw.split(/\s+/).filter(Boolean);
  var looseTokSpecs = rawTokens.map(function (tok) { return T.queryVariants(tok); })
    .filter(function (vs) { return vs.length && vs[0].length >= 2; });
  if ((!looseJoinedVars[0] || looseJoinedVars[0].length < 2) && !looseTokSpecs.length) return Promise.resolve(0);

  return loadIndex(work.id, work.baseUrl, ed).then(function (data) {
    var rows = data.rows, meta = data.meta, n = 0;
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      if (!matchFacet(r, meta, k, singleWork, isGita, meterName, speakerName)) continue;
      var lk = getLooseKey(r);
      var hit = false;
      if (looseJoinedVars[0] && looseJoinedVars[0].length >= 2 && lk.indexOf(looseJoinedVars[0]) >= 0) hit = true;
      else if (looseTokSpecs.length > 1) {
        hit = looseTokSpecs.every(function (vs) { return vs.some(function (v) { return v.length >= 2 && lk.indexOf(v) >= 0; }); });
      } else {
        for (var lj = 1; lj < looseJoinedVars.length; lj++) {
          if (looseJoinedVars[lj].length >= 2 && lk.indexOf(looseJoinedVars[lj]) >= 0) { hit = true; break; }
        }
      }
      if (hit) n++;
    }
    return n;
  }).catch(function () { return 0; });
}

function runMeaningOne(work, ed, raw, k, singleWork, meterName, speakerName) {
  var isGita = work.id === "gita";
  var enToks = U.enTokens(raw);
  var knToks = U.knTokens(raw);
  if (!enToks.length && !knToks.length) return Promise.resolve({ exact: [], prefix: [] });

  return loadIndex(work.id, work.baseUrl, ed).then(function (data) {
    var rows = data.rows, meta = data.meta;
    var shards = meta.shards || {};
    var tasks = [];
    if (enToks.length && shards.en) {
      tasks.push(queryShards(work.baseUrl, ed, "en", shards.en, enToks.map(function (t) { return [t]; }), 4));
    }
    if (knToks.length && shards.kn) {
      tasks.push(queryShards(work.baseUrl, ed, "kn", shards.kn, knToks.map(function (t) { return [t]; }), 2));
    }
    if (!tasks.length) return { exact: [], prefix: [] };

    return Promise.all([Promise.all(tasks), loadCeAnv(work.id, work.baseUrl, ed, meta)]).then(function (pair) {
      var results = pair[0], ceAnv = pair[1];
      var exactLists = results.map(function (r) { return r.exact; });
      var allLists = results.map(function (r) { return U.unionSorted([r.exact, r.prefix]); });
      var allIds = U.intersectSorted(allLists);
      var exactIds = exactLists.every(function (l) { return l.length > 0; }) ? U.intersectSorted(exactLists) : [];
      var exactSet = {};
      for (var i = 0; i < exactIds.length; i++) exactSet[exactIds[i]] = 1;

      var exactHits = [], prefixHits = [];
      for (var j = 0; j < allIds.length; j++) {
        var id = allIds[j];
        var row = rows[id];
        if (!row || !matchFacet(row, meta, k, singleWork, isGita, meterName, speakerName)) continue;
        var h = packHit(work.id, row, meta, { anvRef: ceAnv ? ceAnv[String(id)] : null });
        if (exactSet[id]) exactHits.push(h);
        else prefixHits.push(h);
      }
      return { exact: exactHits, prefix: prefixHits };
    });
  });
}

function countAltMode(works, ed, raw, k, singleWork, meterName, speakerName) {
  var enToks = U.enTokens(raw), knToks = U.knTokens(raw);
  if (!enToks.length && !knToks.length) return Promise.resolve(0);
  return Promise.all(works.map(function (w) {
    return runMeaningOne(w, ed, raw, k, singleWork, meterName, speakerName).then(function (r) {
      return r.exact.length + r.prefix.length;
    }).catch(function () { return 0; });
  })).then(function (counts) {
    return counts.reduce(function (a, b) { return a + b; }, 0);
  });
}

function interleave(lists) {
  if (lists.length <= 1) return lists[0] || [];
  var out = [], maxLen = 0;
  for (var i = 0; i < lists.length; i++) if (lists[i].length > maxLen) maxLen = lists[i].length;
  for (var j = 0; j < maxLen; j++) {
    for (var k2 = 0; k2 < lists.length; k2++) {
      if (j < lists[k2].length) out.push(lists[k2][j]);
    }
  }
  return out;
}

self.onmessage = function (ev) {
  var msg = ev.data || {};
  var id = msg.id;

  if (msg.type === "meta") {
    Promise.all(msg.works.map(function (w) {
      return loadMeta(w.id, w.baseUrl, msg.ed);
    })).then(function (metas) {
      var mSet = {}, meters = [], spSet = {}, speakers = [];
      metas.forEach(function (m) {
        (m.meters || []).forEach(function (x) { if (x && !mSet[x]) { mSet[x] = 1; meters.push(x); } });
        (m.speakers || []).forEach(function (x) { if (x && !spSet[x]) { spSet[x] = 1; speakers.push(x); } });
      });
      var hasMeaning = metas.some(function (m) { return m.shards && (m.shards.en > 0 || m.shards.kn > 0); });
      self.postMessage({ id: id, ok: true, meters: meters, speakers: speakers, hasMeaning: hasMeaning });
    }, function (err) {
      self.postMessage({ id: id, ok: false, error: String(err) });
    });
    return;
  }

  if (msg.type === "ref") {
    var w = msg.work;
    loadIndex(w.id, w.baseUrl, msg.ed).then(function (data) {
      var r = msg.ref, hits = [];
      for (var i = 0; i < data.rows.length; i++) {
        var row = data.rows[i];
        if (row.k === r.k && row.s === r.s && (!r.isVerse || String(row.v) === String(r.v))) {
          hits.push(packHit(w.id, row, data.meta));
        }
      }
      lastHits = hits; lastEd = msg.ed; lastMode = "ref";
      self.postMessage({ id: id, ok: true, total: hits.length, slice: hits.slice(0, msg.page || 100), ed: msg.ed, mode: "ref" });
    }, function (err) {
      self.postMessage({ id: id, ok: false, error: String(err) });
    });
    return;
  }

  if (msg.type === "slice") {
    var start = msg.start || 0, end = msg.end || (start + 100);
    self.postMessage({
      id: id, ok: true,
      slice: lastHits.slice(start, end),
      total: lastHits.length,
      ed: lastEd,
      mode: lastMode
    });
    return;
  }

  if (msg.type === "search") {
    var works = msg.works || [];
    var singleWork = works.length === 1;
    var ed = msg.ed, mode = msg.mode || "sanskrit", raw = msg.raw || "";
    var k = msg.k || 0, meterName = msg.meter || "", speakerName = msg.speaker || "";
    var broad = !!msg.broad;
    var page = msg.page || (mode === "meaning" ? 30 : 100);

    if (mode === "meaning") {
      Promise.all(works.map(function (w) {
        return runMeaningOne(w, ed, raw, k, singleWork, meterName, speakerName);
      })).then(function (parts) {
        var byWork = {};
        works.forEach(function (w, idx) { byWork[w.id] = parts[idx].exact.length + parts[idx].prefix.length; });
        var hits = interleave(parts.map(function (p) { return p.exact; }))
          .concat(interleave(parts.map(function (p) { return p.prefix; })));
        lastHits = hits; lastEd = ed; lastMode = "meaning";
        self.postMessage({
          id: id, ok: true, mode: "meaning", ed: ed,
          total: hits.length, anvCount: 0, byWork: byWork,
          slice: hits.slice(0, page),
          altCount: 0, broadCount: 0
        });
      }, function (err) {
        self.postMessage({ id: id, ok: false, error: String(err) });
      });
      return;
    }

    Promise.all(works.map(function (w) {
      return runSanskritOne(w, ed, raw, k, singleWork, meterName, speakerName, broad);
    })).then(function (parts) {
      var byWork = {};
      var anvCount = 0;
      works.forEach(function (w, idx) {
        var p = parts[idx];
        byWork[w.id] = p.b5.length + p.b4.length + p.b3.length + p.b3a.length + p.b2.length + p.b1.length;
        anvCount += p.b3a.length + p.b2.filter(function (h) { return h.anv; }).length;
      });
      var hits = interleave(parts.map(function (p) { return p.b5; })).concat(
        interleave(parts.map(function (p) { return p.b4; })),
        interleave(parts.map(function (p) { return p.b3; })),
        interleave(parts.map(function (p) { return p.b3a; })),
        interleave(parts.map(function (p) { return p.b2; })),
        interleave(parts.map(function (p) { return p.b1; }))
      );
      lastHits = hits; lastEd = ed; lastMode = "sanskrit";
      var finish = function (altCount, broadCount) {
        self.postMessage({
          id: id, ok: true, mode: "sanskrit", ed: ed,
          total: hits.length, anvCount: anvCount, byWork: byWork,
          slice: hits.slice(0, page),
          altCount: altCount, broadCount: broadCount
        });
      };
      if (hits.length === 0) {
        var altP = countAltMode(works, ed, raw, k, singleWork, meterName, speakerName);
        var broadP = broad ? Promise.resolve(0) : Promise.all(works.map(function (w) {
          return countBroadOne(w, ed, raw, k, singleWork, meterName, speakerName);
        })).then(function (cs) { return cs.reduce(function (a, b) { return a + b; }, 0); });
        Promise.all([altP, broadP]).then(function (res) { finish(res[0], res[1]); }, function () { finish(0, 0); });
      } else {
        finish(0, 0);
      }
    }, function (err) {
      self.postMessage({ id: id, ok: false, error: String(err) });
    });
  }
};
