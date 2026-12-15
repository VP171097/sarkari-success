# Sarkari Success

A modern, fast job-portal front end that mirrors the latest jobs, results, admit cards,
answer keys, admissions, syllabus, yojna and upcoming updates from rojgarresult.com.

- `index.html`, `css/`, `js/` – static front end (no build step)
- `scripts/fetch_data.py` – pulls headlines, links and key facts via the site's WordPress REST API into `data/` (full articles stay on the source site)
- `.github/workflows/update.yml` – refreshes `data/` every 30 min and deploys to GitHub Pages
- The page also re-checks the live API every few minutes in the browser and shows new items instantly.

Run locally: `python3 scripts/fetch_data.py && python3 -m http.server 8000`
