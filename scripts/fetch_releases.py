#!/usr/bin/env python3
"""
Dare World — GitHub Releases Fetcher
Reads public GitHub Releases for all configured Dare World repositories.
Strictly ignores drafts and prereleases by default and never invents data.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
GITHUB_API_BASE = "https://api.github.com"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def github_get(url: str, token: str | None = None) -> tuple[int, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "DareWorldWebsiteAutomation/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status, data
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return 404, None
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API HTTP {exc.code} for {url}: {body}") from exc


def format_size(size_bytes: int) -> str:
    if size_bytes <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB"]
    size = float(size_bytes)
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{size_bytes} B"


def extract_matched_assets(
    release_assets: list[dict[str, Any]],
    asset_patterns: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for pattern_cfg in asset_patterns:
        regex = re.compile(pattern_cfg["regex"])
        for asset in release_assets:
            name = asset.get("name", "")
            url = asset.get("browser_download_url", "")
            if not name or not url or url in seen_urls:
                continue
            if regex.search(name):
                seen_urls.add(url)
                matched.append(
                    {
                        "role": pattern_cfg["role"],
                        "label": pattern_cfg["label"],
                        "name": name,
                        "url": url,
                        "size_bytes": int(asset.get("size", 0)),
                        "size_human": format_size(int(asset.get("size", 0))),
                    }
                )
    return matched


def fetch_latest_stable_release(
    repo: str,
    asset_patterns: list[dict[str, Any]],
    token: str | None = None,
    allow_prerelease: bool = False,
) -> dict[str, Any]:
    """
    Returns a structured status dict for a repository:
      - status: "available" | "no_releases" | "repo_not_found"
      - release: dict | None
    """
    url = f"{GITHUB_API_BASE}/repos/{repo}/releases?per_page=15"
    status_code, data = github_get(url, token=token)
    if status_code == 404:
        return {"repo": repo, "status": "repo_not_found", "release": None}

    if not isinstance(data, list) or not data:
        return {"repo": repo, "status": "no_releases", "release": None}

    stable_releases = [
        rel
        for rel in data
        if not rel.get("draft", False)
        and (allow_prerelease or not rel.get("prerelease", False))
    ]
    if not stable_releases:
        return {"repo": repo, "status": "no_releases", "release": None}

    latest = stable_releases[0]
    assets = extract_matched_assets(latest.get("assets", []), asset_patterns)

    return {
        "repo": repo,
        "status": "available",
        "release": {
            "id": latest.get("id"),
            "tag_name": latest.get("tag_name", ""),
            "name": latest.get("name") or latest.get("tag_name", ""),
            "published_at": latest.get("published_at", ""),
            "html_url": latest.get("html_url", ""),
            "body": latest.get("body") or "",
            "assets": assets,
        },
    }


def fetch_all_projects(
    projects_config: dict[str, Any] | None = None,
    token: str | None = None,
    allow_prerelease: bool = False,
) -> list[dict[str, Any]]:
    if projects_config is None:
        projects_config = load_json(CONFIG_DIR / "projects.json")
    if token is None:
        token = os.environ.get("GITHUB_TOKEN") or None

    results: list[dict[str, Any]] = []
    for project in projects_config.get("projects", []):
        project_copy = dict(project)
        platform_results: list[dict[str, Any]] = []
        any_available = False

        for plat in project.get("platforms", []):
            plat_copy = dict(plat)
            if plat.get("monitor_releases", True):
                info = fetch_latest_stable_release(
                    repo=plat["repo"],
                    asset_patterns=plat.get("asset_patterns", []),
                    token=token,
                    allow_prerelease=allow_prerelease,
                )
            else:
                info = {"repo": plat["repo"], "status": "disabled", "release": None}

            plat_copy["release_status"] = info["status"]
            plat_copy["latest_release"] = info["release"]
            if info["status"] == "available":
                any_available = True
            platform_results.append(plat_copy)

        project_copy["platforms"] = platform_results
        project_copy["has_published_release"] = any_available
        results.append(project_copy)

    return results


if __name__ == "__main__":
    snapshot = fetch_all_projects()
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
