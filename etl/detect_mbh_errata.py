#!/usr/bin/env python3
"""Multi-signal OCR/typing-error detector for Kumbakonam Mahābhārata (data/normalized/mbh/vu.jsonl).

Combines four independent signals:
  1. Anvaya (data/mbh/anvaya/vu/): sandhi- and nasal-normalized word & sub-stem diffs
  2. Pune Critical Edition (data/normalized/mbh/ce.jsonl via data/crosswalk/mbh/verses.json)
  3. Metre scansion (etl/meter.py): checks if a fix restores or preserves metre
  4. Mechanical SARIT signatures: stray footnote-ka (ḥka/ṃka), glued 2-half-verse single lines

Usage:
    python etl/detect_mbh_errata.py --scope phase-a --out /tmp/phase_a_candidates.json
    python etl/detect_mbh_errata.py --scope stotras --out /tmp/stotras_candidates.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fix_vu_clumped as fvc  # noqa: E402
import meter  # noqa: E402
from translit import iast_to_slp1, slp1_to_iast  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VU_PATH = ROOT / "data" / "normalized" / "mbh" / "vu.jsonl"
CE_PATH = ROOT / "data" / "normalized" / "mbh" / "ce.jsonl"
CW_PATH = ROOT / "data" / "crosswalk" / "mbh" / "verses.json"
ANV_DIR = ROOT / "data" / "mbh" / "anvaya" / "vu"

PROSE_CH = {(1, 3), (12, 188), (12, 189), (12, 190), (12, 346), (12, 351)} | {(3, s) for s in range(195, 203)}


def norm_nasal(s: str) -> str:
    s = re.sub(r"N(?=[kKgG])", "M", s)
    s = re.sub(r"Y(?=[cCjJ])", "M", s)
    s = re.sub(r"R(?=[wWqQ])", "M", s)
    s = re.sub(r"n(?=[tTdD])", "M", s)
    s = re.sub(r"m(?=[pPbB])", "M", s)
    return s


def load_list(path: Path) -> list:
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, list):
        return d
    for v in d.values():
        if isinstance(v, list):
            return v
    return []


def collect_scope_uids(vu: list[dict], scope: str) -> dict[str, set[str]]:
    """Return {uid: set of tags ('stotra:<id>', 'gita:<id>', 'quote')} for requested scope."""
    by_ksv = {(r["k"], r["s"], r["v"]): r["uid"] for r in vu}
    tags: dict[str, set[str]] = {}

    def add_passages(path: Path, prefix: str):
        for it in load_list(path):
            if it.get("work") != "mbh":
                continue
            loc = it.get("loc", {}).get("vu")
            if not loc:
                continue
            k, s1, s2 = loc["k"], loc["s"], loc.get("s2", loc["s"])
            v1, v2 = loc.get("v", [1, 9999])
            for s in range(s1, s2 + 1):
                a = v1 if s == s1 else 1
                b = v2 if s == s2 else 9999
                for r in vu:
                    if r["k"] == k and r["s"] == s and a <= r["v"] <= b:
                        tags.setdefault(r["uid"], set()).add(f"{prefix}:{it['id']}")

    if scope in ("stotras", "phase-a", "all"):
        add_passages(ROOT / "data" / "stotras.json", "stotra")
    if scope in ("gitas", "phase-a", "all"):
        add_passages(ROOT / "data" / "gitas.json", "gita")
    if scope in ("quotes", "phase-a", "all"):
        for q in load_list(ROOT / "data" / "daily" / "quotes_mbh.json"):
            if q.get("ed") == "vu":
                k, s, v = map(int, q["ref"].split("."))
                uid = by_ksv.get((k, s, v))
                if uid:
                    tags.setdefault(uid, set()).add("quote")
    if scope == "all":
        for r in vu:
            tags.setdefault(r["uid"], set()).add("mbh")
    return tags


def is_internal_typo(vw: str, aw: str) -> tuple[bool, str, str]:
    """Check if SLP1 tokens vw and aw differ by <=2 chars strictly inside (not external sandhi or nasal/gemination)."""
    v = norm_nasal(vw)
    a = norm_nasal(aw)
    if v == a or len(v) < 5 or len(a) < 5:
        return False, "", ""
    pref = 0
    while pref < min(len(v), len(a)) and v[pref] == a[pref]:
        pref += 1
    suf = 0
    while suf < min(len(v) - pref, len(a) - pref) and v[len(v) - 1 - suf] == a[len(a) - 1 - suf]:
        suf += 1
    if pref < 2 or suf < 2:
        return False, "", ""
    dv = v[pref:len(v) - suf]
    da = a[pref:len(a) - suf]
    if len(dv) > 2 or len(da) > 2 or dv == da:
        return False, "", ""
    # Skip harmless print gemination (satva/sattva, dharmma/dharma, etc.)
    if dv and da and (dv == da[0] * 2 or da == dv[0] * 2) and dv[0] == da[0] and dv[0] in "tTdmnyrv":
        return False, "", ""
    return True, dv, da


def detect_word_candidates(r: dict, anv_iast: str, ce_text: str) -> list[dict]:
    """Detect internal word & compound-substring typo candidates in a single VU verse."""
    if not anv_iast:
        return []
    out = []
    vt = " ".join(" ".join(ln) for ln in r["lines"])
    a_slp_toks = re.findall(r"[a-zA-Z~]{5,}", iast_to_slp1(anv_iast))
    a_joined = norm_nasal("".join(a_slp_toks))
    ce_joined = norm_nasal(re.sub(r"[^a-zA-Z~]", "", iast_to_slp1(ce_text))) if ce_text else ""

    # Tokenize VU preserving exact IAST token strings
    for m in re.finditer(r"[a-zA-ZāīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ']{5,}", vt):
        v_iast = m.group(0)
        vw = iast_to_slp1(v_iast).replace("'", "")
        nv = norm_nasal(vw)
        if len(nv) < 5 or nv[1:-1] in a_joined:
            continue
        best = None
        for aw in a_slp_toks:
            ok, dv, da = is_internal_typo(vw, aw)
            if ok:
                na = norm_nasal(aw)
                ce_conf = bool(ce_joined and na[1:-1] in ce_joined and nv[1:-1] not in ce_joined)
                # Build exact replacement preserving the original prefix/suffix casing/sandhi
                to_iast = slp1_to_iast(aw)
                # Keep original final sandhi if only internal letters changed
                p = 0
                while p < min(len(vw), len(aw)) and vw[p] == aw[p]:
                    p += 1
                s = 0
                while s < min(len(vw) - p, len(aw) - p) and vw[len(vw) - 1 - s] == aw[len(aw) - 1 - s]:
                    s += 1
                # If raw vw/aw only differed at nasal normalization outside p..s, use aw directly
                patched_slp = vw[:p] + aw[p:len(aw) - s] + vw[len(vw) - s:] if (p >= 2 and s >= 2) else aw
                to_iast = slp1_to_iast(patched_slp)
                if to_iast == v_iast:
                    continue
                cand = {
                    "uid": r["uid"],
                    "ref": f"{r['k']}.{r['s']}.{r['v']}",
                    "from": v_iast,
                    "to": to_iast,
                    "diff": f"{dv}->{da}",
                    "ce_confirmed": ce_conf,
                    "vu_line": vt,
                    "anvaya": anv_iast,
                }
                if ce_conf:
                    best = cand
                    break
                if best is None:
                    best = cand
        if best:
            out.append(best)
    return out


def detect_mechanical_ka(vu: list[dict]) -> list[dict]:
    """Find all stray SARIT footnote 'ka' suffixes (ḥka / ṃka) across VU main and sub-verses."""
    out = []
    for r in vu:
        for ln in r["lines"]:
            for m in re.finditer(r"([a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ']+[ḥṃ])ka(?=\s|$)", ln[0]):
                out.append({
                    "uid": r["uid"],
                    "ref": f"{r['k']}.{r['s']}.{r['v']}",
                    "from": m.group(0),
                    "to": m.group(1),
                    "kind": "footnote_ka",
                    "confidence": "high",
                    "evidence": "SARIT stray footnote marker 'ka' after visarga/anusvāra",
                })
        for sb in r.get("sub", ()):
            for ln in sb["lines"]:
                for m in re.finditer(r"([a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ']+[ḥṃ])ka(?=\s|$)", ln[0]):
                    out.append({
                        "uid": f"{r['uid']}.{sb['n']}",
                        "ref": f"{r['k']}.{r['s']}.{r['v']}.{sb['n']}",
                        "from": m.group(0),
                        "to": m.group(1),
                        "kind": "footnote_ka",
                        "confidence": "high",
                        "evidence": "SARIT stray footnote marker 'ka' after visarga/anusvāra",
                    })
    return out


def detect_glued_single_lines(vu: list[dict]) -> list[dict]:
    """Find single-line non-prose verses (>=58 chars) that cleanly split into a metered 2-line śloka."""
    out = []
    for r in vu:
        if len(r["lines"]) != 1 or (r["k"], r["s"]) in PROSE_CH:
            continue
        raw = r["lines"][0][0]
        if len(raw) < 58 or "*" in raw:
            continue
        sp = fvc.split_single_line_shloka(raw)
        if len(sp) != 2:
            continue
        m = fvc.compute_meter(sp)
        if m:
            out.append({
                "uid": r["uid"],
                "ref": f"{r['k']}.{r['s']}.{r['v']}",
                "from": raw,
                "to": f"{sp[0][0]} / {sp[1][0]}",
                "kind": "line_split",
                "confidence": "high",
                "meter_restored": m,
                "evidence": f"Single-line glued śloka; split restores {m}",
            })
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scope", choices=("stotras", "gitas", "quotes", "phase-a", "mechanical", "all"), default="phase-a")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    vu = [json.loads(l) for l in VU_PATH.read_text(encoding="utf-8").splitlines() if l]
    ce = {r["uid"]: r for r in (json.loads(l) for l in CE_PATH.read_text(encoding="utf-8").splitlines() if l)}
    cw_vu = json.loads(CW_PATH.read_text(encoding="utf-8"))["vu"]
    anv = {
        (int(f.parent.name[1:]), int(f.stem[1:])): json.loads(f.read_text(encoding="utf-8"))
        for f in ANV_DIR.glob("k*/s*.json")
    }

    result: dict = {"scope": args.scope, "word_candidates": [], "footnote_ka": [], "line_splits": []}

    if args.scope != "mechanical":
        tags = collect_scope_uids(vu, args.scope)
        for r in vu:
            if r["uid"] not in tags:
                continue
            at = anv.get((r["k"], r["s"]), {}).get(str(r["v"]), {}).get("anvaya_iast", "")
            ent = cw_vu.get(r["uid"])
            ce_txt = ""
            if ent and ent.get("status") in ("match", "variant", "partial", "regrouped"):
                ce_txt = " ".join(" ".join(ln) for t in (ent.get("targets") or []) if t in ce for ln in ce[t]["lines"])
            for c in detect_word_candidates(r, at, ce_txt):
                c["tags"] = sorted(tags[r["uid"]])
                result["word_candidates"].append(c)

    if args.scope in ("phase-a", "mechanical", "all"):
        result["footnote_ka"] = detect_mechanical_ka(vu)
        result["line_splits"] = detect_glued_single_lines(vu)

    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Scope={args.scope}: {len(result['word_candidates'])} word candidates "
        f"({sum(1 for c in result['word_candidates'] if c['ce_confirmed'])} CE-confirmed), "
        f"{len(result['footnote_ka'])} footnote-ka, {len(result['line_splits'])} metered line-splits -> {args.out}"
    )


if __name__ == "__main__":
    main()
