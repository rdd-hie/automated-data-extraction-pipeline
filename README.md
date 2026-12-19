# Automated Data Extraction & Cleaning Pipeline

A Python ETL pipeline that extracts unstructured product catalog records from HTML web pages and PDF reports, normalizes text and currency fields, validates schema constraints, and exports clean CSV datasets alongside an error log.

## Features
- **Multi-Source Extraction:** Scrapes live HTML product listings with `BeautifulSoup` and parses text records from PDF documents with `pypdf`.
- **Regex & Type Normalization:** Cleans inconsistent whitespace, strips mixed currency symbols, and enforces numeric types using `Pandas`.
- **Automated Quality Gate:** Separates valid records (`data_clean/validated_catalog.csv`) from malformed or corrupted entries (`data_clean/rejected_rows.csv`).

## Quickstart
```bash
git clone https://github.com
cd automated-data-extraction-pipeline
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Generate sample PDF and run pipeline
python generate_sample_pdf.py
python extractor.py
```

