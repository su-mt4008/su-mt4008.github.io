# /// script
# requires-python = ">=3.12"
# ///
"""Pack the course's week 6 run into public/data/week-6/week6-course-run.zip, laid out like a
student's project folder, so the page's labels.py / labels.R and exercises run on it as they are:

    data/books.csv                  the 40 books, descriptions as scraped (not cleaned)
    data/raw/llm/main/*.json        the main run, one response per book
    data/raw/llm/rerun-seed-*/      the reruns of 10 books
    data/raw/llm/short-prompt/      the same 10 books with the short prompt
    data/raw/agent/trace.json       the agentic run
    prompts/books.txt               the prompt
    prompts/books-schema.json       the schema
    scrape.py, llm.py, extract.py, labels.py, transcribe.py, and the same in R

Run from the repository root after scripts/week6_collect.py:  uv run scripts/week6_zip.py
The zip is the same byte for byte each time (fixed dates, sorted names).
"""

import zipfile
from pathlib import Path

SRC = Path("public/data/week-6")
OUT = SRC / "week6-course-run.zip"

files = {"data/books.csv": SRC / "books.csv",
         "prompts/books.txt": SRC / "books.txt",
         "prompts/books-schema.json": SRC / "books-schema.json",
         "data/raw/agent/trace.json": SRC / "agent" / "trace.json"}
for path in (SRC / "code").iterdir():            # the scripts on the page, Python and R
    files[path.name] = path
for path in (SRC / "llm").rglob("*.json"):
    files[f"data/raw/llm/{path.relative_to(SRC / 'llm').as_posix()}"] = path

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(files):
        if not files[name].exists():
            print("missing:", files[name])
            continue
        info = zipfile.ZipInfo(name, date_time=(2026, 12, 6, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, files[name].read_bytes())
print(OUT, len(files), "files", OUT.stat().st_size // 1024, "KB")
