import hashlib
import json
from pathlib import Path

import pandas as pd

from llm import MODEL, chat

PROMPT = Path("prompts/books.txt").read_text()
SCHEMA = json.loads(Path("prompts/books-schema.json").read_text())
# a new prompt, schema or LLM gets a new folder
VERSION = hashlib.sha256((PROMPT + json.dumps(SCHEMA) + MODEL).encode()).hexdigest()[:8]
RAW = Path("data/raw/llm") / VERSION
RAW.mkdir(parents=True, exist_ok=True)

books = pd.read_csv("data/books.csv").dropna(subset=["description"])
for _, book in books.iterrows():
    path = RAW / f"{book['book_id']}.json"
    if path.exists():                          # already asked: don't ask again
        continue
    r = chat(messages=[{"role": "system", "content": PROMPT},
                       {"role": "user", "content": book["description"]}],
             temperature=0, seed=4008,         # the most likely answer, as far as the service allows
             response_format={"type": "json_schema",
                              "json_schema": {"name": "book", "strict": True, "schema": SCHEMA}})
    path.write_bytes(r.content)                # exactly as received
print("answers in", RAW)
