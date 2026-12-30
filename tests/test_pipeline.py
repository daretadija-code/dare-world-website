#!/usr/bin/env python3
"""
Dare Software — Dare World Radio Website Verification & Accessibility Test Suite
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from fetch_releases import CONFIG_DIR, extract_matched_assets, load_json  # noqa: E402
from render_content import render_release_post  # noqa: E402
from sync_site import build_media_map, find_new_releases, generate_all_pages  # noqa: E402
from wp_oauth_gui import is_localhost_redirect  # noqa: E402
from wp_oauth_helper import build_authorize_url, extract_code_from_input  # noqa: E402


class DareWorldPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.site = load_json(CONFIG_DIR / "site.json")
        cls.projects_cfg = load_json(CONFIG_DIR / "projects.json")
        cls.communities_cfg = load_json(CONFIG_DIR / "communities.json")
        cls.languages_cfg = load_json(CONFIG_DIR / "languages.json")
        cls.media_map = build_media_map(
            {
                "published": {},
                "wp_media": {
                    "dare-world-radio-promo.png": {
                        "id": 101,
                        "url": "https://dareworld0.wordpress.com/wp-content/uploads/promo.png",
                    },
                    "dare-world-radio-windows-screen.png": {
                        "id": 102,
                        "url": "https://dareworld0.wordpress.com/wp-content/uploads/win.png",
                    },
                    "dare-world-radio-android-screen.png": {
                        "id": 103,
                        "url": "https://dareworld0.wordpress.com/wp-content/uploads/android.png",
                    },
                },
            }
        )

        # Mocked realistic v4.7.0 release data across all 3 active platforms
        cls.sample_projects = json.loads(json.dumps(cls.projects_cfg["projects"]))
        cls.sample_projects[0]["has_published_release"] = True

        cls.sample_projects[0]["platforms"][0]["release_status"] = "available"
        cls.sample_projects[0]["platforms"][0]["latest_release"] = {
            "id": 4701,
            "tag_name": "v4.7.0",
            "name": "Dare World Radio 4.7.0 (Windows)",
            "published_at": "2026-12-29T16:30:20Z",
            "html_url": "https://github.com/daretadija-code/dare-world-radio/releases/tag/v4.7.0",
            "body": "## Šta je novo u verziji 4.7.0 (Srpski)\n- Kartica Šta je novo na sve tri platforme.\n## What's New in 4.7.0 (English)\n- Unified What's New tab across all three platforms.\n",
            "assets": [
                {
                    "role": "setup",
                    "label": {"sr": "Windows instalacija (Setup EXE)", "en": "Windows Installer (Setup EXE)"},
                    "name": "Dare.World.Radio.4.7.0.Setup.exe",
                    "url": "https://github.com/daretadija-code/dare-world-radio/releases/download/v4.7.0/Dare.World.Radio.4.7.0.Setup.exe",
                    "size_bytes": 131228139,
                    "size_human": "125.1 MB",
                }
            ],
        }

        cls.sample_projects[0]["platforms"][1]["release_status"] = "available"
        cls.sample_projects[0]["platforms"][1]["latest_release"] = {
            "id": 4702,
            "tag_name": "v4.7.0",
            "name": "Dare World Radio 4.7.0 (Android)",
            "published_at": "2026-12-29T16:29:36Z",
            "html_url": "https://github.com/daretadija-code/dare-world-radio-android/releases/tag/v4.7.0",
            "body": "## Šta je novo u verziji 4.7.0 (Srpski)\n- Android 4.7.0 TalkBack unapređenja.\n## What's New in 4.7.0 (English)\n- Android 4.7.0 TalkBack enhancements.\n",
            "assets": [
                {
                    "role": "apk",
                    "label": {"sr": "Android instalacioni paket (APK)", "en": "Android Installer Package (APK)"},
                    "name": "Dare-World-Radio-4.7.0-Android.apk",
                    "url": "https://github.com/daretadija-code/dare-world-radio-android/releases/download/v4.7.0/Dare-World-Radio-4.7.0-Android.apk",
                    "size_bytes": 31044414,
                    "size_human": "29.6 MB",
                }
            ],
        }

        cls.sample_projects[0]["platforms"][2]["release_status"] = "available"
        cls.sample_projects[0]["platforms"][2]["latest_release"] = {
            "id": 4703,
            "tag_name": "v4.7.0",
            "name": "Dare World Radio Linux 4.7.0",
            "published_at": "2026-12-29T16:23:51Z",
            "html_url": "https://github.com/daretadija-code/dare-world-radio-linux/releases/tag/v4.7.0",
            "body": "## Highlights\n- Orca / AT-SPI2 accessibility improvements.\n",
            "assets": [
                {
                    "role": "deb",
                    "label": {"sr": "Debian / Ubuntu / Linux Mint paket (DEB amd64)", "en": "Debian / Ubuntu / Linux Mint Package (DEB amd64)"},
                    "name": "Dare-World-Radio-Linux-4.7.0-amd64.deb",
                    "url": "https://github.com/daretadija-code/dare-world-radio-linux/releases/download/v4.7.0/Dare-World-Radio-Linux-4.7.0-amd64.deb",
                    "size_bytes": 54994424,
                    "size_human": "52.4 MB",
                }
            ],
        }

    def test_default_publish_mode_is_approval_draft(self) -> None:
        self.assertEqual(self.site["default_publish_mode"], "draft")
        self.assertEqual(self.site["wordpress_site"], "dareworld0.wordpress.com")

    def test_exact_community_urls_preserved(self) -> None:
        expected = {
            "telegram": "https://t.me/+ytDHHPW48pRjMThk",
            "whatsapp": "https://chat.whatsapp.com/FrdnigqhG9f3KFZfP42CTi",
            "facebook": "https://www.facebook.com/share/g/1EkUswK9zD/",
        }
        actual = {c["id"]: c["url"] for c in self.communities_cfg["communities"]}
        self.assertEqual(actual, expected)

    def test_complete_bilingual_pages_generated(self) -> None:
        pages = generate_all_pages(
            self.site,
            self.sample_projects,
            self.communities_cfg,
            self.languages_cfg,
            self.media_map,
            ecosystem_projects=self.projects_cfg.get("ecosystem_projects", []),
        )
        slugs = {p["slug"] for p in pages}
        expected_slugs = {
            "home",
            "preuzimanje",
            "dare-world-radio",
            "pristupacnost",
            "o-projektu",
            "kontakt",
            "jezici",
            "en",
            "en-downloads",
            "en-dare-world-radio",
            "en-accessibility",
            "en-about",
            "en-contact",
            "en-languages",
        }
        self.assertEqual(slugs, expected_slugs)
        for p in pages:
            self.assertGreater(len(p["content"]), 400, f"Page {p['slug']} content is unexpectedly short")

    def test_duplicate_release_protection_for_all_three_platforms(self) -> None:
        empty_state = {"published": {}}
        new_items = find_new_releases(self.sample_projects, empty_state)
        self.assertEqual(len(new_items), 3)

        already_synced = {
            "published": {
                "daretadija-code/dare-world-radio@v4.7.0": {},
                "daretadija-code/dare-world-radio-android@v4.7.0": {},
                "daretadija-code/dare-world-radio-linux@v4.7.0": {},
            }
        }
        self.assertEqual(len(find_new_releases(self.sample_projects, already_synced)), 0)

    def test_asset_pattern_extraction_windows_and_linux(self) -> None:
        win_patterns = self.projects_cfg["projects"][0]["platforms"][0]["asset_patterns"]
        win_assets = [
            {"name": "Dare.World.Radio.4.7.0.Setup.exe", "browser_download_url": "https://example.com/setup.exe", "size": 1024},
            {"name": "Dare.World.Radio.4.7.0.Portable.zip", "browser_download_url": "https://example.com/portable.zip", "size": 2048},
            {"name": "Dare.World.Radio.4.7.0.Update.zip", "browser_download_url": "https://example.com/update.zip", "size": 512},
            {"name": "SHA256SUMS.txt", "browser_download_url": "https://example.com/sha.txt", "size": 256},
            {"name": "catalog.db.gz", "browser_download_url": "https://example.com/catalog.db.gz", "size": 512},
        ]
        self.assertEqual([m["role"] for m in extract_matched_assets(win_assets, win_patterns)], ["setup", "portable", "update", "checksums"])

        linux_patterns = self.projects_cfg["projects"][0]["platforms"][2]["asset_patterns"]
        linux_assets = [
            {"name": "Dare-World-Radio-Linux-4.7.0-amd64.deb", "browser_download_url": "https://example.com/a.deb", "size": 1024},
            {"name": "Dare-World-Radio-Linux-4.7.0-x86_64.AppImage", "browser_download_url": "https://example.com/a.AppImage", "size": 2048},
            {"name": "Dare-World-Radio-Linux-4.7.0-Portable-linux-x64.tar.gz", "browser_download_url": "https://example.com/a.tar.gz", "size": 4096},
            {"name": "SHA256SUMS.txt", "browser_download_url": "https://example.com/sha.txt", "size": 128},
        ]
        self.assertEqual([m["role"] for m in extract_matched_assets(linux_assets, linux_patterns)], ["deb", "appimage", "portable", "checksums"])

    def test_accessibility_gutenberg_and_wordpress_free_safety(self) -> None:
        pages = generate_all_pages(
            self.site,
            self.sample_projects,
            self.communities_cfg,
            self.languages_cfg,
            self.media_map,
            ecosystem_projects=self.projects_cfg.get("ecosystem_projects", []),
        )
        rendered_docs = [(p["slug"], p["content"]) for p in pages]
        for lang in ("sr", "en"):
            for plat in self.sample_projects[0]["platforms"]:
                post = render_release_post(
                    self.site,
                    self.sample_projects[0],
                    plat,
                    plat["latest_release"],
                    self.media_map,
                    lang,
                )
                rendered_docs.append((post["slug"], post["content"]))
                self.assertIn('translate="no">v4.7.0</span>', post["content"])

        for slug, html_doc in rendered_docs:
            lower = html_doc.lower()
            self.assertNotIn("<script", lower, f"Disallowed <script> in {slug}")
            self.assertNotIn("<iframe", lower, f"Disallowed <iframe> in {slug}")
            self.assertNotIn("<form", lower, f"Disallowed <form> in {slug}")
            # Page body must not introduce duplicate <h1> tags (theme renders page title as H1)
            self.assertNotIn("<h1", lower, f"Duplicate <h1> found inside body of {slug}")
            # Valid Gutenberg blocks used
            self.assertIn("<!-- wp:", html_doc, f"Missing Gutenberg block markup in {slug}")
            # Every img must have non-empty alt
            for img_tag in re.findall(r"<img\b[^>]*>", html_doc):
                self.assertRegex(img_tag, r'alt="[^"]+"', f"Missing alt text in {slug}")
            # Every link must have visible accessible text
            for link_inner in re.findall(r"<a\b[^>]*>(.*?)</a>", html_doc, flags=re.DOTALL):
                plain = re.sub(r"<[^>]+>", "", link_inner).strip()
                self.assertTrue(plain, f"Empty anchor text found in {slug}")
            # No skipped heading levels (H2 -> H4 without H3)
            levels = [int(m) for m in re.findall(r"<h([2-6])\b", lower)]
            prev = 1
            for lvl in levels:
                self.assertLessEqual(lvl - prev, 1, f"Skipped heading level H{prev} -> H{lvl} in {slug}")
                prev = lvl

    def test_all_manifest_images_exist_with_bilingual_alt(self) -> None:
        manifest = load_json(ROOT_DIR / "assets" / "images" / "manifest.json")
        for key, meta in manifest["images"].items():
            img_path = ROOT_DIR / meta["file"]
            self.assertTrue(img_path.exists(), f"Missing image file for {key}: {img_path}")
            self.assertTrue(meta["alt"].get("sr"), f"Missing SR alt text for {key}")
            self.assertTrue(meta["alt"].get("en"), f"Missing EN alt text for {key}")

    def test_oauth2_authorize_url_and_code_extraction(self) -> None:
        url = build_authorize_url(
            client_id="12345",
            redirect_uri="https://dareworld0.wordpress.com",
            blog="dareworld0.wordpress.com",
        )
        self.assertTrue(url.startswith("https://public-api.wordpress.com/oauth2/authorize?"))
        self.assertIn("client_id=12345", url)
        self.assertIn("response_type=code", url)
        self.assertIn("redirect_uri=https%3A%2F%2Fdareworld0.wordpress.com", url)
        self.assertEqual(
            extract_code_from_input("https://dareworld0.wordpress.com/?code=abc123XYZ&state=1"),
            "abc123XYZ",
        )
        self.assertEqual(extract_code_from_input("abc123XYZ"), "abc123XYZ")
        self.assertEqual(is_localhost_redirect("http://localhost:8765/callback"), (True, "127.0.0.1", 8765, "/callback"))
        self.assertEqual(is_localhost_redirect("https://github.com/daretadija-code/dare-world-website")[0], False)


if __name__ == "__main__":
    unittest.main()
