/* Search normalization, stemming, prefix-hash sharding, and sorted posting-list ops.
   Exact browser/Worker mirror of etl/search_index.py (verified by tests/test_search.py). */
(function (global) {
  "use strict";

  var EN_STOP = {};
  (
    "the and of to in a is that for with his her their was were from by on at as it be this " +
    "who which not but are had have he she they you your my our we me him them into all out " +
    "up so or an no if has its when then than there been also upon one two those these being " +
    "will would shall should may might can could did does do having what where how why whom " +
    "whose while through after before over under about between such only even very thus here " +
    "now other another both each every own same some any more most much many like just well " +
    "too again still yet ever never always away back down off without within among against " +
    "toward towards unto thy thee thou art hath doth o"
  ).split(" ").forEach(function (w) { EN_STOP[w] = 1; });

  var EN_SUFFIXES = [
    ["ies", "y"], ["ied", "y"], ["ness", ""], ["ment", ""],
    ["tion", "t"], ["sion", "s"], ["ing", ""], ["ed", ""],
    ["ly", ""], ["es", ""], ["s", ""]
  ];

  var KN_SUFFIXES = [
    "ಗಳಿಂದಲೂ", "ಗಳಿಂದ", "ಗಳನ್ನು", "ಗಳಿಗೆ", "ಗಳಲ್ಲಿ", "ಗಳಿಗೂ", "ಗಳೂ", "ಗಳು", "ಗಳ",
    "ದಿಂದಲೂ", "ದಿಂದ", "ವನ್ನು", "ಯನ್ನು", "ನನ್ನು", "ಅನ್ನು", "ನ್ನು",
    "ದಲ್ಲಿಯೂ", "ದಲ್ಲಿಯೇ", "ಯಲ್ಲಿಯೇ", "ನಲ್ಲಿಯೇ", "ದಲ್ಲೇ", "ನಲ್ಲೇ", "ದಲ್ಲಿ", "ಯಲ್ಲಿ", "ನಲ್ಲಿ", "ಅಲ್ಲಿ",
    "ನಿಗೆ", "ಯಿಗೆ", "ಇಗೆ", "ಕ್ಕೆ", "ಗೆ",
    "ಯಿಂದ", "ನಿಂದ", "ಇಂದ", "ಯೂ", "ನೂ", "ವೂ",
    "ನೇ", "ವೇ", "ಯೇ", "ರು", "ನು", "ವು", "ದ", "ನ", "ಯ"
  ];

  function fnv1a(s) {
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) {
      h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0;
    }
    return h;
  }

  function stripDiacritics(s) {
    s = s.normalize("NFC").toLowerCase()
      .replace(/[ṛṝ]/g, "ri").replace(/[śṣ]/g, "sh");
    return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function enStem(w) {
    for (var pass = 0; pass < 2; pass++) {
      if (w.length <= 3) return w;
      var changed = false;
      for (var i = 0; i < EN_SUFFIXES.length; i++) {
        var suf = EN_SUFFIXES[i][0], rep = EN_SUFFIXES[i][1];
        if (w.length - suf.length >= 3 && w.slice(-suf.length) === suf) {
          if (suf === "s" && w.slice(-2) === "ss") continue;
          w = w.slice(0, -suf.length) + rep;
          changed = true;
          break;
        }
      }
      if (!changed) break;
    }
    return w;
  }

  function enTokens(text) {
    var clean = stripDiacritics(text);
    var m = clean.match(/[a-z]{3,}/g) || [];
    var out = [], seen = {};
    for (var i = 0; i < m.length; i++) {
      var w = m[i];
      if (EN_STOP[w]) continue;
      var st = enStem(w);
      if (!EN_STOP[st] && st.length >= 3 && !seen[st]) {
        seen[st] = 1;
        out.push(st);
      }
    }
    return out;
  }

  function knStem(w) {
    for (var i = 0; i < KN_SUFFIXES.length; i++) {
      var suf = KN_SUFFIXES[i];
      if (w.length - suf.length >= 2 && w.slice(-suf.length) === suf) {
        var out = w.slice(0, -suf.length);
        if (out.slice(-1) === "\u0ccd") out = out.slice(0, -1);
        if (out.length >= 2) return out.slice(0, 8);
      }
    }
    return w.slice(0, 8);
  }

  function knTokens(text) {
    var m = text.normalize("NFC").match(/[\u0C80-\u0CFF]{2,}/g) || [];
    var out = [], seen = {};
    for (var i = 0; i < m.length; i++) {
      var st = knStem(m[i]);
      if (st.length >= 2 && !seen[st]) {
        seen[st] = 1;
        out.push(st);
      }
    }
    return out;
  }

  function bucketFor(term, kind, nBuckets) {
    if (nBuckets <= 1) return 0;
    var key = (kind === "en" || kind === "kn" || kind === "sa") && term.length >= 3 ? term.slice(0, 3) : term;
    return fnv1a(key) % nBuckets;
  }

  function decodeDeltas(arr) {
    if (!arr || !arr.length) return [];
    var out = new Array(arr.length), acc = 0;
    for (var i = 0; i < arr.length; i++) {
      acc += arr[i];
      out[i] = acc;
    }
    return out;
  }

  function unionSorted(lists) {
    if (!lists.length) return [];
    if (lists.length === 1) return lists[0];
    var set = {}, out = [];
    for (var i = 0; i < lists.length; i++) {
      var a = lists[i];
      for (var j = 0; j < a.length; j++) {
        var v = a[j];
        if (!set[v]) { set[v] = 1; out.push(v); }
      }
    }
    out.sort(function (x, y) { return x - y; });
    return out;
  }

  function intersectSorted(lists) {
    if (!lists.length) return [];
    lists.sort(function (a, b) { return a.length - b.length; });
    var cur = lists[0];
    for (var k = 1; k < lists.length && cur.length; k++) {
      var b = lists[k], res = [], i = 0, j = 0;
      while (i < cur.length && j < b.length) {
        if (cur[i] === b[j]) { res.push(cur[i]); i++; j++; }
        else if (cur[i] < b[j]) i++;
        else j++;
      }
      cur = res;
    }
    return cur;
  }

  global.SearchUtil = {
    fnv1a: fnv1a,
    stripDiacritics: stripDiacritics,
    enStem: enStem,
    enTokens: enTokens,
    knStem: knStem,
    knTokens: knTokens,
    bucketFor: bucketFor,
    decodeDeltas: decodeDeltas,
    unionSorted: unionSorted,
    intersectSorted: intersectSorted
  };
})(typeof self !== "undefined" ? self : (typeof window !== "undefined" ? window : globalThis));
