#!/usr/bin/env python3
"""
Dare World — Official WordPress.com OAuth2 Authorization Helper

Helps the site owner complete the official WordPress.com OAuth2 Authorization Code flow
locally without ever writing secrets or tokens into the repository.

Reference: https://developer.wordpress.com/docs/oauth2/
"""

from __future__ import annotations

import argparse
import getpass
import json
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from wordpress_client import WordPressClient

OAUTH_AUTHORIZE_URL = "https://public-api.wordpress.com/oauth2/authorize"
OAUTH_TOKEN_URL = "https://public-api.wordpress.com/oauth2/token"
DEFAULT_REDIRECT_URI = "http://localhost:8765/callback"


def build_authorize_url(
    client_id: str,
    redirect_uri: str = DEFAULT_REDIRECT_URI,
    blog: str | None = None,
    state: str | None = None,
) -> str:
    params: dict[str, str] = {
        "client_id": client_id.strip(),
        "redirect_uri": redirect_uri.strip(),
        "response_type": "code",
    }
    if state:
        params["state"] = state.strip()
    if blog:
        params["blog"] = blog.strip()
    return f"{OAUTH_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"


def extract_code_from_input(raw: str) -> str:
    value = raw.strip()
    if "code=" in value:
        parsed = urllib.parse.urlparse(value)
        qs = urllib.parse.parse_qs(parsed.query)
        codes = qs.get("code")
        if codes and codes[0]:
            return codes[0].strip()
    return value


def exchange_code_for_token(
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    code: str,
) -> dict[str, Any]:
    form_data = urllib.parse.urlencode(
        {
            "client_id": client_id.strip(),
            "client_secret": client_secret.strip(),
            "redirect_uri": redirect_uri.strip(),
            "code": code.strip(),
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        OAUTH_TOKEN_URL,
        data=form_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "DareWorldWebsiteAutomation/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"WordPress.com OAuth2 token exchange failed (HTTP {exc.code}): {body}") from exc


def save_to_github_secrets(repo: str, wp_site: str, access_token: str) -> None:
    subprocess.run(
        ["gh", "secret", "set", "WP_SITE", "--repo", repo],
        input=wp_site.encode("utf-8"),
        check=True,
    )
    subprocess.run(
        ["gh", "secret", "set", "WP_ACCESS_TOKEN", "--repo", repo],
        input=access_token.encode("utf-8"),
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Dare World — WordPress.com OAuth2 Helper")
    parser.add_argument("--site", default="dareworld0.wordpress.com", help="WordPress.com site host (e.g. dareworld0.wordpress.com)")
    parser.add_argument("--redirect-uri", default=DEFAULT_REDIRECT_URI, help="Exact Redirect URI configured in developer.wordpress.com/apps")
    parser.add_argument("--repo", default="daretadija-code/dare-world-website", help="GitHub repository for saving secrets")
    parser.add_argument("--save-gh-secrets", action="store_true", help="Save WP_SITE and WP_ACCESS_TOKEN directly to GitHub Secrets via gh CLI")
    args = parser.parse_args()

    print("=== Dare World — WordPress.com OAuth2 Autorizacija ===")
    client_id = input("Unesite WordPress.com Client ID: ").strip()
    if not client_id:
        print("Greška: Client ID je obavezan.")
        return 1

    auth_url = build_authorize_url(client_id=client_id, redirect_uri=args.redirect_uri, blog=args.site)
    print("\n1. Otvorite sledeći link u pregledaču i kliknite Approve (Odobri):\n")
    print(auth_url)
    print("\n2. Nakon odobrenja, pregledač će vas preusmeriti na adresu koja sadrži ?code=...")
    raw_code = input("Nalepite celu adresu iz pregledača (ili samo vrednost parametra code): ").strip()
    code = extract_code_from_input(raw_code)
    if not code:
        print("Greška: kod za autorizaciju nije pronađen.")
        return 1

    client_secret = getpass.getpass("Unesite WordPress.com Client Secret (skriven unos): ").strip()
    if not client_secret:
        print("Greška: Client Secret je obavezan.")
        return 1

    token_resp = exchange_code_for_token(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=args.redirect_uri,
        code=code,
    )
    access_token = token_resp.get("access_token", "")
    if not access_token:
        print("Greška: WordPress.com nije vratio access_token.")
        return 1

    wp = WordPressClient(site=args.site, access_token=access_token)
    info = wp.verify_connection()
    print("\nUspešno povezano sa WordPress.com!")
    print(json.dumps(info, ensure_ascii=False, indent=2))

    if args.save_gh_secrets:
        save_to_github_secrets(args.repo, args.site, access_token)
        print(f"\nTajne WP_SITE i WP_ACCESS_TOKEN su bezbedno sačuvane u GitHub Secrets za {args.repo}.")
    else:
        print("\nPokrenite ponovo sa --save-gh-secrets ili sačuvajte token ručno u GitHub Secrets (WP_ACCESS_TOKEN).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
