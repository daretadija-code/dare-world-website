#!/usr/bin/env python3
"""
Dare World — Official WordPress.com REST API v1.1 OAuth2 Client
Works with WordPress.com Free sites using an official OAuth2 Bearer token
stored securely in GitHub Secrets (WP_ACCESS_TOKEN) or environment variables.
Never stores or requests plain-text WordPress passwords.
"""

from __future__ import annotations

import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

WP_API_BASE = "https://public-api.wordpress.com/rest/v1.1"


class WordPressClient:
    def __init__(self, site: str | None = None, access_token: str | None = None) -> None:
        self.site = (site or os.environ.get("WP_SITE", "")).strip()
        self.access_token = (access_token or os.environ.get("WP_ACCESS_TOKEN", "")).strip()
        if not self.site:
            raise ValueError("Missing WP_SITE (e.g. dareworld0.wordpress.com).")
        if not self.access_token:
            raise ValueError("Missing WP_ACCESS_TOKEN (WordPress.com OAuth2 Bearer token).")

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{WP_API_BASE}{path}"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "User-Agent": "DareWorldWebsiteAutomation/1.0",
        }
        data: bytes | None = None
        if payload is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
            data = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"WordPress.com API HTTP {exc.code} on {method} {path}: {body}") from exc

    def verify_connection(self) -> dict[str, Any]:
        site_info = self._request("GET", f"/sites/{urllib.parse.quote(self.site)}")
        me_info = self._request("GET", "/me")
        return {
            "site_id": site_info.get("ID"),
            "site_name": site_info.get("name"),
            "site_url": site_info.get("URL"),
            "plan": site_info.get("plan", {}).get("product_name_short", "Free"),
            "user": me_info.get("username"),
        }

    def find_by_slug(self, slug: str, post_type: str = "page") -> dict[str, Any] | None:
        encoded_site = urllib.parse.quote(self.site)
        # WordPress.com v1.1 /posts/slug:{slug} may omit drafts; search with status=any first.
        query = urllib.parse.urlencode({"type": post_type, "status": "any", "number": 100})
        try:
            listing = self._request("GET", f"/sites/{encoded_site}/posts?{query}")
            for post in listing.get("posts", []):
                if post.get("slug") == slug and post.get("type") == post_type:
                    return post
        except RuntimeError:
            pass

        encoded_slug = urllib.parse.quote(slug)
        try:
            post = self._request("GET", f"/sites/{encoded_site}/posts/slug:{encoded_slug}")
            if post and post.get("type") == post_type:
                return post
        except RuntimeError:
            return None
        return None

    def upsert_page(
        self,
        slug: str,
        title: str,
        content: str,
        status: str = "draft",
        featured_image_id: int | None = None,
    ) -> dict[str, Any]:
        encoded_site = urllib.parse.quote(self.site)
        existing = self.find_by_slug(slug, post_type="page")
        payload: dict[str, Any] = {
            "title": title,
            "content": content,
            "slug": slug,
            "type": "page",
            "status": status,
        }
        if featured_image_id:
            payload["featured_image"] = featured_image_id

        if existing and existing.get("ID"):
            return self._request("POST", f"/sites/{encoded_site}/posts/{existing['ID']}", payload)
        return self._request("POST", f"/sites/{encoded_site}/posts/new", payload)

    def create_post(
        self,
        slug: str,
        title: str,
        content: str,
        categories: list[str],
        tags: list[str],
        status: str = "draft",
        featured_image_id: int | None = None,
    ) -> dict[str, Any]:
        if status not in ("draft", "publish"):
            raise ValueError(f"Unsupported post status: {status}")

        encoded_site = urllib.parse.quote(self.site)
        existing = self.find_by_slug(slug, post_type="post")
        if existing and existing.get("ID"):
            return {"skipped": True, "reason": "slug_exists", "ID": existing["ID"], "URL": existing.get("URL")}

        payload: dict[str, Any] = {
            "title": title,
            "content": content,
            "slug": slug,
            "type": "post",
            "status": status,
            "categories": ",".join(categories),
            "tags": ",".join(tags),
        }
        if featured_image_id:
            payload["featured_image"] = featured_image_id

        return self._request("POST", f"/sites/{encoded_site}/posts/new", payload)

    def upload_media(self, file_path: Path, alt_text: str, title: str) -> dict[str, Any]:
        encoded_site = urllib.parse.quote(self.site)
        url = f"{WP_API_BASE}/sites/{encoded_site}/media/new"
        boundary = f"----DareWorldBoundary{uuid.uuid4().hex}"
        mime_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        file_bytes = file_path.read_bytes()

        body_parts = [
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="media[]"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"),
            file_bytes,
            f"\r\n--{boundary}\r\n"
            f'Content-Disposition: form-data; name="attrs[0][title]"\r\n\r\n{title}\r\n'
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="attrs[0][alt]"\r\n\r\n{alt_text}\r\n'
            f"--{boundary}--\r\n".encode("utf-8"),
        ]
        body = b"".join(body_parts)

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "DareWorldWebsiteAutomation/1.0",
        }
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                media_list = data.get("media", [])
                if not media_list:
                    raise RuntimeError(f"Unexpected WordPress media response: {data}")
                return media_list[0]
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"WordPress.com media upload HTTP {exc.code}: {err_body}") from exc
