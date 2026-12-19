"""Stage 2+4: normalized JSONL -> static site in dist/

    python site/build.py [--out dist]

Pre-renders every verse in Kannada script, Devanāgarī and IAST (plus the
para-savarṇa nasal variant of the Kannada where it differs), writes one HTML page per
sarga, per-sarga JSON, and a compact per-edition search index.
"""
from __future__ import annotations

import argparse
import re
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
import daily  # noqa: E402
import grammar  # noqa: E402
import card_art  # noqa: E402
import chandas  # noqa: E402
import characters as chars  # noqa: E402
import mbh_art  # noqa: E402
import gita_art  # noqa: E402
import meter  # noqa: E402
import search_index  # noqa: E402
from translit import iast_to_slp1, render, slp1_to_brahmic, to_digits  # noqa: E402

SCRIPTS = ("knda", "deva", "iast")

KANDAS = [
    # (iast, kannada-ui, english)
    ("bālakāṇḍam", "ಬಾಲಕಾಂಡ", "Bāla Kāṇḍa"),
    ("ayodhyākāṇḍam", "ಅಯೋಧ್ಯಾಕಾಂಡ", "Ayodhyā Kāṇḍa"),
    ("araṇyakāṇḍam", "ಅರಣ್ಯಕಾಂಡ", "Araṇya Kāṇḍa"),
    ("kiṣkindhākāṇḍam", "ಕಿಷ್ಕಿಂಧಾಕಾಂಡ", "Kiṣkindhā Kāṇḍa"),
    ("sundarakāṇḍam", "ಸುಂದರಕಾಂಡ", "Sundara Kāṇḍa"),
    ("yuddhakāṇḍam", "ಯುದ್ಧಕಾಂಡ", "Yuddha Kāṇḍa"),
    ("uttarakāṇḍam", "ಉತ್ತರಕಾಂಡ", "Uttara Kāṇḍa"),
]


PARVANS = [(en.lower().replace(" ", ""), kn, en) for kn, en in mbh_art._NAMES]

# the public address, printed on shared verse cards (change here if a custom domain is added)
SITE = "ramayana-blond.vercel.app"

WORKS = {
    "ram": dict(id="ram", prefix="", kn="ವಾಲ್ಮೀಕಿ ರಾಮಾಯಣ", en="Vālmīki Rāmāyaṇa", short_en="Rāmāyaṇa", short_kn="ರಾಮಾಯಣ", kn_chip="ರಾಮಾಯಣ",
                tile="ರಾ", theme="#1B2358", blurb="Sanskrit text with Kannada",
                editions="editions.json", units=KANDAS, unit="kāṇḍa", units_pl="kāṇḍas", Unit="Kāṇḍa",
                sub="sarga", subs="sargas", Sub="Sarga", sub_kn="ಸರ್ಗ", sub_deva="सर्गः", sub_iast="sargaḥ",
                epic_kn="ರಾಮಾಯಣದಲ್ಲಿ", lean=False, site=SITE,
                credit='Baroda Critical Edition text from <a href="https://gretil.sub.uni-goettingen.de/">GRETIL</a>, CC BY-NC-SA 4.0; Traditional (Vulgate) text from <a href="https://sa.wikisource.org/">Sanskrit Wikisource</a>, CC BY-SA 4.0. Not for commercial use.'),
    "mbh": dict(id="mbh", prefix="mbh/", kn="ಮಹಾಭಾರತ", en="Mahābhārata", short_en="Mahābhārata", short_kn="ಮಹಾಭಾರತ", kn_chip="ಮಹಾಭಾರತ",
                tile="ಮ", theme="#3B1220", blurb="Sanskrit text with Kannada",
                editions="editions_mbh.json", units=PARVANS, unit="parva", units_pl="parvas", Unit="Parva",
                sub="adhyāya", subs="adhyāyas", Sub="Adhyāya", sub_kn="ಅಧ್ಯಾಯ", sub_deva="अध्यायः", sub_iast="adhyāyaḥ",
                epic_kn="ಮಹಾಭಾರತದಲ್ಲಿ", lean=True, site=SITE + "/mbh",
                credit='Pune critical text © Bhandarkar Oriental Research Institute, via <a href="https://gretil.sub.uni-goettingen.de/">GRETIL</a>, shown with attribution for non-commercial reading; Traditional (Kumbakonam) text from <a href="https://github.com/sarit/SARIT-corpus">SARIT</a>, CC BY-SA 3.0. Not for commercial use.'),
    # The Bhagavadgītā, taken out of the Mahābhārata's Bhīṣma Parva (etl/extract_gita.py). One unit whose
    # pages are its 18 adhyāyas (gita/<ed>/1/<adhyāya>/); page 0 holds the Gītā Dhyāna ślokas. Verse refs are adhyāya.verse.
    "gita": dict(id="gita", prefix="gita/", kn="ಶ್ರೀಮದ್ಭಗವದ್ಗೀತಾ", en="Bhagavadgītā", short_en="Bhagavadgītā", short_kn="ಭಗವದ್ಗೀತಾ", kn_chip="ಭಗವದ್ಗೀತಾ",
                 tile="ಗೀ", theme="#5C3A12", blurb="Sanskrit text with Kannada",
                 editions="editions_gita.json", units=[("śrīmadbhagavadgītā", "ಶ್ರೀಮದ್ಭಗವದ್ಗೀತಾ", "Bhagavadgītā")],
                 unit="Gītā", units_pl="adhyāyas", Unit="Adhyāya",
                 sub="adhyāya", subs="adhyāyas", Sub="Adhyāya", sub_kn="ಅಧ್ಯಾಯ", sub_deva="अध्यायः", sub_iast="adhyāyaḥ",
                 epic_kn="ಭಗವದ್ಗೀತೆಯಲ್ಲಿ", lean=False, single=True, site=SITE + "/gita",
                 credit='The Gītā is Bhīṣma Parva 25–42 of the Kumbakonam Mahābhārata (<a href="https://github.com/sarit/SARIT-corpus">SARIT</a>, CC BY-SA 3.0) and 23–40 of the Pune critical text (© Bhandarkar Oriental Research Institute, via <a href="https://gretil.sub.uni-goettingen.de/">GRETIL</a>, shown with attribution for non-commercial reading). Not for commercial use.'),
}

EPICS = ("ram", "mbh")          # the works the Chandas appendix counts (the Gītā is already inside the Mahābhārata)
GITA_DIR = ROOT / "data" / "gita"


def gita_chapters() -> list[dict]:
    """The 18 adhyāyas with their traditional names (data/gita/chapters.json) and card colours."""
    p = GITA_DIR / "chapters.json"
    raw = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    rows = raw["chapters"] if isinstance(raw, dict) else raw
    by = {r["ch"]: r for r in rows}
    out = []
    for ch in range(1, 19):
        r = by.get(ch, {})
        iast = r.get("iast", f"adhyāyaḥ {ch}")
        d = {"n": ch, "iast": iast, "en": r.get("en", f"Adhyāya {ch}"),
             "kn": r.get("kn") or slp1_to_brahmic(iast_to_slp1(iast), "knda"),
             "deva": r.get("deva") or slp1_to_brahmic(iast_to_slp1(iast), "deva"),
             "n_knda": to_digits(ch, "knda"), "n_deva": to_digits(ch, "deva")}
        d.update(gita_art.card(ch))
        out.append(d)
    return out


def gita_dhyana() -> dict | None:
    p = GITA_DIR / "dhyana.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def load_recs(W: dict, ed_id: str) -> list[dict]:
    """An edition's verse records. Gītā records ({ch, v}) are put on the k/s/v frame the pages use: k=1, s=adhyāya,
    with the Dhyāna ślokas as adhyāya 0."""
    recs = [json.loads(l) for l in open(norm_path(W, ed_id), encoding="utf-8")]
    for r in recs:  # editors' running numbers inside a verse ("[1] … [171]", Pune 12.325.4) are not text: hide them
        if any("[" in p for ln in r["lines"] for p in ln):
            r["lines"] = [[re.sub(r"\s*\[\d+(?:_\d+)?\]", "", p) for p in ln] for ln in r["lines"]]
    if W["id"] != "gita":
        return recs
    for r in recs:
        r["k"], r["s"] = 1, r["ch"]
    dh = gita_dhyana()
    if dh:
        recs = [{"uid": f"BG-{ed_id.upper()}-00-{d['n']:03d}", "k": 1, "s": 0, "ch": 0, "v": d["n"], "lines": d["lines"],
                 "meter": d.get("meter"), "dhyana": True} for d in dh["verses"]] + recs
    return recs


# the Pariśiṣṭa (appendix) chip beside the two works; its pages are built by build_appendix()
APPENDIX = dict(id="app", prefix="appendix/", kn_chip="\u0caa\u0cb0\u0cbf\u0cb6\u0cbf\u0cb7\u0ccd\u0c9f", short_en="Pariśiṣṭa", sub_en="Chandas, Characters, Stotras, Gītās, Atlas", theme="#1F4B3F")


def load_editions(W=None):
    return json.loads((ROOT / "data" / (W or WORKS["ram"])["editions"]).read_text(encoding="utf-8"))


def norm_path(W: dict, ed: str) -> Path:
    base = ROOT / "data" / "normalized"
    return (base / W["id"] if W["id"] in ("mbh", "gita") else base) / f"{ed}.jsonl"


def sx(kn: str, deva: str, iast: str):
    """One label in all three scripts; style.css shows the one that matches the reader's script choice."""
    from markupsafe import Markup, escape
    return Markup(f'<span class="sx sx-kn" lang="kn">{escape(kn)}</span><span class="sx sx-deva" lang="sa">{escape(deva)}</span><span class="sx sx-iast" lang="sa-Latn">{escape(iast)}</span>')


def unit_info(W: dict, k: int) -> dict:
    iast, kn, en = W["units"][k - 1]
    d = {"n": k, "iast": iast, "kn": kn, "en": en,
         "deva": slp1_to_brahmic(iast_to_slp1(iast), "deva"),
         "n_knda": to_digits(k, "knda"), "n_deva": to_digits(k, "deva")}
    if W["id"] == "mbh":
        bg, panel = mbh_art.PAL[(k - 1) % 6]
        d.update(kb=bg, kp=panel, svg=mbh_art.svg(k).replace('class="kart"', 'class="kart" data-v="0"', 1))
    if W["id"] == "gita":
        d.update(gita_art.card(0))
        return d
    d["alts"] = card_art.alts(W["id"], k)
    return d


def kanda_info(k: int) -> dict:
    return unit_info(WORKS["ram"], k)


def end_marks(script: str, ref: str | None = None) -> tuple[str, str]:
    """Verse-end marks as HTML: the daṇḍas (and the reference, if given) sit in <span class="d"> (accent colour, bold).
    The reader shows the reference in the verse's pill, so its closing mark is a plain ॥; the Chandas examples pass it."""
    from markupsafe import Markup
    nb = "\u00a0"  # keep daṇḍas on the line they close
    if script == "iast":
        mid, last = f"{nb}|", (f"{nb}||{nb}{ref}{nb}||" if ref else f"{nb}||")
    else:
        mid, last = f"{nb}।", (f"{nb}॥{nb}{to_digits(ref, script)}{nb}॥" if ref else f"{nb}॥")
    return Markup('<span class="d">%s</span>') % mid, Markup('<span class="d">%s</span>') % last


def with_marks(lines: list[str], mid, last) -> list:
    """Escaped verse lines, each followed by its end mark (Markup, safe to print as is)."""
    from markupsafe import escape
    return [escape(l) + (last if i == len(lines) - 1 else mid) for i, l in enumerate(lines)]


def verse_ref(rec: dict) -> str:
    """'k.s.v'; a Gītā verse is 'adhyāya.verse', a Dhyāna śloka just its number."""
    if str(rec.get("uid", "")).startswith("BG-"):
        return str(rec["v"]) if rec["s"] == 0 else f'{rec["s"]}.{rec["v"]}'
    return f'{rec["k"]}.{rec["s"]}.{rec["v"]}'


def render_verse(rec: dict, ed: dict, W: dict | None = None) -> dict:
    slp_lines = [" ".join(iast_to_slp1(p) for p in line) for line in rec["lines"]]
    ref = verse_ref(rec)
    out = {}
    for sc in SCRIPTS:
        mid, last = end_marks(sc)
        raw = [render(l, sc) for l in slp_lines]
        base = with_marks(raw, mid, last)
        alt = None
        if sc == "knda":                     # the "classical pañcama" switch is Kannada-only
            ps = [render(l, sc, savarna=True) for l in slp_lines]
            if ps != raw:
                alt = with_marks(ps, mid, last)
        out[sc] = {"lines": base, "savarna": alt}
    met = meter.identify([[iast_to_slp1(p) for p in line] for line in rec["lines"]])
    scan = [" ".join("".join("ऽ" if w == "G" else "।" for w in pada) for pada in line)
            for line in met["scansion"]]
    return {
        "lines": rec["lines"],
        "uid": rec["uid"], "k": rec["k"], "s": rec["s"], "v": rec["v"], "ref": ref,
        "v_knda": to_digits(rec["v"], "knda"), "v_deva": to_digits(rec["v"], "deva"),
        "ref_knda": to_digits(ref, "knda"), "ref_deva": to_digits(ref, "deva"),
        "text": out, "meter": rec.get("meter"), "scan": scan,
        "slp1": " / ".join(slp_lines),
        "ids": rec_ids(rec, ed),
        "crosswalk": crosswalk_for(rec, ed, W),
        "flags": rec.get("flags", []),
        "speaker": ({sc: render(" ".join(iast_to_slp1(w) for w in rec["speaker"].split()), sc) for sc in SCRIPTS}
                    if rec.get("speaker") else None),
        "mbh": mbh_place(rec),
        "speaker_at": rec.get("speaker_at"),
        "corrected": rec.get("corrected"),
        "corr_mark": rec["uid"] in PHASE_A_UIDS,
    }


def mbh_place(rec: dict) -> dict | None:
    """Where a Gītā verse stands in the Mahābhārata reader (same edition)."""
    m = rec.get("mbh_uid")
    if not m:
        return None
    e, k, s, v = uid_ref(m)
    return {"ref": f"{k}.{s}.{v}", "path": f"mbh/{e}/{k}/{s}/#v{v}"}


def lean_verse(rec: dict, ed: dict | None = None, W: dict | None = None) -> dict:
    """Mahābhārata verse: IAST only (lean.js builds Kannada and Devanāgarī from it).
    With ed and W it also carries the cross-walk link and where its word-by-word data lives."""
    slp_lines = [" ".join(iast_to_slp1(p) for p in line) for line in rec["lines"]]
    ref = f'{rec["k"]}.{rec["s"]}.{rec["v"]}'
    mid, last = end_marks("iast")
    lines = with_marks([render(l, "iast") for l in slp_lines], mid, last)
    scan = []
    if rec.get("meter"):
        met = meter.identify([[iast_to_slp1(p) for p in line] for line in rec["lines"]])
        scan = [" ".join("".join("ऽ" if w == "G" else "।" for w in pada) for pada in line) for line in met["scansion"]]
    raw_corr = rec.get("corrected", ())
    out = {"uid": rec["uid"], "k": rec["k"], "s": rec["s"], "v": rec["v"], "ref": ref, "iast": lines,
           "meter": rec.get("meter"), "scan": scan, "slp1": " / ".join(slp_lines), "flags": rec.get("flags", []),
           "ids": [{"label": "GRETIL", "value": rec["gretil_id"]}] if rec.get("gretil_id") else
                  [{"label": "Source", "value": rec["source_ref"]}] if rec.get("source_ref") else [],
           "crosswalk": None, "wsrc": None,
           "corrected": [c for c in raw_corr if " / " not in c[1]],
           "corr_split": any(" / " in c[1] for c in raw_corr),
           "corr_mark": rec["uid"] in PHASE_A_UIDS}
    # speaker lines ("sañjaya uvāca", etl/split_speakers.py): above the verse (at 0) in all three scripts,
    # or inside it before line i (IAST; lean.js renders the other scripts)
    def spk3(t):
        l1 = " ".join(iast_to_slp1(w) for w in t.split())
        return sx(render(l1, "knda"), render(l1, "deva"), render(l1, "iast"))
    out["spk0"] = [spk3(x["t"]) for x in rec.get("spk", []) if x["at"] == 0 or not rec["lines"]]
    out["spk_at"] = {x["at"]: render(" ".join(iast_to_slp1(w) for w in x["t"].split()), "iast")
                     for x in rec.get("spk", []) if x["at"] > 0 and rec["lines"]}
    # Pune Appendix I passages that the source runs into this verse: shown in a fold (lean.js renders them on open)
    out["app"] = []
    for a in rec.get("app", []):
        ls = [render(" ".join(iast_to_slp1(p) for p in ln), "iast") for ln in a["lines"]]
        rows, sp = [], sorted(a.get("spk", []), key=lambda x: x["at"])
        for i, l in enumerate(ls):
            rows += [(True, render(iast_to_slp1(x["t"]), "iast")) for x in sp if x["at"] == i]
            rows.append((False, l))
        rows += [(True, render(iast_to_slp1(x["t"]), "iast")) for x in sp if x["at"] >= len(ls)]
        out["app"].append({"id": a["id"].lstrip("0") or a["id"], "n": len(ls), "rows": rows,
                           "inside": 0 < a["at"] < len(rec["lines"]), "after": a["at"]})
    if ed is not None:
        cw = crosswalk_for(rec, ed, W)
        out["crosswalk"] = cw
        if ed["id"] == "ce":
            if rec["uid"] in MBH_WORD_UIDS:
                out["wsrc"] = {"url": "words.json", "vn": rec["v"], "note": ""}
        elif cw and len(cw["links"]) == 1 and cw["status"] in ("match", "variant", "partial", "regrouped"):
            oe, tk, ts, tv = uid_ref(cw_target_uid(cw))
            if f"CE-{tk}-{ts:03d}-{tv:03d}" in MBH_WORD_UIDS:
                out["wsrc"] = {"url": cw["links"][0]["path"].split("#")[0] + "words.json", "vn": tv,
                               "note": "" if cw["status"] == "match" else cw["status"]}
    out["sub"] = []
    if rec.get("sub"):
        subs = []
        for sb in rec["sub"]:
            sub_rec = {
                "uid": f'{rec["uid"]}.{sb["n"]}',
                "k": rec["k"], "s": rec["s"], "v": f'{rec["v"]}.{sb["n"]}',
                "lines": sb["lines"], "meter": sb.get("meter"),
                "spk": sb.get("spk", []),
                "corrected": sb.get("corrected", []),
                "source_ref": rec.get("source_ref"),
            }
            sv = lean_verse(sub_rec)
            sv["sub_of"] = rec["v"]
            subs.append(sv)
        out["sub"] = subs
        out["sub_note"] = rec.get("sub_note", "Kumbakonam unnumbered passage")
        first_ref = subs[0]["ref"]
        rng = first_ref if len(subs) == 1 else f'{first_ref}–{rec["sub"][-1]["n"]}'
        out["sub_range_sx"] = sx(to_digits(rng, "knda"), to_digits(rng, "deva"), rng)
    return out


def cw_target_uid(cw: dict) -> str:
    """'ce/6/23/#v4' -> 'CE-6-23-4' (uid_ref only needs the four parts)."""
    e, k, s, frag = cw["links"][0]["path"].split("/")
    return f"{e.upper()}-{k}-{s}-{frag[2:]}"


_CW: dict = {}                       # work id -> {"vu": {...}, "ce": {...}}
_SARGA_CW: dict = {}
WORDS: dict[str, list] = {}          # Rāmāyaṇa: CE verse uid -> word units
ANVAYA: dict[tuple[str, str, int, int], dict[int, dict]] = {}  # (work_id, ed, k, s) -> {v: {a, kn, en}}
MBH_WORDS: dict[tuple, str] = {}     # Mahābhārata: (parva, adhyāya) -> words.json text (built while reading, to keep memory low)
MBH_WORD_UIDS: set[str] = set()      # Pune verse uids that have words
MBH_LEMMAS: dict[str, tuple[str, ...]] = {}  # Pune verse uid -> unique SLP1 lemmas (for search index)
GLOSS: dict[str, str] = {}
GLOSS_KN: dict[str, str] = {}
LEMCNT: dict[str, dict[str, list]] = {"ram": {}, "mbh": {}}   # work -> lemma -> occurrences per kāṇḍa / parva (Characters mention counts)
CHAR_SHELL: list[str] = []                                    # Characters pages the service worker keeps with the shell


def _load_phase_a_errata() -> tuple[set[str], dict]:
    """UIDs corrected in Phase A (marked with a small * next to the verse number) and counts for About."""
    uids: set[str] = set()
    mbh_p = ROOT / "data" / "mbh" / "errata_vu.json"
    mbh_e = json.loads(mbh_p.read_text(encoding="utf-8")).get("errata", []) if mbh_p.exists() else []
    for e in mbh_e:
        uids.add(e["uid"])
    gita_p = ROOT / "data" / "gita" / "errata_vu.json"
    gita_e = json.loads(gita_p.read_text(encoding="utf-8")).get("errata", []) if gita_p.exists() else []
    gita_pa = [e for e in gita_e if str(e.get("by", "")).startswith("Phase A")]
    for e in gita_pa:
        uids.add(e["uid"])
        if e.get("mbh_uid"):
            uids.add(e["mbh_uid"])
    words_e = [e for e in mbh_e if e.get("kind") != "line_split"]
    splits_e = [e for e in mbh_e if e.get("kind") == "line_split"]
    ka_e = [e for e in mbh_e if e.get("phase") == "A4-ka"]
    stats = {
        "total": len(mbh_e) + len(gita_pa),
        "verses": len({e["uid"] for e in mbh_e}) + len({e["uid"] for e in gita_pa}),
        "words": len(words_e) + len(gita_pa),
        "word_verses": len({e["uid"] for e in words_e}) + len({e["uid"] for e in gita_pa}),
        "splits": len(splits_e),
        "ka": len(ka_e),
    }
    return uids, stats


PHASE_A_UIDS, PHASE_A_STATS = _load_phase_a_errata()


def _count_lemmas(work: str, k: int, units: list) -> None:
    n = len(WORKS[work]["units"])
    tab = LEMCNT[work]
    for u in units:
        ls = u["l"]
        for l in (ls + ["".join(ls)] if len(ls) > 1 else ls):
            row = tab.get(l)
            if row is None:
                row = tab[l] = [0] * n
            row[k - 1] += 1


def _words_json(verses: dict, lemmas: set) -> str:
    return json.dumps({"verses": verses,
                       "gloss": {l: GLOSS[l] for l in sorted(lemmas) if l in GLOSS},
                       "kn": {l: GLOSS_KN[l] for l in sorted(lemmas) if l in GLOSS_KN}},
                      ensure_ascii=False, separators=(",", ":"))


def _load_anvaya_file(f: Path) -> dict[int, dict]:
    raw = json.loads(f.read_text(encoding="utf-8"))
    verses = {}
    for vn, entry in raw.items():
        if not isinstance(entry, dict) or not entry.get("anvaya_iast"):
            continue
        key = int(vn) if vn.isdigit() else vn
        verses[key] = {
            "a": iast_to_slp1(entry["anvaya_iast"]),
            "kn": entry.get("tatparya_kn", ""),
            "en": entry.get("tatparya_en", ""),
        }
    return verses


def load_anvaya() -> None:
    """Load Rāmāyaṇa, Mahābhārata (data/{ram,mbh}/anvaya/{vu,ce}/k*/s*.json) and Gītā (data/gita/anvaya/{vu,ce}/s*.json) Anvaya & Tātparya."""
    for wid in ("ram", "mbh"):
        base = ROOT / "data" / wid / "anvaya"
        if not base.exists():
            continue
        for ed in ("vu", "ce"):
            ed_dir = base / ed
            if not ed_dir.exists():
                continue
            for f in sorted(ed_dir.glob("k*/s*.json")):
                k = int(f.parent.name[1:])
                s = int(f.stem[1:])
                verses = _load_anvaya_file(f)
                if verses:
                    ANVAYA[(wid, ed, k, s)] = verses
    gita_base = ROOT / "data" / "gita" / "anvaya"
    if gita_base.exists():
        for ed in ("vu", "ce"):
            ed_dir = gita_base / ed
            if not ed_dir.exists():
                continue
            for f in sorted(ed_dir.glob("s*.json")):
                s = int(f.stem[1:])
                verses = _load_anvaya_file(f)
                if verses:
                    ANVAYA[("gita", ed, 1, s)] = verses


def _anvaya_for_verse(W: dict, ed_id: str, k: int, s: int, v: dict) -> dict | None:
    """Return {url, vn, note} for a Rāmāyaṇa, Mahābhārata, or Gītā verse's Anvaya/Tātparya, or None."""
    wid = W["id"]
    if wid not in ("ram", "gita", "mbh"):
        return None
    local = ANVAYA.get((wid, ed_id, k, s))
    if local and v["v"] in local:
        return {"url": "anvaya.json", "vn": v["v"], "note": ""}
    if wid == "gita" and ed_id == "ce" and s == 0:
        if v["v"] in ANVAYA.get(("gita", "vu", 1, 0), {}):
            return {"url": "vu/1/0/anvaya.json", "vn": v["v"], "note": ""}
    if ed_id == "ce":
        cw = v.get("crosswalk")
        if cw and cw.get("links") and cw["status"] in ("match", "variant", "partial", "regrouped"):
            oe, tk, ts, tv = uid_ref(cw_target_uid(cw))
            if oe == "vu" and tv in ANVAYA.get((wid, "vu", tk, ts), {}):
                note = "" if (cw["status"] == "match" and len(cw["links"]) == 1) else cw["status"]
                return {"url": cw["links"][0]["path"].split("#")[0] + "anvaya.json", "vn": tv,
                        "note": note}
    return None


def _anvaya_data_for_search(W: dict, ed_id: str, k: int, s: int, v: dict) -> tuple[dict | None, tuple[int, int, int] | None]:
    """Return (anvaya_entry_dict, ce_vu_ref) for indexing meaning and sandhi-split anvaya."""
    wid = W["id"]
    local = ANVAYA.get((wid, ed_id, k, s))
    if local and v["v"] in local:
        return local[v["v"]], None
    if wid == "gita" and ed_id == "ce" and s == 0:
        entry = ANVAYA.get(("gita", "vu", 1, 0), {}).get(v["v"])
        if entry:
            return entry, (1, 0, v["v"])
    if ed_id == "ce":
        cw = v.get("crosswalk")
        if cw and cw.get("links") and cw["status"] in ("match", "variant", "partial", "regrouped"):
            oe, tk, ts, tv = uid_ref(cw_target_uid(cw))
            if oe == "vu":
                entry = ANVAYA.get((wid, "vu", tk, ts), {}).get(tv)
                if entry:
                    return entry, (tk, ts, tv)
    return None, None


def _lemmas_for_search(W: dict, ed_id: str, v: dict) -> tuple[str, ...]:
    """Return unique SLP1 DCS lemmas for a verse (direct on CE, via crosswalk on VU)."""
    wid = W["id"]
    uid = v["uid"]
    if ed_id == "vu":
        cw = v.get("crosswalk")
        if not (cw and cw.get("links") and cw["status"] in ("match", "variant", "partial", "regrouped")):
            return ()
        uid = cw_target_uid(cw)
    if wid == "ram":
        units = WORDS.get(uid)
        return tuple({l for u in units for l in u["l"]}) if units else ()
    if wid == "mbh":
        return MBH_LEMMAS.get(uid, ())
    return ()


def load_words() -> None:
    """Word-by-word analysis (DCS) and lemma glosses, keyed by Critical Edition verse uid."""
    import gzip
    wp = ROOT / "data" / "normalized" / "words.jsonl"
    gp = ROOT / "data" / "lexicon" / "gloss.json"
    kp = ROOT / "data" / "lexicon" / "gloss_kn.json"
    if wp.exists():
        for line in open(wp, encoding="utf-8"):
            r = json.loads(line)
            WORDS[r["uid"]] = r["units"]
            _count_lemmas("ram", int(r["uid"].split("-")[1]), r["units"])
    if gp.exists():
        GLOSS.update(json.loads(gp.read_text(encoding="utf-8")))
    if kp.exists():
        GLOSS_KN.update(json.loads(kp.read_text(encoding="utf-8")))
    mp = ROOT / "data" / "normalized" / "mbh" / "words.jsonl.gz"
    if mp.exists():
        cur, verses, lemmas, seen = None, {}, set(), set()
        for line in gzip.open(mp, "rt", encoding="utf-8"):
            r = json.loads(line)
            _, k, s, v = r["uid"].split("-")
            key = (int(k), int(s))
            if key != cur:
                if cur is not None:
                    MBH_WORDS[cur] = _words_json(verses, lemmas)
                assert key not in seen, f"words for {key} are not contiguous in {mp.name}"
                cur, verses, lemmas = key, {}, set()
                seen.add(key)
            verses[int(v)] = r["units"]
            MBH_WORD_UIDS.add(r["uid"])
            v_lems = tuple({l for u in r["units"] for l in u["l"]})
            if v_lems:
                MBH_LEMMAS[r["uid"]] = v_lems
            _count_lemmas("mbh", int(k), r["units"])
            lemmas.update(v_lems)
        if cur is not None:
            MBH_WORDS[cur] = _words_json(verses, lemmas)


_EDITION_LABEL = {"ce": "Baroda Text", "vu": "Traditional Text"}


def edition_label(W: dict | None, ed_id: str) -> str:
    if W is not None and W["id"] in ("mbh", "gita"):
        return {"ce": "Pune Text", "vu": "Traditional Text"}[ed_id]
    return _EDITION_LABEL[ed_id]
STATUS_TEXT = {
    "match": "{other} {refs}",
    "variant": "Different reading in the {other} ({refs})",
    "regrouped": "Lines grouped differently in the {other} ({refs})",
    "partial": "Only partly in the {other} ({refs})",
    "absent": "Not in the {other}",
}


def uid_ref(uid: str) -> tuple[str, int, int, int]:
    parts = uid.split("-")
    if parts[0] == "BG":                      # BG-VU-02-047: Gītā adhyāya 2, verse 47 (k is always 1)
        return parts[1].lower(), 1, int(parts[2]), int(parts[3])
    ed, k, s, v = parts
    return ed.lower(), int(k), int(s), int(v)


def crosswalk_for(rec: dict, ed: dict, W: dict | None = None):
    """Per-verse link to the other edition, from data/crosswalk/[mbh/]verses.json."""
    wid = W["id"] if W else "ram"
    if wid not in _CW:
        p = ROOT / "data" / "crosswalk" / (wid if wid in ("mbh", "gita") else "") / "verses.json"
        _CW[wid] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    entry = _CW[wid].get(ed["id"], {}).get(rec["uid"])
    if not entry:
        return None
    other = "ce" if ed["id"] == "vu" else "vu"
    links = []
    for t in entry.get("targets", []):
        oe, k, s, v = uid_ref(t)
        links.append({"ref": f"{s}.{v}" if wid == "gita" else f"{k}.{s}.{v}", "path": f"{oe}/{k}/{s}/#v{v}"})
    return {"status": entry["status"], "other": other, "other_label": edition_label(W, other),
            "links": links, "score": entry.get("score")}


def rec_ids(rec: dict, ed: dict) -> list[dict]:
    ids = []
    if rec.get("gretil_id"):
        ids.append({"label": "GRETIL", "value": rec["gretil_id"]})
    if rec.get("source_ref"):
        ids.append({"label": ed.get("source_label", "Source"), "value": rec["source_ref"]})
    return ids


def make_env() -> Environment:
    env = Environment(loader=FileSystemLoader(ROOT / "site" / "templates"),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.filters["knda"] = lambda n: to_digits(n, "knda")
    env.globals["sx"] = sx
    env.globals["unit_sx"] = lambda k: sx(k["kn"], k["deva"], k["en"])
    env.globals["work_sx"] = lambda w: sx(w["kn_chip"], slp1_to_brahmic(iast_to_slp1(w["short_en"]), "deva"), w["short_en"])
    env.globals["num_sx"] = lambda n: sx(to_digits(n, "knda"), to_digits(n, "deva"), str(n))
    env.filters["deva"] = lambda n: to_digits(n, "deva")
    return env


NO_WORDS_CE: set = set()
NAV: dict = {}                       # work -> edition -> unit -> sarga numbers ([first, last] when contiguous), for the jump sheet
GITA_START = {"ce": 23, "vu": 25}    # Bhīṣma Parva adhyāya where the Gītā begins in each Mahābhārata edition


def mbh_gita_chapter(ed_id: str, k: int, s: int) -> int | None:
    """Gītā adhyāya held by Mahābhārata adhyāya k.s of this edition, else None."""
    if k == 6 and GITA_START[ed_id] <= s < GITA_START[ed_id] + 18:
        return s - GITA_START[ed_id] + 1
    return None


def gita_note(s: int) -> str:
    if s == 0:
        return ""
    return "Word-by-word meanings are not yet available for the Gītā: the Digital Corpus of Sanskrit leaves it out."


def no_words_note(k: int, s: int) -> str:
    if (k, s) == (6, 23) or (k == 6 and 23 <= s <= 40):
        return ("Word-by-word meanings are not available for the Bhagavadgītā (Bhīṣma Parva 23–40 in the Pune text): "
                "the Digital Corpus of Sanskrit's Mahābhārata file leaves it out.")
    return "Word-by-word meanings are not available for this adhyāya: the Digital Corpus of Sanskrit's Mahābhārata file does not include it."


def build_work(W: dict, out: Path, env: Environment) -> dict:
    """One work (Rāmāyaṇa at the site root, Mahābhārata under /mbh/). Returns what the shared pages need."""
    pre = W["prefix"]
    wdir = out / pre if pre else out
    up = "../" * len([x for x in pre.split("/") if x])          # work root -> site root
    editions = load_editions(W)
    nu = len(W["units"])
    works_list = [{**w, "n_units": len(w["units"]), "n_eds": len(load_editions(w)), "icons": card_art.chip_icons(w["id"])} for w in WORKS.values()]
    works_list.append({**APPENDIX, "icons": card_art.chip_icons("app")})
    base = dict(W=W, works_list=works_list, rail_kandas=[unit_info(W, k) for k in range(1, nu + 1)], rail_eds=editions, editions=editions)
    G = W["id"] == "gita"
    if G:
        base["gita_chs"] = gita_chapters()
        base["dhyana"] = gita_dhyana()

    def ctx(depth: int, **kw) -> dict:
        return {**base, "wroot": "../" * depth, "root": up + "../" * depth, **kw}

    (wdir / "data").mkdir(parents=True, exist_ok=True)
    global NO_WORDS_CE
    if W["lean"]:
        ce_keys = {(r["k"], r["s"]) for r in map(json.loads, open(norm_path(W, "ce"), encoding="utf-8"))}
        NO_WORDS_CE = {key for key in ce_keys if key not in MBH_WORDS}
    summaries = []
    ce_titles = {}
    for ed in editions:
        recs = load_recs(W, ed["id"])
        by_sarga = defaultdict(list)
        for r in recs:
            by_sarga[(r["k"], r["s"])].append(r)
        sarga_keys = sorted(by_sarga)
        nav = {}
        for k in range(1, nu + 1):
            ss = [s for (kk, s) in sarga_keys if kk == k]
            if ss:
                nav[str(k)] = [ss[0], ss[-1]] if ss == list(range(ss[0], ss[-1] + 1)) else ss
        NAV.setdefault(W["id"], {})[ed["id"]] = nav
        titles = {}
        tpath = ROOT / "data" / "normalized" / f'{ed["id"]}_sargas.json'
        if G:
            dh = base["dhyana"]
            if dh:
                titles[(1, 0)] = {"title_iast": dh["title"]["iast"], "sx": sx(dh["title"]["kn"], dh["title"]["deva"], dh["title"]["iast"])}
            for c in base["gita_chs"]:
                titles[(1, c["n"])] = {"title_iast": c["iast"], "title_en": c["en"], "sx": sx(c["kn"], c["deva"], c["iast"])}
        elif not W["lean"] and tpath.exists():
            for t in json.loads(tpath.read_text(encoding="utf-8")):
                titles[(t["k"], t["s"])] = t
        kandas = []
        for k in range(1, nu + 1):
            ks = [s for (kk, s) in sarga_keys if kk == k and s >= 1]
            kandas.append({**unit_info(W, k), "sargas": len(ks),
                           "verses": sum(len(by_sarga[(k, s)]) for s in ks)})
        n_pages = sum(1 for key in sarga_keys if key[1] >= 1)
        if G:
            base.setdefault("gita_counts", {})[ed["id"]] = {s: len(by_sarga[(1, s)]) for (_, s) in sarga_keys}
        summary = {**ed, "kandas": kandas, "verses": sum(len(by_sarga[key]) for key in sarga_keys if key[1] >= 1), "sargas": n_pages}
        summaries.append(summary)
        if ed["id"] == "ce":
            ce_titles = titles

        sidx = search_index.SearchIndexBuilder(W["id"], ed["id"])
        for i, (k, s) in enumerate(sarga_keys):
            prev_key = sarga_keys[i - 1] if i > 0 else None
            next_key = sarga_keys[i + 1] if i + 1 < len(sarga_keys) else None
            page = wdir / ed["id"] / str(k) / str(s) / "index.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            if W["lean"]:
                raw_recs = by_sarga[(k, s)]
                verses = [lean_verse(r, ed, W) for r in raw_recs]
                # verse numbers our copy lacks (empty in the source): a note where the numbering jumps
                last_v = None
                for v in verses:
                    v["gap"] = (last_v + 1, v["v"] - 1) if last_v is not None and last_v >= 1 and v["v"] > last_v + 1 else None
                    last_v = v["v"]
                other_id = "ce" if ed["id"] == "vu" else "vu"
                alt = alt_edition_href(ed, editions, k, s, W)
                wnote = ""
                if ed["id"] == "ce" and (k, s) in NO_WORDS_CE:
                    wnote = no_words_note(k, s)
                elif ed["id"] == "vu" and alt and tuple(map(int, alt["ref"].split("."))) in NO_WORDS_CE:
                    wnote = no_words_note(*map(int, alt["ref"].split(".")))
                if ed["id"] == "ce" and (k, s) in MBH_WORDS:
                    (page.parent / "words.json").write_text(MBH_WORDS[(k, s)], encoding="utf-8")
                anvaya_local = ANVAYA.get((W["id"], ed["id"], k, s))
                for v in verses:
                    v["asrc"] = _anvaya_for_verse(W, ed["id"], k, s, v)
                    for sv in v.get("sub", ()):
                        sv["asrc"] = _anvaya_for_verse(W, ed["id"], k, s, sv)
                gch = mbh_gita_chapter(ed["id"], k, s)
                page.write_text(env.get_template("sarga.html").render(**ctx(
                    3, ed=summary, kanda=kandas[k - 1], s=s, title=None, verses=verses, prev=prev_key, next=next_key,
                    missing_next=(s + 1, next_key[1] - 1) if next_key and next_key[0] == k and next_key[1] > s + 1 else None,
                    gita_link={"href": f'{up}../../../gita/{ed["id"]}/1/{gch}/', "ch": gch} if gch else None,
                    total_in_kanda=kandas[k - 1]["sargas"], page="sarga", alt_href=alt,
                    shared=sum(1 for v in verses if v["crosswalk"] and v["crosswalk"]["status"] != "absent"),
                    has_cw=any(v["crosswalk"] for v in verses), has_anvaya=any(v["asrc"] for v in verses), wnote=wnote,
                    other_label=edition_label(W, other_id), other_id=other_id, iitk=False)), encoding="utf-8")
                if anvaya_local:
                    (page.parent / "anvaya.json").write_text(
                        json.dumps({"verses": anvaya_local}, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8",
                    )
                for r, v in zip(raw_recs, verses):
                    spk = r["spk"][-1]["t"] if r.get("spk") else ""
                    anv_e, ce_vu = _anvaya_data_for_search(W, ed["id"], k, s, v)
                    sidx.add_verse(k, s, v["v"], v["slp1"], v.get("meter") or "", spk,
                                   anv_e, ce_vu, _lemmas_for_search(W, ed["id"], v))
                    for raw_sub, sv in zip(r.get("sub", ()), v.get("sub", ())):
                        sub_spk = raw_sub["spk"][-1]["t"] if raw_sub.get("spk") else ""
                        sub_anv, _ = _anvaya_data_for_search(W, ed["id"], k, s, sv)
                        sidx.add_verse(k, s, sv["v"], sv["slp1"], sv.get("meter") or "", sub_spk,
                                       sub_anv, None, ())
                continue
            raw_recs = by_sarga[(k, s)]
            verses = [render_verse(r, ed, W) for r in raw_recs]
            words = {}
            if ed["id"] == "ce":
                for v in verses:
                    if v["uid"] in WORDS:
                        words[v["v"]] = WORDS[v["uid"]]
                for v in verses:
                    v["has_words"] = v["v"] in words
            anvaya_local = ANVAYA.get((W["id"], ed["id"], k, s)) if W["id"] in ("ram", "gita") else None
            for v in verses:
                v["asrc"] = _anvaya_for_verse(W, ed["id"], k, s, v)
            other_id = "ce" if ed["id"] == "vu" else "vu"
            page.write_text(env.get_template("sarga.html").render(**ctx(
                3, ed=summary, kanda=unit_info(W, k), s=s,
                title=titles.get((k, s)), verses=verses, prev=prev_key, next=next_key,
                total_in_kanda=kandas[k - 1]["sargas"], page="sarga",
                alt_href=alt_edition_href(ed, editions, k, s, W), wnote=gita_note(s) if G else "",
                dhyana=base["dhyana"] if G and s == 0 else None,
                shared=sum(1 for v in verses if v["crosswalk"] and v["crosswalk"]["status"] != "absent"),
                has_cw=any(v["crosswalk"] for v in verses),
                other_label=edition_label(W, other_id), other_id=other_id,
                iitk=any("iitk_restored" in v["flags"] for v in verses),
            )), encoding="utf-8")
            (page.parent / "sarga.json").write_text(json.dumps(
                {"edition": ed["id"], "kanda": k, "sarga": s,
                 "verses": [{key: v[key] for key in ("uid", "ref", "lines", "meter", "ids", "crosswalk", "flags")}
                            for v in verses]},
                ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            if words:
                lemmas = {l for us in words.values() for u in us for l in u["l"]}
                (page.parent / "words.json").write_text(_words_json(words, lemmas), encoding="utf-8")
            if anvaya_local:
                (page.parent / "anvaya.json").write_text(
                    json.dumps({"verses": anvaya_local}, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
            for r, v in zip(raw_recs, verses):
                spk = r.get("speaker") or ""
                anv_e, ce_vu = _anvaya_data_for_search(W, ed["id"], k, s, v)
                sidx.add_verse(k, s, v["v"], v["slp1"], v.get("meter") or "", spk,
                               anv_e, ce_vu, _lemmas_for_search(W, ed["id"], v))

        for k in range(1, nu + 1):
            ks = [s for (kk, s) in sarga_keys if kk == k]
            items = []
            for s in ks:
                if W["lean"]:
                    r0 = next((r for r in by_sarga[(k, s)] if r["v"] >= 1), by_sarga[(k, s)][0])
                    line = render(" ".join(iast_to_slp1(p) for p in r0["lines"][0]), "knda")
                    first = {"text": {"knda": {"lines": [line]}}}
                else:
                    first = render_verse(by_sarga[(k, s)][0], ed, W)
                prev_s = items[-1]["s"] if items else (0 if s > 1 else s)
                items.append({"s": s, "count": len(by_sarga[(k, s)]), "first": first, "title": titles.get((k, s)),
                              "speaker": first.get("speaker") if not W["lean"] else None,
                              "missing_before": (prev_s + 1, s - 1) if s > prev_s + 1 else None})   # adhyāyas absent from our copy
            page = wdir / ed["id"] / str(k) / "index.html"
            page.write_text(env.get_template("kanda.html").render(**ctx(
                2, ed=summary, kanda=kandas[k - 1], items=items, page="kanda")), encoding="utf-8")

        sidx.write(wdir / "data")

    if G:
        fallback = build_daily_gita(wdir, W, editions)
    else:
        fallback = build_daily(out, editions, ce_titles) if not W["lean"] else build_daily_mbh(wdir, W, editions)
    # work pages: home, read, search, edition lists
    common = dict(fallback=json.dumps(fallback, ensure_ascii=False), eds=summaries, ed=summaries[0])
    (wdir / "index.html").write_text(env.get_template("home.html").render(**ctx(0, page="home", **common)), encoding="utf-8")
    for name in ("search", "read"):
        p = wdir / name / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(env.get_template(f"{name}.html").render(**ctx(1, page=name, **common)), encoding="utf-8")
    for ed in summaries:
        p = wdir / ed["id"] / "index.html"
        p.write_text(env.get_template("edition.html").render(**ctx(1, page="edition", **{**common, "ed": ed})), encoding="utf-8")
    print(f'  {W["id"]}: {sum(e["sargas"] for e in summaries)} pages for {", ".join(e["id"] for e in summaries)}')
    return {"W": W, "eds": summaries, "base": base}


def build_work_base() -> dict:
    """The context the shared pages (appendix) take from the Rāmāyaṇa build, without building the work (development flag)."""
    W = WORKS["ram"]
    editions = load_editions(W)
    works_list = [{**w, "n_units": len(w["units"]), "n_eds": len(load_editions(w)), "icons": card_art.chip_icons(w["id"])} for w in WORKS.values()]
    works_list.append({**APPENDIX, "icons": card_art.chip_icons("app")})
    return dict(W=W, works_list=works_list, rail_kandas=[unit_info(W, k) for k in range(1, len(W["units"]) + 1)], rail_eds=editions, editions=editions)


def build(out: Path, only: str | None = None) -> None:
    env = make_env()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "site" / "static", out / "static")
    sources = json.loads((ROOT / "etl" / "sources.json").read_text(encoding="utf-8"))
    load_words()
    load_anvaya()
    (out / "data").mkdir(exist_ok=True)
    (out / "data" / "grammar.json").write_text(
        json.dumps(grammar.as_json(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    build_dict(out)
    done = [build_work(W, out, env) for key, W in WORKS.items() if only in (None, key)]
    ram = next(d for d in done if d["W"]["id"] == "ram") if only in (None, "ram") else done[0]
    # shared pages at the site root: About and Saved (their tab bar is the Rāmāyaṇa's; app.js points it at the last-used work)
    cw_report = ROOT / "data" / "crosswalk" / "report.json"
    changes = json.loads((ROOT / "data" / "changes.json").read_text(encoding="utf-8"))
    mbh_rep = ROOT / "data" / "crosswalk" / "mbh" / "report.json"
    _err = json.loads((ROOT / "data" / "gita" / "errata_vu.json").read_text(encoding="utf-8"))["errata"] if (ROOT / "data" / "gita" / "errata_vu.json").exists() else []
    shared = dict(**ram["base"], gita_errata=len(_err), gita_errata_verses=len({e["uid"] for e in _err}), mbh_errata=PHASE_A_STATS, mbh_cw=json.loads(mbh_rep.read_text()) if mbh_rep.exists() else None, wroot="../", root="../", changes=changes, sources=sources, eds=ram["eds"], ed=ram["eds"][0],
                  works=[(d["W"], d["eds"]) for d in done],
                  crosswalk=json.loads(cw_report.read_text()) if cw_report.exists() and len(ram["eds"]) > 1 else None)
    for name in ("about", "my", "privacy"):
        p = out / name / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(env.get_template(f"{name}.html").render(page=name, **shared), encoding="utf-8")
    if only is None:
        build_appendix(out, env, ram["base"])
        build_characters(out, env, ram["base"])
        build_stotras(out, env, ram["base"])
        build_atlas(out, env, ram["base"])
    write_units(out)
    if only is None:
        write_daily(out)
    write_pwa(out, done)
    (out / ".nojekyll").write_text("")
    print(f"built {sum(e['sargas'] for d in done for e in d['eds'])} sarga/adhyāya pages -> {out}")


def build_dict(out: Path) -> None:
    """The Śabdārtha Kaustubha dictionary app (vendor/kosha, copied from hms-cap/VedaAlokana by etl/sync_kosha.sh)
    goes to dist/dict/ unchanged, except for a link back to Itihāsa in its top bar."""
    src = ROOT / "vendor" / "kosha"
    if not src.exists():
        return
    shutil.copytree(src, out / "dict")
    (out / "dict" / "SOURCE.txt").unlink(missing_ok=True)
    page = out / "dict" / "kosha" / "index.html"
    html = page.read_text(encoding="utf-8")
    assert '<span class="sp"></span>' in html and "</head>" in html
    html = html.replace('<span class="sp"></span>', '<span class="sp"></span><a class="itihasa-back" href="../../" lang="kn">\u0c87\u0ca4\u0cbf\u0cb9\u0cbe\u0cb8</a>', 1)
    # follow Itihāsa's light/dark setting (vr-prefs; no value means light), and let "back" return to the verse the reader came from (?from=)
    head_js = ("<script>(function(){try{var t=(JSON.parse(localStorage.getItem('vr-prefs')||'{}')).theme,d=document.documentElement;"
               "if(t==='system')d.removeAttribute('data-theme');else d.setAttribute('data-theme',t==='dark'?'dark':'light')}catch(e){}"
               "try{var f=new URLSearchParams(location.search).get('from');if(f&&f.charAt(0)==='/'&&f.charAt(1)!=='/'){"
               "document.addEventListener('DOMContentLoaded',function(){var a=document.querySelector('.itihasa-back');if(!a)return;a.href=f;"
               "var m=/\\/(?:ce|vu)\\/(\\d+)\\/(\\d+)\\/(?:#v(\\d+))?/.exec(f);a.removeAttribute('lang');"
               "a.textContent='\\u2190 '+(m?m[1]+'.'+m[2]+(m[3]?'.'+m[3]:''):'Itihasa')})}}catch(e){}})()</script>\n")
    html = html.replace("</head>", head_js + '<link rel="stylesheet" href="itihasa.css">\n</head>', 1)
    page.write_text(html, encoding="utf-8")
    app = out / "dict" / "kosha" / "app.js"
    js = app.read_text(encoding="utf-8")
    seg = re.search(r'<div class="seg" id="abTheme".*?</div>', js)
    assert seg and "pick('#abTheme', 'theme', applyTheme);" in js and "const savePrefs =" in js
    js = js.replace(seg.group(0), '<p class="muted" id="abTheme">Light or dark follows the setting in Itihāsa (now: ${prefs.theme}).</p>')
    js = js.replace("pick('#abTheme', 'theme', applyTheme);", "")
    js = js.replace("const savePrefs =", """const itheme = () => { try { const t = JSON.parse(localStorage.getItem('vr-prefs') || '{}').theme; return t === 'dark' || t === 'system' ? t : 'light'; } catch { return 'light'; } };
prefs.theme = itheme(); // Itihāsa's setting, not this app's own
window.addEventListener('storage', (e) => { if (e.key === 'vr-prefs') { prefs.theme = itheme(); applyTheme(); } });
const savePrefs =""", 1)
    app.write_text(js, encoding="utf-8")
    ver = out / "dict" / "kosha" / "version.js"           # a new shell for the service worker of anyone who already opened it
    v = ver.read_text(encoding="utf-8")
    assert "version: '1.1.4'" in v
    ver.write_text(v.replace("version: '1.1.4'", "version: '1.1.4-itihasa.2'"), encoding="utf-8")
    (out / "dict" / "kosha" / "itihasa.css").write_text(
        ".itihasa-back{font-size:.9rem;font-weight:700;text-decoration:none;color:inherit;border:1px solid currentColor;border-radius:999px;padding:.25rem .8rem;opacity:.85}\n"
        ".itihasa-back:hover{opacity:1}\n", encoding="utf-8")


DAILY: list = []                     # cards of all works; write_daily() writes them as one set for every home page


def write_units(out: Path) -> None:
    """data/units.json: kāṇḍa / parva / adhyāya names per work in three scripts, for the bookmarks list."""
    d = {}
    for key, W in WORKS.items():
        d[key] = {str(k): [kn, slp1_to_brahmic(iast_to_slp1(iast), "deva"), iast] for k, (iast, kn, en) in enumerate(W["units"], 1)}
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "units.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if NAV:
        (out / "data" / "nav.json").write_text(json.dumps(NAV, separators=(",", ":")), encoding="utf-8")


def write_daily(out: Path) -> None:
    """One card a day for the whole site: the three works' quote cards in one fixed, shuffled order."""
    cards = sorted(DAILY, key=lambda c: daily.digest("day" + c["wk"] + c["uid"] + c["ed"] + c["ref"]))
    from math import gcd
    assert gcd(daily.STRIDE, len(cards)) == 1, len(cards)
    daily.write(out, cards)


def daily_quotes(wid: str, recs_of) -> list[tuple[dict, dict]]:
    """Today's śloka set: well-known verses from data/daily/quotes_<work>.json, each with its meaning.
    recs_of(ed) -> {ref: record}. Returns [(record, quote)] in a fixed shuffled order."""
    qs = json.loads((ROOT / "data" / "daily" / f"quotes_{wid}.json").read_text(encoding="utf-8"))["quotes"]
    out = []
    for q in qs:
        r = recs_of(q["ed"]).get(q["ref"])
        assert r, f"quotes_{wid}: no verse {q['ed']} {q['ref']}"
        out.append((r, q))
    return sorted(out, key=lambda t: daily.digest("order" + t[0]["uid"]))


def _ksv(r: dict) -> str:
    return f'{r["k"]}.{r["s"]}.{r["v"]}'


def build_daily(out: Path, editions, titles: dict) -> dict:
    """365 automatic verse-of-the-day cards (etl/daily.py) -> dist/data/daily/. Returns the fallback card."""
    ed = next(e for e in editions if e["id"] == "ce")
    recs = [json.loads(l) for l in open(ROOT / "data" / "normalized" / "ce.jsonl", encoding="utf-8")]
    cur = json.loads((ROOT / "data" / "daily" / "curated.json").read_text(encoding="utf-8"))
    cur.pop("_comment", None)
    sizes = defaultdict(int)
    for r in recs:
        sizes[(r["k"], r["s"])] += 1
    def metre_of(r):
        return r.get("meter")

    def has_match(r):
        cw = crosswalk_for(r, ed)
        return bool(cw) and cw["status"] == "match" and len(cw["links"]) == 1

    eds = {e["id"]: e for e in editions}
    byed = {"ce": {_ksv(r): r for r in recs},
            "vu": {_ksv(r): r for r in (json.loads(l) for l in open(ROOT / "data" / "normalized" / "vu.jsonl", encoding="utf-8"))}}
    for r in byed["vu"].values():
        sizes[("vu", r["k"], r["s"])] += 1
    chosen = daily_quotes("ram", lambda e: byed[e])

    def card(r, e=ed):
        v = render_verse(r, e)
        k = kanda_info(r["k"])
        units = []
        wuid = r["uid"]
        if e["id"] != "ce":
            cw0 = v["crosswalk"]
            wuid = None
            if cw0 and cw0["status"] == "match" and len(cw0["links"]) == 1:
                _, tk, ts, tv = uid_ref(cw_target_uid(cw0))
                wuid = f"CE-{tk}-{ts:03d}-{tv:03d}"
        for u in WORDS.get(wuid, []):
            g = GLOSS.get(u["l"][-1], "")          # the head word of a compound carries the grammar
            g = re.sub(r"^(?:p\. ?p\. ?\d*\s*|pass\. ?\d*\s*|Ved\.\s*|[PAU]\.,?\s*)", "", g.split(" | ")[0]).strip()
            if len(g) > 70:
                g = g[:70].rsplit(",", 1)[0].rsplit(" ", 1)[0] if "," in g[:70] else g[:70].rsplit(" ", 1)[0]
            if g and u["t"].get("pos") != "i" and len(units) < 8:
                d = {"f": u["f"], "l": u["l"], "t": u["t"], "g": g}
                if GLOSS_KN.get(u["l"][-1]):
                    d["k"] = GLOSS_KN[u["l"][-1]]
                units.append(d)
        cw = v["crosswalk"]
        c = {"uid": r["uid"], "ref": v["ref"], "ed": e["id"], "path": f'{e["id"]}/{r["k"]}/{r["s"]}/#v{r["v"]}',
             "slp": v["slp1"].split(" / "), "meter": v["meter"], "scan": v["scan"],
             "ctx": {"k": r["k"], "kn": k["kn"], "deva": k["deva"], "iast": k["iast"], "en": k["en"], "s": r["s"], "v": r["v"],
                     "of": sizes[(r["k"], r["s"])] if e["id"] == "ce" else sizes[("vu", r["k"], r["s"])],
                     "title": (titles.get((r["k"], r["s"])) or {}).get("title_iast", "") if e["id"] == "ce" else ""},
             "w": units}
        if cw:
            c["cw"] = {"status": cw["status"], "refs": [l["ref"] for l in cw["links"]], "paths": [l["path"] for l in cw["links"]]}
            if e["id"] == "vu":
                c["cw"].update(other=cw["other_label"], other_kn="ಪರಿಷ್ಕೃತ ಪಾಠ")
        if r["uid"] in cur:
            c.update({kk: vv for kk, vv in cur[r["uid"]].items() if kk in ("m", "u")})
        return c

    cards = []
    for r, q in chosen:
        c = card(r, eds[q["ed"]])
        c["m"] = [q["en"], q["kn"]]
        c["wk"] = "ram"
        cards.append(c)
    DAILY.extend(cards)
    return cards[0]


def build_daily_mbh(wdir: Path, W: dict, editions) -> dict:
    """365 verse-of-the-day cards for the Mahābhārata, from the Traditional Text (the default reading text).
    Only verses that match a Pune verse exactly are eligible, so the word-by-word card (taken from that Pune
    verse, DCS) is right for the verse shown. Same deterministic rule as the Rāmāyaṇa (etl/daily.py)."""
    import gzip
    ed_vu = next(e for e in editions if e["id"] == "vu")
    recs = [json.loads(l) for l in open(norm_path(W, "vu"), encoding="utf-8")]
    sizes = defaultdict(int)
    for r in recs:
        sizes[(r["k"], r["s"])] += 1

    def target(r):
        cw = crosswalk_for(r, ed_vu, W)
        if not cw or cw["status"] != "match" or len(cw["links"]) != 1:
            return None
        tid = cw_target_uid(cw)
        e, tk, ts, tv = uid_ref(tid)
        uid = f"CE-{tk}-{ts:03d}-{tv:03d}"
        return (uid, cw) if uid in MBH_WORD_UIDS else None

    ok = {r["uid"]: target(r) for r in recs}
    elig_words = {u: range(8) for u, t in ok.items() if t}          # daily.select only checks membership and a size range
    def accept(r):
        return r["v"] >= 1 and sum(len(" ".join(l)) for l in r["lines"]) <= 130

    ed_ce = next(e for e in editions if e["id"] == "ce")
    recs_ce = [json.loads(l) for l in open(norm_path(W, "ce"), encoding="utf-8")]
    for r in recs_ce:
        sizes[("ce", r["k"], r["s"])] += 1
    byed = {"vu": {_ksv(r): r for r in recs}, "ce": {_ksv(r): r for r in recs_ce}}
    chosen = daily_quotes("mbh", lambda e: byed[e])
    for r, q in chosen:
        if q["ed"] == "ce":
            cw0 = crosswalk_for(r, ed_ce, W)
            ok[r["uid"]] = (r["uid"], cw0)
        elif not ok.get(r["uid"]):
            ok[r["uid"]] = (None, crosswalk_for(r, ed_vu, W))
    want = {ok[r["uid"]][0] for r, q in chosen}
    units_of = {}
    for line in gzip.open(ROOT / "data" / "normalized" / "mbh" / "words.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(line)
        if r["uid"] in want:
            units_of[r["uid"]] = r["units"]

    def card(r, e="vu"):
        v = lean_verse(r, ed_ce if e == "ce" else None, W) if e == "ce" else lean_verse(r)
        k = unit_info(W, r["k"])
        cuid, cw = ok[r["uid"]]
        units = []
        for u in units_of.get(cuid, []):
            g = GLOSS.get(u["l"][-1], "")          # the head word of a compound carries the grammar
            g = re.sub(r"^(?:p\. ?p\. ?\d*\s*|pass\. ?\d*\s*|Ved\.\s*|[PAU]\.,?\s*)", "", g.split(" | ")[0]).strip()
            if len(g) > 70:
                g = g[:70].rsplit(",", 1)[0].rsplit(" ", 1)[0] if "," in g[:70] else g[:70].rsplit(" ", 1)[0]
            if g and u["t"].get("pos") != "i" and len(units) < 8:
                d = {"f": u["f"], "l": u["l"], "t": u["t"], "g": g}
                kn = GLOSS_KN.get(u["l"][-1])
                if kn:
                    d["k"] = kn
                units.append(d)
        c = {"uid": r["uid"], "ref": v["ref"], "ed": e, "path": f'{e}/{r["k"]}/{r["s"]}/#v{r["v"]}',
             "slp": v["slp1"].split(" / "), "meter": v["meter"], "scan": v["scan"],
             "ctx": {"k": r["k"], "kn": k["kn"], "deva": k["deva"], "iast": k["iast"], "en": k["en"], "s": r["s"], "v": r["v"],
                     "of": sizes[(r["k"], r["s"])] if e == "vu" else sizes[("ce", r["k"], r["s"])], "title": ""},
             "w": units}
        if cw and cw.get("links"):
            c["cw"] = {"status": cw["status"], "refs": [l["ref"] for l in cw["links"]], "paths": [l["path"] for l in cw["links"]],
                       "other": cw["other_label"], "other_kn": "ಪುಣೆ ಪರಿಷ್ಕೃತ ಪಾಠ" if e == "vu" else "ಕುಂಭಕೋಣ ಪಾಠ"}
        return c

    cards = []
    for r, q in chosen:
        c = card(r, q["ed"])
        c["m"] = [q["en"], q["kn"]]
        c["wk"] = "mbh"
        cards.append(c)
    DAILY.extend(cards)
    return cards[0]


def build_daily_gita(wdir: Path, W: dict, editions) -> dict:
    """365 verse-of-the-day cards for the Gītā, from the Traditional Text, by the same deterministic rule
    (etl/daily.py). The Gītā has no word-by-word analysis yet, so the cards carry none."""
    ed_vu = next(e for e in editions if e["id"] == "vu")
    recs = [r for r in load_recs(W, "vu") if r["s"] >= 1]
    sizes = defaultdict(int)
    for r in recs:
        sizes[r["s"]] += 1
    chs = {c["n"]: c for c in gita_chapters()}
    chosen = daily_quotes("gita", lambda e: {f'{r["s"]}.{r["v"]}': r for r in recs})

    def card(r):
        v = render_verse(r, ed_vu, W)
        c = chs[r["s"]]
        d = {"uid": r["uid"], "ref": v["ref"], "ed": "vu", "path": f'vu/1/{r["s"]}/#v{r["v"]}',
             "slp": v["slp1"].split(" / "), "meter": v["meter"], "scan": v["scan"],
             "ctx": {"k": r["s"], "kn": c["kn"], "deva": c["deva"], "iast": c["iast"], "en": c["en"], "s": r["s"], "v": r["v"],
                     "of": sizes[r["s"]], "title": "", "gita": True},
             "w": []}
        cw = v["crosswalk"]
        if cw and cw["links"]:
            d["cw"] = {"status": cw["status"], "refs": [l["ref"] for l in cw["links"]], "paths": [l["path"] for l in cw["links"]],
                       "other": cw["other_label"], "other_kn": "ಪುಣೆ ಪರಿಷ್ಕೃತ ಪಾಠ"}
        return d

    cards = []
    for r, q in chosen:
        c = card(r)
        c["m"] = [q["en"], q["kn"]]
        c["wk"] = "gita"
        cards.append(c)
    DAILY.extend(cards)
    return cards[0]


def _example(rec: dict, W: dict, ed: str, root: str) -> dict:
    """One verse for the Chandas pages: all three scripts, the scansion, and a link to the verse in the reader."""
    slp_lines = [" ".join(iast_to_slp1(p) for p in line) for line in rec["lines"]]
    ref = f'{rec["k"]}.{rec["s"]}.{rec["v"]}'
    t = {}
    for sc in SCRIPTS:
        mid, last = end_marks(sc, ref)
        t[sc] = with_marks([render(l, sc) for l in slp_lines], mid, last)
    met = meter.identify([[iast_to_slp1(p) for p in line] for line in rec["lines"]])
    scan = [" ".join("".join("ऽ" if w == "G" else "।" for w in pada) for pada in line) for line in met["scansion"]]
    return {"ref": ref, "text": t, "scan": scan, "href": f'{root}{W["prefix"]}{ed}/{rec["k"]}/{rec["s"]}/#v{rec["v"]}'}


def build_appendix(out: Path, env: Environment, base: dict) -> None:
    """Pariśiṣṭa: the appendix hub and the Chandas (metre) index, with a page for every metre that occurs."""
    cen = chandas.census()
    WK = {w: WORKS[w] for w in EPICS}
    eds = {w: {e["id"]: e for e in load_editions(WORKS[w])} for w in WK}
    present = [m for m in chandas.CATALOGUE if any(m["name"] in cen[w][e]["by"] for w in WK for e in chandas.EDS)]
    def pat(s):  # laghu । and guru ऽ; the last syllable of a pāda may be either (×)
        return "".join("ऽ" if c == "G" else "।" for c in s[:-1]) + "×"
    pada = {name: pat(p) for p, name in meter.PADA.items()}
    for (odd, even), name in meter.ARDHASAMA.items():
        pada[name] = pat(odd) + "   /   " + pat(even)

    def msx(name):  # a metre's name in the three scripts
        s = iast_to_slp1(name)
        return sx(slp1_to_brahmic(s, "knda"), slp1_to_brahmic(s, "deva"), name)

    def counts(m):
        rows = []
        for w, W in WK.items():
            by = {e: cen[w][e]["by"].get(m["name"], {}) for e in chandas.EDS}
            tot = {e: sum(by[e].values()) for e in chandas.EDS}
            rows.append(dict(W=W, w=w, by=by, tot=tot))
        return rows

    shared = dict(**base, page="appendix", chip_on="app", msx=msx)
    # pick examples: from the Traditional Text, the text shown by default; the Critical text only if the other has none
    want = {}
    for m in present:
        for w in WK:
            ed = "vu" if m["name"] in cen[w]["vu"]["by"] else "ce"
            refs = cen[w][ed]["refs"].get(m["name"], [])
            want[(w, m["name"])] = (ed, chandas.spread(sorted(refs), 8))
    need = defaultdict(set)
    for (w, name), (ed, picks) in want.items():
        need[(w, ed)].update(picks)
    recs = {}
    for (w, ed), keys in need.items():
        for line in open(norm_path(WORKS[w], ed), encoding="utf-8"):
            r = json.loads(line)
            if (r["k"], r["s"], r["v"]) in keys:
                recs[(w, ed, r["k"], r["s"], r["v"])] = r

    def write(rel: str, tpl: str, depth: int, **kw):
        p = out / rel / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        ctx = {**shared, "wroot": "../" * depth, "root": "../" * depth, "up": "../", **kw}
        p.write_text(env.get_template(tpl).render(**ctx), encoding="utf-8")

    s3 = lambda iast: sx(slp1_to_brahmic(iast_to_slp1(iast), "knda"), slp1_to_brahmic(iast_to_slp1(iast), "deva"), iast)
    chips = {}
    for key, fn in (("stotras", "stotras.json"), ("gitas", "gitas.json"), ("upakhyanas", "upakhyanas.json")):
        if not (ROOT / "data" / fn).exists():
            chips[key] = []; continue
        rows = json.loads((ROOT / "data" / fn).read_text(encoding="utf-8"))[key]
        chips[key] = [dict(id=r["id"], name=s3(r["name_iast"]), w=r.get("work", "mbh")) for r in rows]
    write("appendix", "appendix.html", 1, n_metres=len(present), n_stotras=len(chips["stotras"]), n_gitas=len(chips["gitas"]), n_upa=len(chips["upakhyanas"]), chips=chips)
    index = []
    for m in present:
        c = counts(m)
        index.append(dict(m=m, rows=c, pada=pada.get(m["name"])))
    notes = {w: {e: cen[w][e]["none"] for e in chandas.EDS} for w in WK}
    totals = {w: {e: cen[w][e]["total"] for e in chandas.EDS} for w in WK}
    write("appendix/chandas", "chandas.html", 2, index=index, notes=notes, totals=totals, works=WK, eds=eds)
    for m in present:
        sections = []
        for w, W in WK.items():
            ed, picks = want[(w, m["name"])]
            root3 = "../../../"
            ex = [_example(recs[(w, ed, *k)], W, ed, root3) for k in picks if (w, ed, *k) in recs]
            allrefs = {}
            for e in chandas.EDS:
                refs = sorted(cen[w][e]["refs"].get(m["name"], []))
                if 0 < len(refs) <= 60:
                    allrefs[e] = [dict(ref=f"{k}.{s}.{v}", href=f'{root3}{W["prefix"]}{e}/{k}/{s}/#v{v}') for k, s, v in refs]
            by = {e: cen[w][e]["by"].get(m["name"], {}) for e in chandas.EDS}
            units = [dict(info=unit_info(W, k), n={e: by[e].get(k, 0) for e in chandas.EDS}) for k in range(1, len(W["units"]) + 1)
                     if any(by[e].get(k) for e in chandas.EDS)]
            sections.append(dict(W=W, w=w, ed=ed, ed_name=eds[w][ed]["short"], examples=ex, allrefs=allrefs, units=units,
                                 tot={e: sum(by[e].values()) for e in chandas.EDS}, eds=eds[w]))
        write(f"appendix/chandas/{m['slug']}", "metre.html", 3, m=m, pada=pada.get(m["name"]), sections=sections, chandas_up="../")


STOTRA_KIND = {"gita": ("ಗೀತೆ", "गीता", "Gītā"), "stotra": ("ಸ್ತೋತ್ರ", "स्तोत्रम्", "Stotra"), "stuti": ("ಸ್ತುತಿ", "स्तुतिः", "Stuti"),
               "sahasranama": ("ಸಹಸ್ರನಾಮ", "सहस्रनाम", "Sahasranāma"), "namavali": ("ನಾಮಾವಳಿ", "नामावलिः", "Nāmāvali"),
               "prayer": ("ಪ್ರಾರ್ಥನೆ", "प्रार्थना", "Prayer"), "upakhyana": ("ಉಪಾಖ್ಯಾನ", "उपाख्यानम्", "Upākhyāna")}


DEITY = {"vishnu": ("ವಿಷ್ಣು", "विष्णुः", "Viṣṇu"), "shiva": ("ಶಿವ", "शिवः", "Śiva"), "devi": ("ದೇವೀ", "देवी", "Devī"),
         "surya": ("ಸೂರ್ಯ", "सूर्यः", "Sūrya"), "other": ("ಇತರ", "इतरे", "Others")}


PASSAGES = {
    "stotras": dict(file="stotras.json", key="stotras", t="s", title=("ಸ್ತೋತ್ರಗಳು", "स्तोत्राणि", "Stotras"),
                    intro="The well-known hymns of praise inside the two epics. Read one with its verses marked in the text, or chant just the hymn.",
                    hint="Which hymns count as well known follows Gita Press and the common stotra collections."),
    "gitas": dict(file="gitas.json", key="gitas", t="g", title=("ಗೀತೆಗಳು", "गीताः", "Gītās"),
                  intro="The teachings inside the Mahābhārata that are called gītās, besides the Bhagavadgītā. Read one with only its verses shown, part by part, or chant it.",
                  hint="Which passages count as gītās follows the usual lists and the chapter colophons of the text."),
    "upakhyanas": dict(file="upakhyanas.json", key="upakhyanas", t="u", title=("ಉಪಾಖ್ಯಾನಗಳು", "उपाख्यानानि", "Upākhyānas"),
                       intro="The tales told inside the two epics: Nala, Sāvitrī, Śakuntalā, the descent of the Gaṅgā and more. Each shows who tells it to whom; read it part by part, or chant it.",
                       hint="Which tales count follows the Mahābhārata's own list in its Parvasaṅgraha (Ādi 2), the Pune edition's section names, and the usual lists for the Rāmāyaṇa."),
}


def _chapter_spans(w: str, eds) -> dict:
    """(ed, k, s) -> (first verse ≥ 1, last verse) for every chapter of a work."""
    sp = {}
    for ed in eds:
        for line in open(norm_path(WORKS[w], ed), encoding="utf-8"):
            r = json.loads(line)
            key = (ed, r["k"], r["s"])
            a, b = sp.get(key, (10**9, -1))
            sp[key] = (min(a, r["v"]) if r["v"] >= 1 else a, max(b, r["v"]))
    return sp


def passage_parts(loc: dict, spans: dict, ed: str) -> list:
    """A passage's verse range as parts, one per chapter: [[k, s, a, b], …]. loc = {k, s, v:[a, b], s2?} (b is in s2)."""
    k, s, (a, b) = loc["k"], loc["s"], loc["v"]
    s2 = loc.get("s2", s)
    if s2 == s:
        return [[k, s, a, b]]
    out = [[k, s, a, spans[(ed, k, s)][1]]]
    for x in range(s + 1, s2):
        if (ed, k, x) in spans:
            out.append([k, x, spans[(ed, k, x)][0], spans[(ed, k, x)][1]])
    out.append([k, s2, spans[(ed, k, s2)][0], b])
    return out


def build_stotras(out: Path, env: Environment, base: dict) -> None:
    """Pariśiṣṭa -> Stotras and Gītās: hymns (data/stotras.json) and the gītās inside the Mahābhārata (data/gitas.json),
    grouped by kāṇḍa / parva, each linking into the reader at its verses (#vA-B: the reader shows just that range).
    A passage may run over several chapters (loc.s2): it is then read part by part, one chapter at a time.
    Writes appendix/stotras/, appendix/gitas/ and one index, data/stotras.json, for search and the reader's bar."""
    s3 = lambda iast: sx(slp1_to_brahmic(iast_to_slp1(iast), "knda"), slp1_to_brahmic(iast_to_slp1(iast), "deva"), iast)
    spans = {w: _chapter_spans(w, ("vu", "ce")) for w in EPICS}
    idx = []
    # cross-links between the lists: an id → (name in three scripts, list page); a tale told in both epics → the other one
    REFS = {}
    for nm, CC in PASSAGES.items():
        pp_ = ROOT / "data" / CC["file"]
        if pp_.exists():
            for x in json.loads(pp_.read_text(encoding="utf-8"))[CC["key"]]:
                ref = dict(name=s3(x["name_iast"]), href=f'../{nm}/#{x["id"]}')
                REFS[x["id"]] = ref
                if x.get("twin"):
                    REFS[("twin", x["twin"], "ram" if x["work"] == "mbh" else "mbh")] = dict(ref, work=x["work"])
    REFS[("twin", "ramayana", "mbh")] = dict(name=sx("ವಾಲ್ಮೀಕಿ ರಾಮಾಯಣ", "वाल्मीकिरामायणम्", "Vālmīki Rāmāyaṇa"), href="../../read/", work="ram")
    for name, C in PASSAGES.items():
        p = ROOT / "data" / C["file"]
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))[C["key"]]
        need = defaultdict(set)
        for st in data:
            for ed, loc in st["loc"].items():
                if loc:
                    need[(st["work"], ed)].add((loc["k"], loc["s"], loc["v"][0]))
        first = {}
        for (w, ed), keys in need.items():
            for line in open(norm_path(WORKS[w], ed), encoding="utf-8"):
                r = json.loads(line)
                if (r["k"], r["s"], r["v"]) in keys:
                    first[(w, ed, r["k"], r["s"], r["v"])] = r
        secs, parts_of = [], {}
        for w in EPICS:
            W, eds = WORKS[w], {e["id"]: e for e in load_editions(WORKS[w])}
            groups = defaultdict(list)
            for st in data:
                if st["work"] != w:
                    continue
                links, pts = [], {}
                for ed in ("vu", "ce"):
                    loc = st["loc"].get(ed)
                    if not loc:
                        continue
                    pp = passage_parts(loc, spans[w], ed)
                    pts[ed] = pp
                    a, b = loc["v"]
                    if len(pp) > 1:
                        ref = f'{loc["k"]}.{loc["s"]}.{a} – {loc["k"]}.{loc["s2"]}.{b}'
                    else:
                        ref = f'{loc["k"]}.{loc["s"]}.{a}–{b}' if b != a else f'{loc["k"]}.{loc["s"]}.{a}'
                    k0, s0, a0, b0 = pp[0]
                    links.append(dict(ed=ed, name=eds[ed]["short"], ref=ref, n=sum(x[3] - x[2] + 1 for x in pp), chs=len(pp),
                                      href=f'../../{W["prefix"]}{ed}/{k0}/{s0}/#v{a0}-{b0}'))
                if not links:
                    continue
                parts_of[st["id"]] = pts
                ed0 = links[0]["ed"]
                loc0 = st["loc"][ed0]
                r = first.get((w, ed0, loc0["k"], loc0["s"], loc0["v"][0]))
                open_ = None
                if r:
                    pads = [x for ln in r["lines"] for x in ln if not re.fullmatch(r"\s*\S+\s+uvāca\s*", x)]   # skip "X uvāca"
                    words = re.sub(r"\s*\[\d+(?:_\d+)?\]|[\[\]]", "", pads[0] if pads else "").split()   # apparatus numbers, stray brackets
                    l1 = iast_to_slp1(" ".join(words[:8]))  # one line on the card: at most eight words
                    open_ = sx(render(l1, "knda"), render(l1, "deva"), render(l1, "iast"))
                g = st.get("gita")
                kind = STOTRA_KIND.get(st.get("kind"), STOTRA_KIND["stotra"])
                groups[loc0["k"]].append(dict(
                    st=st, deity=(re.sub(r"[^a-z]+", "-", st.get("group", "other").lower()).strip("-") if name == "upakhyanas" else st.get("deity", "other")), group=st.get("group"), n=links[0]["n"], chs=links[0]["chs"], name=s3(st["name_iast"]), by=s3(st["by"]), to=s3(st["to"]),
                    kind=sx(*kind), open=open_, links=links, s=loc0["s"], href=links[0]["href"],
                    page=(st["id"] + "/") if len(pts[ed0]) > 1 else None,
                    gita=dict(href=f'../../gita/vu/1/{g["s"]}/#v{g["v"][0]}-{g["v"][1]}', ref=f'{g["s"]}.{g["v"][0]}–{g["v"][1]}') if g else None,
                    only=(eds[links[0]["ed"]]["short"] if len(links) == 1 else None),
                    frame=st.get("frame"), contains=[REFS[c] for c in st.get("contains", []) if c in REFS],
                    twin=REFS.get(("twin", st["twin"], w)) if st.get("twin") else None))
            if not groups:
                continue
            gl = [dict(u=unit_info(W, k), rows=sorted(groups[k], key=lambda x: x["s"])) for k in sorted(groups)]
            rows = [x for g_ in gl for x in g_["rows"]]
            deities = [(d, sx(*DEITY[d]), sum(1 for x in rows if x["deity"] == d)) for d in DEITY if any(x["deity"] == d for x in rows)] if name == "stotras" else []
            if name == "upakhyanas":   # filter chips by who tells the tales (in reading order of first appearance)
                seen = []
                for x in rows:
                    if x["group"] and x["deity"] not in [q[0] for q in seen]:
                        seen.append((x["deity"], x["group"], sum(1 for y in rows if y["deity"] == x["deity"])))
                deities = seen if len(seen) > 1 else []
            secs.append(dict(work=w, W=W, groups=gl, n=len(rows), deities=deities))
        rel = out / "appendix" / name / "index.html"
        rel.parent.mkdir(parents=True, exist_ok=True)
        ctx = {**base, "page": "appendix", "chip_on": "app", "wroot": "../../", "root": "../../", "up": "../", "secs": secs,
               "P": dict(C, title_sx=sx(*C["title"]), name=name)}
        rel.write_text(env.get_template("stotras.html").render(**ctx), encoding="utf-8")
        # one page per passage that runs over several adhyāyas: its adhyāya list, before the verses
        multi = {x["st"]["id"]: x for sec in secs for g_ in sec["groups"] for x in g_["rows"] if x["page"]}
        pneed = defaultdict(set)
        for i in multi:
            for ed, pp in parts_of[i].items():
                for k, sa, a, b in pp:
                    pneed[(multi[i]["st"]["work"], ed)].add((k, sa, a))
        pfirst = {}
        for (w, ed), keys in pneed.items():
            for line in open(norm_path(WORKS[w], ed), encoding="utf-8"):
                r = json.loads(line)
                if (r["k"], r["s"], r["v"]) in keys:
                    pfirst[(w, ed, r["k"], r["s"], r["v"])] = r
        for i, x in multi.items():
            st, w = x["st"], x["st"]["work"]
            W, eds = WORKS[w], {e["id"]: e for e in load_editions(WORKS[w])}
            tabs = []
            for ed, pp in parts_of[i].items():
                rows = []
                for n, (k, sa, a, b) in enumerate(pp, 1):
                    r = pfirst.get((w, ed, k, sa, a))
                    op = None
                    if r:
                        pads = [y for ln in r["lines"] for y in ln if not re.fullmatch(r"\s*\S+\s+uvāca\s*", y)]
                        words = re.sub(r"\s*\[\d+(?:_\d+)?\]", "", pads[0] if pads else "").split()
                        l1 = iast_to_slp1(" ".join(words[:8]))
                        op = sx(render(l1, "knda"), render(l1, "deva"), render(l1, "iast"))
                    rows.append(dict(n=n, ch=sx(to_digits(sa, "knda"), to_digits(sa, "deva"), str(sa)), sa=sa, nv=b - a + 1, open=op,
                                     href=f'../../../{W["prefix"]}{ed}/{k}/{sa}/#v{a}-{b}'))
                tabs.append(dict(ed=ed, name=eds[ed]["short"], rows=rows))
            d = out / "appendix" / name / i
            d.mkdir(parents=True, exist_ok=True)
            ctx = {**base, "page": "appendix", "chip_on": "app", "wroot": "../../../", "root": "../../../", "up": f"../#{i}",
                   "P": dict(C, title_sx=sx(*C["title"]), name=name), "r": x, "tabs": tabs, "unit": "Adhyāya"}
            (d / "index.html").write_text(env.get_template("passage.html").render(**ctx), encoding="utf-8")
        order = [x["st"]["id"] for sec in secs for g_ in sec["groups"] for x in g_["rows"]]
        by_id = {st["id"]: st for st in data}
        for i in order:
            st = by_id[i]
            parts = dict(parts_of[i])
            if st.get("gita"):
                parts["gita"] = [[1, st["gita"]["s"], st["gita"]["v"][0], st["gita"]["v"][1]]]
            idx.append(dict(id=i, t=C["t"], l=f"appendix/{name}/", w=st["work"], n=st["name_iast"], e=st["name_en"], by=st["by"], to=st["to"],
                            d=st.get("deity", "other"), parts=parts))
        print(f"  {name}: {len(data)}")
    (out / "data" / "stotras.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build_characters(out: Path, env: Environment, base: dict) -> None:
    """Pariśiṣṭa -> Characters: an index of both epics, one page per character (relationship circle, key moments,
    mentions), family trees, and names.json per work (the word panel links a lemma to its character; search uses it).
    Reads data/characters/ (see its README); characters without a data entry are listed by name, without a page."""
    from markupsafe import Markup
    shared = dict(**base, page="appendix", chip_on="app", msx=lambda n: sx(*chars.names3(n)))
    CHAR_SHELL[:] = ["appendix/characters/"]
    data = {}
    for work in chars.WORKS:
        Wd = chars.load(work)
        F = chars.facts(Wd)
        n_units = len(WORKS[work]["units"])
        units = []
        for k in range(1, n_units + 1):
            iast, kn, en = WORKS[work]["units"][k - 1]
            units.append({"n": k, "kn": kn, "en": en, "deva": slp1_to_brahmic(iast_to_slp1(iast), "deva"),
                          "iast": en, "n_sx": sx(to_digits(k, "knda"), to_digits(k, "deva"), str(k)), "sx": sx(kn, slp1_to_brahmic(iast_to_slp1(iast), "deva"), en)})
        counts = chars.count_mentions(Wd, LEMCNT[work], n_units)
        lines = chars.LINES[work]
        lay = {l["id"]: chars.tree_layout(Wd, F, l) for l in lines}
        in_lines: dict = {}
        for l in lines:
            for m in lay[l["id"]]["members"]:
                in_lines.setdefault(m, []).append(l)
        data[work] = dict(W=Wd, F=F, units=units, counts=counts, lines=lines, lay=lay, in_lines=in_lines)
        CHAR_SHELL.append(f"appendix/characters/{work}/family/")
        CHAR_SHELL.append(f"appendix/characters/{work}/names.json")

    def write(rel: str, tpl: str, depth: int, **kw):
        p = out / rel / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        ctx = {**shared, "wroot": "../" * depth, "root": "../" * depth, "up": "../", **kw}
        p.write_text(env.get_template(tpl).render(**ctx), encoding="utf-8")

    def nsx(c):
        return sx(*chars.names3(c["name"], c.get("gender")))

    def bars(n):
        top = max(n) if n and max(n) else 1
        return [max(2, round(x / top * 26)) if x else 1 for x in n], sum(n)

    # ---- hub entry count and the index
    secs = []
    for work, d in data.items():
        Wd = d["W"]
        groups = []
        for g in Wd["groups"]:
            rows = []
            for c in Wd["chars"].values():
                if c["group"] != g["id"]:
                    continue
                hs, tot = bars(d["counts"][c["id"]])
                rows.append(dict(id=c["id"], sx=nsx(c), iast=c["name"], has=c["has"], role_kn=c.get("role_kn", ""), role_en=c.get("role_en", ""),
                                 bars=hs, total=tot, tip=", ".join(f'{u["en"]} {n}' for u, n in zip(d["units"], d["counts"][c["id"]])),
                                 href=f"{work}/{c['id']}/" if c["has"] else None))
            if rows:
                groups.append(dict(g=g, rows=rows))
        secs.append(dict(work=work, W=WORKS[work], n=len(Wd["chars"]), n_have=sum(c["has"] for c in Wd["chars"].values()), groups=groups,
                         lines=d["lines"], units=d["units"]))
    write("appendix/characters", "characters.html", 2, secs=secs, works=WORKS, up="../")

    # ---- one page per character, the family trees, names.json
    for work, d in data.items():
        Wd, F = d["W"], d["F"]
        ch = Wd["chars"]
        hrefs = {i: f"../{i}/" for i, c in ch.items() if c["has"]}
        groups = {g["id"]: g for g in Wd["groups"]}
        WK = WORKS[work]
        par_rel = chars.parent_rels(Wd)
        for cid, c in ch.items():
            if not c["has"]:
                continue
            rows = chars.edges_for(Wd, F, cid)
            top, rest = chars.pick_circle(rows)
            svg = chars.circle_svg(Wd, cid, top, hrefs)
            kinds = [k for k in chars.KIND_PRIO if any(r["kind"] == k for r in top)]
            cnt = d["counts"][cid]
            mx = max(cnt) if cnt and max(cnt) else 1
            chart = [dict(u=u, n=n, h=max(2, round(n / mx * 52)) if n else 1) for u, n in zip(d["units"], cnt)]
            peak = max(chart, key=lambda x: x["n"]) if sum(cnt) else None
            moments = []
            for m in c["moments"]:
                a, b, v = (int(x) for x in m["ref"].split("."))
                moments.append(dict(sx=sx(to_digits(m["ref"], "knda"), to_digits(m["ref"], "deva"), m["ref"]), ref=m["ref"],
                                    href=f'../../../../{WK["prefix"]}{m.get("ed", "vu")}/{a}/{b}/#v{v}', kn=m.get("kn", ""), en=m.get("en", ""),
                                    with_=[dict(sx=nsx(ch[w]), href=hrefs.get(w)) for w in m.get("with", []) if w in ch]))
            epis = [sx(*chars.names3(e, c.get("gender"))) for e in c["epithets"]]
            write(f"appendix/characters/{work}/{cid}", "character.html", 4, up=f"../../#{work}", c=c, work=work, WK=WK, nsx=nsx(c),
                  group=groups[c["group"]], epis=epis, circle=Markup(svg), kinds=kinds, rest=[dict(sx=nsx(ch[r["id"]]), href=hrefs.get(r["id"]), en=r["en"], kn=r["kn"]) for r in rest],
                  moments=moments, chart=chart, total=sum(cnt), peak=peak, units=d["units"], lines=d["in_lines"].get(cid, []),
                  n_rel=len(rows))
        # family trees
        trees = []
        for l in d["lines"]:
            lay = d["lay"][l["id"]]
            trees.append(dict(l=l, svg=Markup(chars.tree_svg(Wd, F, lay, hrefs, par_rel)), n=len(lay["members"]), missing=lay["missing"],
                              sx=sx(l["kn"], slp1_to_brahmic(iast_to_slp1(l["en"]), "deva"), l["en"])))
        write(f"appendix/characters/{work}/family", "family.html", 4, up="../../", work=work, WK=WK, trees=trees)
        nj = chars.names_json(Wd)
        (out / "appendix" / "characters" / work / "names.json").write_text(json.dumps(nj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  characters: {sum(len(d['W']['chars']) for d in data.values())} listed, {sum(c['has'] for d in data.values() for c in d['W']['chars'].values())} with pages")


def build_atlas(out: Path, env: Environment, base: dict) -> None:
    """Pariśiṣṭa: Sugrīva's World Map (Kiṣkindhā Kāṇḍa 4.40–43 & 4.46) with contemporary historical maps."""
    src = ROOT / "data" / "atlas" / "sugriva.json"
    if not src.exists():
        return
    data = json.loads(src.read_text(encoding="utf-8"))
    dst = out / "data" / "atlas" / "sugriva.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    p = out / "appendix" / "atlas" / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    ctx = {**base, "page": "appendix", "chip_on": "app", "wroot": "../../", "root": "../../", "up": "../"}
    p.write_text(env.get_template("atlas.html").render(**ctx), encoding="utf-8")
    print(f"  atlas: {len(data.get('places', []))} landmarks, {len(data.get('ancient_maps', []))} ancient maps")


def write_pwa(out: Path, done: list) -> None:
    """Service worker (with its shell list), manifest, Digital Asset Links, and the offline download packs."""
    shell = ["", "about/", "my/", "privacy/", "appendix/", "appendix/chandas/", "appendix/stotras/", "appendix/gitas/", "appendix/upakhyanas/", "appendix/atlas/", "data/stotras.json", "data/nav.json", "data/atlas/sugriva.json"] + CHAR_SHELL
    for d in done:
        pre = d["W"]["prefix"]
        nu = len(d["W"]["units"])
        shell += [pre, f"{pre}read/", f"{pre}search/"] if pre else ["read/", "search/"]
        for e in d["eds"]:
            shell.append(f'{pre}{e["id"]}/')
            shell += [f'{pre}{e["id"]}/{k}/' for k in range(1, nu + 1)]
        shell += ["data/daily/index.json"] if not pre else []
    shell += ["data/grammar.json", "data/units.json", "manifest.webmanifest"]
    shell += sorted(str(p.relative_to(out)) for p in (out / "static").rglob("*") if p.is_file() and p.suffix != ".txt")
    sw = (ROOT / "site" / "sw.js").read_text(encoding="utf-8").replace("/*SHELL_FILES*/[]", json.dumps(shell))
    (out / "sw.js").write_text(sw, encoding="utf-8")
    shutil.copy(ROOT / "site" / "manifest.webmanifest", out / "manifest.webmanifest")
    wk = ROOT / "site" / ".well-known"
    if wk.exists():
        shutil.copytree(wk, out / ".well-known", dirs_exist_ok=True)
    packs = []

    def size(paths):
        return sum((out / p.rstrip("/") / "index.html").stat().st_size if p.endswith("/") else (out / p).stat().st_size for p in paths)

    for d in done:
        W, pre = d["W"], d["W"]["prefix"]
        for e in d["eds"]:
            for k in range(1, len(W["units"]) + 1):
                urls = []
                for sd in sorted((out / pre / e["id"] / str(k)).iterdir(), key=lambda x: int(x.name) if x.name.isdigit() else 0):
                    if sd.is_dir():
                        urls.append(f'{pre}{e["id"]}/{k}/{sd.name}/')
                        if (sd / "words.json").exists():
                            urls.append(f'{pre}{e["id"]}/{k}/{sd.name}/words.json')
                kn = unit_info(W, k)
                label = f'{e["short"]}: {kn["en"]}' if not pre else f'{W["short_en"]}, {e["short"]}: {kn["en"]}'
                packs.append({"id": f'{pre.strip("/")}{"-" if pre else ""}{e["id"]}-{k}', "label": label, "urls": urls, "bytes": size(urls),
                              "w": W["id"], "e": e["id"], "k": k, "u": [kn["kn"], kn["deva"], kn["iast"]]})
        core = [u for e in d["eds"] for u in (f"{pre}data/search-{e['id']}.json", f"{pre}data/search-{e['id']}-meta.json")] + ([f"data/daily/{f.name}" for f in sorted((out / "data" / "daily").glob("c*.json"))] if not pre else [])
        packs.append({"id": f'{pre.strip("/") or "ram"}-core', "label": ("Search index and verse-of-the-day cards" if not pre else f'{W["short_en"]}: search index'),
                      "urls": core, "bytes": size(core), "w": W["id"], "e": "", "k": 0})
    (out / "data" / "offline.json").write_text(json.dumps({"version": json.loads((ROOT / "data" / "changes.json").read_text())[0][0], "packs": packs},
                                                         ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def alt_edition_href(ed, editions, k, s, W=None):
    """Link to the same sarga in the other edition, when the sarga cross-walk knows it."""
    wid = W["id"] if W else "ram"
    if wid == "gita":
        other = "ce" if ed["id"] == "vu" else "vu"
        label = next((e["short"] for e in editions if e["id"] == other), other)
        return {"href": f"../../../{other}/{k}/{s}/", "label": label, "ref": str(s)} if s >= 1 else None
    if wid not in _SARGA_CW:
        cw_path = ROOT / "data" / "crosswalk" / ("mbh" if wid == "mbh" else "") / "sargas.json"
        _SARGA_CW[wid] = json.loads(cw_path.read_text(encoding="utf-8")) if cw_path.exists() else {}
    tgt = _SARGA_CW[wid].get(f"{ed['id']}:{k}.{s}")
    if not tgt:
        return None
    other, ks = tgt.split(":")
    kk, ss = ks.split(".")
    label = next((e["short"] for e in editions if e["id"] == other), other)
    return {"href": f"../../../{other}/{kk}/{ss}/", "label": label, "ref": ks}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--only", choices=list(WORKS), help="build one work only (faster while developing)")
    ap.add_argument("--characters-only", action="store_true", help="rewrite only the appendix and Characters pages and static files in an existing build (development)")
    a = ap.parse_args()
    if a.characters_only:
        out = Path(a.out)
        shutil.rmtree(out / "static"); shutil.copytree(ROOT / "site" / "static", out / "static")
        shutil.rmtree(out / "appendix" / "characters", ignore_errors=True)
        load_words()
        load_anvaya()
        e = make_env()
        ram = build_work_base()
        build_appendix(out, e, ram)
        build_characters(out, e, ram)
        build_stotras(out, e, ram)
        build_atlas(out, e, ram)
    else:
        build(Path(a.out), a.only)
