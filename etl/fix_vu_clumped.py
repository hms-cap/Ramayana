#!/usr/bin/env python3
"""Repair clumped / SARIT-flattened verses in data/normalized/mbh/vu.jsonl.

In the upstream SARIT Kumbakonam XML, a small set of verses had unnumbered
bracketed/variant ślokas or second half-verses concatenated into a single <l>
with inline verse-id tags (- aa / - ab / - aḷ / - - a / - - b / - - c / - - ab)
or inline manuscript footnotes (*etacchlokasya sthāne ...).

This script (idempotent):
1. Splits multi-śloka unnumbered/bracketed/variant passages cleanly into:
   - the parent verse's own clean lines & recomputed metre, plus
   - `sub`: [{n, lines, meter, spk?}, ...] and `sub_note` describing the passage.
2. Splits single-verse joined-line artifacts (- - b, - - ab, - - c, colophon)
   into clean 2- or 3-line verses and recomputes metre.

Usage:
    python etl/fix_vu_clumped.py --dry-run
    python etl/fix_vu_clumped.py --apply
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import meter  # noqa: E402
from translit import iast_to_slp1  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VU_PATH = ROOT / "data" / "normalized" / "mbh" / "vu.jsonl"


def syl_count(iast: str) -> int:
    return len(meter.scan(iast_to_slp1(iast)))


def compute_meter(lines: list[list[str]]) -> str | None:
    if len(lines) not in (2, 3, 4):
        return None
    try:
        res = meter.identify([[iast_to_slp1(p) for p in ln] for ln in lines])
        return res["name"] if res and res.get("name") else None
    except Exception:
        return None


def split_single_line_shloka(text: str) -> list[list[str]]:
    """Split a single-line glued 2-half-verse śloka (e.g. 32 syl Anuṣṭubh or 44 syl Triṣṭubh)
    into [[line1], [line2]] at the word boundary closest to half the syllables."""
    text = re.sub(r"\s+", " ", text).strip()
    total = syl_count(text)
    if total < 24:
        return [[text]]
    words = text.split(" ")
    if len(words) < 2:
        return [[text]]
    # Target half-verse syllable count (16 for Anuṣṭubh, 22 for Triṣṭubh, 24 for Jagatī, else total/2)
    target = 16 if 28 <= total <= 36 else (22 if 40 <= total <= 46 else total / 2)
    best_i, best_diff = 1, 1e9
    for i in range(1, len(words)):
        left = " ".join(words[:i])
        right = " ".join(words[i:])
        ls, rs = syl_count(left), syl_count(right)
        # Prefer exact match on target and balanced halves
        diff = abs(ls - target) + abs(rs - target) * 0.6 + abs(ls - rs) * 0.25
        if diff < best_diff:
            best_diff = diff
            best_i = i
    return [[" ".join(words[:best_i])], [" ".join(words[best_i:])]]


def split_n_lines_shloka(text: str, n_lines: int) -> list[list[str]]:
    """Split a glued N-line śloka (e.g. 3-line Anuṣṭubh ~48 syl) into N balanced lines."""
    text = re.sub(r"\s+", " ", text).strip()
    if n_lines <= 1:
        return [[text]]
    if n_lines == 2:
        return split_single_line_shloka(text)
    words = text.split(" ")
    total = syl_count(text)
    target = total / n_lines
    out = []
    start = 0
    for seg in range(n_lines - 1):
        rem_segs = n_lines - seg
        rem_words = words[start:]
        best_i, best_diff = 1, 1e9
        for i in range(1, len(rem_words) - (rem_segs - 2)):
            ls = syl_count(" ".join(rem_words[:i]))
            diff = abs(ls - target)
            if diff < best_diff:
                best_diff = diff
                best_i = i
        out.append([" ".join(rem_words[:best_i])])
        start += best_i
    out.append([" ".join(words[start:])])
    return out


def clean_brackets(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = s.lstrip("[").rstrip("]").strip()
    return s


def make_sub(n: int, lines: list[list[str]], spk_text: str | None = None) -> dict:
    item: dict = {"n": n, "lines": lines, "meter": compute_meter(lines)}
    if spk_text:
        item["spk"] = [{"at": 0, "t": spk_text.strip()}]
    return item


def repair_vu_1_064_132(r: dict) -> dict:
    """1.64.132: 1 main śloka + 86 unnumbered bracketed ślokas with - aa/- ab/- ac/- aḷ tags."""
    raw = r["lines"][0][0]
    parts = re.split(r"\s*-\s*(a[a-zḷ])\s*", raw)
    main_lines = split_single_line_shloka(parts[0])

    # Group half-verses into speaker-delimited runs; odd-length runs close with a 3-line tri-pādī śloka.
    runs: list[tuple[str | None, list[str]]] = []
    cur_spk: str | None = None
    cur_lines: list[str] = []
    for i in range(1, len(parts) - 1, 2):
        tag = parts[i]
        body = clean_brackets(parts[i + 1])
        if not body:
            continue
        if tag == "aḷ":
            if cur_lines:
                runs.append((cur_spk, cur_lines))
            cur_spk = body
            cur_lines = []
        else:
            cur_lines.append(body)
    if cur_lines:
        runs.append((cur_spk, cur_lines))

    subs: list[dict] = []
    for spk, lines in runs:
        n = len(lines)
        i = 0
        first = True
        while i < n:
            if n - i == 3:
                grp = lines[i:i + 3]
                i += 3
            elif n - i == 1:
                grp = lines[i:i + 1]
                i += 1
            else:
                grp = lines[i:i + 2]
                i += 2
            subs.append(make_sub(len(subs) + 1, [[x] for x in grp], spk if first else None))
            first = False

    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    r["sub_note"] = "Kumbakonam bracketed passage"
    r["sub"] = subs
    return r


def repair_vu_8_090_015(r: dict) -> dict:
    """8.90.15: 1 main Triṣṭubh śloka + ~24 unnumbered ślokas tagged - - ḷ / - - a / - - b / - - c."""
    l0 = r["lines"][0][0]
    l1 = r["lines"][1][0]
    parts = re.split(r"\s*-\s*-\s*([a-zḷ])\s+", l1)
    main_lines = [[l0], [parts[0].strip()]]

    subs: list[dict] = []
    cur_lines: list[list[str]] = []
    pending_spk: str | None = None
    cur_spk: str | None = None

    def flush():
        nonlocal cur_lines, cur_spk
        if cur_lines:
            subs.append(make_sub(len(subs) + 1, cur_lines, cur_spk))
            cur_lines = []
            cur_spk = None

    for i in range(1, len(parts) - 1, 2):
        tag = parts[i]
        body = clean_brackets(parts[i + 1])
        if not body:
            continue
        if tag == "ḷ":
            flush()
            pending_spk = body
            continue
        if tag == "a":
            flush()
            cur_spk = pending_spk
            pending_spk = None
            cur_lines = [[body]]
        else:  # b, c
            cur_lines.append([body])
    flush()

    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    r["sub_note"] = "Kumbakonam unnumbered passage"
    r["sub"] = subs
    return r


def repair_vu_13_173_108(r: dict) -> dict:
    """13.173.108: 1 main Anuṣṭubh śloka + 25 unnumbered ślokas tagged a / b / c."""
    raw = r["lines"][0][0]
    parts = re.split(r"\s+([abc])\s+", raw)
    main_lines = split_single_line_shloka(parts[0])

    subs: list[dict] = []
    cur_lines: list[list[str]] = []

    def flush():
        nonlocal cur_lines
        if cur_lines:
            subs.append(make_sub(len(subs) + 1, cur_lines))
            cur_lines = []

    for i in range(1, len(parts) - 1, 2):
        tag = parts[i]
        body = clean_brackets(parts[i + 1])
        if not body:
            continue
        if tag == "a":
            flush()
            cur_lines = [[body]]
        else:  # b, c
            cur_lines.append([body])
    flush()

    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    r["sub_note"] = "Kumbakonam unnumbered passage"
    r["sub"] = subs
    return r


def repair_vu_9_056_002(r: dict) -> dict:
    """9.56.2: main verse split around an inline footnote containing 5 variant ślokas from manuscript jha."""
    l0 = r["lines"][0][0]
    l1 = r["lines"][1][0]
    m = re.match(
        r"^(prītyā)\s+\*etacchlokasya sthāne jha\.pustake adholikhitāḥ pañca ślokā vartante te ca\s+(.*?)\s+(paramayā yukto yudhiṣṭhiramathābravīt)$",
        l1,
    )
    if not m:
        raise ValueError(f"Unexpected VU-9-056-002 layout: {l1[:120]}")
    main_lines = [[l0], [f"{m.group(1)} {m.group(3)}"]]
    var_text = m.group(2).strip()
    # The 5 variant ślokas (10 Anuṣṭubh half-verses) split cleanly at exact verse boundaries:
    var_verses = [
        ["prītyā paramayā yuktāḥ samabhyarcya yathāvidhi", "āsanaṃ ca dadau tasmai paryapṛcchadanāmayam"],
        ["tato yudhiṣṭhiraṃ rāmo vākyametaduvāca ha", "madhuraṃ dharmasaṃyuktaṃ śūrāṇāṃ hitameva ca"],
        ["mayā śrutaṃ kathayatāmṛṣīṇāṃ rājasattama", "kurukṣetraṃ paraṃ puṇyaṃ pāvanaṃ svargyameva ca"],
        ["devatairṛṣibhirjuṣṭaṃ brāhmaṇaiśca mahātmabhiḥ", "tatra vai yotsyamānā ye dehaṃ tyakṣyanti mānavāḥ"],
        ["teṣāṃ svarge dhruvo vāsaḥ śakreṇa saha māriṣa", "tasmātsamantapañcakamito yāma drutaṃ nṛpa"],
    ]
    joined_check = " ".join(p for v in var_verses for p in v)
    if joined_check != var_text:
        raise ValueError(f"VU-9-056-002 lossless check failed:\n  got: {joined_check}\n  exp: {var_text}")
    subs = [make_sub(i + 1, [[a], [b]]) for i, (a, b) in enumerate(var_verses)]

    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    r["sub_note"] = "Variant passage in manuscript jha"
    r["sub"] = subs
    return r


def repair_vu_8_012_044(r: dict) -> dict:
    """8.12.44: strip trailing adhyāya colophon footnote glued onto the verse."""
    raw = r["lines"][0][0]
    main_txt = raw.split("*iti śrīmanmahābhārate")[0].strip()
    main_lines = split_single_line_shloka(main_txt)
    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    return r


def repair_two_or_three_shloka(r: dict) -> dict:
    """Split a verse where '- - a' glued 1 or 2 extra unnumbered ślokas onto the record."""
    uid = r["uid"]
    # Preserve existing line boundaries when present by joining with a sentinel, then splitting at `- - a`
    SEP = " \u241e "
    joined = SEP.join(ln[0] for ln in r["lines"])
    # Special case: VU-6-045-026 has `- - b` between the 2 lines of the extra śloka
    joined = re.sub(r"\s*-\s*-\s*b(?=[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ])", SEP, joined)
    chunks = re.split(r"\s*-\s*-\s*a(?=\s|\[|[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ])", joined)
    if len(chunks) < 2:
        raise ValueError(f"Expected - - a split in {uid}: {joined}")

    def parse_chunk_to_lines(ch: str) -> tuple[list[list[str]], str | None]:
        raw_lines = [clean_brackets(x) for x in ch.split(SEP) if clean_brackets(x)]
        spk = None
        # Handle inline speaker at start or end (e.g. VU-5-147-006: `yudhiṣṭhira uvāca`)
        if raw_lines and re.fullmatch(r"\S+\s+uvāca", raw_lines[0]):
            spk = raw_lines.pop(0)
        out_lines: list[list[str]] = []
        for rl in raw_lines:
            sc = syl_count(rl)
            if len(raw_lines) == 1:
                if sc >= 44 and sc <= 54:
                    # 3-line Anuṣṭubh (~48 syl) vs 2-line Triṣṭubh (~44 syl): test meter!
                    cand2 = split_single_line_shloka(rl)
                    cand3 = split_n_lines_shloka(rl, 3)
                    m2, m3 = compute_meter(cand2), compute_meter(cand3)
                    out_lines.extend(cand2 if (m2 and not m3) or sc <= 45 else cand3)
                elif sc >= 26:
                    out_lines.extend(split_single_line_shloka(rl))
                else:
                    out_lines.append([rl])
            else:
                if sc >= 28:
                    out_lines.extend(split_single_line_shloka(rl))
                else:
                    out_lines.append([rl])
        return out_lines, spk

    # Check if main chunk ends with a trailing speaker line (VU-5-147-006: `...| yudhiṣṭhira uvāca` before `- - a`)
    main_raw_lines = [clean_brackets(x) for x in chunks[0].split(SEP) if clean_brackets(x)]
    next_spk: str | None = None
    if len(main_raw_lines) >= 2 and re.fullmatch(r"\S+\s+uvāca", main_raw_lines[-1]):
        next_spk = main_raw_lines.pop()
    main_lines, _ = parse_chunk_to_lines(SEP.join(main_raw_lines))

    subs: list[dict] = []
    bracketed = False
    for idx, ch in enumerate(chunks[1:], 1):
        if ch.lstrip().startswith("["):
            bracketed = True
        sub_lines, spk = parse_chunk_to_lines(ch)
        if idx == 1 and next_spk and not spk:
            spk = next_spk
        subs.append(make_sub(idx, sub_lines, spk))

    r = dict(r)
    r["lines"] = main_lines
    r["meter"] = compute_meter(main_lines)
    if r.get("spk"):
        keep_spk, move_spk = [], []
        for s_item in r["spk"]:
            if s_item["at"] < len(main_lines):
                keep_spk.append(s_item)
            else:
                move_spk.append(dict(s_item, at=min(s_item["at"] - len(main_lines) + 1, len(subs[0]["lines"]) - 1)))
        if keep_spk:
            r["spk"] = keep_spk
        else:
            r.pop("spk", None)
        if move_spk and subs:
            subs[0].setdefault("spk", []).extend(move_spk)
    r["sub_note"] = "Kumbakonam bracketed passage" if bracketed else "Kumbakonam unnumbered verse"
    r["sub"] = subs
    return r


# Single-verse records where `- - b` / `- - ab` / `- - c` / `- - a` / `- -- c` merely glued two lines of ONE verse
SINGLE_VERSE_LINE_JOINS = {
    "VU-2-020-011",
    "VU-2-057-011",
    "VU-2-061-031",
    "VU-3-083-124",
    "VU-3-140-018",
    "VU-3-191-124",
    "VU-3-203-124",
    "VU-5-015-022",
    "VU-5-037-038",
    "VU-5-051-015",
    "VU-5-091-010",
    "VU-12-254-010",
    "VU-13-098-031",
}

MULTI_SHLOKA_DASH_A = {
    "VU-2-032-009", "VU-2-100-002", "VU-3-227-027", "VU-3-294-024",
    "VU-4-027-044", "VU-4-063-038", "VU-5-008-014", "VU-5-010-033",
    "VU-5-021-016", "VU-5-035-013", "VU-5-071-013", "VU-5-081-048",
    "VU-5-115-014", "VU-5-131-038", "VU-5-147-006", "VU-5-151-028",
    "VU-5-163-038", "VU-6-006-007", "VU-6-019-026", "VU-6-043-028",
    "VU-6-045-026", "VU-6-048-109", "VU-6-050-026", "VU-6-054-092",
    "VU-6-057-037", "VU-6-058-037", "VU-6-075-008", "VU-6-080-011",
    "VU-6-082-003", "VU-6-087-023", "VU-6-090-070", "VU-6-094-037",
    "VU-12-012-012",
}


def repair_single_verse_join(r: dict) -> dict:
    """Clean stray `- - b` / `- - ab` / `- - c` / `- - a` within a single verse and split its lines cleanly."""
    uid = r["uid"]
    out_lines: list[list[str]] = []
    for ln in r["lines"]:
        t = ln[0]
        if uid == "VU-5-037-038":
            # `sahāyabandhanā hyarthāḥ sahāyāścārthabandhanāḥ - - anyonyabandhanāvetau vinānyonyaṃ na siddhyataḥ`
            # Note: `anyonyabandhanāvetau` genuinely begins with `a`!
            parts = re.split(r"\s*-\s*-\s+", t)
        else:
            parts = re.split(r"\s*-\s*-+\s*(?:ab|[abc])(?=\s|\.|[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ-])\s*", t)
        for p in parts:
            p = p.strip()
            if not p:
                continue
            if syl_count(p) >= 28:
                out_lines.extend(split_single_line_shloka(p))
            else:
                out_lines.append([p])
    r = dict(r)
    r["lines"] = out_lines
    r["meter"] = compute_meter(out_lines)
    return r


def process_record(r: dict) -> tuple[dict, bool]:
    uid = r["uid"]
    # Idempotency check: skip if already repaired
    if r.get("sub"):
        return r, False
    if uid == "VU-1-064-132":
        return repair_vu_1_064_132(r), True
    if uid == "VU-8-090-015":
        return repair_vu_8_090_015(r), True
    if uid == "VU-13-173-108":
        return repair_vu_13_173_108(r), True
    if uid == "VU-9-056-002":
        return repair_vu_9_056_002(r), True
    if uid == "VU-8-012-044" and "*iti śrīmanmahābhārate" in r["lines"][0][0]:
        return repair_vu_8_012_044(r), True
    if uid in MULTI_SHLOKA_DASH_A:
        t = " ".join(ln[0] for ln in r["lines"])
        if re.search(r"-\s*-\s*a", t):
            return repair_two_or_three_shloka(r), True
        return r, False
    if uid in SINGLE_VERSE_LINE_JOINS:
        t = " ".join(ln[0] for ln in r["lines"])
        if uid == "VU-5-037-038":
            return (repair_single_verse_join(r), True) if "- -" in t else (r, False)
        if re.search(r"-\s*-+\s*(?:ab|[abc])(?=\s|\.|[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ-])", t):
            return repair_single_verse_join(r), True
        return r, False
    return r, False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not args.dry_run and not args.apply:
        args.dry_run = True

    recs = [json.loads(l) for l in VU_PATH.read_text(encoding="utf-8").splitlines() if l]
    out = []
    changed = 0
    total_subs = 0
    for r in recs:
        nr, did = process_record(r)
        out.append(nr)
        if did:
            changed += 1
            subs = nr.get("sub", [])
            total_subs += len(subs)
            syls = [syl_count(ln[0]) for ln in nr["lines"]]
            sub_info = f" + {len(subs)} sub(s)" if subs else ""
            print(f"  {nr['uid']}: {len(nr['lines'])} lines {syls} meter={nr.get('meter')}{sub_info}")
            if subs and len(subs) <= 5:
                for sb in subs:
                    ss = [syl_count(ln[0]) for ln in sb["lines"]]
                    sp = f" spk={sb['spk'][0]['t']!r}" if sb.get("spk") else ""
                    print(f"      .{sb['n']}: {len(sb['lines'])} lines {ss} meter={sb.get('meter')}{sp} | {sb['lines'][0][0][:55]}")
            elif subs:
                spks = sum(1 for sb in subs if sb.get("spk"))
                anu = sum(1 for sb in subs if sb.get("meter"))
                print(f"      -> {len(subs)} sub-verses ({anu} metered, {spks} with speaker)")

    print(f"\nSummary: {changed} records repaired, {total_subs} total sub-verses created.")
    if args.apply and changed:
        with open(VU_PATH, "w", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"Wrote {len(out)} records to {VU_PATH}")


if __name__ == "__main__":
    main()
