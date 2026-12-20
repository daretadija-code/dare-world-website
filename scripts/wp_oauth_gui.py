#!/usr/bin/env python3
"""
Dare World — NVDA-Accessible Local GUI for WordPress.com OAuth 2.0 Setup

Allows the owner to enter Client ID and Client Secret (masked) securely on their own PC,
complete WordPress.com OAuth 2.0 approval in the browser, verify the connection, and
save WP_SITE and WP_ACCESS_TOKEN directly into GitHub Secrets via `gh secret set`.

Never writes Client Secret or access_token to disk, logs, or stdout.
"""

from __future__ import annotations

import http.server
import threading
import tkinter as tk
from tkinter import messagebox, ttk
import urllib.parse
import webbrowser
from typing import Any

from wordpress_client import WordPressClient
from wp_oauth_helper import (
    DEFAULT_REDIRECT_URI,
    build_authorize_url,
    exchange_code_for_token,
    extract_code_from_input,
    save_to_github_secrets,
)

DEFAULT_SITE = "dareworld0.wordpress.com"
DEFAULT_REPO = "daretadija-code/dare-world-website"


class OneShotCallbackServer:
    """Listens on localhost for a single OAuth2 redirect containing ?code=..."""

    def __init__(self, host: str, port: int, expected_path: str) -> None:
        self.host = host
        self.port = port
        self.expected_path = expected_path or "/"
        self.code: str | None = None
        self.error: str | None = None
        self._server: http.server.HTTPServer | None = None

    def wait_for_code(self, timeout_seconds: int = 300) -> tuple[str | None, str | None]:
        parent = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                if "code" in qs and qs["code"]:
                    parent.code = qs["code"][0].strip()
                    body = (
                        "<!DOCTYPE html><html lang='sr'><head><meta charset='utf-8'>"
                        "<title>Dare World — Autorizacija uspešna</title></head>"
                        "<body><h1>Autorizacija je uspešno primljena</h1>"
                        "<p>Možete zatvoriti ovu karticu i vratiti se u prozor Dare World OAuth povezivanja.</p>"
                        "</body></html>"
                    )
                elif "error" in qs:
                    parent.error = qs["error"][0]
                    body = (
                        "<!DOCTYPE html><html lang='sr'><head><meta charset='utf-8'>"
                        "<title>Dare World — Greška</title></head>"
                        "<body><h1>Autorizacija nije uspela</h1>"
                        "<p>Vratite se u prozor Dare World OAuth povezivanja.</p></body></html>"
                    )
                else:
                    self.send_response(404)
                    self.end_headers()
                    return

                raw = body.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                # Never log query parameters or OAuth codes
                return

        self._server = http.server.HTTPServer((self.host, self.port), Handler)
        self._server.timeout = 1.0
        elapsed = 0
        try:
            while self.code is None and self.error is None and elapsed < timeout_seconds:
                self._server.handle_request()
                elapsed += 1
        finally:
            self._server.server_close()
        return self.code, self.error


def is_localhost_redirect(redirect_uri: str) -> tuple[bool, str, int, str]:
    parsed = urllib.parse.urlparse(redirect_uri.strip())
    if parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1"):
        port = parsed.port or 80
        return True, "127.0.0.1", port, parsed.path or "/"
    return False, "", 0, ""


class OAuthGuiApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Dare World — WordPress.com OAuth 2.0 povezivanje")
        self.root.geometry("640x430")
        self.root.resizable(True, True)

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Bezbedno povezivanje WordPress.com naloga (tajne se čuvaju isključivo u GitHub Secrets).",
            wraplength=600,
        ).pack(anchor="w", pady=(0, 12))

        self.site_var = tk.StringVar(value=DEFAULT_SITE)
        self.redirect_var = tk.StringVar(value=DEFAULT_REDIRECT_URI)
        self.client_id_var = tk.StringVar()
        self.client_secret_var = tk.StringVar()
        self.manual_code_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Unesite Client ID i novi Client Secret, pa pritisnite Pokreni autorizaciju.")

        self._add_field(frame, "WordPress sajt (WP_SITE):", self.site_var)
        self._add_field(frame, "Registrovani Redirect URL (mora se tačno poklapati):", self.redirect_var)
        self._add_field(frame, "WordPress Client ID:", self.client_id_var)
        self._add_field(frame, "WordPress Client Secret (skriven unos):", self.client_secret_var, show="*")

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill="x", pady=(10, 8))

        self.start_btn = ttk.Button(
            btn_row,
            text="1. Pokreni WordPress autorizaciju u pregledaču",
            command=self.start_authorization,
        )
        self.start_btn.pack(side="left", padx=(0, 8))

        self.manual_label = ttk.Label(
            frame,
            text="Samo ako Redirect URL nije localhost — nalepite adresu iz pregledača (?code=...):",
        )
        self.manual_label.pack(anchor="w", pady=(8, 2))
        self.manual_entry = ttk.Entry(frame, textvariable=self.manual_code_var, width=78)
        self.manual_entry.pack(fill="x", pady=(0, 8))

        self.finish_btn = ttk.Button(
            frame,
            text="2. Završi ručni unos koda i sačuvaj u GitHub Secrets",
            command=self.finish_manual_code,
        )
        self.finish_btn.pack(anchor="w", pady=(0, 10))

        ttk.Label(frame, textvariable=self.status_var, wraplength=600).pack(anchor="w", pady=(6, 0))

    @staticmethod
    def _add_field(parent: ttk.Frame, label_text: str, var: tk.StringVar, show: str = "") -> ttk.Entry:
        ttk.Label(parent, text=label_text).pack(anchor="w", pady=(4, 2))
        entry = ttk.Entry(parent, textvariable=var, width=78, show=show)
        entry.pack(fill="x", pady=(0, 4))
        return entry

    def _complete_exchange(self, code: str) -> None:
        site = self.site_var.get().strip()
        redirect_uri = self.redirect_var.get().strip()
        client_id = self.client_id_var.get().strip()
        client_secret = self.client_secret_var.get().strip()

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

            self.client_secret_var.set("")
            self.manual_code_var.set("")
            msg = (
                f"Uspešno povezano sa {info.get('site_url')} (korisnik: {info.get('user')}).\n"
                f"WP_SITE i WP_ACCESS_TOKEN su bezbedno sačuvani u GitHub Secrets za {DEFAULT_REPO}."
            )
            self.root.after(0, lambda: self.status_var.set(msg))
            self.root.after(0, lambda: messagebox.showinfo("Dare World — Uspeh", msg))
        except Exception as exc:  # noqa: BLE001
            err_msg = f"Greška pri povezivanju: {exc}"
            self.root.after(0, lambda: self.status_var.set(err_msg))
            self.root.after(0, lambda: messagebox.showerror("Dare World — Greška", err_msg))
        finally:
            self.root.after(0, lambda: self.start_btn.config(state="normal"))

    def start_authorization(self) -> None:
        site = self.site_var.get().strip()
        redirect_uri = self.redirect_var.get().strip()
        client_id = self.client_id_var.get().strip()
        client_secret = self.client_secret_var.get().strip()

        if not site or not redirect_uri or not client_id or not client_secret:
            messagebox.showwarning(
                "Nedostaju podaci",
                "Molimo popunite WordPress sajt, Redirect URL, Client ID i Client Secret.",
            )
            return

        auth_url = build_authorize_url(client_id=client_id, redirect_uri=redirect_uri, blog=site)
        is_local, host, port, path = is_localhost_redirect(redirect_uri)

        if is_local:
            self.start_btn.config(state="disabled")
            self.status_var.set("Otvaram WordPress.com u pregledaču... Kliknite Approve (Odobri).")

            def worker() -> None:
                listener = OneShotCallbackServer(host, port, path)
                webbrowser.open(auth_url)
                code, err = listener.wait_for_code(timeout_seconds=300)
                if err:
                    self.root.after(0, lambda: self.status_var.set(f"Autorizacija odbijena: {err}"))
                    self.root.after(0, lambda: self.start_btn.config(state="normal"))
                    return
                if not code:
                    self.root.after(0, lambda: self.status_var.set("Isteklo je vreme čekanja na odobrenje u pregledaču."))
                    self.root.after(0, lambda: self.start_btn.config(state="normal"))
                    return
                self.root.after(0, lambda: self.status_var.set("Kod primljen! Preuzimam token i čuvam u GitHub Secrets..."))
                self._complete_exchange(code)

            threading.Thread(target=worker, daemon=True).start()
        else:
            webbrowser.open(auth_url)
            self.status_var.set(
                "Pregledač je otvoren. Kliknite Approve, zatim kopirajte adresu iz pregledača (Ctrl+L, Ctrl+C), "
                "nalepite u polje ispod i pritisnite dugme 2."
            )

    def finish_manual_code(self) -> None:
        raw = self.manual_code_var.get().strip()
        code = extract_code_from_input(raw)
        if not code:
            messagebox.showwarning("Nedostaje kod", "Nalepite adresu iz pregledača koja sadrži ?code=... ili sam kod.")
            return
        self.start_btn.config(state="disabled")
        self.status_var.set("Preuzimam token i čuvam u GitHub Secrets...")
        threading.Thread(target=self._complete_exchange, args=(code,), daemon=True).start()


def main() -> int:
    root = tk.Tk()
    OAuthGuiApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
