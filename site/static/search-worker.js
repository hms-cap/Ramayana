/* Off-main-thread search engine for Itihāsa (Sanskrit 5-tier + Anvaya/DCS-lemma shards,
   English & Kannada Meaning sharded inverted index, cross-work search, and facet filtering). */
"use strict";

importScripts("translit.js", "search-util.js");

var T = self.Translit;
var U = self.SearchUtil;

var metaCache = {};    // key -> Promise<meta>
var indexCache = {};   // key -> Promise<{rows, meta}>
var shardCache = {};   // url -> Promise<dict>
var ceAnvCache = {};   // key -> Promise<dict>

var lastHits = [];     // cached full result list for instant pagination via "slice"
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
      rows[i] = {
        idx: i,
        k: r[0],
        s: r[1],
        v: r[2],
        slp1: r[3],
        key: T.looseForIndex(r[3]),
        m: r.length > 4 ? r[4] : 0,
        sp: r.length > 5 ? r[5] : 0
      };
    }
    return { rows: rows, meta: meta };
  });
  indexCache[key].catch(function () { delete indexCache[key]; });
  return indexCache[key];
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

function spacedLoose(slp1) {
  return slp1.split(/[\s/]+/).map(function (w) { return T.looseForIndex(w); }).filter(Boolean).join(" ");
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

// Query a single sharded inverted index ("en", "kn", or "sa") for a list of terms (AND across terms).
// Each item in `termGroups` is an array of equivalent variants for one query word (OR within group).
// Returns Promise<{ exact: int[], prefix: int[] }> of sorted verse indices.
function queryShards(baseUrl, ed, kind, nb, termGroups, minPrefixLen) {
  if (!nb || !termGroups.length) return Promise.resolve({ exact: [], prefix: [] });
  var needed = {};
  termGroups.forEach(function (grp) {
    grp.forEach(function (term) {
      if (!term) return;
      var b = U.bucketFor(term, kind, nb);
      needed[b] = true;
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
    if (extra.anvRef) h.anvRef = extra.anvRef;
  }
  return h;
}

function runSanskritOne(work, ed, raw, k, singleWork, meterName, speakerName) {
  var rawTokens = raw.split(/\s+/).filter(Boolean);
  var joinedVariants = T.queryVariants(raw);
  var tokenSpecs = rawTokens.map(function (tok) {
    return { raw: tok, vars: T.queryVariants(tok), exact: exactSlp1(tok) };
  }).filter(function (ts) { return ts.vars.length && ts.vars[0].length >= 2; });
  var primaryJoined = joinedVariants[0] || "";
  var isGita = work.id === "gita";

  return loadIndex(work.id, work.baseUrl, ed).then(function (data) {
    var rows = data.rows, meta = data.meta;
    var b4 = [], b3 = [], b2v = [], b2 = [], b1 = [];
    var seen = {};
    var multi = tokenSpecs.length > 1;

    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      if (!matchFacet(r, meta, k, singleWork, isGita, meterName, speakerName)) continue;
      var rk = r.key;
      var matched = false, usedVariant = false;

      if (primaryJoined.length >= 2 && rk.indexOf(primaryJoined) >= 0) {
        matched = true;
      } else if (multi) {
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
        for (var jv = 1; jv < joinedVariants.length; jv++) {
          if (joinedVariants[jv].length >= 2 && rk.indexOf(joinedVariants[jv]) >= 0) {
            matched = true; usedVariant = true; break;
          }
        }
      }
      if (!matched) continue;
      seen[r.idx] = 1;

      if (usedVariant) {
        var spv = " " + spacedLoose(r.slp1) + " ";
        var wbv = tokenSpecs.length
          ? tokenSpecs.every(function (ts) { return ts.vars.some(function (v) { return spv.indexOf(" " + v) >= 0; }); })
          : joinedVariants.some(function (v) { return v.length >= 2 && spv.indexOf(" " + v) >= 0; });
        (wbv ? b2v : b1).push(packHit(work.id, r, meta));
        continue;
      }

      var tier = 2;
      var hasExact = tokenSpecs.length > 0 && tokenSpecs.every(function (ts) { return ts.exact.length >= 2; });
      if (hasExact) {
        var slpPad = " " + r.slp1.replace(/\//g, " ") + " ";
        if (tokenSpecs.every(function (ts) { return slpPad.indexOf(ts.exact) >= 0; })) tier = 4;
      }
      if (tier < 4) {
        var sp = " " + spacedLoose(r.slp1) + " ";
        var wb = tokenSpecs.length
          ? tokenSpecs.every(function (ts) { return sp.indexOf(" " + ts.vars[0]) >= 0; })
          : (primaryJoined.length >= 2 && sp.indexOf(" " + primaryJoined) >= 0);
        if (wb) tier = 3;
      }
      var packed = packHit(work.id, r, meta);
      if (tier === 4) b4.push(packed);
      else if (tier === 3) b3.push(packed);
      else b2.push(packed);
    }

    // Also query the Anvaya + DCS lemma shard index so sandhi-split words and verbal roots match!
    var saNb = (meta.shards && meta.shards.sa) || 0;
    var saGroups = tokenSpecs.map(function (ts) { return ts.vars; });
    if (!saNb || !saGroups.length) {
      return { b4: b4, b3: b2v.length ? b3 : b3, b2v: b2v, b2: b2, b1: b1, b0: [] };
    }
    return Promise.all([
      queryShards(work.baseUrl, ed, "sa", saNb, saGroups, 4),
      loadCeAnv(work.id, work.baseUrl, ed, meta)
    ]).then(function (pair) {
      var res = pair[0], ceAnv = pair[1];
      var b0 = [];
      var allIds = res.exact.concat(res.prefix);
      for (var j = 0; j < allIds.length; j++) {
        var id = allIds[j];
        if (seen[id]) continue;
        var row = rows[id];
        if (!row || !matchFacet(row, meta, k, singleWork, isGita, meterName, speakerName)) continue;
        seen[id] = 1;
        b0.push(packHit(work.id, row, meta, { anv: true, anvRef: ceAnv ? ceAnv[String(id)] : null }));
      }
      return { b4: b4, b3: b3, b2v: b2v, b2: b2, b1: b1, b0: b0 };
    });
  });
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

// Fast count-only check for cross-mode suggestion banner when primary mode yields 0 hits
function countAltMode(works, ed, mode, raw, k, singleWork, meterName, speakerName) {
  if (mode === "sanskrit") {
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
  return Promise.resolve(0);
}

self.onmessage = function (ev) {
  var msg = ev.data || {};
  var id = msg.id;

  if (msg.type === "meta") {
    Promise.all(msg.works.map(function (w) {
      return loadMeta(w.id, w.baseUrl, msg.ed);
    })).then(function (metas) {
      // Merge meters & speakers across requested works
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
      var r = msg.ref;
      var hits = [];
      for (var i = 0; i < data.rows.length; i++) {
        var row = data.rows[i];
        if (row.k === r.k && row.s === r.s && (!r.isVerse || row.v === r.v)) {
          hits.push(packHit(w.id, row, data.meta));
        }
      }
      lastHits = hits;
      lastEd = msg.ed;
      lastMode = "ref";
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

  if (msg.type === "search") {
    var works = msg.works || [];
    var singleWork = works.length === 1;
    var ed = msg.ed, mode = msg.mode || "sanskrit", raw = msg.raw || "";
    var k = msg.k || 0, meterName = msg.meter || "", speakerName = msg.speaker || "";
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
          altCount: 0
        });
      }, function (err) {
        self.postMessage({ id: id, ok: false, error: String(err) });
      });
      return;
    }

    // Sanskrit mode (direct 5-tier + Anvaya/DCS lemma shards)
    Promise.all(works.map(function (w) {
      return runSanskritOne(w, ed, raw, k, singleWork, meterName, speakerName);
    })).then(function (parts) {
      var byWork = {};
      works.forEach(function (w, idx) {
        var p = parts[idx];
        byWork[w.id] = p.b4.length + p.b3.length + p.b2v.length + p.b2.length + p.b1.length + p.b0.length;
      });
      var b0 = interleave(parts.map(function (p) { return p.b0; }));
      var hits = interleave(parts.map(function (p) { return p.b4; })).concat(
        interleave(parts.map(function (p) { return p.b3; })),
        interleave(parts.map(function (p) { return p.b2v; })),
        interleave(parts.map(function (p) { return p.b2; })),
        interleave(parts.map(function (p) { return p.b1; })),
        b0
      );
      lastHits = hits; lastEd = ed; lastMode = "sanskrit";
      var finish = function (altCount) {
        self.postMessage({
          id: id, ok: true, mode: "sanskrit", ed: ed,
          total: hits.length, anvCount: b0.length, byWork: byWork,
          slice: hits.slice(0, page),
          altCount: altCount
        });
      };
      if (hits.length === 0) {
        countAltMode(works, ed, "sanskrit", raw, k, singleWork, meterName, speakerName).then(finish, function () { finish(0); });
      } else {
        finish(0);
      }
    }, function (err) {
      self.postMessage({ id: id, ok: false, error: String(err) });
    });
  }
};
