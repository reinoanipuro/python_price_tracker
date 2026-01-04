import re
from typing import Dict, List, Optional
import os
import csv
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from playwright.sync_api import sync_playwright


# --- Configuration ---------------------------------------------------------
STORES = [
    {
        "name": "Prisma",
        "url": "https://www.prisma.fi/tuotteet/111204162/apple-iphone-17-256gb-kuura-mg6l4qn-a-111204162",
        "price_object": "section[data-test-id='product-price'] span.text-heading-medium-medium",
    },
    {
        "name": "Verkkokauppa",
        "url": "https://www.verkkokauppa.com/fi/product/1011410/Apple-iPhone-17-256-Gt-puhelin-kuura",
        "price_object": "span.sc-kAkpmW.sc-1sb4xgl-0.sc-946knr-1.jyEBFj.kVdvpY",
    },
    {
        "name": "DNA",
        "url": "https://kauppa.dna.fi/tuote/p/apple-iphone-17-5g-256-gt-kuura",
        "price_object": "div.sc-uTkjZ.fwtXdx div.sc-eOfwBW.gqMytT",
    },
    {
        "name": "Gigantti",
        "url": "https://www.gigantti.fi/product/puhelimet-tabletit-ja-alykellot/puhelimet/iphone-17-5g-alypuhelin-256-gb-kuura/982720",
        "price_object": "div[data-primary-price]",
    },
    {
        "name": "Elisa",
        "url": "https://elisa.fi/kauppa/tuote/apple-iphone-17-256-gt-5g?paymentOption=1&deviceTypeId=16795&deviceVariant=iPhone%2017%20256%20Gt%205G%20Kuura",
        "price_object": "div.ds-price-content span.ds-price-content-number",
    },
    {
        "name": "Power",
        "url": "https://www.power.fi/puhelimet-ja-kamerat/puhelimet/apple-iphone-17-256-gt-kuura/p-4157286/",
        "price_object": "pwr-price span",
    },
    {
        "name": "Telia",
        "url": "https://www.telia.fi/kauppa/tuote/apple-iphone-17/mg6l4qn-a",
        "price_object": "span.price-now.pricingText--md",
    },
]




# --- Utilities -------------------------------------------------------------


def fetch_html(url: str, timeout: int = 10) -> Optional[str]:
    headers = {"User-Agent": "price-tracker/1.0 (+https://example.org)"}
    try:
        r = requests.get(url, headers=headers, timeout=timeout)
        r.raise_for_status()
        return r.text
    except Exception as exc:  # keep broad for network errors
        print(f"Failed to fetch {url}: {exc}")
        return None


def normalize_price(text: str) -> Optional[float]:
    if not text:
        return None

    # remove NBSP and currency signs
    s = text.replace("\xa0", " ").replace("€", "").strip()

    # find a number with optional decimal (comma or dot)
    m = re.search(r"(\d[\d\s]*[.,]?\d*)", s)
    if not m:
        return None

    num = m.group(1)
    # remove spaces, convert comma to dot
    num = num.replace(" ", "").replace(",", ".")
    try:
        return float(num)
    except ValueError:
        return None





def append_rows_to_csv(filename: str, rows: List[Dict[str, str]]) -> None:
    header = ["store", "price", "date", "raw"]
    file_exists = os.path.exists(filename)
    with open(filename, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=header)
        if not file_exists:
            writer.writeheader()
        for r in rows:
            writer.writerow({
                "store": r.get("store", ""),
                "price": r.get("price", ""),
                "date": r.get("date", ""),
                "raw": r.get("raw", ""),
            })


# --- Parsing logic --------------------------------------------------------

def fetch_playwright(url: str, selector: str) -> Optional[str]:
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            locator = page.locator(selector)
            texts: list = []
            try:
                texts = locator.all_text_contents()
            except Exception:
                pass
            if not texts:
                try:
                    page.wait_for_selector(selector, state="attached", timeout=5000)
                    texts = page.locator(selector).all_text_contents()
                except Exception:
                    pass
            browser.close()
            for t in texts:
                if t and re.search(r"\d", t):
                    return t.strip()
            return texts[0].strip() if texts else None
    except Exception:
        return None


def get_price_for_store(store: Dict[str, str]) -> Optional[str]:
    html = fetch_html(store["url"])
    if html:
        soup = BeautifulSoup(html, "html.parser")
        name = store["name"].lower()
        if name == "gigantti":
            e = soup.select_one("div[data-primary-price]")
            if e and e.has_attr("data-primary-price"):
                return e["data-primary-price"].strip()
        if name == "power":
            e = soup.select_one("pwr-price span") or next((p.find("span") for p in soup.find_all("pwr-price") if p.find("span")), None)
            if e:
                return e.get_text(strip=True)
        sel = store.get("price_object")
        if sel:
            e = soup.select_one(sel)
            if e:
                return e.get_text(strip=True)
    sel = store.get("price_object") or "pwr-price span"
    return fetch_playwright(store["url"], sel)


def read_last_prices(csv_file: str) -> Dict[str, float]:
    """Return a mapping of store -> last recorded price from CSV."""
    last: Dict[str, float] = {}
    try:
        with open(csv_file, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                store = row.get("store", "")
                price = row.get("price", "").strip()
                if store and price:
                    try:
                        last[store] = float(price)
                    except Exception:
                        continue
    except FileNotFoundError:
        return {}
    return last


def get_store_url(name: str) -> str:
    for s in STORES:
        if s.get("name") == name:
            return s.get("url", "")
    return ""


def send_price_drop_notification(drops: List[Dict[str, object]]) -> None:
    """Send a price-drop notification via Telegram.

    Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from environment variables.
    If not set, the function will print a message and skip sending.
    """
    if not drops:
        return

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not bot_token or not chat_id:
        print("TELEGRAM_BOT_TOKEN and/or TELEGRAM_CHAT_ID not set — skipping Telegram notification")
        return

    # Build the message body
    lines = [f"Price drop detected: {len(drops)} store(s)", ""]
    for d in drops:
        lines.append(f"{d['store']}: {d['prev']:.2f} -> {d['curr']:.2f} ({d.get('raw', '')})")
        if d.get("url"):
            lines.append(f"{d['url']}")
        lines.append("")
    message = "\n".join(lines)

    try:
        import requests

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        data = {"chat_id": chat_id, "text": message}
        resp = requests.post(url, data=data, timeout=10)
        try:
            resp_json = resp.json()
        except Exception:
            resp_json = None

        if resp.status_code == 200 and (resp_json is None or resp_json.get("ok", True)):
            print("Sent Telegram notification")
        else:
            print(f"Telegram notify failed: status={resp.status_code}, body={resp.text}")
    except Exception as exc:
        print(f"Failed to send Telegram notification: {exc}")


def main() -> None:
    results: List[Dict[str, Optional[str]]] = []
    for s in STORES:
        raw = get_price_for_store(s)
        val = normalize_price(raw)
        results.append({"store": s["name"], "raw": raw or "", "price": val})
        # TEST OVERRIDE: force Prisma price to 800 for testing price-drop behavior
        if s["name"] == "Prisma": results[-1]["price"] = 690.0

    # Print summary
    for r in results:
        price = r["price"]
        if price is not None:
            print(f"{r['store']}: {price:.2f} €")
        else:
            print(f"{r['store']}: n/a (raw: {r['raw'] or 'n/a'})")

    # Append results to CSV for automation
    csv_file = os.getenv("PRICE_CSV", "prices.csv")

    # Read previous prices before appending current ones
    previous = read_last_prices(csv_file)

    # Use day-month-year format as requested
    ts = datetime.now(timezone.utc).strftime('%d-%m-%Y')
    rows = []
    drops: List[Dict[str, object]] = []

    for r in results:
        rows.append({
            "store": r["store"],
            "price": f"{r['price']:.2f}" if r["price"] is not None else "",
            "date": ts,
            "raw": r["raw"],
        })
        prev_price = previous.get(r["store"])
        curr_price = r["price"]
        if prev_price is not None and curr_price is not None and curr_price < prev_price:
            drops.append({"store": r["store"], "prev": prev_price, "curr": curr_price, "raw": r["raw"], "url": get_store_url(r["store"])})

    append_rows_to_csv(csv_file, rows)

    if drops:
        send_price_drop_notification(drops)


if __name__ == "__main__":
    main()
