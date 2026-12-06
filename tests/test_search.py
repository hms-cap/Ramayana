"""Tests for search indexing, speaker normalization, sharded inverted indices, and Python<->JS parity.

Run: python3 -m unittest tests/test_search.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "etl"))
import search_index as si  # noqa: E402
from translit import iast_to_slp1  # noqa: E402


class SearchIndexNormalization(unittest.TestCase):
    def test_en_tokens_and_stemming(self):
        toks = si.en_tokens("Arjuna's chariots and arrows; detachment, forgiveness, and Kṛṣṇa's teachings.")
        self.assertIn("arjuna", toks)
        self.assertIn("chariot", toks)
        self.assertIn("arrow", toks)
        self.assertIn("detach", toks)
        self.assertIn("forgive", toks)
        self.assertIn("krishna", toks)
        self.assertIn("teach", toks)
        self.assertNotIn("and", toks)

    def test_kn_tokens_and_stemming(self):
        toks = si.kn_tokens("ಧರ್ಮಕ್ಷೇತ್ರದಲ್ಲಿ ರಥವನ್ನು ಏರಿ ಕೃಷ್ಣನು ಅರ್ಜುನನಿಗೆ ವೈರಾಗ್ಯವನ್ನು ಬೋಧಿಸಿದನು.")
        self.assertIn("ರಥ", toks)
        self.assertIn("ಕೃಷ್ಣ", toks)
        self.assertIn("ಅರ್ಜುನ", toks)
        self.assertIn("ವೈರಾಗ್ಯ", toks)
        self.assertTrue(any(t.startswith("ಧರ್ಮ") for t in toks))

    def test_sa_tokens_anvaya_and_lemmas(self):
        anv_slp1 = iast_to_slp1("karmaṇi eva te adhikāraḥ asti")
        toks = si.sa_tokens(anv_slp1, ["gam", "kf", "dA"])
        self.assertIn("karmani", toks)
        self.assertIn("eva", toks)
        self.assertIn("adikara", toks)
        self.assertIn("gam", toks)
        self.assertIn("kri", toks)
        self.assertIn("da", toks)

    def test_speaker_normalization(self):
        self.assertEqual(si.normalize_speaker("śrībhagavānuvāca"), "Śrībhagavān")
        self.assertEqual(si.normalize_speaker("śrībhagavanuvāca"), "Śrībhagavān")
        self.assertEqual(si.normalize_speaker("vaiśaṃpāyana uvāca"), "Vaiśaṃpāyana")
        self.assertEqual(si.normalize_speaker("vaiśampāyana uvāca"), "Vaiśaṃpāyana")
        self.assertEqual(si.normalize_speaker("umovāca"), "Umā")
        self.assertEqual(si.normalize_speaker("brahmovāca"), "Brahmā")
        self.assertEqual(si.normalize_speaker("draupadyuvāca"), "Draupadī")
        self.assertEqual(si.normalize_speaker("gāndhāryuvāca"), "Gāndhārī")
        self.assertEqual(si.normalize_speaker("upamanyuruvāca"), "Upamanyu")
        self.assertEqual(si.normalize_speaker("sautiruvāca"), "Sauti")
        self.assertEqual(si.normalize_speaker("sañcaya uvāca"), "Sañjaya")
        self.assertEqual(si.normalize_speaker("arjuna uvāca"), "Arjuna")
        self.assertEqual(si.normalize_speaker("bhīṣma uvāca"), "Bhīṣma")

    def test_builder_writes_compact_rows_meta_and_shards(self):
        b = si.SearchIndexBuilder("gita", "vu")
        b.add_verse(
            1, 2, 47,
            iast_to_slp1("karmaṇy evādhikāras te mā phaleṣu kadācana"),
            "Anuṣṭubh",
            "śrībhagavānuvāca",
            {
                "a": iast_to_slp1("te adhikāraḥ karmaṇi eva asti phaleṣu kadācana mā"),
                "kn": "ನಿನಗೆ ಕರ್ಮದಲ್ಲಿಯೇ ಅಧಿಕಾರವಿದೆ, ಫಲಗಳಲ್ಲಿ ಎಂದಿಗೂ ಇಲ್ಲ.",
                "en": "Your right is to action alone, never to its fruits.",
            },
            None,
            ("karman", "aDikAra", "Pala"),
        )
        b.add_verse(
            1, 2, 48,
            iast_to_slp1("yogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanaṃjaya"),
            "Upajāti",
            "",
            {
                "a": iast_to_slp1("dhanañjaya! saṅgam tyaktvā yogasthaḥ karmāṇi kuru"),
                "kn": "ಅರ್ಜುನನೇ! ಆಸಕ್ತಿಯನ್ನು ತ್ಯಜಿಸಿ ಯೋಗದಲ್ಲಿ ನಿಂತು ಕರ್ಮಗಳನ್ನು ಮಾಡು.",
                "en": "Steadfast in yoga, perform actions abandoning attachment, O Arjuna.",
            },
            None,
            ("tyaj", "kf"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            b.write(d)
            rows = json.loads((d / "search-vu.json").read_text(encoding="utf-8"))
            meta = json.loads((d / "search-vu-meta.json").read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 2)
            # Speaker propagates from 2.47 to 2.48 within chapter 2
            self.assertEqual(meta["meters"][0], "Anuṣṭubh")
            self.assertIn("Śrībhagavān", meta["speakers"])
            self.assertEqual(meta["speakers"][rows[0][5]], "Śrībhagavān")
            self.assertEqual(meta["speakers"][rows[1][5]], "Śrībhagavān")
            self.assertEqual(meta["meters"][rows[1][4]], "Upajāti")
            # Shards written and contain expected terms
            en0 = json.loads((d / "idx" / "vu" / "en-0.json").read_text(encoding="utf-8"))
            kn0 = json.loads((d / "idx" / "vu" / "kn-0.json").read_text(encoding="utf-8"))
            sa0 = json.loads((d / "idx" / "vu" / "sa-0.json").read_text(encoding="utf-8"))
            self.assertIn("fruit", en0)
            self.assertEqual(en0["fruit"], [0])
            self.assertIn("attach", en0)
            self.assertEqual(en0["attach"], [1])
            self.assertIn("ಅರ್ಜುನ", kn0)
            self.assertIn("eva", sa0)
            self.assertIn("tyaj", sa0)
            self.assertIn("kri", sa0)


class SearchUtilJsParity(unittest.TestCase):
    """site/static/search-util.js must match etl/search_index.py verbatim."""

    def test_js_parity(self):
        en_samples = [
            "Dhṛtarāṣṭra asked: assembled on Kurukṣetra, eager for battle, what did my sons do?",
            "Steadfast in yoga, abandoning attachment, forgiveness, chariots, arrows, duties, happiness.",
            "Rāma killed the golden deer Mārīca with a single blazing arrow in the forest.",
            "the and of to in a is",
        ]
        kn_samples = [
            "ಧೃತರಾಷ್ಟ್ರನು ಕೇಳಿದನು: ಧರ್ಮಕ್ಷೇತ್ರವಾದ ಕುರುಕ್ಷೇತ್ರದಲ್ಲಿ ಯುದ್ಧಮಾಡಲು ಒಟ್ಟುಗೂಡಿದ ನನ್ನ ಮಕ್ಕಳೂ ಪಾಂಡವರೂ ಏನು ಮಾಡಿದರು?",
            "ರಥದಲ್ಲಿ ಕುಳಿತು ಬಾಣಗಳಿಂದ ವೈರಾಗ್ಯವನ್ನು ಅರ್ಜುನನಿಗೆ ಕೃಷ್ಣನು ಬೋಧಿಸಿದನು.",
            "ರಾಮನು ಚಿನ್ನದ ಜಿಂಕೆಯನ್ನು ಬಾಣದಿಂದ ಹೊಡೆದನು.",
        ]
        hash_samples = ["detach", "fruit", "dharma", "ಧರ್ಮ", "ರಥ", "ಕೃಷ್ಣ", "gam", "eva", "kri", "ವೈರಾಗ್ಯ"]

        py = {
            "en": [si.en_tokens(s) for s in en_samples],
            "kn": [si.kn_tokens(s) for s in kn_samples],
            "fnv": [si.fnv1a(s) for s in hash_samples],
            "b_en": [si.bucket_for(s, "en", 48) for s in hash_samples],
            "b_kn": [si.bucket_for(s, "kn", 48) for s in hash_samples],
            "b_sa": [si.bucket_for(s, "sa", 16) for s in hash_samples],
            "deltas": si.encode_deltas([0, 3, 10, 11, 500]),
        }

        js = r"""
const fs = require('fs');
require(process.argv[1]);
const U = globalThis.SearchUtil;
const inp = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = {
  en: inp.en.map(U.enTokens),
  kn: inp.kn.map(U.knTokens),
  fnv: inp.hash.map(U.fnv1a),
  b_en: inp.hash.map(s => U.bucketFor(s, 'en', 48)),
  b_kn: inp.hash.map(s => U.bucketFor(s, 'kn', 48)),
  b_sa: inp.hash.map(s => U.bucketFor(s, 'sa', 16)),
  decoded: U.decodeDeltas(inp.deltas),
  inter: U.intersectSorted([[1, 3, 5, 8, 12], [2, 3, 8, 9], [3, 8, 15]]),
  union: U.unionSorted([[5, 10], [1, 5, 8], [2, 8]])
};
process.stdout.write(JSON.stringify(out));
"""
        try:
            res = subprocess.run(
                ["node", "-e", js, str(ROOT / "site" / "static" / "search-util.js")],
                input=json.dumps({"en": en_samples, "kn": kn_samples, "hash": hash_samples, "deltas": py["deltas"]}),
                capture_output=True, text=True, check=True,
            )
        except FileNotFoundError:
            self.skipTest("node not installed")
        got = json.loads(res.stdout)
        self.assertEqual(got["en"], py["en"])
        self.assertEqual(got["kn"], py["kn"])
        self.assertEqual(got["fnv"], py["fnv"])
        self.assertEqual(got["b_en"], py["b_en"])
        self.assertEqual(got["b_kn"], py["b_kn"])
        self.assertEqual(got["b_sa"], py["b_sa"])
        self.assertEqual(got["decoded"], [0, 3, 10, 11, 500])
        self.assertEqual(got["inter"], [3, 8])
        self.assertEqual(got["union"], [1, 2, 5, 8, 10])


if __name__ == "__main__":
    unittest.main()
