# Rozgaar Khabar

A modern, fast job-portal front end for latest jobs, results, admit cards, answer keys, admissions, syllabus and yojana updates.

- `index.html`, `css/`, `js/` – static front end (no build step)
- `scripts/fetch_data.py` – pulls headlines, links and key facts via the site's WordPress REST API into `data/` (full articles stay on the source site)
- `.github/workflows/update.yml` – builds fresh data every 30 min and deploys to GitHub Pages (data is generated at deploy time and not committed, so branches never conflict on it)
- The page also re-checks the live API every few minutes in the browser and shows new items instantly.

Run locally: `python3 scripts/fetch_data.py && python3 -m http.server 8000`

## SEO, analytics and ads

Everything is controlled from `js/config.js` (leave a value empty to keep it off):

| Key | What it does |
| --- | --- |
| `siteUrl` | Public URL (canonical links, sitemap, share cards). Change it when you add a custom domain. |
| `ga4` | Google Analytics 4 measurement ID (`G-XXXXXXXXXX`); loads only after the visitor accepts cookies. |
| `clarity` | Microsoft Clarity project ID (heatmaps / recordings), also consent-gated. |
| `searchConsole` | Google Search Console verification token (adds the verification meta tag). |
| `adsenseClient` | AdSense publisher ID (`ca-pub-…`); also generates `ads.txt`. |
| `adSlots` | Ad unit IDs for `top`, `inline`, `drawer`, `post`. Slots without an ID stay hidden. |

On every deploy `scripts/build_seo.py` generates a crawlable page per post (`p/<id>.html`), `sitemap.xml` and `robots.txt`.

## Domain

The site is served from `https://rozgaarkhabar.in` (DNS at Hostinger -> GitHub Pages). Keep `siteUrl` in `js/config.js` in sync with the custom domain set under Settings -> Pages.
