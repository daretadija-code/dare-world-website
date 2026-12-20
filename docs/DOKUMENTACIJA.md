# Dare World — Zvanična dokumentacija (prilagođena za NVDA korisnike)

Autor i vlasnik projekta: **Darko Tadić**  
Platforma: **WordPress.com Free** (`dareworld0.wordpress.com`)  
Izvorni kod i automatizacija: **GitHub** (`https://github.com/daretadija-code/dare-world-website`)  
Zvanični jezici: **Srpski (latinica)** i **English** (uz besplatno prevođenje na 58 dodatnih jezika)

---

## 1. Kako je napravljen Dare World

Dare World je osmišljen kao modularan, potpuno besplatan i pristupačan sistem koji spaja:

1. **WordPress.com Free sajt** — služi kao javni sajt za korisnike, sa jasnom strukturom stranica (Početna, Aplikacije, Dare World Radio, Dare Video Editor, Zajednica, Kontakt i podrška, Jezici) i dvojezičnim objavama za nova izdanja.
2. **GitHub repozitorijum (`dare-world-website`)** — sadrži konfiguraciju svih aplikacija (`config/projects.json`), zajednica (`config/communities.json`), jezika (`config/languages.json`), slike (`assets/images/`), Python skripte (`scripts/`) i GitHub Actions automatizaciju (`.github/workflows/`).
3. **Postojeći GitHub repozitorijumi aplikacija (samo za čitanje)** — sistem čita isključivo stvarne podatke iz GitHub Releases API-ja za:
   - `daretadija-code/dare-world-radio` (Windows)
   - `daretadija-code/dare-world-radio-android` (Android)
   - `daretadija-code/dare-world-radio-ios` (iOS — prikazuje se kao „U pripremi“ dok ne postoji stabilno izdanje)
   - `daretadija-code/dare-world-radio-macos` (macOS — „U pripremi“)
   - `daretadija-code/dare-world-radio-linux` (Linux — „U pripremi“)
   - `daretadija-code/dare-video-editor` (Dare Video Editor — „U pripremi“ dok se ne objavi prvo stabilno izdanje)

Sistem **nikada ne menja** postojeće repozitorijume aplikacija, **ignoriše draft i prerelease izdanja**, i čuva evidenciju već obrađenih verzija u fajlu `state/published_releases.json` radi zaštite od duplih objava.

---

## 2. Mogućnosti i ograničenja WordPress.com Free paketa (iskreno objašnjenje)

Tokom analize potvrđeno je sledeće:
- **Šta radi potpuno besplatno na WordPress.com Free:**
  - Zvanični WordPress.com REST API v1.1 sa OAuth2 autentifikacijom (kreiranje nacrta, objava, stranica i otpremanje slika do 1 GB besplatnog prostora).
  - Semantički HTML sadržaj (naslovi `h1`–`h4`, liste, linkovi, `aria-label`, `hreflang`, `translate="no"`, ALT opisi slika).
  - Pristupačne teme sa potpunom navigacijom tastaturom.
- **Šta WordPress.com Free ne dozvoljava:**
  - Ne dozvoljava instalaciju dodataka (plugins) niti ugrađivanje prilagođenih `<script>` JavaScript blokova ili kolačića u stranice.
  - Zbog toga ugrađeni JavaScript Google Translate vidžet i automatsko preusmeravanje jezika putem JavaScript-a nisu tehnički mogući na Free planu.
- **Besplatno rešenje koje stvarno radi:**
  - Originalne objave i stranice na **srpskom (latinica)** i **engleskom** jeziku sa jasnim linkovima za prebacivanje na vrhu svake stranice.
  - Posebna stranica **Jezici** sa direktnim, besplatnim Google Translate linkovima za **58 dodatnih jezika** (prikazanim na maternjem jeziku), kao i uputstvom za ugrađeni prevodilac pregledača.
  - Nazivi aplikacija, brojevi verzija i GitHub linkovi imaju atribut `translate="no"` kako ih prevodilac ne bi menjao.

---

## 3. NVDA prečice za kretanje kroz WordPress.com i GitHub

Kada koristite NVDA u pregledaču (Chrome, Edge ili Firefox):
- `H` / `Shift+H` — sledeći / prethodni naslov.
- `K` / `Shift+K` — sledeći / prethodni link.
- `B` / `Shift+B` — sledeće / prethodno dugme.
- `E` / `Shift+E` — sledeće / prethodno polje za unos teksta.
- `NVDA+F7` — otvara listu svih elemenata na stranici (Linkovi, Naslovi, Dugmad, Orijentiri).
- `NVDA+Space` — prebacivanje između režima pregledanja (Browse Mode) i režima fokusa (Focus Mode).
- `Ctrl+L` — prelazak na adresnu traku pregledača.
- `Tab` / `Shift+Tab` — kretanje između interaktivnih elemenata.

---

## 4. Bezbedno povezivanje WordPress.com naloga (OAuth2, bez lozinke u kodu)

Nikada ne unosite svoju WordPress lozinku u kod ili javne fajlove. Koristi se zvanični WordPress.com OAuth2 token:

1. Otvorite `https://developer.wordpress.com/apps/` dok ste prijavljeni na svoj WordPress.com nalog.
2. Pritisnite `K` dok ne pronađete link **Create New Application** i pritisnite `Enter`.
3. Popunite polja (krećite se sa `Tab`):
   - **Name:** `Dare World Automation`
   - **Description:** `Automatsko objavljivanje GitHub izdanja za Dare World`
   - **Website URL:** `https://dareworld.wordpress.com`
   - **Redirect URLs:** `https://dareworld.wordpress.com`
   - **Type:** izaberite **Web**
4. Potvrdite kreiranje aplikacije. Otvorite kreiranu aplikaciju i zabeležite **Client ID** i **Client Secret**.
5. Za generisanje OAuth2 tokena otvorite adresu za autorizaciju u pregledaču (sa vašim `CLIENT_ID`), kliknite **Approve** (Odobri), i dobijeni `access_token` sačuvajte isključivo u **GitHub Secrets**.

### Kako dodati GitHub Secrets (NVDA uputstvo)
1. Otvorite `https://github.com/daretadija-code/dare-world-website/settings/secrets/actions`.
2. Pritisnite `B` dok ne pronađete dugme **New repository secret** i pritisnite `Enter`.
3. Dodajte dve tajne:
   - Naziv: `WP_SITE` — Vrednost: `dareworld.wordpress.com`
   - Naziv: `WP_ACCESS_TOKEN` — Vrednost: vaš WordPress.com OAuth2 token.
4. Pritisnite dugme **Add secret**.

---

## 5. Režim odobravanja (podrazumevano) i prelazak na automatski režim

Sistem je podrazumevano podešen na **režim odobravanja (`draft`)**:
- Kada objavite novo stabilno izdanje na GitHubu, GitHub Actions automatski kreira **srpski i engleski nacrt (Draft)** na WordPress.com.
- U WordPress kontrolnoj tabli otvorite **Posts -> Drafts** (Objave -> Nacrti), pregledajte oba nacrta i kliknite **Publish** (Objavi) kada ste zadovoljni.

### Kako kasnije uključiti potpuni automatski režim
1. Otvorite `https://github.com/daretadija-code/dare-world-website/settings/variables/actions`.
2. Kliknite **New repository variable**.
3. Unesite naziv `WP_PUBLISH_MODE` i vrednost `publish`.
4. Sačuvajte. Od tog trenutka nova stabilna izdanja će se objavljivati automatski. Ako želite da se vratite na režim odobravanja, promenite vrednost nazad u `draft`.

---

## 6. Kako dodati novu aplikaciju u budućnosti

Za dodavanje nove aplikacije **nije potrebno menjati kod sajta**:
1. Otvorite fajl `config/projects.json`.
2. U niz `"projects"` dodajte novi objekat sa: `id`, `name`, `slug` (`sr` i `en`), `categories`, `short_description`, `long_description`, `featured_image` i `platforms` (sa GitHub `repo` adresom i `asset_patterns`).
3. Dodajte grafiku u `assets/images/` i upišite njen srpski i engleski ALT opis u `assets/images/manifest.json`.
4. Pokrenite GitHub Actions workflow **Sync Core Pages to WordPress** (kartica **Actions** -> **Sync Core Pages to WordPress** -> **Run workflow**).

---

## 7. Lokalno pokretanje i testiranje

```powershell
# Pokretanje svih automatskih i testova pristupačnosti
python -m unittest discover -s tests -v

# Bezbedan dry-run (preuzima stvarna GitHub izdanja i generiše lokalni HTML pregled u build/preview/)
python scripts/sync_site.py --dry-run

# Provera veze sa WordPress.com (nakon postavljanja WP_SITE i WP_ACCESS_TOKEN)
python scripts/sync_site.py --test-wp
```
