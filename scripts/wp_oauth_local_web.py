#!/usr/bin/env python3
"""
Dare World — Local NVDA-Accessible Web Wizard for WordPress.com OAuth 2.0

Runs ONLY on 127.0.0.1:8765 (never exposed to the network).
Stores Client ID / Client Secret strictly in RAM during the setup flow,
never writes secrets or tokens to disk, git, or console logs, and saves
WP_SITE and WP_ACCESS_TOKEN directly into GitHub Secrets via `gh secret set`.
"""

from __future__ import annotations

import html
import http.server
import secrets
import urllib.parse
from typing import Any

from wordpress_client import WordPressClient
from wp_oauth_helper import (
    DEFAULT_REDIRECT_URI,
    build_authorize_url,
    exchange_code_for_token,
    extract_code_from_input,
    save_to_github_secrets,
)

HOST = "127.0.0.1"
PORT = 8765
DEFAULT_SITE = "dareworld0.wordpress.com"
DEFAULT_REPO = "daretadija-code/dare-world-website"

# In-memory session state only (cleared immediately after token exchange)
SESSION: dict[str, str] = {}


def page_shell(title: str, body: str) -> bytes:
    doc = (
        "<!DOCTYPE html>\n"
        '<html lang="sr">\n'
        "<head>\n"
        '  <meta charset="utf-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        f"  <title>{html.escape(title)}</title>\n"
        "  <style>\n"
        "    body { font-family: Segoe UI, Arial, sans-serif; background: #0A1628; color: #F8FAFC; margin: 0; padding: 24px; line-height: 1.6; }\n"
        "    main { max-width: 700px; margin: 0 auto; background: #102340; padding: 28px; border-radius: 10px; border: 2px solid #38BDF8; }\n"
        "    h1, h2 { color: #FFFFFF; margin-top: 0; }\n"
        "    label { display: block; font-weight: 600; margin-top: 14px; margin-bottom: 4px; }\n"
        "    input[type=text], input[type=password], input[type=url] { width: 100%; box-sizing: border-box; padding: 10px; font-size: 16px; border-radius: 6px; border: 2px solid #94A3B8; background: #FFFFFF; color: #0F172A; }\n"
        "    button { margin-top: 18px; padding: 12px 20px; font-size: 16px; font-weight: 700; background: #F59E0B; color: #0A1628; border: none; border-radius: 6px; cursor: pointer; }\n"
        "    button:focus, input:focus, a:focus { outline: 3px solid #38BDF8; outline-offset: 2px; }\n"
        "    .box { background: #0A1628; padding: 14px; border-radius: 6px; border-left: 4px solid #38BDF8; margin-top: 14px; }\n"
        "    .ok { border-left-color: #22C55E; }\n"
        "    .err { border-left-color: #EF4444; }\n"
        "    a { color: #38BDF8; }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        f"<main>\n{body}\n</main>\n"
        "</body>\n"
        "</html>\n"
    )
    return doc.encode("utf-8")


def render_home_form(message: str = "") -> bytes:
    msg_html = f'<div class="box" role="status">{html.escape(message)}</div>' if message else ""
    body = f"""
<h1>Dare World — WordPress.com OAuth 2.0 povezivanje</h1>
<p>Ovaj lokalni obrazac radi isključivo na vašem računaru (<code>127.0.0.1:8765</code>). Vaš <strong>Client Secret</strong> i <strong>OAuth2 token</strong> nikada se ne upisuju u fajlove, kod niti logove — čuvaju se direktno u GitHub Secrets.</p>
{msg_html}
<form method="POST" action="/start">
  <label for="site">1. WordPress.com sajt (WP_SITE):</label>
  <input id="site" name="site" type="text" required value="{html.escape(SESSION.get('site', DEFAULT_SITE))}" />

  <label for="redirect_uri">2. Registrovani Redirect URL (mora se tačno poklapati sa developer.wordpress.com/apps):</label>
  <input id="redirect_uri" name="redirect_uri" type="url" required value="{html.escape(SESSION.get('redirect_uri', DEFAULT_REDIRECT_URI))}" />

  <label for="client_id">3. WordPress Client ID:</label>
  <input id="client_id" name="client_id" type="text" required autocomplete="off" value="{html.escape(SESSION.get('client_id', ''))}" />

  <label for="client_secret">4. WordPress novi Client Secret (skriven unos):</label>
  <input id="client_secret" name="client_secret" type="password" required autocomplete="off" />

  <button type="submit">Pokreni WordPress.com autorizaciju</button>
</form>
"""
    return page_shell("Dare World — WordPress.com OAuth 2.0 povezivanje", body)


def render_manual_form(auth_url: str) -> bytes:
    body = f"""
<h1>Korak 2 — Odobrenje na WordPress.com</h1>
<div class="box">
  <p>Pošto vaš Redirect URL nije <code>http://localhost:8765/callback</code>, uradite sledeće:</p>
  <ol>
    <li>Otvorite zvanični link za odobrenje: <a href="{html.escape(auth_url)}" target="_blank" rel="noopener noreferrer">Otvori WordPress.com Approve stranicu (nova kartica)</a>.</li>
    <li>Kliknite <strong>Approve</strong> (Odobri).</li>
    <li>Kada vas WordPress preusmeri, pritisnite <code>Ctrl+L</code> pa <code>Ctrl+C</code> da kopirate celu adresu iz pregledača (sadrži <code>?code=...</code>) i nalepite je u polje ispod.</li>
  </ol>
</div>
<form method="POST" action="/manual">
  <label for="raw_code">Nalepite adresu iz pregledača (ili samo vrednost parametra code):</label>
  <input id="raw_code" name="raw_code" type="text" required autocomplete="off" />
  <button type="submit">Završi povezivanje i sačuvaj u GitHub Secrets</button>
</form>
"""
    return page_shell("Dare World — Korak 2", body)


def complete_token_exchange(code: str) -> bytes:
    site = SESSION.get("site", DEFAULT_SITE)
    redirect_uri = SESSION.get("redirect_uri", DEFAULT_REDIRECT_URI)
    client_id = SESSION.get("client_id", "")
    client_secret = SESSION.get("client_secret", "")

    if not client_id or not client_secret:
        return render_home_form("Sesija je istekla. Molimo ponovo unesite Client ID i Client Secret.")

    try:
        token_resp = exchange_code_for_token(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            code=code,
        )
        access_token = token_resp.get("access_token", "")
        if not access_token:
            raise RuntimeError("WordPress.com nije vratio access_token.")

        wp = WordPressClient(site=site, access_token=access_token)
        info = wp.verify_connection()
        save_to_github_secrets(DEFAULT_REPO, site, access_token)
        SESSION.clear()

        body = f"""
<h1>Uspešno povezano sa WordPress.com!</h1>
<div class="box ok" role="status">
  <p><strong>Sajt:</strong> {html.escape(str(info.get("site_url", site)))}</p>
  <p><strong>Korisnik:</strong> {html.escape(str(info.get("user", "")))}</p>
  <p><strong>Plan:</strong> {html.escape(str(info.get("plan", "Free")))}</p>
  <p>Tajne <code>WP_SITE</code> i <code>WP_ACCESS_TOKEN</code> su bezbedno sačuvane u GitHub Secrets za <code>{html.escape(DEFAULT_REPO)}</code>.</p>
  <p>Sada možete zatvoriti ovu karticu i javiti u razgovoru da je povezivanje gotovo kako bismo pokrenuli prvu probnu sinhronizaciju <strong>isključivo kao Draft (Nacrt)</strong>.</p>
</div>
"""
        return page_shell("Dare World — Povezivanje uspešno", body)
    except Exception as exc:  # noqa: BLE001
        body = f"""
<h1>Greška pri OAuth 2.0 povezivanju</h1>
<div class="box err" role="alert">
  <p>{html.escape(str(exc))}</p>
  <p><a href="/">Vrati se na početak i pokušaj ponovo</a></p>
</div>
"""
        return page_shell("Dare World — Greška", body)


class OAuthWebHandler(http.server.BaseHTTPRequestHandler):
    def _send_html(self, content: bytes, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            self._send_html(render_home_form())
            return
        if parsed.path == "/callback":
            qs = urllib.parse.parse_qs(parsed.query)
            if "error" in qs:
                self._send_html(
                    page_shell(
                        "Dare World — Odbijeno",
                        f'<h1>Autorizacija odbijena</h1><div class="box err"><p>{html.escape(qs["error"][0])}</p><p><a href="/">Pokušaj ponovo</a></p></div>',
                    ),
                    status=400,
                )
                return
            codes = qs.get("code")
            if not codes or not codes[0]:
                self._send_html(render_home_form("Parametar code nije pronađen u odgovoru."), status=400)
                return
            expected_state = SESSION.get("state", "")
            returned_state = (qs.get("state", [""])[0]).strip()
            if expected_state and returned_state != expected_state:
                self._send_html(render_home_form("Bezbednosna provera (state) se ne poklapa. Pokušajte ponovo."), status=400)
                return
            self._send_html(complete_token_exchange(codes[0].strip()))
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
        form = urllib.parse.parse_qs(raw_body)

        if self.path == "/start":
            site = (form.get("site", [""])[0]).strip()
            redirect_uri = (form.get("redirect_uri", [""])[0]).strip()
            client_id = (form.get("client_id", [""])[0]).strip()
            client_secret = (form.get("client_secret", [""])[0]).strip()

            if not (site and redirect_uri and client_id and client_secret):
                self._send_html(render_home_form("Sva polja su obavezna."), status=400)
                return

            state_token = secrets.token_urlsafe(16)
            SESSION["site"] = site
            SESSION["redirect_uri"] = redirect_uri
            SESSION["client_id"] = client_id
            SESSION["client_secret"] = client_secret
            SESSION["state"] = state_token

            auth_url = build_authorize_url(
                client_id=client_id,
                redirect_uri=redirect_uri,
                state=state_token,
            )
            parsed_redir = urllib.parse.urlparse(redirect_uri)
            if parsed_redir.scheme == "http" and parsed_redir.hostname in ("localhost", "127.0.0.1") and (parsed_redir.port or 80) == PORT:
                self.send_response(302)
                self.send_header("Location", auth_url)
                self.end_headers()
                return

            self._send_html(render_manual_form(auth_url))
            return

        if self.path == "/manual":
            raw_code = (form.get("raw_code", [""])[0]).strip()
            code = extract_code_from_input(raw_code)
            if not code:
                self._send_html(render_home_form("Kod za autorizaciju nije pronađen."), status=400)
                return
            self._send_html(complete_token_exchange(code))
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Never log query strings, OAuth codes, or form payloads
        return


def main() -> int:
    server = http.server.HTTPServer((HOST, PORT), OAuthWebHandler)
    print(f"Dare World OAuth2 local web wizard listening on http://{HOST}:{PORT}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
