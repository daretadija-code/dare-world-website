# Dare World Radio (Dare Software) — Zvanična dokumentacija sajta (prilagođena za NVDA korisnike)

Autor i vlasnik projekta: **Darko Tadić — Dare Software**  
Zvanični sajt: **WordPress.com Free** (`https://dareworld0.wordpress.com`)  
Aktivna WordPress tema: **Ipsum** (`pub/ipsum`)  
Izvorni kod sajta i automatizacija: **GitHub** (`https://github.com/daretadija-code/dare-world-website`)  
Zvanični jezici sajta: **Srpski (latinica)** i **English** (proširiva struktura za dodavanje novih jezika)

---

## 1. Struktura sajta i povezani repozitorijumi

Sajt spaja postojeću WordPress.com Free instalaciju i automatizaciju iz ovog GitHub repozitorijuma:

1. **14 kompletnih dvojezičnih Gutenberg stranica (7 na srpskom + 7 na engleskom):**
   - Početna (`/`) ↔ Home (`/en/`)
   - Preuzimanje (`/preuzimanje/`) ↔ Downloads (`/en-downloads/`)
   - Dare World Radio (`/dare-world-radio/`) ↔ Dare World Radio (`/en-dare-world-radio/`)
   - Pristupačnost (`/pristupacnost/`) ↔ Accessibility (`/en-accessibility/`)
   - O projektu i Dare Software (`/o-projektu/`) ↔ About & Dare Software (`/en-about/`)
   - Zajednica i kontakt (`/kontakt/`) ↔ Community & Contact (`/en-contact/`)
   - Jezici (`/jezici/`) ↔ Languages (`/en-languages/`)
2. **Zvanični GitHub repozitorijumi aplikacije (isključivo samo za čitanje — nikada se ne menjaju):**
   - Windows: `https://github.com/daretadija-code/dare-world-radio` (aktuelno izdanje `v4.7.0`: Setup EXE, Portable ZIP, Update ZIP, `SHA256SUMS.txt`)
   - Android: `https://github.com/daretadija-code/dare-world-radio-android` (aktuelno izdanje `v4.7.0`: APK, `SHA256SUMS.txt`)
   - Linux: `https://github.com/daretadija-code/dare-world-radio-linux` (aktuelno izdanje `v4.7.0`: DEB amd64, AppImage x86_64, Portable tar.gz, `SHA256SUMS.txt`)
3. **Zaštita od duplih objava:** fajl `state/published_releases.json` čuva evidenciju već sinhronizovanih izdanja i otpremljenih slika.

---

## 2. Mogućnosti i ograničenja WordPress.com Free paketa

- **Šta radi potpuno besplatno na WordPress.com Free:**
  - Zvanični Gutenberg blokovi (`wp:group`, `wp:columns`, `wp:buttons`, `wp:heading`, `wp:list`, `wp:image`, `wp:separator`) i aktivna blok-tema **Ipsum**.
  - Zvanični WordPress.com REST API v1.1 (OAuth2) i WordPress MCP dodatak.
  - Potpuna pristupačnost bez dodataka (semantički naslovi, ALT opisi, jasni linkovi, puna navigacija tastaturom).
- **Šta WordPress.com Free ne dozvoljava:**
  - Instalaciju spoljnih dodataka (plugins) i prilagođene `<script>` blokove.
  - Zato je višejezičnost rešena čistim, kompletno prevedenim stranicama (Srpski + English) sa jasnim prefiksima i trakom za promenu jezika na vrhu svake stranice — bez nedovršenih automatskih prevoda i bez plaćenih dodataka.

---

## 3. NVDA prečice za kretanje kroz WordPress.com i GitHub

- `H` / `Shift+H` — sledeći / prethodni naslov.
- `K` / `Shift+K` — sledeći / prethodni link.
- `B` / `Shift+B` — sledeće / prethodno dugme.
- `E` / `Shift+E` — sledeće / prethodno polje za unos teksta.
- `NVDA+F7` — lista svih naslova, linkova, dugmadi i orijentira.
- `NVDA+Space` — prelazak između Browse Mode i Focus Mode režima.
- `Ctrl+L` — prelazak na adresnu traku pregledača.

---

## 4. Bezbedno podešavanje `WP_ACCESS_TOKEN` (OAuth2, bez slanja lozinke)

Nikada ne šaljite lozinku niti tajni token u porukama ili u kodu repozitorijuma. Koristi se zvanični WordPress.com OAuth2 token koji čuvate isključivo u **GitHub Secrets**:

### Korak A: Kreiranje WordPress.com OAuth2 aplikacije
1. Prijavite se na svoj WordPress.com nalog i otvorite `https://developer.wordpress.com/apps/`.
2. Pritisnite `K` do linka **Create New Application** i pritisnite `Enter`.
3. Popunite polja:
   - **Name:** `Dare World Automation`
   - **Description:** `Automatsko objavljivanje GitHub izdanja za Dare World Radio`
   - **Website URL:** `https://dareworld0.wordpress.com`
   - **Redirect URLs:** `http://localhost:8765/callback`
   - **Type:** `Web`
4. Sačuvajte aplikaciju i zabeležite svoj **Client ID** i **Client Secret**.

### Korak B: Najlakše generisanje tokena (lokalni NVDA-pristupačan čarobnjak)
U ovom repozitorijumu već postoje spremni pomoćni alati koji čuvaju tajne isključivo u memoriji i upisuju ih direktno u GitHub Secrets:

```powershell
python scripts/wp_oauth_local_web.py
```
Zatim otvorite `http://127.0.0.1:8765/` u pregledaču, unesite `dareworld0.wordpress.com`, `http://localhost:8765/callback`, svoj **Client ID** i **Client Secret**, pa kliknite **Pokreni WordPress.com autorizaciju** i na WordPress stranici kliknite **Approve**.

Alternativno, ako već imate token, možete ga uneti ručno u GitHub Secrets:
1. Otvorite `https://github.com/daretadija-code/dare-world-website/settings/secrets/actions`.
2. Kliknite **New repository secret**.
3. Proverite da postoji `WP_SITE` sa vrednošću `dareworld0.wordpress.com`.
4. Dodajte novu tajnu:
   - **Name:** `WP_ACCESS_TOKEN`
   - **Secret:** vaš WordPress.com OAuth2 `access_token`.
5. Sačuvajte (**Add secret**).

### Korak C: Provera veze i sinhronizacija u režimu nacrta (`draft`)
1. Otvorite `https://github.com/daretadija-code/dare-world-website/actions`.
2. Izaberite workflow **Verify WordPress.com API Connection** → **Run workflow** (potvrđuje da token radi).
3. Zatim pokrenite **Sync Core Pages to WordPress** sa opcijom `page_status = draft` (ili `publish` dok je sajt još uvek u **Coming Soon** režimu).

---

## 5. Lokalno testiranje i provera

```powershell
# Pokretanje svih testova (struktura, linkovi, pristupačnost, Gutenberg blokovi)
python -m unittest discover -s tests -v

# Bezbedan dry-run (čita stvarna GitHub v4.7.0 izdanja i generiše pregled u build/preview/)
python scripts/sync_site.py --dry-run
```
