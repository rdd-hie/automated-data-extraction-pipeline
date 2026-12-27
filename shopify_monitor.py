import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

CONFIG_PATH = Path("config.json")
OUTPUT_DIR = Path("data_clean")
OUTPUT_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def fetch_json_with_retry(url: str, retries: int = 3) -> dict | None:
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code == 429:
                time.sleep(attempt * 15)
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"[RETRY {attempt}/{retries}] {url}: {e}")
            time.sleep(2)
    return None


def fetch_store_products(domain: str) -> list[dict]:
    domain = domain.replace("https://", "").replace("http://", "").strip("/")
    rows = []
    page = 1

    while True:
        url = f"https://{domain}/products.json?limit=250&page={page}"
        payload = fetch_json_with_retry(url)
        if not payload:
            break

        products = payload.get("products", [])
        if not products:
            break

        for p in products:
            title = (p.get("title") or "").strip()
            handle = p.get("handle") or ""
            product_url = f"https://{domain}/products/{handle}"
            product_type = (p.get("product_type") or "").strip()

            for v in p.get("variants", []):
                try:
                    price = float(v.get("price") or 0.0)
                except ValueError:
                    price = 0.0

                rows.append({
                    "store": domain,
                    "variant_id": str(v.get("id", "")),
                    "product_title": title,
                    "variant_title": (v.get("title") or "").strip(),
                    "product_type": product_type,
                    "price": f"{price:.2f}",
                    "compare_at_price": v.get("compare_at_price") or "",
                    "available": str(bool(v.get("available", False))),
                    "url": product_url,
                })

        page += 1
        time.sleep(3.0)

    print(f"[OK] {domain}: fetched {len(rows)} variants")
    return rows


def main():
    config = load_config()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    all_rows = []

    for domain in config.get("stores", []):
        all_rows.extend(fetch_store_products(domain))

    if not all_rows:
        print("[WARN] No data collected. Check config.json domains.")
        return

    out_file = OUTPUT_DIR / f"snapshot_{today}.csv"
    fieldnames = [
        "store", "variant_id", "product_title", "variant_title",
        "product_type", "price", "compare_at_price", "available", "url"
    ]
    with out_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"[SAVED] {out_file} ({len(all_rows)} total rows)")


if __name__ == "__main__":
    main()
