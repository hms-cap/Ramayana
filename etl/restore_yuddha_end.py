"""Restore the 3 missing final sargas of Yuddha Kāṇḍa (VU 6.129–6.131 = Wikisource 6.126–6.128)
into data/normalized/vu.jsonl.

The upstream Ramayana_Book dump stopped at VU 6.128 (= Wikisource 6.125 = CE 6.113), omitting
the final 3 sargas (244 ślokas) including Śrī Rāma's Paṭṭābhiṣeka and the Yuddha Kāṇḍa Phalaśruti.
This script parses the Sanskrit Wikisource (CC BY-SA 4.0) text for those 3 sargas, converts to
normalized IAST with computed metre, and idempotently inserts them right after VU 6.128.

Usage:
    python etl/restore_yuddha_end.py <wikisource_k6_end.json>
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import meter  # noqa: E402
from translit import brahmic_to_slp1, iast_to_slp1, slp1_to_iast  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VU_PATH = ROOT / "data" / "normalized" / "vu.jsonl"
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

SARGA_MAP = [
    ("रामायणम्/युद्धकाण्डम्/सर्गः १२६", 129),
    ("रामायणम्/युद्धकाण्डम्/सर्गः १२७", 130),
    ("रामायणम्/युद्धकाण्डम्/सर्गः १२८", 131),
]


def parse_sarga(wikitext: str, vu_s: int) -> list[dict]:
    poem = re.search(r"<poem>(.*?)</poem>", wikitext, re.S).group(1)
    # Remove bold header and colophon lines
    clean = re.sub(r"'''.*?'''", "", poem)
    chunks = re.findall(r"(.*?)॥\s*([०-९0-9]+)\s*॥", clean, re.S)
    records = []
    for raw_text, num_str in chunks:
        v = int(num_str.translate(DIGITS))
        txt = unicodedata.normalize("NFC", raw_text).strip()
        # Strip any leftover leading heading markers
        txt = re.sub(r"^॥[^॥]+॥\s*", "", txt).strip()
        # Join line-break hyphens if any, then split into half-verses on single danda '।'
        # Wikisource poems put 1 pāda per line (4 lines per verse, with '।' after line 2)
        # or 1 half-verse per line (2 lines per verse). Split on '।' to get half-verses!
        parts = [p.strip() for p in re.split(r"।+", txt) if p.strip()]
        lines = []
        for p in parts:
            # Join wrapped lines inside a half-verse; handle Sanskrit line-wrap hyphen '-'
            p = re.sub(r"-\s*\n\s*", "", p)
            p = re.sub(r"\s+", " ", p).strip()
            slp = brahmic_to_slp1(p)
            iast = slp1_to_iast(slp).strip()
            if iast:
                lines.append([iast])
        slp_lines = [iast_to_slp1(" ".join(ln)) for ln in lines]
        m = meter.identify(slp_lines)
        m_name = m["name"] if isinstance(m, dict) else m
        records.append({
            "uid": f"VU-6-{vu_s:03d}-{v:03d}",
            "k": 6,
            "s": vu_s,
            "v": v,
            "lines": lines,
            "meter": m_name,
        })
    return records


def main() -> None:
    ws_path = Path(sys.argv[1])
    ws = json.loads(ws_path.read_text(encoding="utf-8"))

    new_recs = []
    for title, vu_s in SARGA_MAP:
        recs = parse_sarga(ws[title], vu_s)
        null_m = sum(1 for r in recs if not r["meter"])
        print(f"Parsed VU 6.{vu_s} (from {title}): {len(recs)} verses, null_meter={null_m}")
        new_recs.extend(recs)

    raw_lines = VU_PATH.read_text(encoding="utf-8").splitlines()
    # Filter out any previously inserted 6.129..6.131 (idempotent)
    kept = []
    inserted = False
    for line in raw_lines:
        if not line:
            continue
        r = json.loads(line)
        if r["k"] == 6 and r["s"] in (129, 130, 131):
            continue
        if not inserted and r["k"] == 7:
            for nr in new_recs:
                kept.append(json.dumps(nr, ensure_ascii=False, separators=(",", ":")))
            inserted = True
        kept.append(line)
    if not inserted:
        for nr in new_recs:
            kept.append(json.dumps(nr, ensure_ascii=False, separators=(",", ":")))

    tmp = VU_PATH.with_suffix(".jsonl.tmp")
    tmp.write_text("\n".join(kept) + "\n", encoding="utf-8")
    tmp.replace(VU_PATH)
    print(f"Inserted {len(new_recs)} verses into {VU_PATH.name} (total {len(kept)} records)")


if __name__ == "__main__":
    main()
