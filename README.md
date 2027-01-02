# Dare World Radio — Official Website & Automated Publishing System

**Brand:** Dare Software  
**Author:** Darko Tadić  
**Platform:** WordPress.com Free (`https://dareworld0.wordpress.com`) — Active Theme: **Ipsum**  
**Official Languages:** Srpski (latinica) & English (extensible modular architecture for additional curated languages)  
**Accessibility:** NVDA, JAWS, Windows Narrator, Google TalkBack, Orca (AT-SPI2) & keyboard-only friendly

## What This Repository Does

- **Monitors public GitHub Releases (read-only)** for Dare World Radio across **Windows**, **Android**, and **Linux** (`config/projects.json`) without modifying any application repository.
- **Ignores drafts and prereleases** by default and protects against duplicate release posts (`state/published_releases.json`).
- **Generates valid Gutenberg block markup** tailored to the active **Ipsum** WordPress.com Free theme for all **14 bilingual pages** (7 Serbian + 7 English) and bilingual release announcements, with `translate="no"` on brand names, versions, filenames, and URLs.
- **Publishes via official WordPress.com REST API v1.1 (OAuth2)** using GitHub Secrets (`WP_SITE`, `WP_ACCESS_TOKEN`).
- **Defaults to Approval Mode (`draft`)**, keeping the site safe while in Coming Soon mode, with optional switching to Automatic Mode (`WP_PUBLISH_MODE=publish`).

## Documentation

Complete Serbian documentation tailored for NVDA screen-reader users (including step-by-step `WP_ACCESS_TOKEN` setup) is available in [`docs/DOKUMENTACIJA.md`](docs/DOKUMENTACIJA.md).
