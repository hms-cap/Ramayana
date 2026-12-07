"""Validate Mahābhārata Anvaya/Tātparya JSON files (data/mbh/anvaya/{vu,ce}/k*/s*.json).

Usage:
    python etl/validate_mbh_at.py [--ed vu|ce] [--k K] [--s S] [--s-end S2]
    python etl/validate_mbh_at.py --all
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from translit import iast_to_slp1, loose_key, render_prose  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ANVAYA_DIR = ROOT / "data" / "mbh" / "anvaya"
KN_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVA_RE = re.compile(r"[\u0900-\u097F]")
BAD_IAST_RE = re.compile(r"[\u0900-\u097F\u0C80-\u0CFF]")


def _line_recall(line_txt: str, anv_key: str) -> float:
    lk = loose_key(iast_to_slp1(line_txt))
    if len(lk) < 12:
        return 1.0
    grams = {lk[i:i + 4] for i in range(len(lk) - 3)}
    return sum(1 for g in grams if g in anv_key) / len(grams) if grams else 1.0


def load_adhyaya_verses(ed: str) -> dict[tuple[int, int], list[dict]]:
    by: dict[tuple[int, int], list[dict]] = {}
    p = ROOT / "data" / "normalized" / "mbh" / f"{ed}.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        r = json.loads(line)
        by.setdefault((r["k"], r["s"]), []).append(r)
    return by


def validate_adhyaya(ed: str, k: int, s: int, expected_recs: list[dict], *, check_align: bool = False) -> list[str]:
    errs: list[str] = []
    path = ANVAYA_DIR / ed / f"k{k}" / f"s{s:03d}.json"
    if not path.exists():
        return [f"missing file: {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as ex:
        return [f"{path}: invalid JSON: {ex}"]

    by_v = {str(r["v"]): r for r in expected_recs}
    for r in expected_recs:
        for sub in r.get("sub", ()):
            by_v[f'{r["v"]}.{sub["n"]}'] = sub
    expected_vs = set(by_v.keys())
    actual_vs = set(data.keys())
    vkey = lambda x: tuple(int(p) for p in x.split(".")) if all(p.isdigit() for p in x.split(".")) else (999999,)
    missing = sorted(expected_vs - actual_vs, key=vkey)
    extra = sorted(actual_vs - expected_vs, key=vkey)
    if ed == "vu" and missing:
        errs.append(f"mbh {ed} {k}.{s}: missing verses {missing[:10]} (total {len(missing)})")
    if extra:
        errs.append(f"mbh {ed} {k}.{s}: extra verses {extra[:10]} (total {len(extra)})")

    for v, entry in data.items():
        if not isinstance(entry, dict):
            errs.append(f"mbh {ed} {k}.{s}.{v}: entry is not a dict")
            continue
        for field in ("anvaya_iast", "tatparya_kn", "tatparya_en"):
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errs.append(f"mbh {ed} {k}.{s}.{v}: empty or missing {field}")
        anv = entry.get("anvaya_iast", "")
        kn = entry.get("tatparya_kn", "")
        if anv:
            if BAD_IAST_RE.search(anv):
                errs.append(f"mbh {ed} {k}.{s}.{v}: anvaya_iast contains non-Latin script characters")
            try:
                slp = iast_to_slp1(anv)
                _ = render_prose(slp, "knda")
                _ = render_prose(slp, "deva")
            except Exception as ex:
                errs.append(f"mbh {ed} {k}.{s}.{v}: translit failed: {ex}")
            if check_align and v in by_v:
                anv_key = loose_key(iast_to_slp1(re.sub(r"\([^)]*\)", "", anv)))
                for idx, ln in enumerate(by_v[v]["lines"]):
                    txt = " ".join(ln)
                    if "*" in txt or "pustake" in txt or "pāṭhe" in txt or "ḷḷḷ" in txt:
                        continue
                    sc = _line_recall(txt, anv_key)
                    if sc < 0.15:
                        errs.append(f"mbh {ed} {k}.{s}.{v}: low line-{idx} alignment recall ({sc:.2f})")
        if kn and not KN_RE.search(kn):
            errs.append(f"mbh {ed} {k}.{s}.{v}: tatparya_kn has no Kannada characters")
        if kn and DEVA_RE.search(kn):
            errs.append(f"mbh {ed} {k}.{s}.{v}: tatparya_kn contains Devanāgarī characters")

    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed", choices=("vu", "ce"), default="vu")
    ap.add_argument("--k", type=int)
    ap.add_argument("--s", type=int)
    ap.add_argument("--s-end", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check-align", action="store_true", help="verify per-line phonetic 4-gram recall >= 0.15")
    args = ap.parse_args()

    by = load_adhyaya_verses(args.ed)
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
        total_errs.extend(validate_adhyaya(args.ed, k, s, recs, check_align=args.check_align))

    if total_errs:
        for e in total_errs[:30]:
            print("ERROR:", e)
        print(f"FAILED: {len(total_errs)} error(s) across {len(targets)} adhyāya(s)")
        sys.exit(1)
    print(f"OK: {len(targets)} adhyāya(s), {total_verses} verses validated cleanly ({args.ed})")


if __name__ == "__main__":
    main()
