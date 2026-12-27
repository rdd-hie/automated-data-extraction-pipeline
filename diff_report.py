import csv
import json
from pathlib import Path

DATA_DIR = Path("data_clean")
CONFIG_PATH = Path("config.json")


def load_currency() -> str:
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return json.load(f).get("currency_symbol", "$")
    return "$"


def load_snapshot(path: Path) -> dict[str, dict]:
    data = {}
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = f"{row['store']}::{row['variant_id']}"
            data[key] = row
    return data


def main():
    snapshots = sorted(DATA_DIR.glob("snapshot_*.csv"))
    if len(snapshots) < 2:
        print("[INFO] Need at least 2 snapshots in data_clean/ to generate a diff.")
        return

    currency = load_currency()
    prev_path, curr_path = snapshots[-2], snapshots[-1]
    prev_data = load_snapshot(prev_path)
    curr_data = load_snapshot(curr_path)
    changes = []

    for key, curr in curr_data.items():
        name = f"{curr['product_title']} ({curr['variant_title']})"
        if key not in prev_data:
            changes.append({
                "store": curr["store"],
                "event": "NEW_PRODUCT",
                "product": name,
                "old_value": "-",
                "new_value": f"{currency}{curr['price']}",
                "url": curr["url"],
            })
            continue

        prev = prev_data[key]
        old_price = float(prev["price"])
        new_price = float(curr["price"])

        if old_price != new_price:
            pct = ((new_price - old_price) / old_price * 100) if old_price else 0.0
            event = "PRICE_DROP" if new_price < old_price else "PRICE_HIKE"
            changes.append({
                "store": curr["store"],
                "event": event,
                "product": name,
                "old_value": f"{currency}{old_price:.2f}",
                "new_value": f"{currency}{new_price:.2f} ({pct:+.1f}%)",
                "url": curr["url"],
            })

        if prev["available"] != curr["available"]:
            event = "BACK_IN_STOCK" if curr["available"] == "True" else "OUT_OF_STOCK"
            changes.append({
                "store": curr["store"],
                "event": event,
                "product": name,
                "old_value": "In Stock" if prev["available"] == "True" else "Out of Stock",
                "new_value": "In Stock" if curr["available"] == "True" else "Out of Stock",
                "url": curr["url"],
            })

    date_str = curr_path.stem.replace("snapshot_", "")
    out_file = DATA_DIR / f"changes_{date_str}.csv"
    fieldnames = ["store", "event", "product", "old_value", "new_value", "url"]

    with out_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(changes)

    print(f"[DIFF] {prev_path.name} -> {curr_path.name}: {len(changes)} changes -> {out_file}")


if __name__ == "__main__":
    main()
