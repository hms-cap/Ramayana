"""Prepare compact per-sarga context bundles for Rāmāyaṇa Anvaya/Tātparya & proofreading.

Usage:
    python etl/ram_prep.py --ed vu --k 1 --out <dir> [--s-start 1 --s-end 77]

For each sarga, writes a compact JSON file `k{k}_s{s:03d}.json` containing each verse's:
- uid, v, lines (IAST), meter, flags
- ce_lines (matched CE verse lines via crosswalk, when available, for spotting VU typos/sandhi errors)
- cw_status (match/regrouped/partial/variant/absent)
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed", choices=("vu", "ce"), default="vu")
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--s-start", type=int, default=1)
    ap.add_argument("--s-end", type=int, default=999)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    vu_by_sarga: dict[int, list[dict]] = defaultdict(list)
    ce_by_uid: dict[str, dict] = {}
    ce_by_sarga: dict[int, list[dict]] = defaultdict(list)

    for line in (ROOT / "data" / "normalized" / "ce.jsonl").read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        r = json.loads(line)
        ce_by_uid[r["uid"]] = r
        if r["k"] == args.k:
            ce_by_sarga[r["s"]].append(r)

    for line in (ROOT / "data" / "normalized" / "vu.jsonl").read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        r = json.loads(line)
        if r["k"] == args.k:
            vu_by_sarga[r["s"]].append(r)

    cw = json.loads((ROOT / "data" / "crosswalk" / "verses.json").read_text(encoding="utf-8"))
    cw_ed = cw.get(args.ed, {})

    args.out.mkdir(parents=True, exist_ok=True)
    source = vu_by_sarga if args.ed == "vu" else ce_by_sarga
    count = 0
    for s in sorted(source):
        if not (args.s_start <= s <= args.s_end):
            continue
        verses_out = []
        for r in source[s]:
            entry = {
                "uid": r["uid"],
                "v": r["v"],
                "lines": [" ".join(ln) for ln in r["lines"]],
                "meter": r.get("meter"),
            }
            if r.get("flags"):
                entry["flags"] = r["flags"]
            c = cw_ed.get(r["uid"])
            if c:
                entry["cw"] = c["status"]
                if args.ed == "vu" and c.get("targets"):
                    ce_ref = ce_by_uid.get(c["targets"][0])
                    if ce_ref:
                        entry["ce_lines"] = [" ".join(ln) for ln in ce_ref["lines"]]
            verses_out.append(entry)
        out_file = args.out / f"{args.ed}_k{args.k}_s{s:03d}.json"
        out_file.write_text(
            json.dumps({"ed": args.ed, "k": args.k, "s": s, "verses": verses_out}, ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        count += 1
    print(f"Prepared {count} sarga bundle(s) for {args.ed} Kāṇḍa {args.k} in {args.out}")


if __name__ == "__main__":
    main()
