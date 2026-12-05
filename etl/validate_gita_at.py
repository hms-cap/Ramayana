"""Validate Bhagavadgītā Anvaya/Tātparya JSON files (data/gita/anvaya/vu/s000.json..s018.json).

Usage:
    python etl/validate_gita_at.py [--ch N] [--ch-end M]
    python etl/validate_gita_at.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from translit import iast_to_slp1, render_prose  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ANVAYA_DIR = ROOT / "data" / "gita" / "anvaya" / "vu"
KN_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVA_RE = re.compile(r"[\u0900-\u097F]")
BAD_IAST_RE = re.compile(r"[\u0900-\u097F\u0C80-\u0CFF]")


def load_chapter_verses() -> dict[int, list[dict]]:
    by: dict[int, list[dict]] = {}
    dh_path = ROOT / "data" / "gita" / "dhyana.json"
    if dh_path.exists():
        dh = json.loads(dh_path.read_text(encoding="utf-8"))
        by[0] = [{"v": d["n"], "lines": d["lines"]} for d in dh["verses"]]
    p = ROOT / "data" / "normalized" / "gita" / "vu.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        r = json.loads(line)
        by.setdefault(r["ch"], []).append(r)
    return by


def validate_chapter(ch: int, expected_recs: list[dict]) -> list[str]:
    errs: list[str] = []
    path = ANVAYA_DIR / f"s{ch:03d}.json"
    if not path.exists():
        return [f"missing file: {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as ex:
        return [f"{path}: invalid JSON: {ex}"]

    expected_vs = {str(r["v"]) for r in expected_recs}
    actual_vs = set(data.keys())
    missing = sorted(expected_vs - actual_vs, key=lambda x: int(x) if x.isdigit() else 999999)
    extra = sorted(actual_vs - expected_vs, key=lambda x: int(x) if x.isdigit() else 999999)
    if missing:
        errs.append(f"gita ch {ch}: missing verses {missing[:10]} (total {len(missing)})")
    if extra:
        errs.append(f"gita ch {ch}: extra verses {extra[:10]} (total {len(extra)})")

    for v, entry in data.items():
        if not isinstance(entry, dict):
            errs.append(f"gita {ch}.{v}: entry is not a dict")
            continue
        for field in ("anvaya_iast", "tatparya_kn", "tatparya_en"):
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errs.append(f"gita {ch}.{v}: empty or missing {field}")
        anv = entry.get("anvaya_iast", "")
        kn = entry.get("tatparya_kn", "")
        if anv:
            if BAD_IAST_RE.search(anv):
                errs.append(f"gita {ch}.{v}: anvaya_iast contains non-Latin script characters")
            try:
                slp = iast_to_slp1(anv)
                _ = render_prose(slp, "knda")
                _ = render_prose(slp, "deva")
            except Exception as ex:
                errs.append(f"gita {ch}.{v}: translit failed: {ex}")
        if kn and not KN_RE.search(kn):
            errs.append(f"gita {ch}.{v}: tatparya_kn has no Kannada characters")
        if kn and DEVA_RE.search(kn):
            errs.append(f"gita {ch}.{v}: tatparya_kn contains Devanāgarī characters")

    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ch", type=int)
    ap.add_argument("--ch-end", type=int)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    by = load_chapter_verses()
    targets: list[int] = []
    if args.all:
        targets = sorted(by.keys())
    elif args.ch is not None:
        ch_end = args.ch_end if args.ch_end is not None else args.ch
        targets = [c for c in range(args.ch, ch_end + 1) if c in by]

    total_errs: list[str] = []
    total_verses = 0
    for ch in targets:
        recs = by[ch]
        total_verses += len(recs)
        total_errs.extend(validate_chapter(ch, recs))

    if total_errs:
        for e in total_errs[:30]:
            print("ERROR:", e)
        print(f"FAILED: {len(total_errs)} error(s) across {len(targets)} chapter(s)")
        sys.exit(1)
    print(f"OK: {len(targets)} chapter(s), {total_verses} verses validated cleanly")


if __name__ == "__main__":
    main()
