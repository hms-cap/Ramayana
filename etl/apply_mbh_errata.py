#!/usr/bin/env python3
"""Apply data/mbh/errata_vu.json idempotently to data/normalized/mbh/vu.jsonl.

Supports both main verses (uid='VU-13-254-015') and sub-verses (uid='VU-6-050-026.1').
Each erratum replaces exact 'from' within one line by 'to'; ' / ' in 'to' splits that
line into separate lines. Records 'corrected': [[from, to], ...] on each modified
verse/sub-verse and recomputes its metre via etl/meter.py.

Usage:
    python etl/apply_mbh_errata.py [--dry-run]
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
ERRATA_PATH = ROOT / "data" / "mbh" / "errata_vu.json"
SPEAKER_RE = re.compile(r"\buvāca$")


def compute_meter(lines: list[list[str]]) -> str | None:
    if len(lines) not in (2, 3, 4):
        return None
    if any(SPEAKER_RE.search(" ".join(ln)) for ln in lines):
        return None
    try:
        res = meter.identify([[iast_to_slp1(p) for p in ln] for ln in lines])
        return res["name"] if isinstance(res, dict) and res.get("name") else None
    except Exception:
        return None


def apply_one(target: dict, e: dict) -> str:
    """Apply one erratum dict to a verse or sub-verse dict. Returns 'applied' or 'present' or raises."""
    pair = [e["from"], e["to"]]
    if pair in target.get("corrected", []):
        return "present"
    lines = [" ".join(ln) for ln in target["lines"]]
    hits = [i for i, ln in enumerate(lines) if e["from"] in ln]
    if len(hits) == 1 and lines[hits[0]].count(e["from"]) == 1:
        i = hits[0]
        new_line = lines[i].replace(e["from"], e["to"], 1)
        parts = [p.strip() for p in new_line.split(" / ") if p.strip()]
        target["lines"] = [[ln] for ln in lines[:i]] + [[p] for p in parts] + [[ln] for ln in lines[i + 1:]]
        target.setdefault("corrected", []).append(pair)
        target["meter"] = compute_meter(target["lines"])
        return "applied"
    # Check if already applied in text (e.g. from an overlapping prior split or fix)
    if " / " in e["to"]:
        parts = [p.strip() for p in e["to"].split(" / ") if p.strip()]
        if lines == parts or all(p in lines for p in parts):
            return "present"
    elif any(e["to"] in ln for ln in lines) and not any(e["from"] in ln for ln in lines):
        return "present"
    raise SystemExit(f"{e.get('ref')} ({e['uid']}): {e['from']!r} not found once in {' / '.join(lines)!r}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not ERRATA_PATH.exists():
        print("No data/mbh/errata_vu.json found; nothing to apply.")
        return
    doc = json.loads(ERRATA_PATH.read_text(encoding="utf-8"))
    errata = doc.get("errata", [])

    by_parent: dict[str, list[tuple[int | None, dict]]] = {}
    for e in errata:
        uid = e["uid"]
        if "." in uid:
            puid, sub_n = uid.rsplit(".", 1)
            by_parent.setdefault(puid, []).append((int(sub_n), e))
        else:
            by_parent.setdefault(uid, []).append((None, e))

    recs = [json.loads(l) for l in VU_PATH.read_text(encoding="utf-8").splitlines() if l]
    n_app, n_pre, touched = 0, 0, 0
    metres_before, metres_after = 0, 0

    for rec in recs:
        items = by_parent.pop(rec["uid"], None)
        if not items:
            continue
        before = json.dumps(rec, ensure_ascii=False)
        items.sort(key=lambda pair: (0 if pair[1].get("kind") == "line_split" else 1))
        for sub_n, e in items:
            if sub_n is None:
                tgt = rec
            else:
                tgt = next((sb for sb in rec.get("sub", ()) if sb["n"] == sub_n), None)
                if tgt is None:
                    raise SystemExit(f"Sub-verse not found: {e['uid']}")
            mb = bool(tgt.get("meter"))
            st = apply_one(tgt, e)
            ma = bool(tgt.get("meter"))
            if st == "applied":
                n_app += 1
                metres_before += int(mb)
                metres_after += int(ma)
            else:
                n_pre += 1
        if json.dumps(rec, ensure_ascii=False) != before:
            touched += 1

    if by_parent:
        raise SystemExit(f"Errata target records not found: {sorted(by_parent)[:10]}")

    print(
        f"{n_app} errata applied, {n_pre} already in place, {touched} records rewritten "
        f"(metered targets: {metres_before} -> {metres_after}, net +{metres_after - metres_before})"
    )
    if not args.dry_run and touched:
        tmp = VU_PATH.with_suffix(".jsonl.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        tmp.replace(VU_PATH)
        print(f"Wrote {len(recs)} records to {VU_PATH}")


if __name__ == "__main__":
    main()
