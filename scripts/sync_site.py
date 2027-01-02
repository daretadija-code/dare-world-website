#!/usr/bin/env python3
"""
Dare Software — Dare World Radio Website & Release Automation Orchestrator

Modes:
  --dry-run         Fetch real GitHub releases and render all 14 bilingual pages + release posts to build/preview/.
  --test-wp         Verify WordPress.com OAuth2 connection using WP_SITE and WP_ACCESS_TOKEN.
  --sync-media      Upload local assets from assets/images/ to WordPress.com Media Library.
  --sync-pages      Create or update all 14 bilingual WordPress.com pages (status controlled by --page-status).
  --sync-releases   Check GitHub for new stable releases and create SR + EN posts (default: draft / approval mode).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fetch_releases import CONFIG_DIR, ROOT_DIR, fetch_all_projects, load_json
from render_content import (
    render_about_page,
    render_accessibility_page,
    render_contact_page,
    render_downloads_page,
    render_home_page,
    render_languages_page,
    render_project_page,
    render_release_post,
)
from wordpress_client import WordPressClient

STATE_DIR = ROOT_DIR / "state"
STATE_FILE = STATE_DIR / "published_releases.json"
MEDIA_MANIFEST = ROOT_DIR / "assets" / "images" / "manifest.json"
PREVIEW_DIR = ROOT_DIR / "build" / "preview"


def load_state() -> dict[str, Any]:
    if STATE_FILE.exists():
        return load_json(STATE_FILE)
    return {"published": {}, "wp_media": {}}


def save_state(state: dict[str, Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")


def build_media_map(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    manifest = load_json(MEDIA_MANIFEST) if MEDIA_MANIFEST.exists() else {"images": {}}
    wp_media = state.get("wp_media", {})
    combined: dict[str, dict[str, Any]] = {}
    for key, meta in manifest.get("images", {}).items():
        wp_entry = wp_media.get(key, {})
        combined[key] = {
            "local_path": str(ROOT_DIR / meta["file"]),
            "alt": meta.get("alt", {}),
            "title": meta.get("title", key),
            "url": wp_entry.get("url") or meta.get("preview_url", ""),
            "wp_id": wp_entry.get("id"),
        }
    return combined


def generate_all_pages(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    communities_cfg: dict[str, Any],
    languages_cfg: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    ecosystem_projects: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    pages: list[dict[str, str]] = []
    eco = ecosystem_projects or []
    for lang in ("sr", "en"):
        pages.append(render_home_page(site, projects, communities_cfg, media_map, lang))
        pages.append(render_downloads_page(site, projects, lang))
        for proj in projects:
            pages.append(render_project_page(site, proj, media_map, lang))
        pages.append(render_accessibility_page(site, lang))
        pages.append(render_about_page(site, projects, eco, lang))
        pages.append(render_contact_page(site, projects, communities_cfg, lang))
        pages.append(render_languages_page(site, languages_cfg, lang))
    return pages


def find_new_releases(
    projects: list[dict[str, Any]],
    state: dict[str, Any],
) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
    published = state.get("published", {})
    new_items: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    for proj in projects:
        for plat in proj.get("platforms", []):
            if plat.get("release_status") != "available":
                continue
            rel = plat.get("latest_release")
            if not rel:
                continue
            key = f"{plat['repo']}@{rel['tag_name']}"
            if key not in published:
                new_items.append((proj, plat, rel))
    return new_items


def main() -> int:
    parser = argparse.ArgumentParser(description="Dare World Radio — Website & Release Automation")
    parser.add_argument("--dry-run", action="store_true", help="Render all pages and release posts to build/preview/")
    parser.add_argument("--test-wp", action="store_true", help="Test WordPress.com OAuth2 connection")
    parser.add_argument("--sync-media", action="store_true", help="Upload images to WordPress.com Media Library")
    parser.add_argument("--sync-pages", action="store_true", help="Sync core bilingual pages to WordPress.com")
    parser.add_argument("--sync-releases", action="store_true", help="Sync new GitHub releases to WordPress.com")
    parser.add_argument(
        "--publish-mode",
        choices=["draft", "publish"],
        default=os.environ.get("WP_PUBLISH_MODE", "draft"),
        help="WordPress post status: draft (approval mode, default) or publish (automatic mode)",
    )
    parser.add_argument(
        "--page-status",
        choices=["draft", "publish"],
        default="draft",
        help="WordPress page status when running --sync-pages (default: draft)",
    )
    args = parser.parse_args()

    site = load_json(CONFIG_DIR / "site.json")
    projects_cfg = load_json(CONFIG_DIR / "projects.json")
    communities_cfg = load_json(CONFIG_DIR / "communities.json")
    languages_cfg = load_json(CONFIG_DIR / "languages.json")
    state = load_state()

    if args.test_wp:
        wp = WordPressClient(site=os.environ.get("WP_SITE") or site["wordpress_site"])
        info = wp.verify_connection()
        print("WordPress.com connection verified:")
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    projects = fetch_all_projects(projects_cfg)
    ecosystem_projects = projects_cfg.get("ecosystem_projects", [])
    media_map = build_media_map(state)

    if args.dry_run:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        pages = generate_all_pages(
            site,
            projects,
            communities_cfg,
            languages_cfg,
            media_map,
            ecosystem_projects=ecosystem_projects,
        )
        for page in pages:
            page_lang = "en" if page["slug"] == "en" or page["slug"].startswith("en-") else "sr"
            out = PREVIEW_DIR / f"page-{page['slug']}.html"
            out.write_text(
                f'<!DOCTYPE html>\n<html lang="{page_lang}">\n'
                f'<head><meta charset="utf-8"><title>{page["title"]}</title></head>\n'
                f'<body><main><h1>{page["title"]}</h1>\n{page["content"]}\n</main></body></html>\n',
                encoding="utf-8",
            )
        (PREVIEW_DIR / "pages_export.json").write_text(
            json.dumps(pages, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        new_releases = find_new_releases(projects, state)
        for proj, plat, rel in new_releases:
            for lang in ("sr", "en"):
                post = render_release_post(site, proj, plat, rel, media_map, lang)
                out = PREVIEW_DIR / f"post-{post['slug']}.html"
                out.write_text(
                    f'<!DOCTYPE html>\n<html lang="{lang}">\n'
                    f'<head><meta charset="utf-8"><title>{post["title"]}</title></head>\n'
                    f'<body><main><h1>{post["title"]}</h1>\n{post["content"]}\n</main></body></html>\n',
                    encoding="utf-8",
                )
        print(f"Dry-run complete: rendered {len(pages)} pages and {len(new_releases) * 2} release posts to {PREVIEW_DIR}")
        return 0

    wp = WordPressClient(site=os.environ.get("WP_SITE") or site["wordpress_site"])

    if args.sync_media:
        manifest = load_json(MEDIA_MANIFEST)
        state.setdefault("wp_media", {})
        for key, meta in manifest.get("images", {}).items():
            if key in state["wp_media"]:
                print(f"Media already uploaded: {key}")
                continue
            img_path = ROOT_DIR / meta["file"]
            if not img_path.exists():
                print(f"Skipping missing media file: {img_path}")
                continue
            alt_sr = meta.get("alt", {}).get("sr", meta.get("title", key))
            res = wp.upload_media(img_path, alt_text=alt_sr, title=meta.get("title", key))
            state["wp_media"][key] = {"id": res.get("ID"), "url": res.get("URL")}
            print(f"Uploaded media {key} -> ID={res.get('ID')} URL={res.get('URL')}")
        save_state(state)
        media_map = build_media_map(state)

    if args.sync_pages:
        pages = generate_all_pages(
            site,
            projects,
            communities_cfg,
            languages_cfg,
            media_map,
            ecosystem_projects=ecosystem_projects,
        )
        for page in pages:
            res = wp.upsert_page(
                slug=page["slug"],
                title=page["title"],
                content=page["content"],
                status=args.page_status,
            )
            print(f"Synced page [{args.page_status}] {page['slug']} -> ID={res.get('ID')} URL={res.get('URL')}")

    if args.sync_releases:
        new_releases = find_new_releases(projects, state)
        if not new_releases:
            print("No new stable releases found.")
            return 0

        for proj, plat, rel in new_releases:
            key = f"{plat['repo']}@{rel['tag_name']}"
            created_posts: dict[str, Any] = {}
            for lang in ("sr", "en"):
                post = render_release_post(site, proj, plat, rel, media_map, lang)
                feat_id = media_map.get(post["featured_image_key"], {}).get("wp_id")
                res = wp.create_post(
                    slug=post["slug"],
                    title=post["title"],
                    content=post["content"],
                    categories=post["categories"],
                    tags=post["tags"],
                    status=args.publish_mode,
                    featured_image_id=feat_id,
                )
                created_posts[lang] = {
                    "id": res.get("ID"),
                    "url": res.get("URL"),
                    "status": args.publish_mode,
                }
                print(f"Created {lang.upper()} release post [{args.publish_mode}] {post['slug']} -> ID={res.get('ID')}")

            state.setdefault("published", {})[key] = {
                "project": proj["id"],
                "platform": plat["id"],
                "tag": rel["tag_name"],
                "published_at": rel.get("published_at"),
                "synced_at": datetime.now(timezone.utc).isoformat(),
                "posts": created_posts,
            }
        save_state(state)

    return 0


if __name__ == "__main__":
    sys.exit(main())
