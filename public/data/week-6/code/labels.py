import json
import sys
from pathlib import Path

import jsonschema
import pandas as pd

SCHEMA = json.loads(Path("prompts/books-schema.json").read_text())


def check(response):
    """The answer as a dict if it finished and fits the schema, otherwise None."""
    choice = response["choices"][0]
    if choice.get("finish_reason") != "stop":      # cut off, refused or filtered
        return None
    try:
        answer = json.loads(choice["message"]["content"])
        jsonschema.validate(answer, SCHEMA)
    except (json.JSONDecodeError, TypeError, jsonschema.ValidationError):
        return None
    return answer


rows = []
for path in sorted(Path(sys.argv[1]).glob("*.json")):
    response = json.loads(path.read_text())
    answer = check(response)
    rows.append({"book_id": path.stem, "model": response.get("model"),
                 "valid": answer is not None, **(answer or {})})
labels = pd.DataFrame(rows)
labels.to_csv("data/llm-labels.csv", index=False)
print(labels["valid"].sum(), "of", len(labels), "answers valid")
