import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))

import apply_mbh_errata as ame  # noqa: E402


class TestMbhErrata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vu = [
            json.loads(l)
            for l in (ROOT / "data" / "normalized" / "mbh" / "vu.jsonl").read_text(encoding="utf-8").splitlines()
            if l
        ]
        cls.by_uid = {r["uid"]: r for r in cls.vu}
        cls.errata = json.loads((ROOT / "data" / "mbh" / "errata_vu.json").read_text(encoding="utf-8"))["errata"]

    def test_all_errata_applied_and_idempotent(self):
        self.assertGreaterEqual(len(self.errata), 2300)
        for e in self.errata:
            uid = e["uid"]
            if "." in uid:
                puid, sn = uid.rsplit(".", 1)
                tgt = next(sb for sb in self.by_uid[puid]["sub"] if sb["n"] == int(sn))
            else:
                tgt = self.by_uid[uid]
            self.assertIn([e["from"], e["to"]], tgt.get("corrected", []), e["uid"])
            self.assertEqual(ame.apply_one(tgt, e), "present", e["uid"])

    def test_vishnusahasranama_13_254_15_fixed(self):
        r = self.by_uid["VU-13-254-015"]
        self.assertEqual(len(r["lines"]), 2)
        self.assertEqual(r["meter"], "Anuṣṭubh")
        txt = " / ".join(ln[0] for ln in r["lines"])
        self.assertIn("amṛtāṃśūdbhavo", txt)
        self.assertIn("devakīnandanaḥ", txt)
        self.assertIn("trisāmā", txt)
        self.assertNotIn("amutāṃśū", txt)

    def test_no_remaining_sarit_footnote_ka(self):
        leftover = []
        for r in self.vu:
            for ln in r["lines"]:
                if re.search(r"[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ']+[ḥṃ]ka(?=\s|$)", ln[0]):
                    leftover.append(r["uid"])
            for sb in r.get("sub", ()):
                for ln in sb["lines"]:
                    if re.search(r"[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ']+[ḥṃ]ka(?=\s|$)", ln[0]):
                        leftover.append(f"{r['uid']}.{sb['n']}")
        self.assertEqual(leftover, [], f"Leftover footnote-ka markers: {leftover[:10]}")

    def test_gita_2_11_fixed_in_both_mbh_and_gita(self):
        r_mbh = self.by_uid["VU-6-026-011"]
        self.assertIn("paṇḍitāḥ", " ".join(ln[0] for ln in r_mbh["lines"]))
        self.assertNotIn("pāṇḍitāḥ", " ".join(ln[0] for ln in r_mbh["lines"]))
        gita = [
            json.loads(l)
            for l in (ROOT / "data" / "normalized" / "gita" / "vu.jsonl").read_text(encoding="utf-8").splitlines()
            if l
        ]
        r_bg = next(x for x in gita if x["uid"] == "BG-VU-02-011")
        self.assertIn("paṇḍitāḥ", " ".join(ln[0] for ln in r_bg["lines"]))

    def test_phase_a_asterisk_uids_and_stats(self):
        sys.path.insert(0, str(ROOT / "site"))
        import build  # noqa: E402
        self.assertIn("VU-13-254-015", build.PHASE_A_UIDS)
        self.assertIn("VU-1-001-007", build.PHASE_A_UIDS)
        self.assertIn("VU-6-050-026.1", build.PHASE_A_UIDS)
        self.assertIn("VU-6-026-011", build.PHASE_A_UIDS)
        self.assertIn("BG-VU-02-011", build.PHASE_A_UIDS)
        self.assertNotIn("BG-VU-02-047", build.PHASE_A_UIDS)
        self.assertNotIn("VU-13-254-001", build.PHASE_A_UIDS)
        self.assertEqual(build.PHASE_A_STATS["total"], 2365)
        self.assertEqual(build.PHASE_A_STATS["verses"], 2310)
        v15 = build.lean_verse(self.by_uid["VU-13-254-015"])
        self.assertTrue(v15["corr_mark"])
        self.assertTrue(v15["corr_split"])
        self.assertEqual(len(v15["corrected"]), 3)
        v7 = build.lean_verse(self.by_uid["VU-1-001-007"])
        self.assertTrue(v7["corr_mark"])
        self.assertTrue(v7["corr_split"])
        self.assertEqual(v7["corrected"], [])
        v1 = build.lean_verse(self.by_uid["VU-13-254-001"])
        self.assertFalse(v1["corr_mark"])
        self.assertFalse(v1["corr_split"])


if __name__ == "__main__":
    unittest.main()
