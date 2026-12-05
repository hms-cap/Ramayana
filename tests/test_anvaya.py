"""Tests for Rāmāyaṇa Anvaya/Tātparya data and errata pipeline."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))

import apply_ram_errata  # noqa: E402
import validate_gita_at  # noqa: E402
import validate_ram_at  # noqa: E402


class TestRamayanaAnvayaAndErrata(unittest.TestCase):
    def test_apply_one_idempotent(self):
        rec = {
            "uid": "VU-1-001-002",
            "lines": [["konvasmin sāmprataṃ loke guṇavān kaśca vīryavān"],
                      ["dharmajñaśca kṛtajñaśca satyavākyo dhṛḍhavrataḥ"]],
            "meter": "Anuṣṭubh",
        }
        e = {"uid": "VU-1-001-002", "from": "dhṛḍhavrataḥ", "to": "dṛḍhavrataḥ"}
        self.assertEqual(apply_ram_errata.apply_one(rec, e), "applied")
        self.assertIn("dṛḍhavrataḥ", rec["lines"][1][0])
        self.assertEqual(apply_ram_errata.apply_one(rec, e), "present")

    def test_apply_sandhi_restores_meter(self):
        rec = {
            "uid": "VU-1-001-003",
            "lines": [["cāritreṇa ca ko yuktaḥ sarvabhūteṣu ko hitaḥ"],
                      ["vidvān kaḥ kaḥ samarthaśca kaśca eka priyadarśanaḥ"]],
            "meter": None,
        }
        e = {"uid": "VU-1-001-003", "from": "kaśca eka priyadarśanaḥ", "to": "kaścaikapriyadarśanaḥ"}
        self.assertEqual(apply_ram_errata.apply_one(rec, e), "applied")
        self.assertEqual(apply_ram_errata.compute_meter(rec["lines"]), "Anuṣṭubh")

    def test_all_present_anvaya_files_valid(self):
        anv_dir = ROOT / "data" / "ram" / "anvaya"
        if not anv_dir.exists():
            return
        for ed in ("vu", "ce"):
            ed_dir = anv_dir / ed
            if not ed_dir.exists():
                continue
            by = validate_ram_at.load_sarga_verses(ed)
            for f in sorted(ed_dir.glob("k*/s*.json")):
                k = int(f.parent.name[1:])
                s = int(f.stem[1:])
                errs = validate_ram_at.validate_sarga(ed, k, s, by[(k, s)])
                self.assertEqual(errs, [], f"Validation errors in {f}: {errs[:5]}")

    def test_all_gita_anvaya_files_valid(self):
        anv_dir = ROOT / "data" / "gita" / "anvaya" / "vu"
        if not anv_dir.exists():
            return
        by = validate_gita_at.load_chapter_verses()
        for ch in sorted(by):
            errs = validate_gita_at.validate_chapter(ch, by[ch])
            self.assertEqual(errs, [], f"Validation errors in gita ch {ch}: {errs[:5]}")

    def test_all_present_mbh_anvaya_files_valid(self):
        anv_dir = ROOT / "data" / "mbh" / "anvaya"
        if not anv_dir.exists():
            return
        import validate_mbh_at
        for ed in ("vu", "ce"):
            ed_dir = anv_dir / ed
            if not ed_dir.exists():
                continue
            by = validate_mbh_at.load_adhyaya_verses(ed)
            for f in sorted(ed_dir.glob("k*/s*.json")):
                k = int(f.parent.name[1:])
                s = int(f.stem[1:])
                errs = validate_mbh_at.validate_adhyaya(ed, k, s, by[(k, s)])
                self.assertEqual(errs, [], f"Validation errors in {f}: {errs[:5]}")


if __name__ == "__main__":
    unittest.main()
