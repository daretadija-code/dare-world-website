#!/usr/bin/env python3
"""
Dare World — Automated Verification & Accessibility Test Suite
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
from render_content import (  # noqa: E402
    render_applications_page,
    render_community_page,
    render_contact_page,
    render_home_page,
    render_languages_page,
    render_project_page,
    render_release_post,
)
from sync_site import build_media_map, find_new_releases  # noqa: E402
from wp_oauth_helper import build_authorize_url, extract_code_from_input  # noqa: E402
from wp_oauth_gui import is_localhost_redirect  # noqa: E402


class DareWorldPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.site = load_json(CONFIG_DIR / "site.json")
        cls.projects_cfg = load_json(CONFIG_DIR / "projects.json")
        cls.communities_cfg = load_json(CONFIG_DIR / "communities.json")
        cls.languages_cfg = load_json(CONFIG_DIR / "languages.json")
        cls.media_map = build_media_map({"published": {}, "wp_media": {}})

        # Mocked realistic release data for offline unit testing
        cls.sample_projects = json.loads(json.dumps(cls.projects_cfg["projects"]))
        cls.sample_projects[0]["has_published_release"] = True
        cls.sample_projects[0]["platforms"][0]["release_status"] = "available"
        cls.sample_projects[0]["platforms"][0]["latest_release"] = {
            "id": 1001,
            "tag_name": "v3.8.7",
            "name": "Dare World Radio 3.8.7 (Windows x64)",
            "published_at": "2026-12-20T02:17:26Z",
            "html_url": "https://github.com/daretadija-code/dare-world-radio/releases/tag/v3.8.7",
            "body": "## Šta je novo (Srpski)\n- Nova stanica Radio 012\n## What's New (English)\n- Added Radio 012\n",
            "assets": [
                {
                    "role": "setup",
                    "label": {"sr": "Windows instalacija (Setup EXE)", "en": "Windows Installer (Setup EXE)"},
                    "name": "Dare.World.Radio.3.8.7.Setup.exe",
                    "url": "https://github.com/daretadija-code/dare-world-radio/releases/download/v3.8.7/Dare.World.Radio.3.8.7.Setup.exe",
                    "size_bytes": 182070940,
                    "size_human": "173.6 MB",
                }
            ],
        }
        cls.sample_projects[0]["platforms"][1]["release_status"] = "available"
        cls.sample_projects[0]["platforms"][1]["latest_release"] = {
            "id": 1002,
            "tag_name": "v3.8.7",
            "name": "Dare World Radio 3.8.7 (Android)",
            "published_at": "2026-12-20T01:28:04Z",
            "html_url": "https://github.com/daretadija-code/dare-world-radio-android/releases/tag/v3.8.7",
            "body": "## Šta je novo u verziji 3.8.7 (Srpski)\n- Poboljšanja\n## What's New in 3.8.7 (English)\n- Improvements\n",
            "assets": [
                {
                    "role": "apk",
                    "label": {"sr": "Android instalacioni paket (APK)", "en": "Android Package (APK)"},
                    "name": "Dare-World-Radio-3.8.7-Android.apk",
                    "url": "https://github.com/daretadija-code/dare-world-radio-android/releases/download/v3.8.7/Dare-World-Radio-3.8.7-Android.apk",
                    "size_bytes": 24003710,
                    "size_human": "22.9 MB",
                }
            ],
        }

    def test_default_publish_mode_is_approval_draft(self) -> None:
        self.assertEqual(self.site["default_publish_mode"], "draft")

    def test_exact_community_urls_preserved(self) -> None:
        expected = {
            "telegram": "https://t.me/+ytDHHPW48pRjMThk",
            "whatsapp": "https://chat.whatsapp.com/FrdnigqhG9f3KFZfP42CTi",
            "facebook": "https://www.facebook.com/share/g/1EkUswK9zD/",
        }
        actual = {c["id"]: c["url"] for c in self.communities_cfg["communities"]}
        self.assertEqual(actual, expected)

    def test_multilingual_50_plus_languages(self) -> None:
        self.assertGreaterEqual(len(self.languages_cfg["additional_languages"]), 50)
        for lang in ("sr", "en"):
            page = render_languages_page(self.site, self.languages_cfg, lang)
            self.assertIn("translate.google.com/translate", page["content"])
            self.assertNotIn("<script", page["content"].lower())

    def test_duplicate_release_protection(self) -> None:
        empty_state = {"published": {}}
        new_items = find_new_releases(self.sample_projects, empty_state)
        self.assertEqual(len(new_items), 2)

        already_synced = {
            "published": {
                "daretadija-code/dare-world-radio@v3.8.7": {},
                "daretadija-code/dare-world-radio-android@v3.8.7": {},
            }
        }
        self.assertEqual(len(find_new_releases(self.sample_projects, already_synced)), 0)

    def test_asset_pattern_extraction(self) -> None:
        patterns = self.projects_cfg["projects"][0]["platforms"][0]["asset_patterns"]
        raw_assets = [
            {"name": "Dare.World.Radio.3.8.7.Setup.exe", "browser_download_url": "https://example.com/setup.exe", "size": 1024},
            {"name": "Dare.World.Radio.3.8.7.Portable.zip", "browser_download_url": "https://example.com/portable.zip", "size": 2048},
            {"name": "catalog.db.gz", "browser_download_url": "https://example.com/catalog.db.gz", "size": 512},
        ]
        matched = extract_matched_assets(raw_assets, patterns)
        roles = [m["role"] for m in matched]
        self.assertEqual(roles, ["setup", "portable"])

    def test_accessibility_and_wordpress_free_safety(self) -> None:
        rendered_docs = []
        for lang in ("sr", "en"):
            rendered_docs.append(render_home_page(self.site, self.sample_projects, self.communities_cfg, self.media_map, lang)["content"])
            rendered_docs.append(render_applications_page(self.site, self.sample_projects, lang)["content"])
            rendered_docs.append(render_community_page(self.site, self.communities_cfg, lang)["content"])
            rendered_docs.append(render_contact_page(self.site, self.sample_projects, self.communities_cfg, lang)["content"])
            rendered_docs.append(render_languages_page(self.site, self.languages_cfg, lang)["content"])
            for proj in self.sample_projects:
                rendered_docs.append(render_project_page(self.site, proj, self.media_map, lang)["content"])

            post = render_release_post(
                self.site,
                self.sample_projects[0],
                self.sample_projects[0]["platforms"][0],
                self.sample_projects[0]["platforms"][0]["latest_release"],
                self.media_map,
                lang,
            )
            rendered_docs.append(post["content"])
            self.assertIn('translate="no">v3.8.7</span>', post["content"])

        for html_doc in rendered_docs:
            lower = html_doc.lower()
            self.assertNotIn("<script", lower)
            self.assertNotIn("<iframe", lower)
            self.assertNotIn("<form", lower)
            # Every img tag must have a non-empty alt attribute
            for img_tag in re.findall(r"<img\b[^>]*>", html_doc):
                self.assertRegex(img_tag, r'alt="[^"]+"')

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
            redirect_uri="https://dareworld.wordpress.com",
            blog="dareworld.wordpress.com",
        )
        self.assertTrue(url.startswith("https://public-api.wordpress.com/oauth2/authorize?"))
        self.assertIn("client_id=12345", url)
        self.assertIn("response_type=code", url)
        self.assertIn("redirect_uri=https%3A%2F%2Fdareworld.wordpress.com", url)
        self.assertEqual(
            extract_code_from_input("https://dareworld.wordpress.com/?code=abc123XYZ&state=1"),
            "abc123XYZ",
        )
        self.assertEqual(extract_code_from_input("abc123XYZ"), "abc123XYZ")
        self.assertEqual(is_localhost_redirect("http://localhost:8765/callback"), (True, "127.0.0.1", 8765, "/callback"))
        self.assertEqual(is_localhost_redirect("https://github.com/daretadija-code/dare-world-website")[0], False)


if __name__ == "__main__":
    unittest.main()
