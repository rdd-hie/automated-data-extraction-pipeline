import os
import re
import logging
import requests
import pandas as pd
from bs4 import BeautifulSoup
from pypdf import PdfReader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def extract_from_web(url: str) -> pd.DataFrame:
    """Scrapes book titles, prices, ratings, and availability from a catalog page."""
    logging.info(f"Fetching web data from {url}...")
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    records = []
    for article in soup.select("article.product_pod"):
        title = article.h3.a.get("title", "").strip()
        raw_price = article.select_one("p.price_color").get_text(strip=True)
        raw_stock = article.select_one("p.instock.availability").get_text(strip=True)
        rating_classes = article.select_one("p.star-rating").get("class", [])
        rating_word = next((c for c in rating_classes if c in RATING_MAP), None)

        records.append({
            "source": "web_catalog",
            "title": title,
            "raw_price": raw_price,
            "rating": RATING_MAP.get(rating_word),
            "availability": raw_stock
        })

    logging.info(f"Extracted {len(records)} raw records from web.")
    return pd.DataFrame(records)


def extract_from_pdf(pdf_path: str) -> pd.DataFrame:
    """Parses structured pipe-delimited rows from a PDF document."""
    if not os.path.exists(pdf_path):
        logging.warning(f"PDF not found at {pdf_path}. Skipping.")
        return pd.DataFrame()

    logging.info(f"Parsing PDF data from {pdf_path}...")
    reader = PdfReader(pdf_path)
    records = []

    for page in reader.pages:
        text = page.extract_text() or ""
        for line in text.splitlines():
            if line.startswith("Item:"):
                parts = [p.strip() for p in line.split("|")]
                row_dict = {}
                for part in parts:
                    if ":" in part:
                        k, v = part.split(":", 1)
                        row_dict[k.strip().lower()] = v.strip()

                records.append({
                    "source": "pdf_report",
                    "title": row_dict.get("item", ""),
                    "raw_price": row_dict.get("price", ""),
                    "rating": pd.to_numeric(row_dict.get("rating"), errors="coerce"),
                    "availability": row_dict.get("status", "")
                })

    logging.info(f"Extracted {len(records)} raw records from PDF.")
    return pd.DataFrame(records)


def clean_and_validate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cleans fields, enforces data types, and separates valid rows from rejected rows."""
    logging.info("Cleaning and validating combined dataset...")

    # Normalize text whitespace
    df["title"] = df["title"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df["availability"] = df["availability"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()

    # Strip currency symbols (£, $, Â) and convert price to float
    df["price_usd"] = (
        df["raw_price"]
        .astype(str)
        .apply(lambda x: re.sub(r"[^\d.]", "", x))
    )
    df["price_usd"] = pd.to_numeric(df["price_usd"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

    # Deduplicate by title
    df = df.drop_duplicates(subset=["title"], keep="first").copy()

    # Validation rules: title must exist, price must be > 0, rating must be 1-5
    valid_mask = (
        df["title"].str.len().gt(0)
        & df["price_usd"].notna()
        & (df["price_usd"] > 0)
        & df["rating"].between(1, 5)
    )

    clean_df = df[valid_mask].drop(columns=["raw_price"]).reset_index(drop=True)
    rejected_df = df[~valid_mask].reset_index(drop=True)

    logging.info(f"Validation complete: {len(clean_df)} valid rows, {len(rejected_df)} rejected rows.")
    return clean_df, rejected_df


def main():
    os.makedirs("data_clean", exist_ok=True)

    web_df = extract_from_web("http://books.toscrape.com")
    pdf_df = extract_from_pdf("data_raw/sample_catalog.pdf")

    combined_df = pd.concat([web_df, pdf_df], ignore_index=True)
    clean_df, rejected_df = clean_and_validate(combined_df)

    clean_path = "data_clean/validated_catalog.csv"
    error_path = "data_clean/rejected_rows.csv"

    clean_df.to_csv(clean_path, index=False)
    rejected_df.to_csv(error_path, index=False)

    logging.info(f"Saved clean dataset -> {clean_path}")
    logging.info(f"Saved rejected rows -> {error_path}")


if __name__ == "__main__":
    main()
