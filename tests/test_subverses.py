import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
sys.path.insert(0, str(ROOT / "site"))

import build  # noqa: E402
import fix_vu_clumped as fvc  # noqa: E402


class TestMbhSubVerses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vu = [
            json.loads(l)
            for l in (ROOT / "data" / "normalized" / "mbh" / "vu.jsonl").read_text(encoding="utf-8").splitlines()
            if l
        ]
        cls.by_uid = {r["uid"]: r for r in cls.vu}

    def test_no_remaining_sarit_clumping_markers(self):
        bad = []
        for r in self.vu:
            all_lines = list(r["lines"])
            for sb in r.get("sub", ()):
                all_lines.extend(sb["lines"])
            t = " | ".join(" ".join(ln) for ln in all_lines)
            if re.search(r"(?:^|\s)-\s*-\s*(?:[abc]|ab|ḷ)\b|(?:^|\s)-\s*a[abcḷ]\b|(?<!-)-\s*-\s*a(?=[a-zāīūṛṝḷēōṃḥṅñṭḍṇśṣ])", t):
                bad.append(r["uid"])
            if "*etacchlokasya" in t or "*iti śrīmanmahābhārate" in t:
                bad.append(r["uid"])
        self.assertEqual(bad, [], f"Leftover SARIT markers in: {bad[:10]}")

    def test_giant_passages_cleanly_split(self):
        r132 = self.by_uid["VU-1-064-132"]
        self.assertEqual(len(r132["lines"]), 2)
        self.assertEqual(r132["meter"], "Anuṣṭubh")
        self.assertEqual(len(r132["sub"]), 86)
        self.assertTrue(all(sb["meter"] == "Anuṣṭubh" for sb in r132["sub"]))
        self.assertEqual(r132["sub"][16]["spk"][0]["t"], "vaiśaṃpāyana uvāca")
        self.assertEqual(r132["sub"][82]["spk"][0]["t"], "satyavatyuvāca")

        r8 = self.by_uid["VU-8-090-015"]
        self.assertEqual(len(r8["lines"]), 2)
        self.assertEqual(r8["meter"], "Upajāti")
        self.assertEqual(len(r8["sub"]), 24)
        self.assertEqual(r8["sub"][0]["spk"][0]["t"], "sañjaya uvāca")

        r13 = self.by_uid["VU-13-173-108"]
        self.assertEqual(len(r13["lines"]), 2)
        self.assertEqual(r13["meter"], "Anuṣṭubh")
        self.assertEqual(len(r13["sub"]), 25)

        r9 = self.by_uid["VU-9-056-002"]
        self.assertEqual(len(r9["lines"]), 2)
        self.assertEqual(r9["meter"], "Anuṣṭubh")
        self.assertEqual(len(r9["sub"]), 5)

    def test_sub_structure_and_lean_verse_output(self):
        total_subs = 0
        for r in self.vu:
            subs = r.get("sub")
            if not subs:
                continue
            self.assertEqual([sb["n"] for sb in subs], list(range(1, len(subs) + 1)), r["uid"])
            for sb in subs:
                self.assertTrue(sb["lines"] and all(ln and all(p.strip() for p in ln) for ln in sb["lines"]), r["uid"])
            total_subs += len(subs)
        self.assertEqual(total_subs, 174)

        lv = build.lean_verse(self.by_uid["VU-1-064-132"])
        self.assertEqual(lv["ref"], "1.64.132")
        self.assertEqual(len(lv["sub"]), 86)
        self.assertEqual(lv["sub"][0]["ref"], "1.64.132.1")
        self.assertEqual(lv["sub"][0]["v"], "132.1")
        self.assertEqual(lv["sub"][-1]["ref"], "1.64.132.86")
        self.assertIn("೧.೬೪.೧೩೨.೧–೮೬", str(lv["sub_range_sx"]))

    def test_fix_vu_clumped_is_idempotent(self):
        changed = [r["uid"] for r in self.vu if fvc.process_record(r)[1]]
        self.assertEqual(changed, [])


if __name__ == "__main__":
    unittest.main()
