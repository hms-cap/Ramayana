import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANDROID = ROOT / "android"
SITE = ROOT / "site"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


class TwaConfigTests(unittest.TestCase):
    def test_assetlinks_schema_and_package_match(self):
        path = SITE / ".well-known" / "assetlinks.json"
        self.assertTrue(path.exists(), "site/.well-known/assetlinks.json is missing")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, list)
        self.assertGreaterEqual(len(data), 1)
        entry = data[0]
        self.assertIn("delegate_permission/common.handle_all_urls", entry["relation"])
        target = entry["target"]
        self.assertEqual(target["namespace"], "android_app")
        pkg = target["package_name"]
        self.assertRegex(pkg, r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
        self.assertIsInstance(target["sha256_cert_fingerprints"], list)
        for fp in target["sha256_cert_fingerprints"]:
            self.assertRegex(fp, r"^([0-9A-F]{2}:){31}[0-9A-F]{2}$")

        twa = json.loads((ANDROID / "twa-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(twa["packageId"], pkg)

        gradle = (ANDROID / "app" / "build.gradle").read_text(encoding="utf-8")
        self.assertIn(f"applicationId  : '{pkg}'", gradle)

    def test_host_matches_site_constant(self):
        build_py = (SITE / "build.py").read_text(encoding="utf-8")
        m = re.search(r'^SITE\s*=\s*"([^"]+)"', build_py, re.M)
        self.assertIsNotNone(m)
        site_host = m.group(1)

        twa = json.loads((ANDROID / "twa-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(twa["host"], site_host)

        gradle = (ANDROID / "app" / "build.gradle").read_text(encoding="utf-8")
        self.assertIn(f"hostName       : '{site_host}'", gradle)
        self.assertIn(f"launchUrl      : 'https://{site_host}/'", gradle)

    def test_android_manifest_and_shortcuts_valid_xml(self):
        manifest_path = ANDROID / "app" / "src" / "main" / "AndroidManifest.xml"
        root = ET.parse(manifest_path).getroot()
        app = root.find("application")
        self.assertIsNotNone(app)

        activities = {a.attrib.get(f"{ANDROID_NS}name"): a for a in app.findall("activity")}
        self.assertIn("com.google.androidbrowserhelper.trusted.LauncherActivity", activities)
        launcher = activities["com.google.androidbrowserhelper.trusted.LauncherActivity"]
        self.assertEqual(launcher.attrib.get(f"{ANDROID_NS}exported"), "true")

        auto_verify = [
            f for f in launcher.findall("intent-filter")
            if f.attrib.get(f"{ANDROID_NS}autoVerify") == "true"
        ]
        self.assertEqual(len(auto_verify), 1, "Expected one autoVerify App Links intent-filter")

        twa = json.loads((ANDROID / "twa-manifest.json").read_text(encoding="utf-8"))
        shortcuts_path = ANDROID / "app" / "src" / "main" / "res" / "xml" / "shortcuts.xml"
        sroot = ET.parse(shortcuts_path).getroot()
        shortcuts = sroot.findall("shortcut")
        self.assertEqual(len(shortcuts), 4)
        for sc in shortcuts:
            intent = sc.find("intent")
            self.assertIsNotNone(intent)
            self.assertEqual(intent.attrib.get(f"{ANDROID_NS}targetPackage"), twa["packageId"])
            self.assertTrue(
                intent.attrib.get(f"{ANDROID_NS}data", "").startswith(f"https://{twa['host']}/")
            )

    def test_web_manifest_and_vercel_headers_intact(self):
        mf = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(mf["display"], "standalone")
        self.assertEqual(mf["start_url"], "./")
        self.assertEqual(mf["scope"], "./")
        self.assertGreaterEqual(len(mf["icons"]), 3)
        self.assertGreaterEqual(len(mf.get("shortcuts", [])), 4)

        vc = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertEqual(vc["outputDirectory"], "dist")
        self.assertTrue(vc["trailingSlash"])
        hdr_sources = [h["source"] for h in vc.get("headers", [])]
        self.assertIn("/.well-known/assetlinks.json", hdr_sources)

    def test_android_icons_exist(self):
        res = ANDROID / "app" / "src" / "main" / "res"
        for dpi in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
            self.assertTrue((res / f"mipmap-{dpi}" / "ic_launcher.png").exists())
            self.assertTrue((res / f"mipmap-{dpi}" / "ic_launcher_round.png").exists())
            self.assertTrue((res / f"mipmap-{dpi}" / "ic_launcher_foreground.png").exists())
            self.assertTrue((res / f"drawable-{dpi}" / "splash.png").exists())

    def test_privacy_template_exists(self):
        p = SITE / "templates" / "privacy.html"
        self.assertTrue(p.exists())
        text = p.read_text(encoding="utf-8")
        self.assertIn("Privacy Policy", text)
        self.assertIn("io.github.hmscap.itihasa", text)


if __name__ == "__main__":
    unittest.main()
