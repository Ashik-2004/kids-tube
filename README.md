# Kids.tube — Safe, Ad-Free, Privacy-First Kids Video Hub

Kids.tube (`https://kids-tube-apk.pages.dev/`) is a privacy-first, zero-ad, zero-login kids video hub built with vanilla HTML, CSS, and ES Modules, static JSON allow-lists, and optional Cloudflare Pages Functions + D1 for anonymous parent video reports. It curates **30 safe English kids channels** (**22 core channels / 30,946 core catalog videos**: 18,590 Age 2–5 + 12,356 Age 6–10; plus **8 bonus channels / 6,305 videos** = **37,251 total catalog videos**, with exact Shorts-free count unverified after removing Shorts and compilations) and **600 curated 3+ minute playable videos** (20 per channel, Reddit parent favorites ranked first: Bluey Official, Numberblocks, Sesame Street, Daniel Tiger, Ms Rachel).

## Tech Stack

- **Frontend:** Vanilla HTML (`index.html`), CSS (`styles/main.css`), and native ES Modules (`src/`) — zero Node/npm build step, zero external CDNs, zero cookies.
- **Static Builders & Verifier:** Python 3.12+ scripts (`scripts/build_allowlist.py`, `scripts/generate_seo_pages.py`, `scripts/verify_build.py`).
- **Hosting & Backend:** Cloudflare Pages + Cloudflare Pages Functions (`functions/api/report.js`, `functions/api/feedback.js`, `functions/api/video-status.js`) + Cloudflare D1 (`migrations/0001_init.sql`, `schema.sql`, `wrangler.toml`).
- **Video Playback:** Privacy-enhanced `https://www.youtube-nocookie.com/embed/<id>?autoplay=0&rel=0` (no autoplay, no related videos, Shorts `<180s` and compilations blocked).
- **Analytics & Security:** Microsoft Clarity masked-only (`zn8zfs078r`, `data-clarity-mask="true"` across text and input containers), cookieless Cloudflare Web Analytics, and strict CSP in [`_headers`](_headers) (`style-src 'self'` with zero `'unsafe-inline'`, zero Google Analytics, zero ad trackers).
- **Child Safety & Privacy:**
  - **Age 2–5 (Nursery Mode):** Huge 2-per-row picture-first cards, minimal text, search hidden, big category icons (`Shows`, `Music`, `Learning`, `Explore`).
  - **Age 6–10 (Older Mode):** Search bar, 4-per-row cards, category tabs (`Science`, `Drawing`, `Stories`, `History`, `Music`), optional parent toggle for hand-picked `TED-Ed` (10+), `Mark Rober` & `MinuteEarth` (8-10+).
  - **First-Start Onboarding & Parent Lock:** Local-only `localStorage` child profile + multiplication gate or SHA-256 hashed 4-digit PIN (`parentPinHash`), plus a **Report a video** modal (`#report-modal`) and dedicated [`/privacy/`](privacy/index.html) policy page.
  - **Programmatic SEO Pages:** 1,025+ static landing pages (`600` video pages, `30` channel pages, `7` topic pages, `2` age pages, `15` keyword pages, `371` guides) plus `sitemap.xml` and `robots.txt`.

---

## How to Run Locally

Requires **Python 3.12+** (zero Node/npm dependencies).

1. Regenerate static SEO pages (after updating `data/allowlist.json` or templates):
   ```bash
   python3 scripts/generate_seo_pages.py
   ```
2. Run full verification and build `dist/` + `dist/kids-tube-static.zip`:
   ```bash
   python3 scripts/verify_build.py --smoke-test
   ```
3. Start a local HTTP preview server serving `dist/`:
   ```bash
   python3 scripts/verify_build.py --serve --port 4173
   ```
   Open `http://127.0.0.1:4173` in your browser.

---

## Cloudflare D1 Setup & Migrations

Cloudflare D1 stores **only non-PII operational records** (`video_reports`, `parent_feedback`, `video_status`). Child name and age remain strictly in browser `localStorage` and are never sent to D1.

1. Create the D1 database and note the printed `database_id`:
   ```bash
   wrangler d1 create kids-tube-db
   ```
2. Add the returned `database_id` into [`wrangler.toml`](wrangler.toml) under `[[d1_databases]]` (`binding = "DB"`, `database_name = "kids-tube-db"`, `migrations_dir = "migrations"`).
3. Apply migrations to the remote D1 database:
   ```bash
   wrangler d1 migrations apply kids-tube-db --remote
   ```
   (Or apply [`schema.sql`](schema.sql) directly if initializing manually: `wrangler d1 execute kids-tube-db --remote --file=schema.sql`.)

---

## Deploy with Wrangler (Cloudflare Pages + Functions + D1)

To deploy static files together with Cloudflare Pages Functions (`/api/report`, `/api/feedback`, `/api/video-status`):

```bash
wrangler pages deploy . --project-name=kids-tube
```

(Make sure `DB` is bound to `kids-tube-db` in your Cloudflare Pages project settings or [`wrangler.toml`](wrangler.toml).)

---

## GitHub Setup & Push Commands

`git` and `gh` are not bundled inside the build container, so run these commands from your local machine inside the project root (`kids.tube/`):

### Option A: Create & push a new GitHub repo with GitHub CLI (`gh`)
```bash
git init -b main
git add .
git commit -m "Initial Kids.tube build with D1, privacy page, and report modal"
gh repo create Ashik-2004/kids-tube --public --source=. --push
```

### Option B: Push to an existing GitHub repo (`git remote add origin`)
```bash
git init -b main
git add .
git commit -m "Initial Kids.tube build with D1, privacy page, and report modal"
git remote add origin https://github.com/Ashik-2004/kids-tube.git
git push -u origin main
```

---

## Alternative Static-Only Hosting (Free Tier, No Card)

- **Cloudflare Pages Direct Upload:** Run `python3 scripts/verify_build.py` and upload `dist/kids-tube-static.zip` (note: Pages Functions require Git integration or `wrangler pages deploy .`).
- **GitHub Pages:** [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) automatically builds `dist/` and deploys on push to `main`.
- **Netlify Drop:** Drag and drop `dist/` onto [https://app.netlify.com/drop](https://app.netlify.com/drop) ([`netlify.toml`](netlify.toml)).
