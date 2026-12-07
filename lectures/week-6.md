---
outline: 2
---

# Text as Data: An Introduction to LLMs for Data Collection

::: tip Optional, but highly recommended
This post is not a required part of the course, and it has no homework. But if your project has
open answers, reviews, articles, recordings or videos in it, this is how to turn them into
columns you can analyse, without fooling yourself.
:::

Large language models (LLMs) can read text and fill in a table: is this book fiction, where is it
set, what does this speaker claim? This post is a short introduction to using them for data
collection. Three ideas carry it:

1. **Code first.** Fetch, parse and clean with code; give the LLM only what takes reading.
2. **Structured output.** Reach the LLM through an API, as in week 5, and ask it to fill in a
   form, so every answer is a row you can count.
3. **Check everything.** An LLM's answers are not facts: they can change from one run to the
   next, and they can be wrong in ways that look right.

We use one example throughout, then show the same pipeline on a **video**, and end with a first
look at **agents**. Everything the course's own run sent and received is in
<a href="/data/week-6/week6-course-run.zip" download>week6-course-run.zip</a>, so you can follow
along without calling an LLM at all.

## The example: what are these books about?

[Books to Scrape](https://books.toscrape.com) is a made-up bookshop built for practising
scraping. Each book has a page with a title, a price, a category and a **description**, a
paragraph of free text. For the first 40 books we ask:

> **Is it fiction, who is it for, and where and when is it set?**

None of those answers has a place of its own on the page. They are in the description, in words:

> Nan King, an oyster girl, is captivated by the music hall phenomenon Kitty Butler, a male
> impersonator extraordinaire treading the boards in Canterbury. […]

A person reads this and writes down: fiction, for adults, set in Canterbury, in the past. No
regular expression can do that. That reading is the job for an LLM, and the only job we give it.

## Code first, the LLM last

An LLM could also download the pages and find the prices. It shouldn't:

<InlineSvg name="diagram-code-first" caption="The pipeline of this post. Code downloads the pages and reads every field with a fixed place on the page; the LLM reads only the description; code checks what it says." />

Code is **exact**, **fast** (40 pages in under a minute; the free LLM took the better part of an
hour), **free**, and gives **the same answer every time**. So:

> **Everything with a fixed place or a fixed pattern, read with code (weeks 3–5). Give the LLM
> only what takes reading, and check what it says.**

Code also cleans the text before the LLM sees it. On this site each description starts with a
cut-off copy of itself; removing it with a rule makes the text 27% shorter, which is 27% fewer
tokens to pay for. The scraping itself is week 5 code: `scrape.py` and `scrape.R` are in the
zip, with every other script on this page.

## What an LLM does

An LLM writes its answer one small piece of a word (a **token**) at a time. At each step it gives
every possible next token a probability, and one is **drawn**:

<InlineSvg name="diagram-llm-call" caption="One call. The instructions and one description go in; for each next token the LLM gives probabilities, and one is drawn. The probabilities here are an illustration." />

Two things follow:

- **It is not deterministic.** The same text can get a different answer the next time. So you save
  every answer, and check how much they move.
- **It always answers.** A confident wrong answer is also likely text. If the description names no
  place, the LLM may still produce one: a **hallucination**, and nothing in the answer tells you so.

## An LLM is a web API

This is the API part of the course again. You don't run an LLM in your own code: it runs on a
company's servers, and you send it a request, exactly as you sent one to the Nobel Prize API in
[week 5](/lectures/week-5#one-request-from-code). Here are the two side by side:

:::code-group
```python [Python: week 5]
import requests

URL = "https://api.nobelprize.org/2.1/laureates"
HEADERS = {"User-Agent": "MT4008 course example (Stockholm University)"}

r = requests.get(URL, params={"nobelPrizeCategory": "phy", "limit": 2},
                 headers=HEADERS, timeout=30)
r.raise_for_status()      # stop with an error if the status is 4xx or 5xx
page = r.json()           # JSON text -> dictionaries and lists
page["laureates"][0]["knownName"]["en"]   # 'Aage N. Bohr'
```
```python [Python: an LLM]
import json
import os

import requests

URL = "https://api.groq.com/openai/v1/chat/completions"
HEADERS = {"User-Agent": "MT4008 course example (Stockholm University)",
           "Authorization": f"Bearer {os.environ['LLM_API_KEY']}"}   # a key, as in week 5

r = requests.post(URL, json={"model": "openai/gpt-oss-20b",
                             "messages": [{"role": "system", "content": PROMPT},
                                          {"role": "user", "content": description}],
                             "response_format": {"type": "json_schema", "json_schema":
                                 {"name": "book", "strict": True, "schema": SCHEMA}}},
                  headers=HEADERS, timeout=180)
r.raise_for_status()      # stop with an error if the status is 4xx or 5xx
reply = r.json()          # JSON text -> dictionaries and lists
answer = json.loads(reply["choices"][0]["message"]["content"])   # the answer is JSON too
answer["place"]           # 'Canterbury'
```
```r [R: week 5]
library(httr2)

url <- "https://api.nobelprize.org/2.1/laureates"
resp <- request(url) |>
  req_url_query(nobelPrizeCategory = "phy", limit = 2) |>
  req_user_agent("MT4008 course example (Stockholm University)") |>
  req_perform()                 # stops with an error if the status is 4xx or 5xx
page <- resp_body_json(resp)    # JSON text -> nested lists
page$laureates[[1]]$knownName$en   # "Aage N. Bohr"
```
```r [R: an LLM]
library(httr2)
library(jsonlite)

url <- "https://api.groq.com/openai/v1/chat/completions"
resp <- request(url) |>
  req_body_json(list(model = "openai/gpt-oss-20b",
                     messages = list(list(role = "system", content = prompt),
                                     list(role = "user", content = description)),
                     response_format = list(type = "json_schema", json_schema =
                       list(name = "book", strict = TRUE, schema = schema)))) |>
  req_auth_bearer_token(Sys.getenv("LLM_API_KEY")) |>   # a key, as in week 5
  req_user_agent("MT4008 course example (Stockholm University)") |>
  req_perform()                 # stops with an error if the status is 4xx or 5xx
reply <- resp_body_json(resp)   # JSON text -> nested lists
answer <- fromJSON(reply$choices[[1]]$message$content)   # the answer is JSON too
answer$place                    # "Canterbury"
```
:::

Line by line, it is the same request, and every habit from week 5 carries over:

<InlineSvg name="diagram-model-api" caption="A call to an LLM is a call to a web API: POST JSON with the messages and the schema to an address, with your key in a header, and get JSON back." />

| Week 5: the Nobel Prize API | An LLM |
|---|---|
| `GET`, with the question as parameters in the URL | `POST`, with the question as a JSON **body**: the model, the messages, the schema |
| [a key](/lectures/week-5#api-keys) in `.env`, never in Git | the same; it goes in the `Authorization` header |
| stop on errors, set a timeout, send a User-Agent | the same |
| the data under `laureates` | the answer under `choices[0].message.content`, as a JSON string: parse it a second time |
| [`429`: slow down](/lectures/week-5#be-polite) and respect the limits | the same; free plans are strict (one reply per 45 seconds, or about 1 000 a day) |
| check `meta`: did the API understand you? | check `model` (which LLM answered) and `finish_reason` (did it finish?) |
| [cache every response](/lectures/week-5#cache-the-raw-responses) in `data/raw/` | the same, and it matters even more: ask again and the answer may change |

Two things are new. The body holds a list of **messages**: a `system` message with your
instructions, the same for every text, and a `user` message with one text. And the API has **no
memory**: each request stands alone, which is what you want, one request per text. This is what
came back for *Tipping the Velvet* (shortened):

```json
{
  "model": "gpt-6-luna-classic",
  "choices": [{
    "message": {"content": "{\"fiction\":true,\"audience\":\"adult\",\"place\":\"Canterbury\",\"period\":\"past\"}"},
    "finish_reason": "stop"
  }],
  "usage": {"total_tokens": 462}
}
```

We asked for `"openai"` and `gpt-6-luna-classic` answered: record the name in the response. And
`finish_reason` must be `"stop"`; anything else means the answer was cut off or refused.

Almost every service accepts this same request, so only the address, the key and the model name
change. Keep them in `.env`, as in week 5:

| Where | `LLM_URL` | Key | `LLM_MODEL` |
|---|---|---|---|
| **Online, free key** ([Groq](https://console.groq.com/keys)) | `https://api.groq.com/openai/v1/chat/completions` | yes | `openai/gpt-oss-20b` |
| **Online, no account** ([Pollinations](https://pollinations.ai)) | `https://text.pollinations.ai/openai` | no | `openai` |
| **Your laptop** ([Ollama](https://ollama.com)) | `http://localhost:11434/v1/chat/completions` | no | e.g. `llama3.2` |

Free plans may keep what you send. Public text is fine; anything personal belongs on your own
laptop (Ollama), or nowhere ([week 5: personal data](/lectures/week-5#personal-data)).

<details>
<summary><strong>llm.py / llm.R</strong>: the same request as a function, which waits when told to slow down (open to copy)</summary>

:::code-group
```python [Python: llm.py]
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
```
```r [R: llm.R]
library(httr2)

readRenviron(".env")
llm_url <- Sys.getenv("LLM_URL")
api_key <- Sys.getenv("LLM_API_KEY")                # empty for Pollinations and Ollama
model <- Sys.getenv("LLM_MODEL")

chat <- function(...) {
  req <- request(llm_url) |>
    req_user_agent("MT4008 course example (Stockholm University)") |>
    req_body_json(list(model = model, ...)) |>
    req_timeout(180) |>
    req_retry(max_tries = 10,                         # too many requests (402 on Pollinations)
              is_transient = \(resp) resp_status(resp) %in% c(402, 429),
              after = \(resp) as.numeric(resp_header(resp, "retry-after", default = "60")))
  if (api_key != "") req <- req_auth_bearer_token(req, api_key)
  req_perform(req)
}
```
:::

Python: `uv add requests`, and run with `uv run --env-file .env python …`. In R, the package
[ellmer](https://ellmer.tidyverse.org) does all of this for you.

</details>

## Structured output: a form, not a chat

Ask an LLM "what is this book?" and you get a paragraph. The course asked about *Tipping the
Velvet* that way:

> Yes. ***Tipping the Velvet* by Sarah Waters is a work of historical fiction.** […] It begins in
> **Canterbury** and later moves to **London**, especially the music halls around Leicester
> Square. It's set in **late-19th-century Victorian England**, beginning in the 1880s.

You can't count paragraphs. And look closely: the author, London, Leicester Square and the 1880s
are **not in the description**. The LLM answered from memory, not from the text.

Instead, send a **schema**: the columns you want and the values each may take. The service then
makes the LLM fill in a form. This is **structured output**, and it is the most important
technique in this post.

<InlineSvg name="diagram-structured" caption="Structured output. The schema fixes the form of the answer: the fields, their types, the allowed values. It does not make the values right." />

The schema is written in JSON Schema and sent under `response_format`
([books-schema.json](/data/week-6/books-schema.json)):

```json
{
  "type": "object",
  "properties": {
    "fiction":  {"type": "boolean"},
    "audience": {"type": "string", "enum": ["children", "young adult", "adult", "unclear"]},
    "place":    {"type": ["string", "null"]},
    "period":   {"type": "string", "enum": ["past", "present", "future", "unclear"]}
  },
  "required": ["fiction", "audience", "place", "period"],
  "additionalProperties": false
}
```

**How can the service promise the form?** At each step it gives every token that would break the
schema probability zero: after `"period": "` only the four allowed values can be drawn. Among
those, the LLM still draws by its own probabilities. **The schema fixes the form, not the
truth.**

Design the form like a questionnaire, before you see any answers:

- **Decide what one row is**: one book, one job ad, or one claim in a speech.
- **Fixed categories** (`enum`) wherever you can; you can count them. Lists are allowed too
  (`"type": "array"`), e.g. the skills a job ad asks for.
- **A way to say "I don't know"**: `unclear` or `null`. Without it, the LLM must guess.
- **Definitions in the prompt**, the same words you will put in your report. Our prompt is
  [books.txt](/data/week-6/books.txt): for example, *"place: where the book is set, as the
  description names it, or null if no place is named."*

## Run once, save everything

Your report must never call an LLM: the check has no key, and the numbers would change on every
render. So you do what you did with the Nobel Prize API in
[week 5](/lectures/week-5#cache-the-raw-responses): a script asks once and saves every response
exactly as received, and the report reads only files.

<InlineSvg name="diagram-run-once" caption="The script calls the LLM once per book and saves each response exactly as received; the report reads only the table built from them." />

Two details matter. **One file per text**, skipped if it exists, as in week 5, so a run that hits
the daily limit continues tomorrow. And **one folder per version** of the prompt, schema and LLM, so answers to
an old prompt are never mixed with new ones.

<details>
<summary><strong>extract.py / extract.R</strong>: ask once, save every response (open to copy)</summary>

:::code-group
```python [Python: extract.py]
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
```
```r [R: extract.R]
library(httr2)
library(jsonlite)
library(readr)
library(dplyr)
source("llm.R")

prompt <- read_file("prompts/books.txt")
schema <- fromJSON("prompts/books-schema.json", simplifyVector = FALSE)
# a new prompt, schema or LLM gets a new folder
version <- substr(rlang::hash(list(prompt, schema, model)), 1, 8)
raw <- file.path("data/raw/llm", version)
dir.create(raw, recursive = TRUE, showWarnings = FALSE)

books <- read_csv("data/books.csv") |> filter(!is.na(description))
for (i in seq_len(nrow(books))) {
  path <- file.path(raw, paste0(books$book_id[i], ".json"))
  if (file.exists(path)) next                 # already asked: don't ask again
  r <- chat(messages = list(list(role = "system", content = prompt),
                            list(role = "user", content = books$description[i])),
            temperature = 0, seed = 4008,     # the most likely answer, as far as the service allows
            response_format = list(type = "json_schema",
              json_schema = list(name = "book", strict = TRUE, schema = schema)))
  writeBin(resp_body_raw(r), path)            # exactly as received
}
cat("answers in", raw, "\n")
```
:::

</details>

## Check everything

> **Check every column an LLM gives you, before you build on it.**

Four checks, from cheapest to most work. They ask whether the answers have the right **form**,
whether they are **stable**, and whether they are **right**. A stable answer can still be wrong.

<InlineSvg name="diagram-checks" caption="Four checks on an LLM's answers. Validating checks the form, rerunning the stability, comparing and reading by hand whether the answers are right." />

**1. Validate.** Did each answer finish, and does it fit the schema? In the course's run, 39 of 40
did. For *Scott Pilgrim's Precious Little Life*, a comic, the reply was *"I'm sorry, but I cannot
assist with that request."*, with `finish_reason: "content_filter"`. The schema didn't prevent
it. An invalid answer is a **missing value**: report how many, and look at which texts failed. If
they are all of one kind, leaving them out biases the table.

<details>
<summary><strong>labels.py / labels.R</strong>: build the table and validate every answer (open to copy)</summary>

Run it on the course's answers: `uv run python labels.py data/raw/llm/main` (Python:
`uv add jsonschema pandas`), or `Rscript labels.R data/raw/llm/main`.

:::code-group
```python [Python: labels.py]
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
```
```r [R: labels.R]
library(jsonlite)
library(readr)
library(dplyr)

schema <- fromJSON("prompts/books-schema.json", simplifyVector = FALSE)

check <- function(r) {    # the answer as a list if it finished and fits the schema, otherwise NULL
  choice <- r$choices[[1]]
  if (!identical(choice$finish_reason, "stop")) return(NULL)  # cut off, refused or filtered
  a <- tryCatch(fromJSON(choice$message$content, simplifyVector = FALSE), error = \(e) NULL)
  props <- schema$properties
  if (!is.list(a) || !setequal(names(a), names(props))) return(NULL)
  for (f in names(props)) {
    v <- a[[f]]
    types <- unlist(props[[f]]$type)
    allowed <- unlist(props[[f]]$enum)
    ok <- if (is.null(v)) "null" %in% types
      else if (is.logical(v)) "boolean" %in% types
      else if (is.character(v)) "string" %in% types && (is.null(allowed) || v %in% allowed)
      else if (is.numeric(v)) any(c("number", "integer") %in% types)
      else if (is.list(v)) "array" %in% types && all(unlist(v) %in% unlist(props[[f]]$items$enum))
      else FALSE
    if (!isTRUE(ok)) return(NULL)
  }
  a
}

files <- list.files(commandArgs(trailingOnly = TRUE)[1], pattern = "\\.json$", full.names = TRUE)
labels <- bind_rows(lapply(files, function(f) {
  r <- fromJSON(f, simplifyVector = FALSE)
  a <- check(r)
  row <- tibble(book_id = sub("\\.json$", "", basename(f)), model = r$model, valid = !is.null(a))
  if (!is.null(a)) row <- bind_cols(row, as_tibble(lapply(a, \(v) if (is.null(v)) NA else v)))
  row
}))
write_csv(labels, "data/llm-labels.csv")
cat(sum(labels$valid), "of", nrow(labels), "answers valid\n")
```
:::

</details>

**2. Rerun.** Ask again and see whether the answers stay. We sent 10 books four more times, with
the service's usual settings and a different `seed` each time:

![For 10 books and each of the four fields, the answer in the first run and in four reruns; an answer that differs from the first run is red](/img/week-6/reruns.svg)

`fiction` and `audience` never changed. `place` changed for three books, twice only in wording and
once from nothing to `"Earth"`, for *Sapiens*: a hallucination in one run of five. The wording of
the prompt matters as much: with a short prompt that did not define the fields, `place` came out
differently for 8 of the 10 books, three times with a place where the description names none.

**3. Compare** with a column you already trust. The site's category settles `fiction` for 28 of
the books, and the LLM agreed on 27. The one disagreement, *Sophie's World*, is filed under
`Philosophy`, but its description begins "A page-turning novel…". The LLM was right. Read the
disagreements before you blame the LLM: the column you compare with is data too.

**4. Read a sample by hand.** For `audience`, `place` and `period` there is nothing to compare
with, so draw a random sample (with a seed), code it yourself **without looking at the LLM's
answers**, and count how often you agree. Fifteen texts take half an hour and give a rough idea.
If you then tune the prompt, check it on **new** texts.

**Try it.** Unzip the course's run, run `labels.py` or `labels.R` on `data/raw/llm/main`, and
find the invalid row. Then code five books yourself, blind, and compare with the LLM.

## The same pipeline on video

A recorded interview, a debate or a lecture holds text too: what is **said**, and what is
**shown**. Code and a speech-to-text model make it text, and from there it is the same pipeline.
(First check whether the text already exists: subtitles, published transcripts, or the Swedish
parliament's open data, which has every debate as text.)

<InlineSvg name="diagram-video" caption="From video to a table. Speech to text turns the sound into a transcript with timestamps; code splits it; the LLM fills in a form for each part. Text on screen goes through OCR first." />

Our example is a five-minute NASA video from 2015, in the public domain:
[*Cultivating Plant Growth in Space*](https://commons.wikimedia.org/wiki/File:Space_Station_Live_-_Cultivating_Plant_Growth_in_Space.webm),
an interview with two researchers about growing plants on the space station.

![A still from the video: the plant growth chamber on the space station, lit pink](/data/week-6/video/frame-0100.jpg)

**Speech to text.** [Whisper](https://github.com/SYSTRAN/faster-whisper), an open speech-to-text
model, runs on a laptop, or behind an API like any other: Groq's free plan has it at
`…/openai/v1/audio/transcriptions`, where you `POST` the sound file instead of JSON. On a laptop it
took a minute or two and gave 71 segments with timestamps
([transcript.txt](/data/week-6/video/transcript.txt)):

```text
[00:14] Lori Megs at NASA's Marshall Space Flight Center had spoke with some investigators
...
[00:50] Currently APEX is running in something called the VPS, the vegetable production system, also
[00:57] called VEGY on orbit.
```

Very good, but not perfect: the presenter is Lori **Meggs**, and the facility is **Veggie**.
Speech-to-text mishears names and numbers most, which may be exactly what you want as data.

**Transcript to table.** Code cut the transcript into five parts of about a minute. For each, the
LLM returned a list of **claims**, each with a `kind` (finding, method or background) and a
`quote`, the words it rests on. It found 20 claims, among them:

| From | Finding (the LLM's words) |
|---|---|
| 2:02 | On the space station, roots use light as an alternative cue for growth direction when gravity is absent. |
| 3:06 | With diffuse light coming from all directions, plants no longer grow in the same direction. |
| 4:07 | Some observations contradict theories developed over the previous 100 years. |

The quote makes a check possible **with code**: all 20 quotes appear in the transcript, so nothing
was made up from nowhere. But a found quote is not a right claim: some `kind`s are debatable, and
one claim repeats Whisper's "VEGY". **Errors travel down the pipeline**: check the transcript
first.

<details>
<summary><strong>transcribe.py / transcribe.R</strong>: speech to text (open to copy)</summary>

:::code-group
```python [Python: transcribe.py]
# On your own laptop:  uv add faster-whisper av numpy
import json

import av
import numpy as np
from faster_whisper import WhisperModel


def audio(path):
    """The sound track as 16 kHz mono samples, the input Whisper expects."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(path) as container:
        for frame in container.decode(audio=0):
            for f in resampler.resample(frame):
                chunks.append(f.to_ndarray().ravel())
    return np.concatenate(chunks).astype(np.float32) / 32768


model = WhisperModel("small", device="cpu", compute_type="int8")   # downloaded once, about 500 MB
segments, info = model.transcribe(audio("data/raw/plants.webm"), language="en")
rows = [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segments]
with open("data/transcript.json", "w") as f:
    json.dump(rows, f, indent=1)
```
```r [R: transcribe.R]
# Through an API (Groq's free Whisper):  renv::install("av")
library(av)
library(httr2)
library(jsonlite)
readRenviron(".env")

# 73 MB of video become 3 MB of sound: the API takes at most 25 MB
av_audio_convert("data/raw/plants.webm", "data/raw/plants.mp3", channels = 1, sample_rate = 16000)
resp <- request("https://api.groq.com/openai/v1/audio/transcriptions") |>
  req_auth_bearer_token(Sys.getenv("LLM_API_KEY")) |>
  req_body_multipart(file = curl::form_file("data/raw/plants.mp3"),
                     model = "whisper-large-v3-turbo", language = "en",
                     response_format = "verbose_json") |>       # with the segments and their times
  req_perform()
writeBin(resp_body_raw(resp), "data/raw/transcript-response.json")  # exactly as received
segments <- resp_body_json(resp, simplifyVector = TRUE)$segments[, c("start", "end", "text")]
write_json(segments, "data/transcript.json", pretty = TRUE)
```
:::

The LLM step is the books' `extract` script with the
[claims prompt](/data/week-6/video/claims-prompt.txt) and
[schema](/data/week-6/video/claims-schema.json); the parts and responses are in
[`video/`](/data/week-6/video/parts.json).

</details>

Text **on screen** (names, numbers, slides) is read with OCR first; only what OCR can't read
needs an LLM that reads images. And people in videos are personal data, their faces and voices
too: transcribe on your own laptop, and keep videos out of Git.

## A first look at agents

So far code decided every step, and the LLM only read. An **agent** turns that around: the LLM
gets a task and some **tools**, functions it may ask your code to run, and decides itself what to
do next. *An agent is an LLM using tools in a loop.* The pattern is called **ReAct** (Yao et al.,
2022): **reason** (the LLM decides), **act** (it asks for a tool, your code runs it), **observe**
(the result is added to the conversation), and round again until it answers.

<InlineSvg name="diagram-agent-loop" caption="The agentic loop, in the ReAct pattern. The LLM reasons and either answers or asks for a tool; your code acts, running the tool; the result is observed, added to the conversation; and round again, at most a fixed number of times." />

The LLM never runs anything itself: it writes a request, and your code decides whether to run it.
Here the tool is the week 5 request, `requests.get(url)`, wrapped in a function; the agent only
chooses the URL.
We gave an LLM one tool, `fetch_page(url)`, and the task *find the cheapest book in the Travel
category, its price, and where it is set*:

| Round | The LLM asked for | Tokens |
|---|---|---|
| 1 | the home page | 142 |
| 2 | the Travel category | 1 024 |
| 3 | `…/the-road-to-little-dribbling-…_106/index.html`: **no such page** | 1 911 |
| 4–5 | the Travel category, twice more | 2 835 |
| 6 | **413 Payload Too Large** | |

It never answered. It **made up an address** (the real one ends in `_277`), went round in
circles, and every round cost more, because each request carries the whole conversation, until
the request was too large for the free plan ([trace.json](/data/week-6/agent/trace.json)).

And the task never needed an agent. The Travel category has a fixed address and the prices a
fixed place on the page: a few lines of week 5 code find *The Road to Little Dribbling*, £23.21,
in under a second, and only *where is it set?* needs one structured-output request. When code
fixes the steps and calls an LLM at some of them, that is a **workflow**, and it is almost always
the better choice. Use an agent only when the steps can't be written down in advance, and then
with a cap on the rounds, tools that only read, and every step saved.

<details>
<summary><strong>agent.py</strong>: the whole loop, in Python (open to read)</summary>

```python
import json
import re
from urllib.parse import urljoin

import requests
from lxml import html

from llm import chat

SITE = "https://books.toscrape.com/"
TOOLS = [{"type": "function", "function": {
    "name": "fetch_page",
    "description": "Download a page from books.toscrape.com and return its text and links.",
    "parameters": {"type": "object", "properties": {"url": {"type": "string"}},
                   "required": ["url"], "additionalProperties": False}}}]


def fetch_page(url):
    """The tool: plain code. One site only, text and links, at most 3500 characters."""
    if not url.startswith(SITE):
        return "Error: only pages on https://books.toscrape.com/ are allowed."
    page = html.fromstring(requests.get(url, timeout=30).content)
    for junk in page.xpath("//script|//style"):
        junk.drop_tree()
    text = re.sub(r"\s+", " ", page.text_content()).strip()
    links = [f"{a.text_content().strip()} -> {urljoin(url, a.get('href'))}"
             for a in page.xpath("//a[@href]") if a.text_content().strip()]
    return (text[:2500] + "\n\nLINKS:\n" + "\n".join(links))[:3500]


messages = [
    {"role": "system", "content": "You answer questions about the website books.toscrape.com. "
                                  "Use the tool to read pages; do not guess."},
    {"role": "user", "content": "Find the cheapest book in the Travel category on "
                                "https://books.toscrape.com/ and tell me its title, its price, "
                                "and where it is set."},
]
for step in range(8):                              # never more than 8 rounds
    message = chat(messages=messages, tools=TOOLS).json()["choices"][0]["message"]   # reason
    messages.append(message)
    if not message.get("tool_calls"):              # no tool asked for: the answer
        print(message["content"])
        break
    for call in message["tool_calls"]:             # act
        url = json.loads(call["function"]["arguments"])["url"]
        messages.append({"role": "tool", "tool_call_id": call["id"],    # observe
                         "content": fetch_page(url)})
```

</details>

## Your own pipeline

1. **Decide what one row is**, and which columns you need. Audio or video: get the text first.
2. **Read with code** every column that has a fixed place or pattern, and clean the text.
3. **Write a schema and a prompt**: fixed values, an `unclear` option, definitions.
4. **Plan the budget**: texts × tokens × reruns, against the free plan's daily limits. Try 20
   texts first, and read every answer.
5. **Run once**, in a script, saving every response; the report reads files.
6. **Check**: validate, rerun a few, compare with any column you trust, and hand-code a new random
   sample.
7. **Write it up**: the LLM's name and date, the prompt and schema files, how many answers were
   invalid and which, and what the checks found, as limitations next to your results.

## Further reading

- [ellmer: structured data](https://ellmer.tidyverse.org/articles/structured-data.html) and
  [tool calling](https://ellmer.tidyverse.org/articles/tool-calling.html), for R;
  [Groq: structured outputs](https://console.groq.com/docs/structured-outputs).
- [JSON Schema: getting started](https://json-schema.org/learn/getting-started-step-by-step).
- [Ollama](https://ollama.com) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper):
  LLMs and speech to text on your own computer.
- Anthropic, [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents):
  workflows and agents, and why to start with the simplest one that works.
- Yao et al. (2022), [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629).
