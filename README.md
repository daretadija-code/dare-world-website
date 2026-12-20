# Dare World — Official Website & Automated Publishing System

**Author:** Darko Tadić  
**Platform:** WordPress.com Free (`https://dareworld0.wordpress.com`)  
**Official Languages:** Srpski (latinica) & English (+ 58 free Google Translate languages)  
**Accessibility:** NVDA, JAWS, TalkBack & keyboard-only friendly

## What This Repository Does

- **Monitors public GitHub Releases** for all configured Dare World projects (`config/projects.json`) without modifying any application repository.
- **Ignores drafts and prereleases** by default and protects against duplicate posts (`state/published_releases.json`).
- **Generates bilingual (Serbian Latin + English) WordPress.com Free-safe HTML** for core pages and release announcements with `translate="no"` on app names, versions, and URLs.
- **Publishes via official WordPress.com REST API v1.1 (OAuth2)** using GitHub Secrets (`WP_SITE`, `WP_ACCESS_TOKEN`).
- **Defaults to Approval Mode (`draft`)**, with one-variable switching to Automatic Mode (`WP_PUBLISH_MODE=publish`).

## Documentation

Complete Serbian documentation tailored for NVDA screen-reader users is available in [`docs/DOKUMENTACIJA.md`](docs/DOKUMENTACIJA.md).
