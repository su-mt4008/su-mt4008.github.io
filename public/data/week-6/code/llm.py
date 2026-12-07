import os
import time

import requests

URL = os.environ["LLM_URL"]
API_KEY = os.environ.get("LLM_API_KEY", "")         # empty for Pollinations and Ollama
MODEL = os.environ["LLM_MODEL"]


def chat(**body):
    """POST one request to the LLM; wait and retry when told to slow down."""
    headers = {"User-Agent": "MT4008 course example (Stockholm University)"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    while True:
        r = requests.post(URL, json={"model": MODEL, **body}, headers=headers, timeout=180)
        if r.status_code not in (402, 429):            # too many requests (402 on Pollinations)
            r.raise_for_status()
            return r
        time.sleep(float(r.headers.get("retry-after", 60)))
