import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATLAS_DATA = ROOT / "data" / "atlas" / "sugriva.json"


class SugrivaAtlasData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ATLAS_DATA.read_text(encoding="utf-8"))
        cls.places = cls.data["places"]
        cls.place_ids = {p["id"] for p in cls.places}
        cls.hist = cls.data["hist"]
        cls.maps = cls.data["ancient_maps"]
        cls.callouts = cls.data["callouts"]

    def test_counts_and_unique_ids(self):
        self.assertEqual(len(self.places), 52)
        self.assertEqual(len(self.place_ids), 52)
        self.assertEqual(set(self.hist.keys()), self.place_ids)
        self.assertEqual(len(self.maps), 6)
        self.assertGreaterEqual(len(self.callouts), 20)

    def test_quarters_and_coordinates(self):
        by_q = {}
        for p in self.places:
            by_q[p["q"]] = by_q.get(p["q"], 0) + 1
            self.assertGreaterEqual(p["x"], 0)
            self.assertLessEqual(p["x"], 1160)
            self.assertGreaterEqual(p["y"], 0)
            self.assertLessEqual(p["y"], 940)
            self.assertTrue(p["vs"], f"{p['id']} has no verses")
            self.assertTrue(p["se"] and p["sk"] and p["md"], f"{p['id']} missing bilingual/modern summary")
        self.assertEqual(by_q, {"center": 1, "east": 13, "south": 14, "west": 12, "north": 12})

    def test_all_ramayana_verses_exist_in_vu(self):
        vu_k4 = set()
        with open(ROOT / "data/normalized/vu.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["k"] == 4:
                    vu_k4.add((r["s"], r["v"]))
        for p in self.places:
            for v in p["vs"]:
                self.assertIn((v["s"], v["v"]), vu_k4, f"Missing VR 4.{v['s']}.{v['v']} in {p['id']}")
                self.assertTrue(v["i"] and v["tk"] and v["te"], f"Incomplete verse {v['r']} in {p['id']}")

    def test_all_mbh_parallels_exist_in_ce(self):
        mbh_ce = set()
        with open(ROOT / "data/normalized/mbh/ce.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                mbh_ce.add((r["k"], r["s"], r["v"]))
        checked = 0
        for pid, h in self.hist.items():
            self.assertIn(h["kind"], ("hist", "cosmo"))
            self.assertTrue(h["refs"], f"{pid} has no historical refs")
            for ref in h["refs"]:
                m = ref.get("mbh")
                if m:
                    checked += 1
                    self.assertIn((m["k"], m["s"], m["v"]), mbh_ce, f"Missing MBH CE {m} in {pid}")
        self.assertGreaterEqual(checked, 20)

    def test_ancient_maps_and_callouts_reference_valid_places(self):
        map_ids = {m["id"] for m in self.maps}
        for m in self.maps:
            self.assertTrue(m["ids"])
            for pid in m["ids"]:
                self.assertIn(pid, self.place_ids, f"Invalid place {pid} in map {m['id']}")
            for ch in m["chips"]:
                self.assertIn(ch["id"], self.place_ids, f"Invalid chip {ch} in map {m['id']}")
        for pid, h in self.hist.items():
            for mid in h.get("maps", []):
                self.assertIn(mid, map_ids, f"Invalid map {mid} in hist[{pid}]")
        for c in self.callouts:
            self.assertIn(c["id"], self.place_ids, f"Invalid callout {c['id']}")

    def test_ancient_map_nodes_are_browsable_and_valid(self):
        mbh_ce = set()
        with open(ROOT / "data/normalized/mbh/ce.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                mbh_ce.add((r["k"], r["s"], r["v"]))
        total_nodes = 0
        for m in self.maps:
            self.assertTrue(m.get("short") and m.get("topology") and m.get("compare_note"), m["id"])
            nodes = m.get("nodes", [])
            self.assertGreaterEqual(len(nodes), 10, f"{m['id']} has too few browsable nodes")
            seen = set()
            for n in nodes:
                total_nodes += 1
                self.assertNotIn(n["id"], seen, n["id"])
                seen.add(n["id"])
                self.assertGreaterEqual(n["x"], 0)
                self.assertLessEqual(n["x"], 1160)
                self.assertGreaterEqual(n["y"], 0)
                self.assertLessEqual(n["y"], 940)
                self.assertTrue(n["name"] and n["desc"] and n["cmp"] and n["ref"], n["id"])
                self.assertTrue(n["sugriva_ids"], f"{n['id']} missing sugriva_ids")
                for sid in n["sugriva_ids"]:
                    self.assertIn(sid, self.place_ids, f"Invalid sugriva_id {sid} in {n['id']}")
                if "mbh" in n:
                    mb = n["mbh"]
                    self.assertIn((mb["k"], mb["s"], mb["v"]), mbh_ce, f"Missing MBH CE {mb} in {n['id']}")
        self.assertGreaterEqual(total_nodes, 75)


if __name__ == "__main__":
    unittest.main()
