"""Apply data/ram/errata_vu.json (and optional errata_ce.json) to Rāmāyaṇa normalized JSONL.

Usage:
    python etl/apply_ram_errata.py [--merge] [--ed vu|ce|all]

With --merge, merges any per-sarga staging files in data/ram/errata_staging/
(vu_k{k}_s{s:03d}.json or ce_k{k}_s{s:03d}.json) into data/ram/errata_{ed}.json,
deduplicates by (uid, from, to), sorts by uid, and removes the merged staging files.

Each erratum replaces its exact 'from' substring (which must occur once in one line of
the target verse record) with 'to'; ' / ' in 'to' splits that line into separate lines.
The record gets "corrected": [[from, to], ...], its metre is recomputed via meter.identify(),
and the 'source_noise' flag is removed if no noise characters remain.
Idempotent: errata already recorded in rec["corrected"] are skipped.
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
RAM_DIR = ROOT / "data" / "ram"
STAGING_DIR = RAM_DIR / "errata_staging"
NOISE = re.compile(r"[A-Z\^~\\\[\]{}<>!?*;,/()]")


def compute_meter(lines: list[list[str]]) -> str | None:
    slp_lines = [iast_to_slp1(" ".join(ln)) for ln in lines]
    m = meter.identify(slp_lines)
    return m["name"] if isinstance(m, dict) else m


def merge_staging(ed: str, k: int | None = None, s_start: int | None = None, s_end: int | None = None) -> int:
    """Merge staging files for edition `ed` (optionally filtered by k and s range) into data/ram/errata_{ed}.json."""
    if not STAGING_DIR.exists():
        return 0
    if k is not None and s_start is not None and s_end is not None:
        files = [STAGING_DIR / f"{ed}_k{k}_s{s:03d}.json" for s in range(s_start, s_end + 1)]
        files = [f for f in files if f.exists()]
    elif k is not None:
        files = sorted(STAGING_DIR.glob(f"{ed}_k{k}_s*.json"))
    else:
        files = sorted(STAGING_DIR.glob(f"{ed}_*.json"))
    if not files:
        return 0
    errata_path = RAM_DIR / f"errata_{ed}.json"
    if errata_path.exists():
        doc = json.loads(errata_path.read_text(encoding="utf-8"))
    else:
        doc = {
            "_comment": (
                f"Corrections to transliteration, typing, and sandhi errors in "
                f"data/normalized/{ed}.jsonl (Rāmāyaṇa). Applied idempotently by "
                f"etl/apply_ram_errata.py."
            ),
            "errata": [],
        }
    seen = {(e["uid"], e["from"], e["to"]) for e in doc["errata"]}
    added = 0
    for f in files:
        raw = json.loads(f.read_text(encoding="utf-8"))
        items = raw["errata"] if isinstance(raw, dict) else raw
        for e in items:
            if not e.get("uid") or not e.get("from") or e.get("to") is None:
                continue
            if e["from"] == e["to"]:
                continue
            key = (e["uid"], e["from"], e["to"])
            if key not in seen:
                seen.add(key)
                doc["errata"].append(e)
                added += 1
    doc["errata"].sort(key=lambda e: (e["uid"], e["from"]))
    errata_path.parent.mkdir(parents=True, exist_ok=True)
    errata_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for f in files:
        f.unlink()
    print(f"[{ed}] merged {len(files)} staging file(s), +{added} new errata (total {len(doc['errata'])})")
    return added


def apply_one(rec: dict, e: dict) -> str:
    """Return 'applied', 'present', or 'mismatch'."""
    if [e["from"], e["to"]] in rec.get("corrected", []):
        return "present"
    lines = [" ".join(ln) for ln in rec["lines"]]
    hits = [i for i, ln in enumerate(lines) if e["from"] in ln]
    if len(hits) == 1 and lines[hits[0]].count(e["from"]) == 1:
        i = hits[0]
        new_line = lines[i].replace(e["from"], e["to"], 1)
        parts = [p.strip() for p in new_line.split(" / ")]
        rec["lines"] = [[ln] for ln in lines[:i]] + [[p] for p in parts] + [[ln] for ln in lines[i + 1:]]
        rec.setdefault("corrected", []).append([e["from"], e["to"]])
        return "applied"
    # Check if 'to' is already present cleanly (e.g. overlapping fix)
    if any(e["to"] in ln for ln in lines):
        return "present"
    return "mismatch"


def apply_edition(ed: str, strict: bool = False) -> None:
    errata_path = RAM_DIR / f"errata_{ed}.json"
    norm_path = ROOT / "data" / "normalized" / f"{ed}.jsonl"
    if not errata_path.exists():
        print(f"[{ed}] no {errata_path.name}, skipping")
        return
    doc = json.loads(errata_path.read_text(encoding="utf-8"))
    by_uid: dict[str, list[dict]] = {}
    for e in doc.get("errata", []):
        by_uid.setdefault(e["uid"], []).append(e)
    if not by_uid:
        print(f"[{ed}] 0 errata")
        return

    raw_lines = norm_path.read_text(encoding="utf-8").splitlines()
    out = []
    n_app = n_pre = n_mis = touched = meter_fixed = 0
    mismatches = []
    for line in raw_lines:
        if not line:
            continue
        rec = json.loads(line)
        uid = rec["uid"]
        if uid in by_uid:
            before = json.dumps(rec, ensure_ascii=False)
            had_meter = bool(rec.get("meter"))
            for e in by_uid.pop(uid):
                r = apply_one(rec, e)
                if r == "applied":
                    n_app += 1
                elif r == "present":
                    n_pre += 1
                else:
                    n_mis += 1
                    mismatches.append((uid, e["from"], " / ".join(" ".join(l) for l in rec["lines"])))
            if json.dumps(rec, ensure_ascii=False) != before:
                rec["meter"] = compute_meter(rec["lines"])
                if not had_meter and rec["meter"]:
                    meter_fixed += 1
                if "flags" in rec and "source_noise" in rec["flags"]:
                    joined = " ".join(" ".join(ln) for ln in rec["lines"])
                    if not NOISE.search(joined):
                        rec["flags"] = [f for f in rec["flags"] if f != "source_noise"]
                        if not rec["flags"]:
                            del rec["flags"]
                line = json.dumps(rec, ensure_ascii=False, separators=(",", ":"))
                touched += 1
        out.append(line)

    if by_uid:
        msg = f"[{ed}] uids not found in {norm_path.name}: {sorted(by_uid)[:10]}"
        if strict:
            raise SystemExit(msg)
        print("WARN:", msg)
    if mismatches:
        for uid, frm, whole in mismatches[:10]:
            print(f"WARN [{ed}] mismatch {uid}: {frm!r} not in {whole!r}")
        if strict:
            raise SystemExit(f"[{ed}] {n_mis} errata mismatches")
    if touched:
        tmp = norm_path.with_suffix(".jsonl.tmp")
        tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
        tmp.replace(norm_path)
    print(
        f"[{ed}] {n_app} applied, {n_pre} already present, {n_mis} mismatches, "
        f"{touched} records updated, {meter_fixed} metres restored"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", action="store_true", help="Merge staging files before applying")
    ap.add_argument("--ed", choices=("vu", "ce", "all"), default="all")
    ap.add_argument("--k", type=int, help="Only merge staging files for this Kāṇḍa")
    ap.add_argument("--s-start", type=int, help="Start sarga (with --k)")
    ap.add_argument("--s-end", type=int, help="End sarga (with --k)")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    eds = ("vu", "ce") if args.ed == "all" else (args.ed,)
    for ed in eds:
        if args.merge:
            merge_staging(ed, k=args.k, s_start=args.s_start, s_end=args.s_end)
        apply_edition(ed, strict=args.strict)


if __name__ == "__main__":
    main()
