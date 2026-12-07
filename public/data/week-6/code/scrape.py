# Download the first two catalogue pages and the 40 book pages, once; build books.csv.
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from lxml import html

SITE = "https://books.toscrape.com/"
HEADERS = {"User-Agent": "MT4008 course example (Stockholm University)"}
RAW = Path("data/raw/html")
RAW.mkdir(parents=True, exist_ok=True)


def get(url, name):
    """Download url once into data/raw/html/name; return the parsed page."""
    path = RAW / name
    if not path.exists():
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        path.write_bytes(r.content)
        time.sleep(1)                          # be polite
    return html.fromstring(path.read_bytes())


def clean(text):
    """The site repeats the start of each description, and ends it with '...more'."""
    text = re.sub(r"\s*\.\.\.more$", "", text)
    k = text.find(text[:30], 1)                # where the start appears again
    return text[k:] if k > 0 else text


STARS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
rows = []
for page in [1, 2]:
    url = f"{SITE}catalogue/page-{page}.html"
    catalogue = get(url, f"catalogue-page-{page}.html")
    for href in catalogue.xpath("//article[@class='product_pod']/h3/a/@href"):
        book_url = urljoin(url, href)
        book_id = book_url.split("/")[-2]      # e.g. tipping-the-velvet_999
        b = get(book_url, f"{book_id}.html")
        stock = " ".join(b.xpath("//p[contains(@class,'availability')]//text()"))
        desc = b.xpath("//div[@id='product_description']/following-sibling::p[1]/text()")
        rows.append({
            "book_id": book_id,
            "title": b.xpath("//h1/text()")[0],
            "category": b.xpath("//ul[@class='breadcrumb']/li[3]/a/text()")[0],
            "price_gbp": float(b.xpath("//p[@class='price_color']/text()")[0].lstrip("£")),
            "stars": STARS[b.xpath("//p[contains(@class,'star-rating')]/@class")[0].split()[-1]],
            "in_stock": int(re.search(r"\((\d+) available\)", stock).group(1)),
            "description": clean(desc[0].strip()) if desc else "",
        })
pd.DataFrame(rows).to_csv("data/books.csv", index=False)
