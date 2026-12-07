# /// script
# requires-python = ">=3.12"
# dependencies = ["requests"]
# ///
"""The LLM step of the video example of week 6: from transcript to a table of claims.

Run from the repository root after scripts/week6_video.py:  uv run scripts/week6_video_llm.py
Reads public/data/week-6/video/transcript.json; splits it, with code, into parts of about a minute
at segment boundaries; asks the LLM (Pollinations, no key) for the claims in each part, with
structured output; saves every response in public/data/week-6/video/llm/part-NN.json, once, and the parts in parts.json.
"""

import json
import time
from pathlib import Path

import requests

OUT = Path("public/data/week-6/video")
URL = "https://text.pollinations.ai/openai"
HEADERS = {"User-Agent": "MT4008 course example (Stockholm University)"}
PROMPT = """You read part of the transcript of a NASA video about growing plants on the International Space Station, and list the claims made in it.

claim: one claim about plants, the experiments or what was found, in one short sentence of your own.
kind: "finding" if it says what the experiments found, "method" if it says how they were done, "background" for anything else.
quote: the words in the transcript the claim rests on, copied exactly, at most 20 words.
List only claims that are in this part of the transcript. If there are none, return an empty list."""
SCHEMA = {
    "type": "object",
    "properties": {"claims": {"type": "array", "items": {
        "type": "object",
        "properties": {"claim": {"type": "string"},
                       "kind": {"type": "string", "enum": ["finding", "method", "background"]},
                       "quote": {"type": "string"}},
        "required": ["claim", "kind", "quote"], "additionalProperties": False}}},
    "required": ["claims"], "additionalProperties": False,
}
(OUT / "claims-prompt.txt").write_text(PROMPT + "\n")
(OUT / "claims-schema.json").write_text(json.dumps(SCHEMA, indent=2) + "\n")

# Code: parts of at least 60 seconds, cut where a segment ends
segments = json.loads((OUT / "transcript.json").read_text())["segments"]
parts, current = [], []
for seg in segments:
    current.append(seg)
    if seg["end"] - current[0]["start"] >= 60:
        parts.append(current)
        current = []
if current:
    parts.append(current)
print(len(parts), "parts")
# the parts' times and text, so the table can point back into the video
(OUT / "parts.json").write_text(json.dumps(
    [{"part": k, "start": p[0]["start"], "end": p[-1]["end"], "text": " ".join(s["text"] for s in p)}
     for k, p in enumerate(parts, start=1)], indent=1, ensure_ascii=False) + "\n")

for k, part in enumerate(parts, start=1):
    path = OUT / "llm" / f"part-{k:02d}.json"
    if path.exists():
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    text = " ".join(s["text"] for s in part)
    body = {"model": "openai", "temperature": 0, "seed": 4008,
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "claims", "strict": True, "schema": SCHEMA}}}
    while True:
        r = requests.post(URL, json=body, headers=HEADERS, timeout=180)
        if r.status_code in (402, 429):
            time.sleep(46)
            continue
        r.raise_for_status()
        break
    path.write_bytes(r.content)                        # exactly as received
    print(k, r.json()["choices"][0]["message"]["content"][:300])
    time.sleep(46)
