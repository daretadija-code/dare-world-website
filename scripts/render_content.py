#!/usr/bin/env python3
"""
Dare World — Accessible Content Renderer (WordPress.com Free Safe)
Generates semantic, NVDA-friendly HTML pages and bilingual (Serbian Latin + English)
release posts without JavaScript or stripped tags.
"""

from __future__ import annotations

import html
import re
import urllib.parse
from typing import Any


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def no_translate(text: str) -> str:
    """Wrap brand names, version numbers, and URLs so machine translation leaves them intact."""
    return f'<span translate="no">{esc(text)}</span>'


def format_date(iso_str: str, lang: str) -> str:
    if not iso_str:
        return ""
    date_part = iso_str.split("T")[0]
    parts = date_part.split("-")
    if len(parts) == 3 and lang == "sr":
        return f"{parts[2]}.{parts[1]}.{parts[0]}."
    return date_part


def extract_language_section(body: str, lang: str) -> list[str]:
    """
    Extracts bullet points from a bilingual GitHub release body if present,
    otherwise returns clean summary lines without fabricating content.
    """
    if not body:
        return []

    lines = body.splitlines()
    target_markers = (
        ["šta je novo", "srpski"]
        if lang == "sr"
        else ["what's new", "whats new", "english"]
    )
    stop_markers = (
        ["what's new", "whats new", "english", "sha-256", "android izdanje", "instalacija"]
        if lang == "sr"
        else ["šta je novo", "srpski", "sha-256", "android release", "installation", "instalacija"]
    )

    in_section = False
    bullets: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        lower = stripped.lower()
        if stripped.startswith("#"):
            if any(m in lower for m in target_markers):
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
                clean = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped[2:].strip())
                clean = re.sub(r"`(.+?)`", r"\1", clean)
                bullets.append(clean)

    if bullets:
        return bullets

    # Fallback: take first 6 bullet points from anywhere in the body
    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith(("- ", "* ")):
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", stripped[2:].strip())
            clean = re.sub(r"`(.+?)`", r"\1", clean)
            bullets.append(clean)
            if len(bullets) >= 6:
                break
    return bullets


def render_language_bar(site: dict[str, Any], current_lang: str, sr_slug: str, en_slug: str) -> str:
    base = site["wordpress_url"].rstrip("/")
    sr_url = f"{base}/" if sr_slug == "home" else f"{base}/{sr_slug}/"
    en_url = f"{base}/{en_slug}/"
    lang_page = f"{base}/jezici/" if current_lang == "sr" else f"{base}/en-languages/"

    if current_lang == "sr":
        return (
            '<nav aria-label="Izbor jezika">\n'
            f'<p><strong>Jezik:</strong> <strong>Srpski (latinica)</strong> | '
            f'<a href="{esc(en_url)}" hreflang="en" lang="en">English</a> | '
            f'<a href="{esc(lang_page)}">Ostali jezici (50+ jezika)</a></p>\n'
            '</nav>\n<hr />\n'
        )
    return (
        '<nav aria-label="Language selection">\n'
        f'<p><strong>Language:</strong> '
        f'<a href="{esc(sr_url)}" hreflang="sr" lang="sr">Srpski (latinica)</a> | '
        f'<strong>English</strong> | '
        f'<a href="{esc(lang_page)}">More Languages (50+ languages)</a></p>\n'
        '</nav>\n<hr />\n'
    )


def render_communities_block(communities_cfg: dict[str, Any], lang: str, heading_level: int = 2) -> str:
    h = f"h{heading_level}"
    h_sub = f"h{min(heading_level + 1, 6)}"
    title = communities_cfg["page_title"][lang]
    parts = [f"<{h}>{esc(title)}</{h}>"]

    for comm in communities_cfg["communities"]:
        name = comm["name"]
        url = comm["url"]
        desc = comm["description"][lang]
        cta = comm["cta"][lang]
        platform = comm["platform"]
        symbol = comm["icon_symbol"]

        parts.append(
            f"<{h_sub}><span aria-hidden=\"true\">{esc(symbol)}</span> "
            f"{no_translate(name)}</{h_sub}>\n"
            f"<p>{esc(desc)}</p>\n"
            f'<p><a href="{esc(url)}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="{esc(platform)}: {esc(name)} - {esc(cta)}">'
            f"<strong>{esc(cta)}</strong></a></p>"
        )

    return "\n".join(parts)


def render_image_figure(
    media_map: dict[str, dict[str, Any]],
    image_key: str,
    lang: str,
) -> str:
    info = media_map.get(image_key)
    if not info or not info.get("url"):
        return ""
    alt_text = info.get("alt", {}).get(lang, "")
    return (
        '<figure class="wp-block-image">\n'
        f'  <img src="{esc(info["url"])}" alt="{esc(alt_text)}" />\n'
        "</figure>\n"
    )


def render_home_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    communities_cfg: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    base = site["wordpress_url"].rstrip("/")
    nav = render_language_bar(site, lang, "home", "en-home")
    banner = render_image_figure(media_map, "dare-world-brand-banner.png", lang)

    if lang == "sr":
        title = "Dare World — Početna"
        slug = "home"
        intro = (
            f"<h2>Dobrodošli u {no_translate('Dare World')}</h2>\n"
            f"<p><strong>{esc(site['tagline']['sr'])}</strong></p>\n"
            "<p>Dare World je centralna zvanična platforma autora Darka Tadića namenjena predstavljanju "
            "besplatnih, pristupačnih i pouzdanih aplikacija, novih verzija, novosti i budućih softverskih projekata. "
            "Svaka aplikacija se razvija sa pažnjom na jednostavnost, brzinu i potpunu pristupačnost za sve korisnike, "
            "uključujući slepe i slabovide osobe koje koriste čitače ekrana kao što su NVDA, JAWS i Google TalkBack.</p>\n"
        )
        apps_heading = "<h2>Aplikacije i projekti</h2>\n"
        apps_items = []
        for proj in projects:
            p_url = f"{base}/{proj['slug']['sr']}/"
            status_label = (
                "Dostupno za preuzimanje"
                if proj.get("has_published_release")
                else "U pripremi"
            )
            versions = []
            for plat in proj.get("platforms", []):
                if plat.get("release_status") == "available" and plat.get("latest_release"):
                    tag = plat["latest_release"]["tag_name"]
                    versions.append(f"{plat['label']['sr']}: {no_translate(tag)}")
            ver_line = (
                f"<p><strong>Aktuelne verzije:</strong> {' | '.join(versions)}</p>"
                if versions
                else "<p><strong>Status:</strong> Projekat je u pripremi; izdanja će biti prikazana čim budu objavljena na GitHubu.</p>"
            )
            apps_items.append(
                f"<h3><a href=\"{esc(p_url)}\">{no_translate(proj['name'])}</a> ({esc(status_label)})</h3>\n"
                f"<p>{esc(proj['short_description']['sr'])}</p>\n"
                f"{ver_line}\n"
                f'<p><a href="{esc(p_url)}">Detaljnije o {no_translate(proj["name"])} i preuzimanje</a></p>'
            )

        quick_links = (
            "<h2>Brza navigacija</h2>\n<ul>\n"
            f'<li><a href="{esc(base)}/aplikacije/">Sve aplikacije po kategorijama</a></li>\n'
            f'<li><a href="{esc(base)}/dare-world-radio/">Dare World Radio (Windows i Android)</a></li>\n'
            f'<li><a href="{esc(base)}/dare-video-editor/">Dare Video Editor</a></li>\n'
            f'<li><a href="{esc(base)}/zajednica/">Pridruži se Dare World zajednici</a></li>\n'
            f'<li><a href="{esc(base)}/kontakt/">Kontakt i podrška</a></li>\n'
            f'<li><a href="{esc(base)}/jezici/">Izbor jezika i automatski prevod</a></li>\n'
            "</ul>\n"
        )
    else:
        title = "Dare World — Home"
        slug = "en-home"
        intro = (
            f"<h2>Welcome to {no_translate('Dare World')}</h2>\n"
            f"<p><strong>{esc(site['tagline']['en'])}</strong></p>\n"
            "<p>Dare World is the official central hub by Darko Tadić showcasing free, accessible, and reliable "
            "applications, new software releases, news, and upcoming digital projects. Every application is built "
            "with focus on clarity, speed, and full accessibility for all users, including blind and low-vision "
            "users relying on screen readers such as NVDA, JAWS, and Google TalkBack.</p>\n"
        )
        apps_heading = "<h2>Applications &amp; Projects</h2>\n"
        apps_items = []
        for proj in projects:
            p_url = f"{base}/{proj['slug']['en']}/"
            status_label = (
                "Available for download"
                if proj.get("has_published_release")
                else "Coming soon"
            )
            versions = []
            for plat in proj.get("platforms", []):
                if plat.get("release_status") == "available" and plat.get("latest_release"):
                    tag = plat["latest_release"]["tag_name"]
                    versions.append(f"{plat['label']['en']}: {no_translate(tag)}")
            ver_line = (
                f"<p><strong>Current releases:</strong> {' | '.join(versions)}</p>"
                if versions
                else "<p><strong>Status:</strong> In preparation; releases will appear here automatically once published on GitHub.</p>"
            )
            apps_items.append(
                f"<h3><a href=\"{esc(p_url)}\">{no_translate(proj['name'])}</a> ({esc(status_label)})</h3>\n"
                f"<p>{esc(proj['short_description']['en'])}</p>\n"
                f"{ver_line}\n"
                f'<p><a href="{esc(p_url)}">Learn more about {no_translate(proj["name"])} &amp; download</a></p>'
            )

        quick_links = (
            "<h2>Quick Navigation</h2>\n<ul>\n"
            f'<li><a href="{esc(base)}/en-applications/">All Applications by Category</a></li>\n'
            f'<li><a href="{esc(base)}/en-dare-world-radio/">Dare World Radio (Windows &amp; Android)</a></li>\n'
            f'<li><a href="{esc(base)}/en-dare-video-editor/">Dare Video Editor</a></li>\n'
            f'<li><a href="{esc(base)}/en-community/">Join the Dare World Community</a></li>\n'
            f'<li><a href="{esc(base)}/en-contact/">Contact &amp; Support</a></li>\n'
            f'<li><a href="{esc(base)}/en-languages/">Languages &amp; Free Translation</a></li>\n'
            "</ul>\n"
        )

    communities_html = render_communities_block(communities_cfg, lang, heading_level=2)
    content = "\n".join([nav, banner, intro, apps_heading, "\n".join(apps_items), quick_links, communities_html])
    return {"slug": slug, "title": title, "content": content}


def render_applications_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    base = site["wordpress_url"].rstrip("/")
    nav = render_language_bar(site, lang, "aplikacije", "en-applications")
    title = "Aplikacije" if lang == "sr" else "Applications"
    slug = "aplikacije" if lang == "sr" else "en-applications"

    cat_map = {c["slug"]: c["name"][lang] for c in site["categories"]}
    sections: list[str] = [nav]

    if lang == "sr":
        sections.append(
            "<p>Pregled svih Dare World aplikacija razvrstanih po kategorijama. "
            "Jedna aplikacija može pripadati većem broju kategorija.</p>"
        )
    else:
        sections.append(
            "<p>Browse all Dare World applications organized by category. "
            "An application may belong to multiple categories.</p>"
        )

    for cat in site["categories"]:
        if cat["slug"] in ("izdanja-sr", "releases-en"):
            continue
        matching = [p for p in projects if cat["slug"] in p.get("categories", [])]
        if not matching:
            continue
        sections.append(f"<h2>{esc(cat['name'][lang])}</h2>\n<ul>")
        for proj in matching:
            p_url = f"{base}/{proj['slug'][lang]}/"
            status_txt = (
                ("Dostupno" if lang == "sr" else "Available")
                if proj.get("has_published_release")
                else ("U pripremi" if lang == "sr" else "Coming soon")
            )
            sections.append(
                f'<li><strong><a href="{esc(p_url)}">{no_translate(proj["name"])}</a></strong> '
                f"({esc(status_txt)}) — {esc(proj['short_description'][lang])}</li>"
            )
        sections.append("</ul>")

    return {"slug": slug, "title": title, "content": "\n".join(sections)}


def render_project_page(
    site: dict[str, Any],
    project: dict[str, Any],
    media_map: dict[str, dict[str, Any]],
    lang: str,
) -> dict[str, str]:
    sr_slug = project["slug"]["sr"]
    en_slug = project["slug"]["en"]
    slug = sr_slug if lang == "sr" else en_slug
    title = project["name"]
    nav = render_language_bar(site, lang, sr_slug, en_slug)
    img_html = render_image_figure(media_map, project.get("featured_image", ""), lang)

    parts = [nav, img_html]
    parts.append(f"<h2>{'Opis aplikacije' if lang == 'sr' else 'About the Application'}</h2>")
    parts.append(f"<p>{esc(project['long_description'][lang])}</p>")

    if project.get("license"):
        lbl = "Licenca" if lang == "sr" else "License"
        parts.append(f"<p><strong>{lbl}:</strong> {no_translate(project['license'])}</p>")

    if project.get("privacy_policy_url"):
        lbl = "Politika privatnosti" if lang == "sr" else "Privacy Policy"
        parts.append(
            f'<p><strong>{lbl}:</strong> '
            f'<a href="{esc(project["privacy_policy_url"])}" target="_blank" rel="noopener noreferrer">'
            f"{no_translate(project['privacy_policy_url'])}</a></p>"
        )

    parts.append(f"<h2>{'Platforme i preuzimanje' if lang == 'sr' else 'Platforms & Downloads'}</h2>")

    for plat in project.get("platforms", []):
        plat_name = plat["label"][lang]
        repo_url = f"https://github.com/{plat['repo']}"
        status = plat.get("release_status")
        rel = plat.get("latest_release")

        parts.append(f"<h3>{esc(plat_name)}</h3>")

        if status == "available" and rel:
            ver = rel["tag_name"]
            pub_date = format_date(rel.get("published_at", ""), lang)
            if lang == "sr":
                parts.append(
                    f"<p><strong>Najnovija stabilna verzija:</strong> {no_translate(ver)} "
                    f"(objavljeno {esc(pub_date)})</p>"
                )
            else:
                parts.append(
                    f"<p><strong>Latest stable release:</strong> {no_translate(ver)} "
                    f"(published {esc(pub_date)})</p>"
                )

            if rel.get("assets"):
                parts.append("<ul>")
                for asset in rel["assets"]:
                    parts.append(
                        f'<li><strong>{esc(asset["label"][lang])}:</strong> '
                        f'<a href="{esc(asset["url"])}" target="_blank" rel="noopener noreferrer">'
                        f"{no_translate(asset['name'])}</a> ({no_translate(asset['size_human'])})</li>"
                    )
                parts.append("</ul>")

            bullets = extract_language_section(rel.get("body", ""), lang)
            if bullets:
                parts.append(f"<h4>{'Šta je novo' if lang == 'sr' else 'What is New'} ({no_translate(ver)})</h4>")
                parts.append("<ul>")
                for b in bullets[:8]:
                    parts.append(f"<li>{esc(b)}</li>")
                parts.append("</ul>")

            gh_rel_lbl = "Sva izdanja na GitHubu" if lang == "sr" else "All Releases on GitHub"
            issues_lbl = "Prijavi problem ili predloži funkciju (GitHub Issues)" if lang == "sr" else "Report an Issue or Request a Feature (GitHub Issues)"
            parts.append(
                f'<p><a href="{esc(rel["html_url"])}" target="_blank" rel="noopener noreferrer">'
                f"{esc(gh_rel_lbl)} ({no_translate(ver)})</a> | "
                f'<a href="{esc(repo_url)}/issues" target="_blank" rel="noopener noreferrer">'
                f"{esc(issues_lbl)}</a></p>"
            )
        else:
            if lang == "sr":
                parts.append(
                    f"<p><strong>Status:</strong> U pripremi (stabilna verzija još nije objavljena). "
                    f"Čim prva zvanična verzija bude objavljena na GitHubu, linkovi za preuzimanje će se automatski pojaviti ovde.</p>"
                )
                if status != "repo_not_found":
                    parts.append(
                        f'<p>GitHub repozitorijum: <a href="{esc(repo_url)}" target="_blank" rel="noopener noreferrer">'
                        f"{no_translate(repo_url)}</a></p>"
                    )
            else:
                parts.append(
                    f"<p><strong>Status:</strong> Coming soon (no stable release has been published yet). "
                    f"Download links will appear here automatically as soon as the first official release is published on GitHub.</p>"
                )
                if status != "repo_not_found":
                    parts.append(
                        f'<p>GitHub repository: <a href="{esc(repo_url)}" target="_blank" rel="noopener noreferrer">'
                        f"{no_translate(repo_url)}</a></p>"
                    )

    return {"slug": slug, "title": title, "content": "\n".join(parts)}


def render_community_page(
    site: dict[str, Any],
    communities_cfg: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    nav = render_language_bar(site, lang, "zajednica", "en-community")
    slug = "zajednica" if lang == "sr" else "en-community"
    title = communities_cfg["page_title"][lang]
    intro = (
        "<p>Pridružite se zvaničnim Dare World zajednicama na Telegramu, WhatsAppu i Facebooku. "
        "Svi linkovi ispod otvaraju se u novoj kartici pregledača.</p>"
        if lang == "sr"
        else "<p>Join the official Dare World communities on Telegram, WhatsApp, and Facebook. "
        "All links below open in a new browser tab.</p>"
    )
    body = render_communities_block(communities_cfg, lang, heading_level=2)
    return {"slug": slug, "title": title, "content": "\n".join([nav, intro, body])}


def render_contact_page(
    site: dict[str, Any],
    projects: list[dict[str, Any]],
    communities_cfg: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    nav = render_language_bar(site, lang, "kontakt", "en-contact")
    slug = "kontakt" if lang == "sr" else "en-contact"
    title = "Kontakt i podrška" if lang == "sr" else "Contact & Support"

    parts = [nav]
    if lang == "sr":
        parts.append(
            "<h2>Prijava problema i predlozi za nove funkcionalnosti</h2>\n"
            "<p>Najbrži način da prijavite grešku ili predložite novu mogućnost za neku od Dare World aplikacija "
            "jeste otvaranje zahteva putem zvaničnog GitHub Issues sistema:</p>\n<ul>"
        )
    else:
        parts.append(
            "<h2>Bug Reports &amp; Feature Requests</h2>\n"
            "<p>The fastest way to report a bug or suggest a new feature for any Dare World application "
            "is to open an issue on the official GitHub repository:</p>\n<ul>"
        )

    for proj in projects:
        for plat in proj.get("platforms", []):
            if plat.get("release_status") == "repo_not_found":
                continue
            issues_url = f"https://github.com/{plat['repo']}/issues"
            parts.append(
                f'<li><strong>{no_translate(proj["name"])} — {esc(plat["label"][lang])}:</strong> '
                f'<a href="{esc(issues_url)}" target="_blank" rel="noopener noreferrer">'
                f"{no_translate(issues_url)}</a></li>"
            )
    parts.append("</ul>")
    parts.append(render_communities_block(communities_cfg, lang, heading_level=2))
    return {"slug": slug, "title": title, "content": "\n".join(parts)}


def render_languages_page(
    site: dict[str, Any],
    languages_cfg: dict[str, Any],
    lang: str,
) -> dict[str, str]:
    base = site["wordpress_url"].rstrip("/")
    nav = render_language_bar(site, lang, "jezici", "en-languages")
    slug = "jezici" if lang == "sr" else "en-languages"
    title = "Jezici i besplatno prevođenje" if lang == "sr" else "Languages & Free Translation"

    parts = [nav]
    if lang == "sr":
        parts.append(
            "<h2>Zvanični jezici sajta</h2>\n"
            "<p>Dare World objavljuje originalne, ručno proverene sadržaje na dva zvanična jezika:</p>\n"
            "<ul>\n"
            f'<li><a href="{esc(base)}/" hreflang="sr" lang="sr"><strong>Srpski (latinica)</strong></a> — zvanična srpska verzija</li>\n'
            f'<li><a href="{esc(base)}/en-home/" hreflang="en" lang="en"><strong>English</strong></a> — zvanična engleska verzija</li>\n'
            "</ul>\n"
            "<h2>Besplatno automatsko prevođenje (50+ dodatnih jezika)</h2>\n"
            "<p>Budući da sajt radi na besplatnom WordPress.com Free planu koji iz bezbednosnih razloga ne dozvoljava "
            "ugrađivanje prilagođenih JavaScript skripti ili plaćenih dodataka, dodatni jezici su dostupni na dva potpuno besplatna načina:</p>\n"
            "<ol>\n"
            "<li><strong>Direktan besplatan prevod putem Google Translate servisa:</strong> izaberite svoj jezik iz liste ispod "
            "(nazivi su prikazani na maternjem jeziku; koristi se engleska verzija kao polazni tekst za najviši kvalitet prevoda).</li>\n"
            "<li><strong>Ugrađeni prevodilac vašeg pregledača:</strong> Google Chrome, Microsoft Edge, Firefox i Safari nude besplatno "
            "prevođenje cele stranice jednim klikom ili preko kontekstnog menija (taster aplikacije / Shift+F10).</li>\n"
            "</ol>\n"
            "<p><em>Napomena:</em> Nazivi aplikacija (kao što je Dare World Radio), brojevi verzija i GitHub linkovi označeni su atributom "
            "<code>translate=\"no\"</code> kako se ne bi menjali prilikom prevođenja.</p>\n"
            "<h3>Lista dostupnih jezika</h3>\n<ul>"
        )
    else:
        parts.append(
            "<h2>Official Website Languages</h2>\n"
            "<p>Dare World publishes original, curated content in two official languages:</p>\n"
            "<ul>\n"
            f'<li><a href="{esc(base)}/" hreflang="sr" lang="sr"><strong>Srpski (latinica)</strong></a> — official Serbian version</li>\n'
            f'<li><a href="{esc(base)}/en-home/" hreflang="en" lang="en"><strong>English</strong></a> — official English version</li>\n'
            "</ul>\n"
            "<h2>Free Automatic Translation (50+ Additional Languages)</h2>\n"
            "<p>Because this website runs on the WordPress.com Free plan (which does not allow custom JavaScript widgets or paid plugins), "
            "additional languages are provided in two completely free ways:</p>\n"
            "<ol>\n"
            "<li><strong>Direct free Google Translate links:</strong> choose your language from the list below "
            "(displayed in its native name; translated from the official English page for best accuracy).</li>\n"
            "<li><strong>Your web browser's built-in translator:</strong> Google Chrome, Microsoft Edge, Firefox, and Safari all offer "
            "free built-in page translation.</li>\n"
            "</ol>\n"
            "<p><em>Note:</em> Application names (such as Dare World Radio), version numbers, and GitHub links are marked with "
            "<code>translate=\"no\"</code> so they remain unchanged during translation.</p>\n"
            "<h3>Available Languages</h3>\n<ul>"
        )

    source_url = f"{base}/en-home/"
    encoded_u = urllib.parse.quote(source_url, safe="")
    proxy_base = languages_cfg["google_translate_proxy_base"]

    for item in languages_cfg["additional_languages"]:
        code = item["code"]
        native = item["native_name"]
        t_url = f"{proxy_base}?sl=en&tl={urllib.parse.quote(code)}&u={encoded_u}"
        parts.append(
            f'<li><a href="{esc(t_url)}" target="_blank" rel="noopener noreferrer nofollow" '
            f'lang="{esc(code)}">{esc(native)}</a></li>'
        )

    parts.append("</ul>")
    return {"slug": slug, "title": title, "content": "\n".join(parts)}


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
        other_link = (
            f'<p><strong>Jezik objave:</strong> Srpski (latinica) | '
            f'<a href="{esc(base)}/{esc(en_slug)}/" hreflang="en" lang="en">Read this release in English</a></p>\n<hr />\n'
        )
        intro = (
            f"<p>Objavljena je nova stabilna verzija aplikacije <strong>{no_translate(project['name'])}</strong> "
            f"({no_translate(tag)}) za platformu <strong>{esc(plat_label)}</strong> (datum objave: {esc(pub_date)}).</p>"
        )
        dl_heading = "<h2>Preuzimanje (zvanični GitHub fajlovi)</h2>"
        notes_heading = f"<h2>Šta je novo u verziji {no_translate(tag)}</h2>"
        links_heading = "<h2>Zvanični linkovi</h2>"
        page_url = f"{base}/{project['slug']['sr']}/"
        footer_links = (
            "<ul>\n"
            f'<li><a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">'
            f"Zvanična GitHub stranica izdanja ({no_translate(tag)})</a></li>\n"
            f'<li><a href="{esc(page_url)}">Stranica aplikacije {no_translate(project["name"])}</a></li>\n'
            f'<li><a href="https://github.com/{esc(platform["repo"])}/issues" target="_blank" rel="noopener noreferrer">'
            "Prijavi problem ili predloži poboljšanje (GitHub Issues)</a></li>\n"
            "</ul>"
        )
        categories = ["izdanja-sr"] + list(project.get("categories", []))
    else:
        title = f"{project['name']} {tag} ({plat_label}) — New Stable Release"
        other_link = (
            f'<p><strong>Post language:</strong> English | '
            f'<a href="{esc(base)}/{esc(sr_slug)}/" hreflang="sr" lang="sr">Pročitajte ovu objavu na srpskom</a></p>\n<hr />\n'
        )
        intro = (
            f"<p>A new stable version of <strong>{no_translate(project['name'])}</strong> "
            f"({no_translate(tag)}) for <strong>{esc(plat_label)}</strong> is now available (published: {esc(pub_date)}).</p>"
        )
        dl_heading = "<h2>Downloads (Official GitHub Assets)</h2>"
        notes_heading = f"<h2>What's New in {no_translate(tag)}</h2>"
        links_heading = "<h2>Official Links</h2>"
        page_url = f"{base}/{project['slug']['en']}/"
        footer_links = (
            "<ul>\n"
            f'<li><a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">'
            f"Official GitHub Release Page ({no_translate(tag)})</a></li>\n"
            f'<li><a href="{esc(page_url)}">{no_translate(project["name"])} Application Page</a></li>\n'
            f'<li><a href="https://github.com/{esc(platform["repo"])}/issues" target="_blank" rel="noopener noreferrer">'
            "Report an Issue or Suggest a Feature (GitHub Issues)</a></li>\n"
            "</ul>"
        )
        categories = ["releases-en"] + list(project.get("categories", []))

    dl_items = ["<ul>"]
    for asset in release.get("assets", []):
        dl_items.append(
            f'<li><strong>{esc(asset["label"][lang])}:</strong> '
            f'<a href="{esc(asset["url"])}" target="_blank" rel="noopener noreferrer">'
            f"{no_translate(asset['name'])}</a> ({no_translate(asset['size_human'])})</li>"
        )
    if len(dl_items) == 1:
        dl_items.append(
            f'<li><a href="{esc(release["html_url"])}" target="_blank" rel="noopener noreferrer">'
            f"{no_translate(release['html_url'])}</a></li>"
        )
    dl_items.append("</ul>")

    notes_html = ""
    if bullets:
        notes_html = notes_heading + "\n<ul>\n" + "\n".join(f"<li>{esc(b)}</li>" for b in bullets) + "\n</ul>"

    content = "\n".join(
        [other_link, img_html, intro, dl_heading, "\n".join(dl_items), notes_html, links_heading, footer_links]
    )

    return {
        "slug": slug,
        "title": title,
        "content": content,
        "categories": categories,
        "tags": [project["name"], plat_id, tag, "Dare World"],
        "featured_image_key": project.get("featured_image", ""),
        "lang": lang,
    }
