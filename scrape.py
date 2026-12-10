"""Save one trading session from ShareSansar's today's-share-price page.

    python scrape.py                 fetch the live page (one request)
    python scrape.py --html page.html  parse a saved copy instead (for testing)

The page states which session it shows ("As of : YYYY-MM-DD"), so the CSV is
named after that date, not after the clock. On weekends and holidays the page
still shows the last session; that file already exists, so nothing is written.
During trading hours the page shows today's session with live, unfinished
prices, so a run before the close writes nothing (a late scheduled run must not
archive half a day, because a later run would then skip that date).

Exit codes: 0 = saved or already had it, 1 = the page could not be read.
"""

import argparse
import csv
import os
import re
import sys
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import requests
from lxml import html

URL = "https://www.sharesansar.com/today-share-price"
DATA_DIR = os.path.join("docs", "Data")
NEPAL = ZoneInfo("Asia/Kathmandu")
CLOSED_AFTER = time(15, 30)  # NEPSE trades 11:00-15:00 Nepal time; 30 min margin
USER_AGENT = "ShareSansarScraper (+https://github.com/OmitNomis/ShareSansarScraper)"


def fetch(url=URL):
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    resp.raise_for_status()
    return resp.text


def cell_text(el):
    """Visible text of a table cell, whitespace collapsed."""
    return " ".join(el.text_content().split())


def parse(page):
    """Return (session_date, header, rows) from the page's HTML."""
    doc = html.fromstring(page)

    stamp = doc.xpath('//h5[contains(., "As of")]//span/text()')
    match = re.search(r"\d{4}-\d{2}-\d{2}", stamp[0]) if stamp else None
    if not match:
        raise ValueError('no "As of" session date on the page')
    session = date.fromisoformat(match.group())

    tables = doc.xpath('//table[@id="headFixed"]')
    if not tables:
        raise ValueError("price table not found")
    table = tables[0]

    header = [cell_text(th) for th in table.xpath(".//thead//th")]
    rows = []
    for tr in table.xpath(".//tbody/tr"):
        cells = [cell_text(td) for td in tr.xpath("./td")]
        if any(cells):
            rows.append(cells)

    if not header or not rows:
        raise ValueError("price table is empty")
    bad = [r for r in rows if len(r) != len(header)]
    if bad:
        raise ValueError(f"{len(bad)} rows do not match the {len(header)}-column header")
    return session, header, rows


def still_trading(session, now=None):
    """True if the page shows today's session and the market may not have closed yet."""
    now = now or datetime.now(NEPAL)
    return session == now.date() and now.time() < CLOSED_AFTER


def save(session, header, rows, data_dir=DATA_DIR):
    """Write the CSV unless the session is already archived. Returns the path or None."""
    path = os.path.join(data_dir, session.strftime("%Y_%m_%d") + ".csv")
    if os.path.exists(path):
        return None
    os.makedirs(data_dir, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    os.replace(tmp, path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--html", help="parse this saved page instead of fetching")
    ap.add_argument("--data-dir", default=DATA_DIR)
    args = ap.parse_args(argv)

    try:
        if args.html:
            with open(args.html, encoding="utf-8") as fh:
                page = fh.read()
        else:
            page = fetch()
        session, header, rows = parse(page)
    except (requests.RequestException, ValueError, OSError) as exc:
        print(f"scrape failed: {exc}", file=sys.stderr)
        return 1

    if still_trading(session):
        print(f"session {session} is still trading; not saving a partial day")
        return 0

    path = save(session, header, rows, args.data_dir)
    if path:
        print(f"saved {path} ({len(rows)} symbols)")
    else:
        print(f"session {session} already archived; nothing to do")
    return 0


if __name__ == "__main__":
    sys.exit(main())
