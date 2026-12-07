# /// script
# requires-python = ">=3.12"
# dependencies = ["requests", "lxml", "pandas"]
# ///
"""Collect the data for week 6 (/lectures/week-6): scrape, then ask a language model.

Run from the repository root:  uv run scripts/week6_collect.py
Everything it downloads or receives is saved in public/data/week-6/, and a file that is already
there is never fetched again, so the script can be stopped and rerun. scripts/week6_figures.py
reads only those files.

1. Scraping, with ordinary code: the first two catalogue pages of https://books.toscrape.com
   (a site made for practising scraping) and the 40 book pages they link to -> books.csv.
2. The model, only for what the code can't do: read each description and fill in a form
   -> llm/main/<book>.json, one response per book, exactly as received.
3. The noise: 12 of the books again, four times, with the service's default settings (only the
   seed differs, so the service can't return a remembered answer), and once with a short prompt
   that names the fields but does not define them -> llm/<variant>/<book>.json.
4. One agentic run: the model gets a tool, fetch_page, and a task -> agent/trace.json.

The model is served by Pollinations (https://pollinations.ai), which needs no account: one reply
per 45 seconds per IP address. It remembers identical requests, so the reruns differ in the seed.
"""

import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from lxml import html as lxml_html

OUT = Path("public/data/week-6")
HEADERS = {"User-Agent": "MT4008 course example (Stockholm University)"}
SITE = "https://books.toscrape.com/"

# --- 1. Scraping: plain code, no model --------------------------------------------------------

def get(url, path):
    """Download url to path once; return the text."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        path.write_bytes(r.content)
        time.sleep(1)                                   # be polite
    return path.read_text(encoding="utf-8")


STARS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
rows = []
for page in [1, 2]:
    url = f"{SITE}catalogue/page-{page}.html"
    tree = lxml_html.fromstring(get(url, OUT / "html" / f"catalogue-page-{page}.html"))
    for href in tree.xpath("//article[@class='product_pod']/h3/a/@href"):
        book_url = urljoin(url, href)
        book_id = book_url.rstrip("/").split("/")[-2]   # e.g. a-light-in-the-attic_1000
        b = lxml_html.fromstring(get(book_url, OUT / "html" / f"{book_id}.html"))
        desc = b.xpath("//div[@id='product_description']/following-sibling::p[1]/text()")
        avail = " ".join(b.xpath("//p[contains(@class,'availability')]//text()")).strip()
        rows.append({
            "book_id": book_id,
            "title": b.xpath("//h1/text()")[0],
            "category": b.xpath("//ul[@class='breadcrumb']/li[3]/a/text()")[0],
            "price_gbp": float(b.xpath("//p[@class='price_color']/text()")[0].lstrip("£Â")),
            "stars": STARS[b.xpath("//p[contains(@class,'star-rating')]/@class")[0].split()[-1]],
            "in_stock": int(re.search(r"\((\d+) available\)", avail).group(1)),
            "description": desc[0].strip() if desc else "",
        })
books = pd.DataFrame(rows)
books.to_csv(OUT / "books.csv", index=False)
print("books:", len(books), " categories:", books["category"].value_counts().to_dict())

# --- 2. The model ------------------------------------------------------------------------------

URL = "https://text.pollinations.ai/openai"            # any OpenAI-compatible address works
MODEL = "openai"                                       # Pollinations' name for its default model
PROMPT = """You read the description of a book and fill in a form. Answer only from the description.

fiction: true if the book tells an invented story (a novel, short stories, a picture book), false otherwise.
audience: who the book is written for: "children", "young adult", "adult", or "unclear" if the description does not say or clearly imply it.
place: where the book is set, as the description names it (e.g. "Paris" or "a small town in Maine"), or null if no place is named.
period: when the book is set: "past", "present", "future", or "unclear" if the description does not say.
"""
SHORT_PROMPT = "Fill in the form for this book: fiction, audience, place, period."
SCHEMA = {
    "type": "object",
    "properties": {
        "fiction": {"type": "boolean"},
        "audience": {"type": "string", "enum": ["children", "young adult", "adult", "unclear"]},
        "place": {"type": ["string", "null"]},
        "period": {"type": "string", "enum": ["past", "present", "future", "unclear"]},
    },
    "required": ["fiction", "audience", "place", "period"],
    "additionalProperties": False,
}
(OUT / "books.txt").write_text(PROMPT)
(OUT / "books-schema.json").write_text(json.dumps(SCHEMA, indent=2) + "\n")

_last = [0.0]


def post(body):
    """One request to the model, at most one per 46 seconds; wait and retry when told to."""
    for _ in range(10):
        time.sleep(max(0, 46 - (time.time() - _last[0])))
        r = requests.post(URL, json=body, headers=HEADERS, timeout=180)
        _last[0] = time.time()
        if r.status_code in (402, 429):                # Pollinations says 402 when too fast
            print("  limit:", r.text[:120])
            continue
        if r.status_code >= 500:
            print("  server error", r.status_code)
            continue
        r.raise_for_status()
        return r
    raise RuntimeError("gave up")


def extract(book, variant, prompt, temperature, seed):
    path = OUT / "llm" / variant / f"{book['book_id']}.json"
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": prompt},
                     {"role": "user", "content": book["description"]}],
        "seed": seed,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "book", "strict": True, "schema": SCHEMA}},
    }
    if temperature is not None:
        body["temperature"] = temperature
    r = post(body)
    path.write_bytes(r.content)
    print(variant, book["book_id"], r.json()["choices"][0]["message"]["content"])


for _, book in books.iterrows():
    extract(book, "main", PROMPT, 0, 4008)

# --- 3. The noise: the same 12 books, again -------------------------------------------------
subset = books.iloc[::4].head(12)          # every 4th book: spread over both pages
for seed in [1, 2, 3, 4]:
    for _, book in subset.iterrows():
        extract(book, f"rerun-seed-{seed}", PROMPT, None, seed)
for _, book in subset.iterrows():
    extract(book, "short-prompt", SHORT_PROMPT, 0, 4008)

# --- 4. One agentic run: the model decides which pages to fetch ------------------------------
TASK = ("Find the cheapest book in the Travel category on https://books.toscrape.com/ "
        "and tell me its title, its price, and where it is set.")
TOOLS = [{"type": "function", "function": {
    "name": "fetch_page",
    "description": "Download a page from books.toscrape.com and return its visible text "
                   "and its links.",
    "parameters": {"type": "object", "properties": {"url": {"type": "string"}},
                   "required": ["url"], "additionalProperties": False}}}]


def fetch_page(url):
    """The tool: plain code. Only books.toscrape.com, text and links, at most 3500 characters.
    (With 6000, the fourth request of the first run was too large for Pollinations: 413.)"""
    if not url.startswith(SITE):
        return "Error: only pages on https://books.toscrape.com/ are allowed."
    r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        return f"Error: status {r.status_code}"
    tree = lxml_html.fromstring(r.content)
    for bad in tree.xpath("//script|//style"):
        bad.drop_tree()
    text = re.sub(r"\s+", " ", tree.text_content()).strip()
    links = [f"{a.text_content().strip()} -> {urljoin(url, a.get('href'))}"
             for a in tree.xpath("//a[@href]") if a.text_content().strip()]
    return (text[:2500] + "\n\nLINKS:\n" + "\n".join(links))[:3500]


trace_path = OUT / "agent" / "trace.json"
if not trace_path.exists():
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    messages = [{"role": "system", "content": "You answer questions about the website "
                 "books.toscrape.com. Use the tool to read pages; do not guess."},
                {"role": "user", "content": TASK}]
    steps, error = [], None
    try:
        for step in range(8):                          # never more than 8 rounds
            r = post({"model": MODEL, "messages": messages, "tools": TOOLS,
                      "temperature": 0, "seed": 4008})
            response = r.json()
            msg = response["choices"][0]["message"]
            messages.append(msg)
            calls = msg.get("tool_calls") or []
            steps.append({"step": step + 1, "model": response.get("model"),
                          "finish_reason": response["choices"][0].get("finish_reason"),
                          "usage": response.get("usage"), "content": msg.get("content"),
                          "tool_calls": [{"name": c["function"]["name"],
                                          "arguments": c["function"]["arguments"]} for c in calls]})
            print("agent step", step + 1, msg.get("content"), [c["function"]["arguments"] for c in calls])
            if not calls:                              # no tool asked for: the model is done
                break
            for c in calls:
                result = fetch_page(json.loads(c["function"]["arguments"])["url"])
                steps[-1].setdefault("results", []).append(result[:600])
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
    except Exception as err:                           # keep the trace of a failed run too
        error = repr(err)
        print("agent failed:", error)
    trace_path.write_text(json.dumps({"task": TASK, "steps": steps, "error": error,
                                      "request_chars": len(json.dumps(messages))},
                                     indent=2, ensure_ascii=False) + "\n")

# --- 5. The same book without a schema: a paragraph, not a row -------------------------------
free = OUT / "llm" / "free-text" / "tipping-the-velvet_999.json"
if not free.exists():
    free.parent.mkdir(parents=True, exist_ok=True)
    velvet = books.set_index("book_id").loc["tipping-the-velvet_999", "description"]
    r = post({"model": MODEL, "seed": 4008, "messages": [
        {"role": "user", "content": "Is this book fiction, who is it for, and where and when is "
                                    "it set?\n\n" + velvet}]})
    free.write_bytes(r.content)
    print("free text:", r.json()["choices"][0]["message"]["content"])
print("done")
