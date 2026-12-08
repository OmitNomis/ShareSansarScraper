# ShareSansar Scraper — NEPSE Historical Data Archive

A self-updating archive of daily share prices from the Nepal Stock Exchange (NEPSE). A small Python scraper reads the [ShareSansar today's-share-price page](https://www.sharesansar.com/today-share-price) once per trading day via GitHub Actions, saves the session as a CSV, and publishes a static site with a JSON API and an Excel download.

[![Last updated](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FOmitNomis%2FShareSansarScraper%2Fmaster%2Fdocs%2Fapi%2Fmeta.json&query=%24.lastUpdated&label=last%20updated&color=brightgreen)](https://omitnomis.github.io/ShareSansarScraper/)
[![Trading days](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FOmitNomis%2FShareSansarScraper%2Fmaster%2Fdocs%2Fapi%2Fmeta.json&query=%24.tradingDays&label=trading%20days&color=blue)](https://omitnomis.github.io/ShareSansarScraper/download.html)
[![Symbols tracked](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FOmitNomis%2FShareSansarScraper%2Fmaster%2Fdocs%2Fapi%2Fmeta.json&query=%24.symbols&label=symbols&color=orange)](https://omitnomis.github.io/ShareSansarScraper/stock.html)

## 🌐 Live site

**Browse, chart, and download the data here — no code required:**

### 👉 https://omitnomis.github.io/ShareSansarScraper/

The site (served by GitHub Pages from the [`docs/`](./docs) folder) lets you:

- See a **daily market recap** — top gainers/losers, turnover, and breadth at a glance
- **Chart** any symbol's full price history, and compare two stocks side by side
- **Preview** any trading day's prices online
- **Download** individual days as CSV, or the full history as a combined Excel file

Data goes back to March 2024 and updates automatically every trading day.

---

## 2026-12-08 rewrite

On 2026-12-08 the project was rewritten and its git history was cleaned up:

- **New scraper.** `scrape.py` replaces the old Scrapy spider. It makes one request per day and names each CSV after the session date shown on the page, so holidays never create duplicate files.
- **Generated files are no longer committed.** The Excel workbook, JSON API, chart pages and sitemap are built during each deploy instead. Their URLs on the site are unchanged.
- **Smaller repository.** The old history held a new copy of the Excel workbook for every trading day. Those copies were removed from every commit, taking the repository from about 1.4 GB to under 15 MB. The daily CSVs and their history are unchanged.

### If you have an older clone or fork

All commit IDs changed, so an older copy can't simply be pulled. To sync a clone (this discards any local changes, so save them first):

```bash
git fetch origin
git reset --hard origin/master
git gc --prune=now   # optional: frees the space used by the old history
```

Or just clone it again. For a fork, the easiest fix is to delete it and fork again. GitHub's "Sync fork" button will offer to discard your fork's commits, which also works if you have no changes of your own.

---

## How it works

1. A scheduled GitHub Action runs `scrape.py` once a day, at 17:00 Nepal time. It makes **one request** to ShareSansar.
2. The page says which session it shows ("As of : YYYY-MM-DD"), so the table is saved as `docs/Data/YYYY_MM_DD.csv` for that date. On weekends and holidays the page still shows the last session, that file already exists, and nothing is written.
3. Only the new CSV is committed. Everything else is built fresh at deploy time and never committed:
   - `build_site_data.py`: the JSON API under `docs/api/`, a static chart page per symbol, and the sitemap
   - `build_downloads.py`: `combined_excel.xlsx` (one worksheet per session) and the file list the site reads
4. The built `docs/` folder is deployed to GitHub Pages.

## Project structure

```
ShareSansarScraper/
├── scrape.py                     # fetch the day's table → docs/Data/YYYY_MM_DD.csv
├── build_site_data.py            # CSVs → docs/api/*.json (+ site_pages.py: chart pages, sitemap)
├── build_downloads.py            # CSVs → combined_excel.xlsx + list_of_csv_files.txt
├── docs/                         # GitHub Pages site
│   ├── index.html, download.html, preview.html, stock.html, about.html
│   ├── js/, css/, assets/
│   └── Data/                     # the archive: one CSV per trading day (committed)
├── .github/workflows/scrape_action.yml  # daily scrape + deploy
└── requirements.txt
```

---

## JSON API

Every trading day the archive is also published as small JSON files under
[`docs/api/`](./docs/api) — no auth, no rate limits, served straight from GitHub Pages.
Base URL: `https://omitnomis.github.io/ShareSansarScraper/api/`

| Endpoint | What it returns |
| --- | --- |
| `meta.json` | Archive stats: `lastUpdated`, `firstDate`, `tradingDays`, `symbols`, `symbolsLatest`. |
| `symbols.json` | Array of every symbol ever traded, sorted. |
| `latest.json` | The most recent session: `{ date, count, rows[] }` with normalized OHLC/LTP/volume/turnover. |
| `history/{SYMBOL}.json` | One symbol's full price history, compact columnar: `{ symbol, cols, rows }`. |
| `recap/latest.json` | Latest-session highlights: breadth, turnover, top gainers/losers, and a plain-text `headline`. |

The full manifest lives at [`docs/api/index.json`](./docs/api/index.json). Example:

```js
const meta = await (await fetch(
  "https://omitnomis.github.io/ShareSansarScraper/api/meta.json"
)).json();

const nabil = await (await fetch(
  "https://omitnomis.github.io/ShareSansarScraper/api/history/NABIL.json"
)).json();
// nabil.cols === ["d","o","h","l","c","ltp","vwap","vol","to","dp"]
```

> Note: `ltp` falls back to `close` for sessions older than the LTP column, since the
> ShareSansar table layout changed over time. Numbers are JSON numbers (commas/`%` stripped).

---

## Running it yourself

### Prerequisites

[Python](https://www.python.org/downloads/) installed on your system.

### 1. Clone the repository

```bash
git clone https://github.com/OmitNomis/ShareSansarScraper.git
cd ShareSansarScraper
```

### 2. Set up a virtual environment (recommended)

```bash
python -m venv venv
```

Activate it:

- **Windows:** `venv\Scripts\activate`
- **macOS / Linux:** `source venv/bin/activate`

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Scrape, then build the site files

```bash
python scrape.py            # save the latest session to docs/Data/ (one request)
python build_site_data.py   # docs/api/, chart pages, sitemap
python build_downloads.py   # combined_excel.xlsx + file list
```

The build scripts are full, idempotent rebuilds from the CSVs, safe to run any time.
To preview the site locally: `python -m http.server -d docs`.

---

## Automation

[`.github/workflows/scrape_action.yml`](./.github/workflows/scrape_action.yml) has two jobs:

- **scrape** (daily at 11:15 UTC, on every push to `master`, or by hand): runs `scrape.py` and commits the new CSV, if there is one.
- **deploy**: builds the JSON API, chart pages, sitemap and Excel workbook, then publishes `docs/` to GitHub Pages. The daily run only deploys when a new session was added.

GitHub Pages must be set to **Source: GitHub Actions** (Settings → Pages).

## License

- **Code:** MIT, see [LICENSE](./LICENSE).
- **Data:** the market data in `docs/Data/` (and everything built from it) is scraped from [ShareSansar](https://www.sharesansar.com/) and originally comes from NEPSE. It is **not** covered by the MIT license, and this project does not grant any rights to it. Check ShareSansar's terms before redistributing it.
