#!/usr/bin/env python3
"""
Dare Software — Dare World Radio Accessible Gutenberg Content Renderer
Generates valid, editable WordPress.com Free Gutenberg block markup tailored to
the Ipsum block theme, with complete human-crafted Serbian (Latin) and English
pages, full NVDA/JAWS/TalkBack/Orca accessibility, and zero JavaScript.
"""

from __future__ import annotations

import html
import re
from typing import Any


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def no_translate(text: str) -> str:
    """Wrap brand names, version tags, filenames, and URLs against alteration."""
    return f'<span translate="no">{esc(text)}</span>'


def format_date(iso_str: str, lang: str) -> str:
    if not iso_str:
        return ""
    date_part = iso_str.split("T")[0]
    parts = date_part.split("-")
    if len(parts) == 3 and lang == "sr":
        return f"{parts[2]}.{parts[1]}.{parts[0]}."
    return date_part


def format_int(value: int, lang: str) -> str:
    formatted = f"{value:,}"
    return formatted.replace(",", ".") if lang == "sr" else formatted


# ---------------------------------------------------------------------------
# Valid WordPress Core Gutenberg Block Builders (Ipsum Theme Tokens)
# ---------------------------------------------------------------------------


def wp_heading(inner_html: str, level: int = 2) -> str:
    attrs = "" if level == 2 else f' {{"level":{level}}}'
    return (
        f"<!-- wp:heading{attrs} -->\n"
        f'<h{level} class="wp-block-heading">{inner_html}</h{level}>\n'
        "<!-- /wp:heading -->"
    )


def wp_paragraph(inner_html: str) -> str:
    return f"<!-- wp:paragraph -->\n<p>{inner_html}</p>\n<!-- /wp:paragraph -->"


def wp_list(items_html: list[str], ordered: bool = False) -> str:
    tag = "ol" if ordered else "ul"
    attrs = ' {"ordered":true}' if ordered else ""
    rendered_items = "\n".join(
        f"<!-- wp:list-item -->\n<li>{item}</li>\n<!-- /wp:list-item -->"
        for item in items_html
    )
    return (
        f"<!-- wp:list{attrs} -->\n"
        f'<{tag} class="wp-block-list">\n'
        f"{rendered_items}\n"
        f"</{tag}>\n"
        "<!-- /wp:list -->"
    )


def wp_separator() -> str:
    return (
        '<!-- wp:separator {"className":"is-style-wide"} -->\n'
        '<hr class="wp-block-separator has-alpha-channel-opacity is-style-wide"/>\n'
        "<!-- /wp:separator -->"
    )


def wp_buttons(buttons: list[dict[str, Any]]) -> str:
    parts: list[str] = ['<!-- wp:buttons -->\n<div class="wp-block-buttons">']
    for btn in buttons:
        href = esc(btn["href"])
        label_html = btn["label_html"]
        is_primary = btn.get("primary", True)
        ext = btn.get("external", False)
        target_attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""

        if is_primary:
            parts.append(
                '<!-- wp:button {"backgroundColor":"accent-1","textColor":"base"} -->\n'
                '<div class="wp-block-button">'
                f'<a class="wp-block-button__link has-base-color has-accent-1-background-color has-text-color has-background wp-element-button" href="{href}"{target_attrs}>{label_html}</a>'
                "</div>\n"
                "<!-- /wp:button -->"
            )
        else:
            parts.append(
                '<!-- wp:button {"className":"is-style-outline"} -->\n'
                '<div class="wp-block-button is-style-outline">'
                f'<a class="wp-block-button__link wp-element-button" href="{href}"{target_attrs}>{label_html}</a>'
                "</div>\n"
                "<!-- /wp:button -->"
            )
    parts.append("</div>\n<!-- /wp:buttons -->")
    return "\n".join(parts)


def wp_card(inner_blocks: list[str]) -> str:
    body = "\n\n".join(b for b in inner_blocks if b)
    return (
        '<!-- wp:group {"style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|40","left":"var:preset|spacing|40","right":"var:preset|spacing|40"}},"border":{"radius":"12px","width":"1px"}},"borderColor":"accent-6","backgroundColor":"accent-5","layout":{"type":"constrained"}} -->\n'
        '<div class="wp-block-group has-border-color has-accent-6-border-color has-accent-5-background-color has-background" style="border-width:1px;border-radius:12px;padding-top:var(--wp--preset--spacing--40);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--40)">\n'
        f"{body}\n"
        "</div>\n"
        "<!-- /wp:group -->"
    )


def wp_columns(columns_blocks: list[list[str]]) -> str:
    parts = ['<!-- wp:columns -->\n<div class="wp-block-columns">']
    for col in columns_blocks:
        inner = "\n\n".join(b for b in col if b)
        parts.append(
            "<!-- wp:column -->\n"
            '<div class="wp-block-column">\n'
            f"{inner}\n"
            "</div>\n"
            "<!-- /wp:column -->"
        )
    parts.append("</div>\n<!-- /wp:columns -->")
    return "\n".join(parts)


def render_image_figure(
    media_map: dict[str, dict[str, Any]],
    image_key: str,
    lang: str,
) -> str:
    info = media_map.get(image_key)
    if not info or not info.get("url"):
        return ""
    alt_text = info.get("alt", {}).get(lang, "") or info.get("title", "")
    wp_id = info.get("wp_id")
    attrs = f'{{"id":{int(wp_id)},"sizeSlug":"large"}}' if wp_id else '{"sizeSlug":"large"}'
    img_class = f' class="wp-image-{int(wp_id)}"' if wp_id else ""
    return (
        f"<!-- wp:image {attrs} -->\n"
        '<figure class="wp-block-image size-large">'
        f'<img src="{esc(info["url"])}" alt="{esc(alt_text)}"{img_class}/>'
        "</figure>\n"
        "<!-- /wp:image -->"
    )


# ---------------------------------------------------------------------------
# Release Notes Parser
# ---------------------------------------------------------------------------


def clean_markdown_line(text: str) -> str:
    # Convert markdown links [Label](url) -> Label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*(.+?)\*", r"\1", cleaned)
    cleaned = re.sub(r"`(.+?)`", r"\1", cleaned)
    return cleaned.strip()


def extract_language_section(body: str, lang: str) -> list[str]:
    """
    Extracts clean bullet points from a bilingual GitHub release body without
    fabricating content or leaking download-link lists.
    """
    if not body:
        return []

    lines = body.splitlines()
    target_markers = (
        ["šta je novo", "srpski", "novine"]
        if lang == "sr"
        else ["what's new", "whats new", "english", "highlights"]
    )
    stop_markers = (
        ["what's new", "whats new", "english", "sha-256", "instalacija", "direktni linkovi"]
        if lang == "sr"
        else ["šta je novo", "srpski", "sha-256", "installation", "instalacija", "direct download"]
    )

    in_section = False
    bullets: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        lower = stripped.lower()
        if stripped.startswith("#"):
            if any(m in lower for m in target_markers) and not any(
                skip in lower for skip in ("direktni linkovi", "direct download")
            ):
                in_section = True
                continue
            if in_section and any(m in lower for m in stop_markers):
                break
            if in_section:
                break
        if in_section:
            if stripped.startswith("---"):
                break
            if stripped.startswith(("- ", "* ")):
                bullets.append(clean_markdown_line(stripped[2:]))

    if bullets:
        return bullets

    # Secondary pass for single-language releases (e.g. Highlights section)
    in_highlights = False
    for raw in lines:
        stripped = raw.strip()
        lower = stripped.lower()
        if stripped.startswith("#"):
            if "highlights" in lower:
                in_highlights = True
                continue
            if in_highlights:
                break
        if in_highlights and stripped.startswith(("- ", "* ")):
            bullets.append(clean_markdown_line(stripped[2:]))

    return bullets[:6]


# ---------------------------------------------------------------------------
# Shared UI Components (Language Bar, Navigation, Communities)
# ---------------------------------------------------------------------------


def page_url(site: dict[str, Any], slug: str) -> str:
    base = site["wordpress_url"].rstrip("/")
    return f"{base}/" if slug == "home" else f"{base}/{slug}/"


def render_language_bar(site: dict[str, Any], current_lang: str, sr_slug: str, en_slug: str) -> str:
    sr_href = page_url(site, sr_slug)
    en_href = page_url(site, en_slug)
    lang_href = page_url(site, "jezici" if current_lang == "sr" else "en-languages")

    if current_lang == "sr":
        line = (
            '<strong>Jezik stranice:</strong> '
            '<strong aria-current="page">Srpski (latinica)</strong> | '
            f'<a href="{esc(en_href)}" hreflang="en" lang="en">English (engleska verzija ove stranice)</a> | '
            f'<a href="{esc(lang_href)}">Svi jezici i jezička podrška</a>'
        )
    else:
        line = (
            '<strong>Page language:</strong> '
            f'<a href="{esc(sr_href)}" hreflang="sr" lang="sr">Srpski (latinica — Serbian version of this page)</a> | '
            '<strong aria-current="page">English</strong> | '
            f'<a href="{esc(lang_href)}">All languages &amp; localization</a>'
        )

    return wp_card([wp_paragraph(line)])


def render_communities_blocks(
    communities_cfg: dict[str, Any],
    lang: str,
    heading_level: int = 2,
) -> list[str]:
    h_sub = min(heading_level + 1, 4)
    blocks: list[str] = [wp_heading(esc(communities_cfg["page_title"][lang]), level=heading_level)]

    cards: list[list[str]] = []
    for comm in communities_cfg["communities"]:
        name = comm["name"]
        url = comm["url"]
        desc = comm["description"][lang]
        cta = comm["cta"][lang]
        cards.append(
            [
                wp_card(
                    [
                        wp_heading(no_translate(name), level=h_sub),
                        wp_paragraph(esc(desc)),
                        wp_buttons([{"href": url, "label_html": esc(cta), "primary": True, "external": True}]),
                    ]
                )
            ]
        )

    blocks.append(wp_columns(cards))
    return blocks


def get_radio_project(projects: list[dict[str, Any]]) -> dict[str, Any]:
    for proj in projects:
        if proj.get("id") == "dare-world-radio":
            return proj
    return projects[0]


def find_platform(project: dict[str, Any], plat_id: str) -> dict[str, Any] | None:
    for plat in project.get("platforms", []):
        if plat.get("id") == plat_id:
            return plat
    return None


def platform_latest_version(platform: dict[str, Any] | None) -> str:
    if platform and platform.get("release_status") == "available" and platform.get("latest_release"):
        return str(platform["latest_release"]["tag_name"])
    return "v4.7.0"


def platform_primary_asset(platform: dict[str, Any] | None) -> dict[str, Any] | None:
    if not platform or not platform.get("latest_release"):
        return None
    assets = platform["latest_release"].get("assets", [])
    return assets[0] if assets else None


def render_platform_download_section(
    platform: dict[str, Any],
    lang: str,
    heading_level: int = 2,
    include_release_notes: bool = True,
) -> str:
    plat_name = platform["label"][lang]
    repo_url = f"https://github.com/{platform['repo']}"
    latest_url = f"{repo_url}/releases/latest"
    issues_url = f"{repo_url}/issues"
    status = platform.get("release_status")
    rel = platform.get("latest_release")
    sub_level = min(heading_level + 1, 4)

    inner: list[str] = [wp_heading(esc(plat_name), level=heading_level)]

    if platform.get("requirements"):
        req_lbl = "Sistemski zahtevi" if lang == "sr" else "System Requirements"
        inner.append(wp_paragraph(f"<strong>{req_lbl}:</strong> {esc(platform['requirements'][lang])}"))

    if platform.get("accessibility"):
        acc_lbl = "Pristupačnost" if lang == "sr" else "Accessibility"
        inner.append(wp_paragraph(f"<strong>{acc_lbl}:</strong> {esc(platform['accessibility'][lang])}"))

    if status == "available" and rel:
        ver = rel["tag_name"]
        pub_date = format_date(rel.get("published_at", ""), lang)
        if lang == "sr":
            inner.append(
                wp_paragraph(
                    f"<strong>Aktuelna stabilna verzija:</strong> {no_translate(ver)} "
                    f"(objavljeno {esc(pub_date)})"
                )
            )
        else:
            inner.append(
                wp_paragraph(
                    f"<strong>Current stable release:</strong> {no_translate(ver)} "
                    f"(published {esc(pub_date)})"
                )
            )

        primary_asset = platform_primary_asset(platform)
        btns: list[dict[str, Any]] = []
        if primary_asset:
            dl_cta = (
                f"Preuzmi {no_translate(primary_asset['name'])} ({no_translate(primary_asset['size_human'])}) — otvara se u novoj kartici"
                if lang == "sr"
                else f"Download {no_translate(primary_asset['name'])} ({no_translate(primary_asset['size_human'])}) — opens in a new tab"
            )
            btns.append({"href": primary_asset["url"], "label_html": dl_cta, "primary": True, "external": True})
        latest_cta = (
            f"Najnovije {esc(plat_name)} izdanje na GitHubu (otvara se u novoj kartici)"
            if lang == "sr"
            else f"Latest {esc(plat_name)} Release on GitHub (opens in a new tab)"
        )
        btns.append({"href": latest_url, "label_html": latest_cta, "primary": False, "external": True})
        inner.append(wp_buttons(btns))

        if rel.get("assets"):
            pkg_heading = "Svi zvanični instalacioni paketi" if lang == "sr" else "All Official Installer Packages"
            inner.append(wp_heading(pkg_heading, level=sub_level))
            asset_items: list[str] = []
            for asset in rel["assets"]:
                new_tab = "otvara se u novoj kartici" if lang == "sr" else "opens in a new tab"
                asset_items.append(
                    f'<strong>{esc(asset["label"][lang])}:</strong> '
                    f'<a href="{esc(asset["url"])}" target="_blank" rel="noopener noreferrer">'
                    f"{no_translate(asset['name'])} ({no_translate(asset['size_human'])}, {new_tab})</a>"
                )
            inner.append(wp_list(asset_items))

        if include_release_notes:
            bullets = extract_language_section(rel.get("body", ""), lang)
            if bullets:
                notes_title = (
                    f"Novine u verziji {no_translate(ver)}"
                    if lang == "sr"
                    else f"What's New in {no_translate(ver)}"
                )
                inner.append(wp_heading(notes_title, level=sub_level))
                inner.append(wp_list([esc(b) for b in bullets[:6]]))

        # Install tips verified from official repos
        plat_id = platform.get("id")
        if plat_id == "windows":
            tip = (
                "<strong>Instalacija i ažuriranje:</strong> Pokrenite <code>Setup.exe</code> za standardnu instalaciju ili raspakujte <code>Portable.zip</code> za prenosivu upotrebu. Aplikacija podržava automatsko ažuriranje bez gubitka omiljenih stanica i podešavanja."
                if lang == "sr"
                else "<strong>Installation &amp; Upgrade:</strong> Run <code>Setup.exe</code> for standard installation or extract <code>Portable.zip</code> for portable use. In-app updates preserve all favorites and settings."
            )
            inner.append(wp_paragraph(tip))
        elif plat_id == "android":
            tip = (
                "<strong>Instalacija i ažuriranje:</strong> Preuzmite <code>APK</code> fajl i instalirajte direktno preko prethodne verzije bez gubitka podataka, ili ažurirajte iz aplikacije (<em>Podešavanja → Ažuriranje aplikacije</em>)."
                if lang == "sr"
                else "<strong>Installation &amp; Upgrade:</strong> Download the <code>APK</code> file and install directly over previous versions without losing data, or update directly inside the app (<em>Settings → App Update</em>)."
            )
            inner.append(wp_paragraph(tip))
        elif plat_id == "linux":
            tip = (
                "<strong>Instalacija na Linuxu:</strong> Za Debian/Ubuntu/Linux Mint pokrenite <code>sudo apt install ./Dare-World-Radio-Linux-*.deb</code>. Za AppImage dodelite izvršnu dozvolu (<code>chmod +x *.AppImage</code>) i pokrenite direktno."
                if lang == "sr"
                else "<strong>Linux Installation:</strong> On Debian/Ubuntu/Linux Mint run <code>sudo apt install ./Dare-World-Radio-Linux-*.deb</code>. For AppImage, make it executable (<code>chmod +x *.AppImage</code>) and run directly."
            )
            inner.append(wp_paragraph(tip))
    else:
        status_msg = (
            "Stabilno izdanje za ovu platformu trenutno nije dostupno. Proverite zvanični GitHub repozitorijum za aktuelni status."
            if lang == "sr"
            else "No stable release is currently published for this platform. Check the official GitHub repository for current status."
        )
        inner.append(wp_paragraph(status_msg))

    repo_links = (
        [
            f'<a href="{esc(repo_url)}" target="_blank" rel="noopener noreferrer">Zvanični GitHub repozitorijum za {esc(plat_name)} ({no_translate(platform["repo"])}, otvara se u novoj kartici)</a>',
            f'<a href="{esc(latest_url)}" target="_blank" rel="noopener noreferrer">Stalni link ka najnovijem izdanju za {esc(plat_name)} (otvara se u novoj kartici)</a>',
            f'<a href="{esc(issues_url)}" target="_blank" rel="noopener noreferrer">Prijava problema i predlozi za {esc(plat_name)} — GitHub Issues (otvara se u novoj kartici)</a>',
        ]
        if lang == "sr"
        else [
            f'<a href="{esc(repo_url)}" target="_blank" rel="noopener noreferrer">Official GitHub repository for {esc(plat_name)} ({no_translate(platform["repo"])}, opens in a new tab)</a>',
            f'<a href="{esc(latest_url)}" target="_blank" rel="noopener noreferrer">Permanent link to the latest {esc(plat_name)} release (opens in a new tab)</a>',
            f'<a href="{esc(issues_url)}" target="_blank" rel="noopener noreferrer">Report an issue or suggest a feature for {esc(plat_name)} — GitHub Issues (opens in a new tab)</a>',
        ]
    )
    inner.append(wp_list(repo_links))

    return wp_card(inner)


# ---------------------------------------------------------------------------
# 14 Complete Bilingual Pages (7 SR + 7 EN)
# ---------------------------------------------------------------------------


def render_home_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    communities_cfg: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    radio = get_radio_project(projects)
    stats = radio.get("verified_stats", {})
    stations = format_int(stats.get("station_count", 85002), lang)
    countries = format_int(stats.get("country_count", 244), lang)
    cities = format_int(stats.get("city_count", 3972), lang)
    app_langs = str(stats.get("interface_languages", 27))
    settings_tabs = str(stats.get("settings_tabs", 30))
    eq_presets = str(stats.get("equalizer_presets", 18))

    win = find_platform(radio, "windows")
    and_p = find_platform(radio, "android")
    lin = find_platform(radio, "linux")
    latest_ver = platform_latest_version(win)

    nav = render_language_bar(site, lang, "home", "en")
    banner = render_image_figure(media_map, "dare-world-radio-promo.png", lang)

    dl_url = page_url(site, "preuzimanje" if lang == "sr" else "en-downloads")
    radio_url = page_url(site, "dare-world-radio" if lang == "sr" else "en-dare-world-radio")
    acc_url = page_url(site, "pristupacnost" if lang == "sr" else "en-accessibility")
    about_url = page_url(site, "o-projektu" if lang == "sr" else "en-about")
    contact_url = page_url(site, "kontakt" if lang == "sr" else "en-contact")
    lang_url = page_url(site, "jezici" if lang == "sr" else "en-languages")

    if lang == "sr":
        title = "Dare World Radio — Početna"
        slug = "home"
        hero = wp_card(
            [
                wp_paragraph(f"<strong>{no_translate('Dare Software')}</strong> — Zvanična prezentacija"),
                wp_heading(f"{no_translate('Dare World Radio')} {no_translate(latest_ver)}", level=2),
                wp_paragraph(
                    f"Besplatan, otvorenog koda i potpuno pristupačan internet radio-plejer za "
                    f"<strong>Windows</strong>, <strong>Android</strong> i <strong>Linux</strong>. "
                    f"Ugrađeni katalog sadrži <strong>{esc(stations)} radio-stanica</strong> iz "
                    f"<strong>{esc(countries)} države</strong> i <strong>{esc(cities)} grada</strong>, "
                    f"bez reklama i bez praćenja korisnika."
                ),
                wp_buttons(
                    [
                        {"href": dl_url, "label_html": f"Preuzmi {no_translate('Dare World Radio')} {no_translate(latest_ver)}", "primary": True},
                        {"href": radio_url, "label_html": "Sve funkcionalnosti i detalji", "primary": False},
                        {"href": acc_url, "label_html": "Pristupačnost (NVDA, JAWS, TalkBack, Orca)", "primary": False},
                    ]
                ),
            ]
        )

        platform_cols: list[list[str]] = []
        for plat, short_desc in [
            (win, "Windows 10 i 11 (x64) — Setup EXE, Portable ZIP i Update ZIP. Potpuna NVDA, JAWS i Narrator pristupačnost."),
            (and_p, "Android 8.0+ — APK instalacioni paket. Potpuna Google TalkBack podrška i rad sa Bluetooth tastaturom."),
            (lin, "64-bit Linux (x86_64) — DEB, AppImage i Portable tar.gz. Nativni GTK 4 sa Orca / AT-SPI2 pristupačnošću."),
        ]:
            if not plat:
                continue
            ver = platform_latest_version(plat)
            latest_gh = f"https://github.com/{plat['repo']}/releases/latest"
            platform_cols.append(
                [
                    wp_card(
                        [
                            wp_heading(f"{esc(plat['label']['sr'])} — {no_translate(ver)}", level=3),
                            wp_paragraph(esc(short_desc)),
                            wp_buttons(
                                [
                                    {
                                        "href": latest_gh,
                                        "label_html": f"Preuzmi za {esc(plat['label']['sr'])} (otvara se u novoj kartici)",
                                        "primary": True,
                                        "external": True,
                                    }
                                ]
                            ),
                        ]
                    )
                ]
            )

        platforms_section = [
            wp_heading("Preuzimanje za sve tri platforme", level=2),
            wp_paragraph(
                f"Sve tri platforme su sinhronizovane na zvanično izdanje <strong>{no_translate(latest_ver)}</strong>. "
                f'Za direktne linkove svih instalacionih paketa i SHA-256 provere posetite stranicu <a href="{esc(dl_url)}">Preuzimanje</a>.'
            ),
            wp_columns(platform_cols),
        ]

        features_section = [
            wp_heading("Ključne mogućnosti aplikacije", level=2),
            wp_list(
                [
                    f"<strong>Ogroman ugrađeni katalog:</strong> {esc(stations)} radio-stanica iz {esc(countries)} države i {esc(cities)} grada, uključujući detaljan Balkan / Ex-YU katalog i radio-mreže.",
                    "<strong>Potpuno besplatno i otvorenog koda:</strong> Licenca GNU GPL-3.0-only, bez reklama, bez skrivenih naplata i bez praćenja korisnika.",
                    f"<strong>Napredni zvuk i snimanje:</strong> 10-pojasni ISO ekvilajzer sa {esc(eq_presets)} preseta, nezavisno snimanje emisija, zakazana snimanja, tajmer za spavanje i radio alarm.",
                    f"<strong>Višejezičnost i sinhronizacija:</strong> {esc(app_langs)} jezika interfejsa (uključujući srpsku latinicu, srpsku ćirilicu i engleski), {esc(settings_tabs)} kartica podešavanja i ujednačena istorija izmena „Šta je novo“ sa dugmetom „Kopiraj“ za svaku sekciju.",
                    "<strong>Automatsko ažuriranje:</strong> Provera i instalacija novih izdanja uz SHA-256 proveru, bez gubitka omiljenih stanica, snimaka i podešavanja.",
                ]
            ),
        ]

        acc_section = [
            wp_card(
                [
                    wp_heading("Pristupačnost bez kompromisa", level=2),
                    wp_paragraph(
                        "Dare World Radio i ova internet prezentacija izrađeni su sa posebnim fokusom na slepe i slabovide korisnike: "
                        "potpuna navigacija tastaturom bez miša, jasna hijerarhija naslova, čisti opisi dugmadi i slika, "
                        "režim visokog kontrasta i temeljno testirana podrška za <strong>NVDA</strong>, <strong>JAWS</strong>, "
                        "<strong>Windows Narrator</strong>, <strong>Google TalkBack</strong> i <strong>Orca (AT-SPI2)</strong>."
                    ),
                    wp_buttons([{"href": acc_url, "label_html": "Pročitajte detalje o pristupačnosti", "primary": False}]),
                ]
            )
        ]

        quick_nav = [
            wp_heading("Brza navigacija kroz sajt", level=2),
            wp_list(
                [
                    f'<a href="{esc(dl_url)}">Preuzimanje — Windows, Android i Linux paketi ({no_translate(latest_ver)})</a>',
                    f'<a href="{esc(radio_url)}">Dare World Radio — detaljan pregled funkcija i tehničkih podataka</a>',
                    f'<a href="{esc(acc_url)}">Pristupačnost — NVDA, JAWS, TalkBack, Orca i navigacija tastaturom</a>',
                    f'<a href="{esc(about_url)}">O projektu i brendu Dare Software</a>',
                    f'<a href="{esc(contact_url)}">Zajednica, podrška i kontakt</a>',
                    f'<a href="{esc(lang_url)}">Jezici sajta (Srpski, English i budući jezici)</a>',
                ]
            ),
        ]
    else:
        title = "Dare World Radio — Home"
        slug = "en"
        hero = wp_card(
            [
                wp_paragraph(f"<strong>{no_translate('Dare Software')}</strong> — Official Website"),
                wp_heading(f"{no_translate('Dare World Radio')} {no_translate(latest_ver)}", level=2),
                wp_paragraph(
                    f"Free, open-source, and fully accessible worldwide internet radio player for "
                    f"<strong>Windows</strong>, <strong>Android</strong>, and <strong>Linux</strong>. "
                    f"Includes a built-in catalog of <strong>{esc(stations)} radio stations</strong> across "
                    f"<strong>{esc(countries)} countries</strong> and <strong>{esc(cities)} cities</strong>, "
                    f"with no ads and no user tracking."
                ),
                wp_buttons(
                    [
                        {"href": dl_url, "label_html": f"Download {no_translate('Dare World Radio')} {no_translate(latest_ver)}", "primary": True},
                        {"href": radio_url, "label_html": "Explore Features & Specifications", "primary": False},
                        {"href": acc_url, "label_html": "Accessibility (NVDA, JAWS, TalkBack, Orca)", "primary": False},
                    ]
                ),
            ]
        )

        platform_cols = []
        for plat, short_desc in [
            (win, "Windows 10 & 11 (x64) — Setup EXE, Portable ZIP, and Update ZIP. Full NVDA, JAWS, and Narrator accessibility."),
            (and_p, "Android 8.0+ — APK installer package. Complete Google TalkBack support and Bluetooth keyboard navigation."),
            (lin, "64-bit Linux (x86_64) — DEB, AppImage, and Portable tar.gz. Native GTK 4 with Orca / AT-SPI2 accessibility."),
        ]:
            if not plat:
                continue
            ver = platform_latest_version(plat)
            latest_gh = f"https://github.com/{plat['repo']}/releases/latest"
            platform_cols.append(
                [
                    wp_card(
                        [
                            wp_heading(f"{esc(plat['label']['en'])} — {no_translate(ver)}", level=3),
                            wp_paragraph(esc(short_desc)),
                            wp_buttons(
                                [
                                    {
                                        "href": latest_gh,
                                        "label_html": f"Download for {esc(plat['label']['en'])} (opens in a new tab)",
                                        "primary": True,
                                        "external": True,
                                    }
                                ]
                            ),
                        ]
                    )
                ]
            )

        platforms_section = [
            wp_heading("Download for All Three Platforms", level=2),
            wp_paragraph(
                f"All three platforms are synchronized on the official <strong>{no_translate(latest_ver)}</strong> release. "
                f'Visit the <a href="{esc(dl_url)}">Downloads page</a> for direct installer links and SHA-256 verification files.'
            ),
            wp_columns(platform_cols),
        ]

        features_section = [
            wp_heading("Key Application Features", level=2),
            wp_list(
                [
                    f"<strong>Extensive Built-In Catalog:</strong> {esc(stations)} radio stations across {esc(countries)} countries and {esc(cities)} cities, including an extensive Balkan / Ex-YU catalog and radio networks.",
                    "<strong>Completely Free &amp; Open Source:</strong> Licensed under GNU GPL-3.0-only, with zero ads, zero paywalls, and zero user tracking.",
                    f"<strong>Advanced Audio &amp; Recording:</strong> 10-band ISO equalizer with {esc(eq_presets)} presets, independent live recording, scheduled recording, sleep timer, and radio alarm.",
                    f"<strong>Multilingual &amp; Synchronized:</strong> {esc(app_langs)} interface languages (including English, Serbian Latin, and Serbian Cyrillic), {esc(settings_tabs)} settings tabs, and unified per-section What's New history with dedicated Copy buttons.",
                    "<strong>Safe Automatic Updates:</strong> Built-in update checks with SHA-256 verification that never overwrite your favorites, recordings, or preferences.",
                ]
            ),
        ]

        acc_section = [
            wp_card(
                [
                    wp_heading("Accessibility Without Compromise", level=2),
                    wp_paragraph(
                        "Both Dare World Radio and this official website are engineered for blind and low-vision users: "
                        "complete keyboard-only navigation, clean heading hierarchy, descriptive button and image labels, "
                        "high-contrast support, and tested compatibility with <strong>NVDA</strong>, <strong>JAWS</strong>, "
                        "<strong>Windows Narrator</strong>, <strong>Google TalkBack</strong>, and <strong>Orca (AT-SPI2)</strong>."
                    ),
                    wp_buttons([{"href": acc_url, "label_html": "Read Full Accessibility Details", "primary": False}]),
                ]
            )
        ]

        quick_nav = [
            wp_heading("Quick Site Navigation", level=2),
            wp_list(
                [
                    f'<a href="{esc(dl_url)}">Downloads — Windows, Android, and Linux packages ({no_translate(latest_ver)})</a>',
                    f'<a href="{esc(radio_url)}">Dare World Radio — Detailed Features &amp; Technical Overview</a>',
                    f'<a href="{esc(acc_url)}">Accessibility — NVDA, JAWS, TalkBack, Orca &amp; Keyboard Navigation</a>',
                    f'<a href="{esc(about_url)}">About the Project &amp; Dare Software Brand</a>',
                    f'<a href="{esc(contact_url)}">Community, Support &amp; Contact</a>',
                    f'<a href="{esc(lang_url)}">Website Languages (Srpski, English &amp; Future Languages)</a>',
                ]
            ),
        ]

    blocks = [
        nav,
        hero,
        banner,
        *platforms_section,
        wp_separator(),
        *features_section,
        *acc_section,
        *quick_nav,
        wp_separator(),
        *render_communities_blocks(communities_cfg, lang, heading_level=2),
    ]
    return {"slug": slug, "title": title, "content": "\n\n".join(b for b in blocks if b)}


def render_downloads_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    radio = get_radio_project(projects)
    nav = render_language_bar(site, lang, "preuzimanje", "en-downloads")
    slug = "preuzimanje" if lang == "sr" else "en-downloads"
    title = "Preuzimanje — Dare World Radio" if lang == "sr" else "Downloads — Dare World Radio"

    if lang == "sr":
        intro = wp_paragraph(
            f"Preuzmite zvanična, stabilna izdanja aplikacije <strong>{no_translate('Dare World Radio')}</strong> "
            f"direktno sa zvaničnih GitHub repozitorijuma autora Darka Tadića (<strong>{no_translate('Dare Software')}</strong>). "
            "Svi paketi su potpuno besplatni, otvorenog koda (GNU GPL-3.0-only) i proverljivi pomoću SHA-256 kontrolnih zbirova."
        )
        verify_note = wp_card(
            [
                wp_heading("Bezbednost i verifikacija fajlova", level=2),
                wp_paragraph(
                    "Svako zvanično izdanje za Windows, Android i Linux sadrži fajl <code>SHA256SUMS.txt</code> kako biste mogli "
                    "da proverite integritet preuzetog paketa. Aplikacija takođe poseduje ugrađeno automatsko ažuriranje koje čuva "
                    "sve vaše omiljene stanice, snimke i podešavanja."
                ),
            ]
        )
    else:
        intro = wp_paragraph(
            f"Download official stable releases of <strong>{no_translate('Dare World Radio')}</strong> "
            f"directly from Darko Tadić's official GitHub repositories (<strong>{no_translate('Dare Software')}</strong>). "
            "All packages are completely free, open-source (GNU GPL-3.0-only), and verifiable via SHA-256 checksums."
        )
        verify_note = wp_card(
            [
                wp_heading("Security & File Verification", level=2),
                wp_paragraph(
                    "Every official Windows, Android, and Linux release includes a <code>SHA256SUMS.txt</code> file so you can "
                    "verify package integrity. The application also includes built-in automatic updates that preserve all of your "
                    "favorites, recordings, and settings."
                ),
            ]
        )

    platform_cards = [
        render_platform_download_section(plat, lang, heading_level=2, include_release_notes=True)
        for plat in radio.get("platforms", [])
    ]

    blocks = [nav, intro, *platform_cards, verify_note]
    return {"slug": slug, "title": title, "content": "\n\n".join(b for b in blocks if b)}


def render_project_page(
    site: dict[str, Any],
    project: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    sr_slug = project["slug"]["sr"]
    en_slug = project["slug"]["en"]
    slug = sr_slug if lang == "sr" else en_slug
    title = f"{project['name']} — Pregled funkcionalnosti" if lang == "sr" else f"{project['name']} — Features & Overview"
    nav = render_language_bar(site, lang, sr_slug, en_slug)

    promo_img = render_image_figure(media_map, project.get("featured_image", ""), lang)
    win_img = render_image_figure(media_map, "dare-world-radio-windows-screen.png", lang)
    and_img = render_image_figure(media_map, "dare-world-radio-android-screen.png", lang)

    stats = project.get("verified_stats", {})
    stations = format_int(stats.get("station_count", 85002), lang)
    countries = format_int(stats.get("country_count", 244), lang)
    cities = format_int(stats.get("city_count", 3972), lang)
    app_langs = str(stats.get("interface_languages", 27))
    settings_tabs = str(stats.get("settings_tabs", 30))
    eq_presets = str(stats.get("equalizer_presets", 18))
    dl_url = page_url(site, "preuzimanje" if lang == "sr" else "en-downloads")

    blocks: list[str] = [nav, promo_img]

    if lang == "sr":
        blocks.extend(
            [
                wp_heading("O aplikaciji Dare World Radio", level=2),
                wp_paragraph(esc(project["long_description"]["sr"])),
                wp_heading("Proverene tehničke karakteristike", level=2),
                wp_list(
                    [
                        f"<strong>Katalog stanica:</strong> {esc(stations)} ugrađenih radio-stanica iz {esc(countries)} države i {esc(cities)} grada, uključujući Balkan / Ex-YU kategoriju i radio-mreže.",
                        f"<strong>Zvuk i obrada:</strong> LibVLC (Windows/Linux) i AndroidX Media3 (Android), 10-pojasni ISO ekvilajzer sa {esc(eq_presets)} preseta, normalizacija zvuka, Mono/Stereo i stereo balans.",
                        "<strong>Snimanje programa:</strong> Nezavisno snimanje bez prekida reprodukcije (MP3, AAC, OGG, WAV; na desktop verzijama i FLAC/Opus), zakazano snimanje, tajmer za spavanje i radio alarm.",
                        f"<strong>Podešavanja i lokalizacija:</strong> {esc(settings_tabs)} funkcionalnih kartica podešavanja i {esc(app_langs)} jezika interfejsa sinhronizovanih na Windows, Android i Linux verziji.",
                        "<strong>Tehnologije po platformi:</strong> Windows (.NET / WPF / LibVLCSharp / SQLite FTS5), Android (Kotlin / Jetpack Compose / Media3 / SQLite FTS5), Linux (GTK 4 / LibVLC / PipeWire / PulseAudio / ALSA).",
                        f'<strong>Licenca:</strong> {no_translate(project.get("license", "GNU GPL-3.0-only"))}.',
                        f'<strong>Politika privatnosti:</strong> <a href="{esc(project["privacy_policy_url"])}" target="_blank" rel="noopener noreferrer">{no_translate(project["privacy_policy_url"])} (otvara se u novoj kartici)</a>',
                    ]
                ),
                wp_buttons([{"href": dl_url, "label_html": "Idi na stranicu za preuzimanje (Windows, Android, Linux)", "primary": True}]),
            ]
        )
        if win_img or and_img:
            blocks.append(wp_heading("Prikaz aplikacije", level=2))
            if win_img:
                blocks.append(win_img)
            if and_img:
                blocks.append(and_img)
        blocks.append(wp_heading("Podržane platforme i najnovija izdanja", level=2))
    else:
        blocks.extend(
            [
                wp_heading("About Dare World Radio", level=2),
                wp_paragraph(esc(project["long_description"]["en"])),
                wp_heading("Verified Technical Specifications", level=2),
                wp_list(
                    [
                        f"<strong>Station Catalog:</strong> {esc(stations)} built-in radio stations across {esc(countries)} countries and {esc(cities)} cities, including a rich Balkan / Ex-YU category and radio networks.",
                        f"<strong>Audio Engine:</strong> LibVLC (Windows/Linux) and AndroidX Media3 (Android), 10-band ISO equalizer with {esc(eq_presets)} presets, volume normalization, Mono/Stereo, and stereo balance.",
                        "<strong>Radio Recording:</strong> Independent recording without interrupting playback (MP3, AAC, OGG, WAV; plus FLAC/Opus on desktop), scheduled recording, sleep timer, and radio alarm.",
                        f"<strong>Settings &amp; Localization:</strong> {esc(settings_tabs)} structured settings tabs and {esc(app_langs)} interface languages synchronized across Windows, Android, and Linux.",
                        "<strong>Platform Stack:</strong> Windows (.NET / WPF / LibVLCSharp / SQLite FTS5), Android (Kotlin / Jetpack Compose / Media3 / SQLite FTS5), Linux (GTK 4 / LibVLC / PipeWire / PulseAudio / ALSA).",
                        f'<strong>License:</strong> {no_translate(project.get("license", "GNU GPL-3.0-only"))}.',
                        f'<strong>Privacy Policy:</strong> <a href="{esc(project["privacy_policy_url"])}" target="_blank" rel="noopener noreferrer">{no_translate(project["privacy_policy_url"])} (opens in a new tab)</a>',
                    ]
                ),
                wp_buttons([{"href": dl_url, "label_html": "Go to Downloads Page (Windows, Android, Linux)", "primary": True}]),
            ]
        )
        if win_img or and_img:
            blocks.append(wp_heading("Application Previews", level=2))
            if win_img:
                blocks.append(win_img)
            if and_img:
                blocks.append(and_img)
        blocks.append(wp_heading("Supported Platforms & Latest Releases", level=2))

    for plat in project.get("platforms", []):
        blocks.append(render_platform_download_section(plat, lang, heading_level=3, include_release_notes=False))

    return {"slug": slug, "title": title, "content": "\n\n".join(b for b in blocks if b)}


def render_accessibility_page(
    site: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    nav = render_language_bar(site, lang, "pristupacnost", "en-accessibility")
    slug = "pristupacnost" if lang == "sr" else "en-accessibility"
    title = "Pristupačnost — Dare World Radio" if lang == "sr" else "Accessibility — Dare World Radio"
    contact_url = page_url(site, "kontakt" if lang == "sr" else "en-contact")

    if lang == "sr":
        blocks = [
            nav,
            wp_paragraph(
                "Pristupačnost nije naknadni dodatak u projektima brenda <strong>Dare Software</strong> — ona je temelj dizajna "
                "aplikacije <strong>Dare World Radio</strong> i ove zvanične internet prezentacije. Cilj je ravnopravno, brzo i "
                "udobno korišćenje za slepe, slabovide i sve korisnike koji rade isključivo tastaturom."
            ),
            wp_heading("Pristupačnost u aplikaciji Dare World Radio", level=2),
            wp_columns(
                [
                    [
                        wp_card(
                            [
                                wp_heading("Windows (NVDA, JAWS, Narrator)", level=3),
                                wp_list(
                                    [
                                        "Potpuna podrška za NVDA, JAWS i Windows Narrator putem čistog UI Automation (UIA) stabla.",
                                        "Upravljanje svim funkcijama tastaturom bez potrebe za mišem.",
                                        "Režim visokog kontrasta (AAA), tamna, svetla i sistemska tema.",
                                        "Govorne potvrde važnih radnji (uključujući kopiranje beleški u kartici „Šta je novo“) i tihi ekran pokretanja koji ne otima fokus čitaču ekrana.",
                                    ]
                                ),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("Android (Google TalkBack)", level=3),
                                wp_list(
                                    [
                                        "Detaljni TalkBack opisi za svaku kontrolu, uključujući oznake verzije i sekcije na svakom dugmetu „Kopiraj“.",
                                        "Velike dodirne površine (najmanje 48 dp) i logičan redosled fokusa.",
                                        "Podrška za Bluetooth tastaturu i bezbedna početna jačina zvuka sa mekim pojačavanjem.",
                                        "Režim visokog kontrasta usklađen sa sistemskim podešavanjima.",
                                    ]
                                ),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("Linux (Orca / AT-SPI2)", level=3),
                                wp_list(
                                    [
                                        "Nativni GTK 4 widget-i sa potpunim AT-SPI2 stablom i govornim objavama (gtk_accessible_announce).",
                                        "Potpuno upravljanje tastaturom bez miša kroz svih 30 kartica podešavanja.",
                                        "Ugrađena zaštita od sukoba sa Orca sistemskim prečicama (Insert, CapsLock, Alt+Super+S).",
                                        "Jasni nazivi svih dugmadi i govorna potvrda pri kopiranju u međuspremnik.",
                                    ]
                                ),
                            ]
                        )
                    ],
                ]
            ),
            wp_heading("Pristupačnost ove internet prezentacije", level=2),
            wp_list(
                [
                    "<strong>Potpuna navigacija tastaturom:</strong> Svi linkovi, meniji i dugmad dostupni su tasterima Tab, Shift+Tab, Enter i Space sa jasno vidljivim fokusom.",
                    "<strong>Pravilna hijerarhija naslova:</strong> Svaka stranica ima jedan glavni naslov (H1) i logičnu strukturu podnaslova (H2, H3, H4) za brzo kretanje u NVDA (taster H) i JAWS čitačima.",
                    "<strong>Opisni nazivi linkova i dugmadi:</strong> Nema neimenovanih kontrola niti nejasnih linkova; spoljašnji linkovi jasno naznačavaju kada se otvaraju u novoj kartici.",
                    "<strong>ALT opisi slika i visok kontrast:</strong> Svaka slika ima jasan opisni ALT tekst, a boje teme pružaju visok kontrast čitljivosti.",
                    "<strong>Bez nametljivih skripti:</strong> Stranice koriste čist, semantički WordPress sadržaj bez pop-up prozora i nepristupačnih dodataka.",
                ]
            ),
            wp_card(
                [
                    wp_heading("Korisne NVDA prečice za kretanje po sajtu", level=2),
                    wp_list(
                        [
                            "<strong>H / Shift+H:</strong> sledeći ili prethodni naslov na stranici.",
                            "<strong>K / Shift+K:</strong> sledeći ili prethodni link.",
                            "<strong>Tab / Shift+Tab:</strong> kretanje kroz interaktivne linkove i dugmad.",
                            "<strong>NVDA+F7:</strong> lista svih naslova, linkova i orijentira na stranici.",
                        ]
                    ),
                    wp_paragraph(
                        f'Ako primetite bilo kakvu prepreku u pristupačnosti sajta ili aplikacije, molimo vas da nam javite putem stranice <a href="{esc(contact_url)}">Zajednica i kontakt</a>.'
                    ),
                ]
            ),
        ]
    else:
        blocks = [
            nav,
            wp_paragraph(
                "Accessibility is not an afterthought in <strong>Dare Software</strong> projects — it is the foundation of "
                "<strong>Dare World Radio</strong> and this official website. Our goal is fast, equal, and comfortable use "
                "for blind, low-vision, and keyboard-only users."
            ),
            wp_heading("Accessibility in Dare World Radio", level=2),
            wp_columns(
                [
                    [
                        wp_card(
                            [
                                wp_heading("Windows (NVDA, JAWS, Narrator)", level=3),
                                wp_list(
                                    [
                                        "Full support for NVDA, JAWS, and Windows Narrator via a clean UI Automation (UIA) tree.",
                                        "Complete keyboard-only operation for every feature without requiring a mouse.",
                                        "AAA High Contrast mode alongside Dark, Light, and System themes.",
                                        "Spoken confirmations for key actions (including per-section Copy in What's New) and a silent startup splash that never steals focus.",
                                    ]
                                ),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("Android (Google TalkBack)", level=3),
                                wp_list(
                                    [
                                        "Detailed TalkBack content descriptions on every control, including version-qualified labels on every Copy button.",
                                        "Accessible 48dp minimum touch targets and logical focus order.",
                                        "Bluetooth keyboard support and safe startup playback volume with soft fade-in.",
                                        "High-contrast theme support aligned with system accessibility settings.",
                                    ]
                                ),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("Linux (Orca / AT-SPI2)", level=3),
                                wp_list(
                                    [
                                        "Native GTK 4 widgets with a complete AT-SPI2 tree and spoken announcements (gtk_accessible_announce).",
                                        "Full keyboard-only control across all 30 settings tabs.",
                                        "Built-in protection against conflicts with Orca shortcuts (Insert, CapsLock, Alt+Super+S).",
                                        "Clear accessible button labels and spoken clipboard confirmation.",
                                    ]
                                ),
                            ]
                        )
                    ],
                ]
            ),
            wp_heading("Accessibility of This Website", level=2),
            wp_list(
                [
                    "<strong>Full Keyboard Navigation:</strong> Every menu item, link, and button is reachable with Tab, Shift+Tab, Enter, and Space with a clearly visible focus indicator.",
                    "<strong>Semantic Heading Structure:</strong> Each page uses a single main heading (H1) followed by properly nested H2, H3, and H4 headings for rapid screen-reader navigation.",
                    "<strong>Descriptive Controls &amp; Links:</strong> Zero unlabeled controls or vague link text; external links explicitly indicate when they open in a new tab.",
                    "<strong>Complete ALT Text &amp; High Contrast:</strong> Every image carries descriptive ALT text, and color combinations maintain strong visual contrast.",
                    "<strong>Clean Semantic Markup:</strong> Built with standard accessible WordPress blocks without intrusive pop-ups or inaccessible scripts.",
                ]
            ),
            wp_card(
                [
                    wp_heading("Helpful NVDA Navigation Shortcuts", level=2),
                    wp_list(
                        [
                            "<strong>H / Shift+H:</strong> jump to the next or previous heading.",
                            "<strong>K / Shift+K:</strong> jump to the next or previous link.",
                            "<strong>Tab / Shift+Tab:</strong> move between interactive links and buttons.",
                            "<strong>NVDA+F7:</strong> open the Elements List for headings, links, and landmarks.",
                        ]
                    ),
                    wp_paragraph(
                        f'If you encounter any accessibility barrier on this website or in the application, please let us know via the <a href="{esc(contact_url)}">Community &amp; Contact page</a>.'
                    ),
                ]
            ),
        ]

    return {"slug": slug, "title": title, "content": "\n\n".join(blocks)}


def render_about_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    ecosystem_projects: list[dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    radio = get_radio_project(projects)
    nav = render_language_bar(site, lang, "o-projektu", "en-about")
    slug = "o-projektu" if lang == "sr" else "en-about"
    title = "O projektu i Dare Software" if lang == "sr" else "About & Dare Software"
    dl_url = page_url(site, "preuzimanje" if lang == "sr" else "en-downloads")

    if lang == "sr":
        blocks = [
            nav,
            wp_heading(f"Brend {no_translate('Dare Software')}", level=2),
            wp_paragraph(
                f"<strong>{no_translate('Dare Software')}</strong> je nezavisni softverski projekat autora "
                f"<strong>{esc(site['author'])}</strong> posvećen razvoju besplatnih, pouzdanih i potpuno pristupačnih "
                "aplikacija otvorenog koda. Naša misija je da savremeni digitalni alati budu jednako dostupni svima — bez "
                "reklama, bez prikupljanja ličnih podataka i sa beskompromisnom podrškom za čitače ekrana i rad tastaturom."
            ),
            wp_heading(f"O projektu {no_translate('Dare World Radio')}", level=2),
            wp_paragraph(esc(radio["long_description"]["sr"])),
            wp_heading("Otvoreni kod, licenca i privatnost", level=2),
            wp_list(
                [
                    f"<strong>Autor i nosilac autorskih prava:</strong> {esc(site['author'])} ({no_translate('Dare Software')}).",
                    f"<strong>Licenca:</strong> {no_translate('GNU General Public License v3.0 only (GPL-3.0-only)')} — izvorni kod je javno dostupan na GitHubu.",
                    f'<strong>Politika privatnosti:</strong> <a href="{esc(radio["privacy_policy_url"])}" target="_blank" rel="noopener noreferrer">{no_translate(radio["privacy_policy_url"])} (otvara se u novoj kartici)</a>.',
                    "<strong>Bez telemetrije i reklama:</strong> Aplikacija ne sadrži reklame i ne prati korisnike.",
                ]
            ),
            wp_buttons([{"href": dl_url, "label_html": "Preuzmi Dare World Radio", "primary": True}]),
        ]
        if ecosystem_projects:
            blocks.append(wp_separator())
            blocks.append(wp_heading(f"Ostali otvoreni projekti iz {no_translate('Dare Software')} ekosistema", level=2))
            eco_items = []
            for eco in ecosystem_projects:
                eco_url = f"https://github.com/{eco['repo']}"
                eco_items.append(
                    f'<strong><a href="{esc(eco_url)}" target="_blank" rel="noopener noreferrer">{no_translate(eco["name"])} (GitHub, otvara se u novoj kartici)</a>:</strong> '
                    f'{esc(eco["description"]["sr"])}'
                )
            blocks.append(wp_list(eco_items))
    else:
        blocks = [
            nav,
            wp_heading(f"The {no_translate('Dare Software')} Brand", level=2),
            wp_paragraph(
                f"<strong>{no_translate('Dare Software')}</strong> is an independent software initiative created by "
                f"<strong>{esc(site['author'])}</strong> dedicated to building free, reliable, and genuinely accessible "
                "open-source applications. Our mission is to make modern digital tools equally usable by everyone — with "
                "no ads, no user tracking, and first-class support for screen readers and keyboard navigation."
            ),
            wp_heading(f"About {no_translate('Dare World Radio')}", level=2),
            wp_paragraph(esc(radio["long_description"]["en"])),
            wp_heading("Open Source, Licensing & Privacy", level=2),
            wp_list(
                [
                    f"<strong>Author &amp; Copyright Holder:</strong> {esc(site['author'])} ({no_translate('Dare Software')}).",
                    f"<strong>License:</strong> {no_translate('GNU General Public License v3.0 only (GPL-3.0-only)')} — source code is publicly available on GitHub.",
                    f'<strong>Privacy Policy:</strong> <a href="{esc(radio["privacy_policy_url"])}" target="_blank" rel="noopener noreferrer">{no_translate(radio["privacy_policy_url"])} (opens in a new tab)</a>.',
                    "<strong>No Ads &amp; No Tracking:</strong> The application contains no advertisements and does not track users.",
                ]
            ),
            wp_buttons([{"href": dl_url, "label_html": "Download Dare World Radio", "primary": True}]),
        ]
        if ecosystem_projects:
            blocks.append(wp_separator())
            blocks.append(wp_heading(f"Other Open-Source Projects in the {no_translate('Dare Software')} Ecosystem", level=2))
            eco_items = []
            for eco in ecosystem_projects:
                eco_url = f"https://github.com/{eco['repo']}"
                eco_items.append(
                    f'<strong><a href="{esc(eco_url)}" target="_blank" rel="noopener noreferrer">{no_translate(eco["name"])} (GitHub, opens in a new tab)</a>:</strong> '
                    f'{esc(eco["description"]["en"])}'
                )
            blocks.append(wp_list(eco_items))

    return {"slug": slug, "title": title, "content": "\n\n".join(blocks)}


def render_contact_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    communities_cfg: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    radio = get_radio_project(projects)
    nav = render_language_bar(site, lang, "kontakt", "en-contact")
    slug = "kontakt" if lang == "sr" else "en-contact"
    title = "Zajednica i kontakt" if lang == "sr" else "Community & Contact"
    email = site.get("contact_email", "dare.tadija@gmail.com")
    author_tg = site.get("author_telegram", "https://t.me/Dare988")

    blocks: list[str] = [nav]
    blocks.extend(render_communities_blocks(communities_cfg, lang, heading_level=2))
    blocks.append(wp_separator())

    if lang == "sr":
        blocks.append(wp_heading("Direktan kontakt autora", level=2))
        blocks.append(
            wp_list(
                [
                    f'<strong>E-mail podrška:</strong> <a href="mailto:{esc(email)}">{no_translate(email)}</a>',
                    f'<strong>Autor na Telegramu ({esc(site["author"])}):</strong> <a href="{esc(author_tg)}" target="_blank" rel="noopener noreferrer">{no_translate(author_tg)} (otvara se u novoj kartici)</a>',
                ]
            )
        )
        blocks.append(wp_heading("Prijava problema i predlozi (GitHub Issues)", level=2))
        blocks.append(
            wp_paragraph(
                "Za prijavu tehničkog problema, neispravne radio-stanice ili predlog nove mogućnosti, koristite zvanični "
                "GitHub Issues sistem odgovarajuće platforme:"
            )
        )
    else:
        blocks.append(wp_heading("Direct Author Contact", level=2))
        blocks.append(
            wp_list(
                [
                    f'<strong>Support Email:</strong> <a href="mailto:{esc(email)}">{no_translate(email)}</a>',
                    f'<strong>Author on Telegram ({esc(site["author"])}):</strong> <a href="{esc(author_tg)}" target="_blank" rel="noopener noreferrer">{no_translate(author_tg)} (opens in a new tab)</a>',
                ]
            )
        )
        blocks.append(wp_heading("Bug Reports & Feature Requests (GitHub Issues)", level=2))
        blocks.append(
            wp_paragraph(
                "To report a bug, submit a broken radio stream, or request a new feature, please open an issue on the "
                "official GitHub repository for your platform:"
            )
        )

    issue_items = []
    for plat in radio.get("platforms", []):
        issues_url = f"https://github.com/{plat['repo']}/issues"
        new_tab = "otvara se u novoj kartici" if lang == "sr" else "opens in a new tab"
        issue_items.append(
            f'<strong>{no_translate(radio["name"])} — {esc(plat["label"][lang])}:</strong> '
            f'<a href="{esc(issues_url)}" target="_blank" rel="noopener noreferrer">{no_translate(issues_url)} ({new_tab})</a>'
        )
    blocks.append(wp_list(issue_items))

    return {"slug": slug, "title": title, "content": "\n\n".join(blocks)}


def render_languages_page(
    site: dict[str, Any],
    languages_cfg: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    nav = render_language_bar(site, lang, "jezici", "en-languages")
    slug = "jezici" if lang == "sr" else "en-languages"
    title = "Jezici i višejezična podrška" if lang == "sr" else "Languages & Multilingual Support"
    page_slugs = languages_cfg.get("page_slugs", {})

    sr_pages = [
        ("Početna stranica", page_url(site, page_slugs.get("home", {}).get("sr", "home"))),
        ("Preuzimanje (Windows, Android, Linux)", page_url(site, page_slugs.get("downloads", {}).get("sr", "preuzimanje"))),
        ("Dare World Radio — pregled", page_url(site, page_slugs.get("radio", {}).get("sr", "dare-world-radio"))),
        ("Pristupačnost", page_url(site, page_slugs.get("accessibility", {}).get("sr", "pristupacnost"))),
        ("O projektu i Dare Software", page_url(site, page_slugs.get("about", {}).get("sr", "o-projektu"))),
        ("Zajednica i kontakt", page_url(site, page_slugs.get("contact", {}).get("sr", "kontakt"))),
    ]
    en_pages = [
        ("Home", page_url(site, page_slugs.get("home", {}).get("en", "en"))),
        ("Downloads (Windows, Android, Linux)", page_url(site, page_slugs.get("downloads", {}).get("en", "en-downloads"))),
        ("Dare World Radio — Overview", page_url(site, page_slugs.get("radio", {}).get("en", "en-dare-world-radio"))),
        ("Accessibility", page_url(site, page_slugs.get("accessibility", {}).get("en", "en-accessibility"))),
        ("About & Dare Software", page_url(site, page_slugs.get("about", {}).get("en", "en-about"))),
        ("Community & Contact", page_url(site, page_slugs.get("contact", {}).get("en", "en-contact"))),
    ]

    planned = languages_cfg.get("planned_languages", [])

    if lang == "sr":
        blocks = [
            nav,
            wp_heading("Aktivne zvanične jezičke verzije sajta", level=2),
            wp_paragraph(
                "Svaka aktivna jezička verzija ovog sajta ima kompletan, pažljivo preveden sadržaj bez nedovršenih "
                "automatskih prevoda. Na vrhu svake stranice nalazi se traka za trenutno prebacivanje jezika."
            ),
            wp_columns(
                [
                    [
                        wp_card(
                            [
                                wp_heading("Srpski (latinica) — kompletno", level=3),
                                wp_list([f'<a href="{esc(u)}" hreflang="sr" lang="sr">{esc(lbl)}</a>' for lbl, u in sr_pages]),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("English — complete", level=3),
                                wp_list([f'<a href="{esc(u)}" hreflang="en" lang="en">{esc(lbl)}</a>' for lbl, u in en_pages]),
                            ]
                        )
                    ],
                ]
            ),
            wp_heading("Proširiva struktura za nove jezike", level=2),
            wp_paragraph(
                "Struktura sajta je modularno organizovana preko konfiguracije <code>config/languages.json</code> i jasnog "
                "obrasca URL adresa sa prefiksom jezika (npr. <code>/en/</code>, <code>/de/</code>, <code>/hr/</code>). "
                "To omogućava da se u budućnosti bez ikakvih WordPress dodataka dodaju novi kompletno prevedeni jezici "
                "uz automatsko povezivanje u traci za izbor jezika."
            ),
            wp_heading("Planirani jezici za buduća proširenja sajta", level=3),
            wp_list([f"{esc(item['native_name'])} ({esc(item['english_name'])}) — prefiks <code>/{esc(item['prefix'])}/</code>" for item in planned]),
            wp_card(
                [
                    wp_heading("Jezici unutar same aplikacije Dare World Radio", level=2),
                    wp_paragraph(
                        "Sama aplikacija <strong>Dare World Radio</strong> (verzija 4.7.0 na Windowsu, Androidu i Linuxu) već "
                        "podržava <strong>27 jezika interfejsa</strong>, uključujući srpsku latinicu, srpsku ćirilicu, engleski, "
                        "hrvatski, bosanski, slovenački, nemački, francuski, španski, ruski, arapski (RTL) i druge."
                    ),
                ]
            ),
        ]
    else:
        blocks = [
            nav,
            wp_heading("Active Official Website Languages", level=2),
            wp_paragraph(
                "Every active language version of this website provides complete, carefully translated content rather than "
                "unfinished machine translations. Every page includes a language bar at the top for direct switching."
            ),
            wp_columns(
                [
                    [
                        wp_card(
                            [
                                wp_heading("English — Complete", level=3),
                                wp_list([f'<a href="{esc(u)}" hreflang="en" lang="en">{esc(lbl)}</a>' for lbl, u in en_pages]),
                            ]
                        )
                    ],
                    [
                        wp_card(
                            [
                                wp_heading("Srpski (latinica) — Kompletno", level=3),
                                wp_list([f'<a href="{esc(u)}" hreflang="sr" lang="sr">{esc(lbl)}</a>' for lbl, u in sr_pages]),
                            ]
                        )
                    ],
                ]
            ),
            wp_heading("Extensible Architecture for Future Languages", level=2),
            wp_paragraph(
                "The site structure is organized modularly through <code>config/languages.json</code> and a predictable "
                "language-prefixed URL scheme (such as <code>/en/</code>, <code>/de/</code>, <code>/hr/</code>). "
                "This makes it straightforward to add new fully translated languages on WordPress.com Free without paid plugins."
            ),
            wp_heading("Planned Languages for Future Website Editions", level=3),
            wp_list([f"{esc(item['native_name'])} ({esc(item['english_name'])}) — prefix <code>/{esc(item['prefix'])}/</code>" for item in planned]),
            wp_card(
                [
                    wp_heading("Languages Inside Dare World Radio", level=2),
                    wp_paragraph(
                        "The <strong>Dare World Radio</strong> application itself (version 4.7.0 across Windows, Android, and Linux) "
                        "already ships with <strong>27 interface languages</strong>, including English, Serbian Latin, Serbian Cyrillic, "
                        "Croatian, Bosnian, Slovenian, German, French, Spanish, Russian, Arabic (RTL), and more."
                    ),
                ]
            ),
        ]

    return {"slug": slug, "title": title, "content": "\n\n".join(blocks)}


# ---------------------------------------------------------------------------
# Release Announcement Posts (Automated GitHub Releases -> WordPress)
# ---------------------------------------------------------------------------


def render_release_post(
    site: dict[str, Any],
    project: dict[str, Any],
    platform: dict[str, Any],
    release: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    lang: str,
) -> dict[str, Any]:
    tag = release["tag_name"]
    clean_tag = re.sub(r"[^a-zA-Z0-9.-]+", "-", tag).strip("-").lower()
    plat_id = platform["id"]
    proj_id = project["id"]
    base = site["wordpress_url"].rstrip("/")

    sr_slug = f"{proj_id}-{plat_id}-{clean_tag}-sr"
    en_slug = f"{proj_id}-{plat_id}-{clean_tag}-en"
    slug = sr_slug if lang == "sr" else en_slug

    plat_label = platform["label"][lang]
    pub_date = format_date(release.get("published_at", ""), lang)
    img_html = render_image_figure(media_map, project.get("featured_image", ""), lang)
    bullets = extract_language_section(release.get("body", ""), lang)

    if lang == "sr":
        title = f"{project['name']} {tag} ({plat_label}) — novo stabilno izdanje"
        other_link = wp_card(
            [
                wp_paragraph(
                    f'<strong>Jezik objave:</strong> Srpski (latinica) | '
                    f'<a href="{esc(base)}/{esc(en_slug)}/" hreflang="en" lang="en">Read this release in English</a>'
                )
            ]
        )
        intro = wp_paragraph(
            f"Objavljena je nova stabilna verzija aplikacije <strong>{no_translate(project['name'])}</strong> "
            f"({no_translate(tag)}) za platformu <strong>{esc(plat_label)}</strong> (datum objave: {esc(pub_date)})."
        )
        dl_heading = wp_heading("Preuzimanje (zvanični GitHub fajlovi)", level=2)
        notes_heading = wp_heading(f"Šta je novo u verziji {no_translate(tag)}", level=2)
        links_heading = wp_heading("Zvanični linkovi", level=2)
        dl_page = page_url(site, "preuzimanje")
        footer_links = wp_list(
            [
                f'<a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">Zvanična GitHub stranica izdanja ({no_translate(tag)}, otvara se u novoj kartici)</a>',
                f'<a href="{esc(dl_page)}">Stranica za preuzimanje — {no_translate(project["name"])}</a>',
                f'<a href="https://github.com/{esc(platform["repo"])}/issues" target="_blank" rel="noopener noreferrer">Prijavi problem ili predloži poboljšanje (GitHub Issues, otvara se u novoj kartici)</a>',
            ]
        )
        categories = ["izdanja-sr"] + list(project.get("categories", []))
    else:
        title = f"{project['name']} {tag} ({plat_label}) — New Stable Release"
        other_link = wp_card(
            [
                wp_paragraph(
                    f'<strong>Post language:</strong> English | '
                    f'<a href="{esc(base)}/{esc(sr_slug)}/" hreflang="sr" lang="sr">Pročitajte ovu objavu na srpskom</a>'
                )
            ]
        )
        intro = wp_paragraph(
            f"A new stable version of <strong>{no_translate(project['name'])}</strong> "
            f"({no_translate(tag)}) for <strong>{esc(plat_label)}</strong> is now available (published: {esc(pub_date)})."
        )
        dl_heading = wp_heading("Downloads (Official GitHub Assets)", level=2)
        notes_heading = wp_heading(f"What's New in {no_translate(tag)}", level=2)
        links_heading = wp_heading("Official Links", level=2)
        dl_page = page_url(site, "en-downloads")
        footer_links = wp_list(
            [
                f'<a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">Official GitHub Release Page ({no_translate(tag)}, opens in a new tab)</a>',
                f'<a href="{esc(dl_page)}">{no_translate(project["name"])} Downloads Page</a>',
                f'<a href="https://github.com/{esc(platform["repo"])}/issues" target="_blank" rel="noopener noreferrer">Report an Issue or Suggest a Feature (GitHub Issues, opens in a new tab)</a>',
            ]
        )
        categories = ["releases-en"] + list(project.get("categories", []))

    dl_items: list[str] = []
    new_tab = "otvara se u novoj kartici" if lang == "sr" else "opens in a new tab"
    for asset in release.get("assets", []):
        dl_items.append(
            f'<strong>{esc(asset["label"][lang])}:</strong> '
            f'<a href="{esc(asset["url"])}" target="_blank" rel="noopener noreferrer">'
            f"{no_translate(asset['name'])} ({no_translate(asset['size_human'])}, {new_tab})</a>"
        )
    if not dl_items:
        dl_items.append(
            f'<a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">'
            f"{no_translate(release['html_url'])} ({new_tab})</a>"
        )

    blocks = [other_link, img_html, intro, dl_heading, wp_list(dl_items)]
    if bullets:
        blocks.extend([notes_heading, wp_list([esc(b) for b in bullets])])
    blocks.extend([links_heading, footer_links])

    return {
        "slug": slug,
        "title": title,
        "content": "\n\n".join(b for b in blocks if b),
        "categories": categories,
        "tags": [project["name"], plat_id, tag, "Dare Software"],
        "featured_image_key": project.get("featured_image", ""),
        "lang": lang,
    }
