"""Validate Rāmāyaṇa Anvaya/Tātparya JSON files and staged errata.

Usage:
    python etl/validate_ram_at.py [--ed vu|ce] [--k K] [--s S]
    python etl/validate_ram_at.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from translit import iast_to_slp1  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ANVAYA_DIR = ROOT / "data" / "ram" / "anvaya"
KN_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVA_RE = re.compile(r"[\u0900-\u097F]")
BAD_IAST_RE = re.compile(r"[\u0900-\u097F\u0C80-\u0CFF]")


def load_sarga_verses(ed: str) -> dict[tuple[int, int], list[dict]]:
    by: dict[tuple[int, int], list[dict]] = {}
    p = ROOT / "data" / "normalized" / f"{ed}.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        r = json.loads(line)
        by.setdefault((r["k"], r["s"]), []).append(r)
    return by


def validate_sarga(ed: str, k: int, s: int, expected_recs: list[dict]) -> list[str]:
    errs: list[str] = []
    path = ANVAYA_DIR / ed / f"k{k}" / f"s{s:03d}.json"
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
    if ed == "vu" and missing:
        errs.append(f"{ed} {k}.{s}: missing verses {missing[:10]} (total {len(missing)})")
    if extra:
        errs.append(f"{ed} {k}.{s}: extra verses {extra[:10]} (total {len(extra)})")

    for v, entry in data.items():
        if not isinstance(entry, dict):
            errs.append(f"{ed} {k}.{s}.{v}: entry is not a dict")
            continue
        for field in ("anvaya_iast", "tatparya_kn", "tatparya_en"):
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errs.append(f"{ed} {k}.{s}.{v}: empty or missing {field}")
        anv = entry.get("anvaya_iast", "")
        kn = entry.get("tatparya_kn", "")
        if anv:
            if BAD_IAST_RE.search(anv):
                errs.append(f"{ed} {k}.{s}.{v}: anvaya_iast contains non-Latin script characters")
            # verify iast_to_slp1 runs without error
            try:
                _ = iast_to_slp1(anv)
            except Exception as ex:
                errs.append(f"{ed} {k}.{s}.{v}: iast_to_slp1 failed: {ex}")
        if kn and not KN_RE.search(kn):
            errs.append(f"{ed} {k}.{s}.{v}: tatparya_kn has no Kannada characters")
        if kn and DEVA_RE.search(kn):
            errs.append(f"{ed} {k}.{s}.{v}: tatparya_kn contains Devanāgarī characters")

    # Also validate staging errata if present
    staging = ROOT / "data" / "ram" / "errata_staging" / f"{ed}_k{k}_s{s:03d}.json"
    if staging.exists():
        try:
            sdoc = json.loads(staging.read_text(encoding="utf-8"))
            items = sdoc["errata"] if isinstance(sdoc, dict) else sdoc
            by_uid = {r["uid"]: r for r in expected_recs}
            for e in items:
                uid = e.get("uid", "")
                if uid not in by_uid:
                    errs.append(f"{staging.name}: unknown uid {uid}")
                    continue
                frm = e.get("from", "")
                to = e.get("to", "")
                if not frm or to is None or frm == to:
                    errs.append(f"{staging.name}: invalid from/to for {uid}")
                    continue
                rec = by_uid[uid]
                lines = [" ".join(ln) for ln in rec["lines"]]
                if [frm, to] in rec.get("corrected", []):
                    continue
                hits = [ln for ln in lines if frm in ln]
                if len(hits) != 1 or hits[0].count(frm) != 1:
                    if not any(to in ln for ln in lines):
                        errs.append(f"{staging.name}: {uid} 'from'={frm!r} not found uniquely in {lines!r}")
        except Exception as ex:
            errs.append(f"{staging.name}: invalid JSON: {ex}")

    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed", choices=("vu", "ce"), default="vu")
    ap.add_argument("--k", type=int)
    ap.add_argument("--s", type=int)
    ap.add_argument("--s-end", type=int)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    by = load_sarga_verses(args.ed)
    targets: list[tuple[int, int]] = []
    if args.all:
        base = ANVAYA_DIR / args.ed
        if base.exists():
            for f in sorted(base.glob("k*/s*.json")):
                k = int(f.parent.name[1:])
                s = int(f.stem[1:])
                if (k, s) in by:
                    targets.append((k, s))
    elif args.k and args.s:
        s_end = args.s_end or args.s
        for s in range(args.s, s_end + 1):
            if (args.k, s) in by:
                targets.append((args.k, s))
    elif args.k:
        for (k, s) in sorted(by):
            if k == args.k:
                p = ANVAYA_DIR / args.ed / f"k{k}" / f"s{s:03d}.json"
                if p.exists():
                    targets.append((k, s))

    total_errs: list[str] = []
    total_verses = 0
    for k, s in targets:
        recs = by[(k, s)]
        total_verses += len(recs)
        total_errs.extend(validate_sarga(args.ed, k, s, recs))

    if total_errs:
        for e in total_errs[:30]:
            print("ERROR:", e)
        print(f"FAILED: {len(total_errs)} error(s) across {len(targets)} sarga(s)")
        sys.exit(1)
    print(f"OK: {len(targets)} sarga(s), {total_verses} verses validated cleanly ({args.ed})")


if __name__ == "__main__":
    main()
