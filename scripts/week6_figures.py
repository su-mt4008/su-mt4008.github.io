# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "pandas", "matplotlib"]
# ///
"""Diagrams, figures and numbers for week 6 (/lectures/week-6).

Run from the repository root:  uv run scripts/week6_figures.py
Reads only the files saved by scripts/week6_collect.py in public/data/week-6/ (it never calls the
web or a model), writes SVGs to public/img/week-6/ and prints every number the page quotes.
The diagrams use the site's colour tokens and are inlined into the page with <InlineSvg>.
"""

import json
import logging
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA = Path("public/data/week-6")
OUT = Path("public/img/week-6")
OUT.mkdir(parents=True, exist_ok=True)

RED, GREY, LIGHT, INK = "#d6453d", "#8a8a8a", "#c8c8c8", "#8a8a8a"
plt.rcParams.update({
    "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
    "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "text.color": INK, "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "svg.fonttype": "none", "svg.hashsalt": "mt4008",
    "font.family": ["IBM Plex Sans", "Helvetica", "Arial", "DejaVu Sans", "sans-serif"],
})
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})  # same file every run
    plt.close(fig)


# ---------------------------------------------------------------------------------------------
# Diagrams: the same small SVG builder and style as scripts/introduction_figures.py.
FLOW_STYLE = """<style>
.fd text{font-family:var(--font-sans,'IBM Plex Sans',system-ui,sans-serif);fill:var(--c-text,#222);font-size:15px}
.fd .muted{fill:var(--c-muted,#777);font-size:13px}
.fd .lg{font-size:19px;font-weight:600}
.fd .head{fill:var(--c-muted,#777);font-size:12px;font-weight:600;letter-spacing:.07em}
.fd .mono{font-family:var(--vp-font-family-mono,ui-monospace,monospace);font-size:13px}
.fd text.hot,.fd .hot text{fill:var(--c-accent,#d6453d)}
.fd .box{fill:var(--c-tint,#f4f4f4);stroke:var(--c-line,#ddd);stroke-width:1.5}
.fd .box.hot{stroke:var(--c-accent,#d6453d);stroke-width:2}
.fd .box.solid{fill:var(--c-text,#222);stroke:none}
.fd .box.open{fill:none;stroke-dasharray:5 5}
.fd .solid-text{fill:var(--c-bg,#fff)}
.fd .edge{stroke:var(--c-faint,#bbb);stroke-width:2;fill:none}
.fd .edge.hot{stroke:var(--c-accent,#d6453d)}
.fd .edge.dashed{stroke-dasharray:6 5;stroke:var(--c-muted,#888);stroke-width:1.6}
.fd .tip{fill:var(--c-faint,#bbb)}
.fd .tip.hot{fill:var(--c-accent,#d6453d)}
.fd .bar{fill:var(--c-faint,#bbb)}
.fd .bar.hot{fill:var(--c-accent,#d6453d)}
</style>"""


class Diagram:
    """A small SVG builder; arrowheads are triangles, so several diagrams can share a page."""

    def __init__(self, w, h, title):
        self.out = [f'<svg class="fd" viewBox="0 0 {w} {h}" role="img" xmlns="http://www.w3.org/2000/svg">',
                    f"<title>{escape(title)}</title>", FLOW_STYLE]

    def text(self, x, y, s, cls="", anchor="start"):
        c = f' class="{cls}"' if cls else ""
        self.out.append(f'<text{c} x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}">{escape(s)}</text>')

    def box(self, x, y, w, h, lines, cls="", first=""):
        self.out.append(f'<rect class="box {cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>')
        y0 = y + h / 2 - (len(lines) - 1) * 10 + 5
        for k, line in enumerate(lines):
            c = first if k == 0 and first else ("muted" if k > 0 else "")
            if "solid" in cls:
                c = "solid-text"
            if "hot" in cls and k == 0:
                c = (c + " hot").strip()
            self.text(x + w / 2, y0 + 20 * k, line, c, "middle")

    def _tip(self, tx, ty, a, h):
        p1 = (tx - 11 * np.cos(a) + 6 * np.sin(a), ty - 11 * np.sin(a) - 6 * np.cos(a))
        p2 = (tx - 11 * np.cos(a) - 6 * np.sin(a), ty - 11 * np.sin(a) + 6 * np.cos(a))
        self.out.append(f'<path class="tip{h}" d="M{tx:.1f},{ty:.1f} L{p1[0]:.1f},{p1[1]:.1f} '
                        f'L{p2[0]:.1f},{p2[1]:.1f} Z"/>')

    def arrow(self, pts, hot=False, dashed=False):
        h = (" hot" if hot else "") + (" dashed" if dashed else "")
        (ax, ay), (x2, y2) = pts[-2], pts[-1]
        a = np.arctan2(y2 - ay, x2 - ax)
        ex, ey = x2 - 9 * np.cos(a), y2 - 9 * np.sin(a)
        d = "M" + " L".join(f"{x},{y}" for x, y in pts[:-1]) + f" L{ex:.1f},{ey:.1f}"
        self.out.append(f'<path class="edge{h}" d="{d}"/>')
        self._tip(x2, y2, a, " hot" if hot else "")

    def curve(self, p0, c1, c2, p1, hot=False, dashed=False):
        h = (" hot" if hot else "") + (" dashed" if dashed else "")
        a = np.arctan2(p1[1] - c2[1], p1[0] - c2[0])
        ex, ey = p1[0] - 9 * np.cos(a), p1[1] - 9 * np.sin(a)
        self.out.append(f'<path class="edge{h}" d="M{p0[0]},{p0[1]} C{c1[0]},{c1[1]} '
                        f'{c2[0]},{c2[1]} {ex:.1f},{ey:.1f}"/>')
        self._tip(p1[0], p1[1], a, " hot" if hot else "")

    def raw(self, s):
        self.out.append(s)

    def save(self, name):
        self.out.append("</svg>")
        (OUT / f"{name}.svg").write_text("\n".join(self.out) + "\n")


# 1. Code first, the model last: the pipeline of the example, with one red step.
d = Diagram(1180, 330, "The pipeline: code downloads the pages and reads every field it can; "
                       "the model reads only the free-text description; code checks its answers")
d.text(10, 22, "CODE: EXACT, FAST, FREE, THE SAME EVERY RUN", "head")
d.text(705, 22, "LLM", "head hot")
d.text(895, 22, "CODE AGAIN", "head")
bw, y, h = 150, 48, 120
steps = [
    (10, ["Catalogue pages", "requests / httr2", "2 pages"], ""),
    (190, ["Book pages", "follow the links", "40 pages, saved"], ""),
    (370, ["Read the fields", "HTML selectors", "title, price, stars,", "category"], ""),
    (550, ["Description", "one paragraph", "of free text"], ""),
    (730, ["Read the text", "a language model", "fiction, audience,", "place, period"], "hot"),
    (910, ["Check", "fits the schema?", "rerun, read a", "sample by hand"], ""),
]
for x, lines, cls in steps:
    d.box(x, y, bw, h, lines, cls=cls, first="lg")
for k in range(len(steps) - 1):
    x = steps[k][0] + bw
    d.arrow([(x, y + h / 2), (steps[k + 1][0], y + h / 2)], hot=k == 3)
d.box(1080, y, 90, h, ["One", "table", "40 rows"], cls="solid")
d.arrow([(1060, y + h / 2), (1080, y + h / 2)])
d.raw(f'<rect class="box open" x="0" y="{y - 14}" width="710" height="{h + 28}" rx="10"/>')
d.text(355, 230, "Everything with a fixed place on the page: no LLM needed.", "muted", "middle")
d.text(805, 230, "Only the meaning", "muted hot", "middle")
d.text(805, 248, "of free text.", "muted hot", "middle")
d.text(985, 230, "The LLM's answers", "muted", "middle")
d.text(985, 248, "are data to check.", "muted", "middle")
d.raw('<line x1="10" y1="285" x2="1170" y2="285" class="edge"/>')
d.text(10, 312, "Ask for each column: can code read it from where it is on the page, or with a pattern "
                "(week 4)? Then use code. Only if it takes reading, use the model.", "muted")
d.save("diagram-code-first")

# 2. What one call to a model does: messages in, a distribution, one draw.
d = Diagram(1180, 340, "One call: the instructions and one text go in; the LLM gives a probability "
                       "for each possible next token; one is drawn; repeated until the answer is done")
d.text(10, 22, "YOU SEND", "head")
d.text(400, 22, "THE LLM", "head")
d.text(720, 22, "PROBABILITIES FOR THE NEXT TOKEN (ILLUSTRATION)", "head")
d.box(10, 44, 330, 120, ["System: the instructions", "the same for every book:", "“fill in the form …”"], first="lg")
d.box(10, 184, 330, 120, ["User: one description", "“Set in Victorian London,", "this mystery follows …”"], first="lg")
d.box(400, 110, 250, 120, ["LLM", "reads all of it, then writes", "the answer token by token"], cls="hot", first="lg")
d.arrow([(340, 104), (400, 150)])
d.arrow([(340, 244), (400, 190)])
d.arrow([(650, 170), (710, 170)], hot=True)
d.text(720, 56, '… "period": "', "mono")
probs = [("past", .71), ("unclear", .17), ("present", .10), ("future", .02)]
for k, (word, p) in enumerate(probs):
    yy = 76 + k * 46
    d.text(800, yy + 24, word, "hot" if k == 0 else "", "end")
    d.raw(f'<rect class="bar{" hot" if k == 0 else ""}" x="812" y="{yy + 6}" width="{p * 330:.0f}" height="26" rx="3"/>')
    d.text(820 + p * 330, yy + 24, f"{p:.2f}", "muted")
d.text(720, 290, "One token is drawn, then the next, and so on.", "")
d.text(720, 312, "Draw again, and the same text can get", "hot")
d.text(720, 332, "a different answer.", "hot")
d.save("diagram-llm-call")

# 2b. A model is a web API: the week 5 request, with a POST body.
d = Diagram(1180, 300, "An LLM is a web API: your code POSTs JSON with the messages and the schema to an "
                       "address, the service runs the model, and sends back JSON with the answer")
d.text(10, 22, "YOUR CODE", "head")
d.text(450, 22, "THE SERVICE (OR OLLAMA ON YOUR LAPTOP)", "head")
d.text(870, 22, "YOUR CODE", "head")
d.box(10, 40, 360, 220, ["POST …/chat/completions", "Authorization: Bearer <key>", "{ model,", "  messages: [system, user],",
                         "  response_format: <schema> }"], first="lg")
d.box(450, 90, 300, 120, ["The LLM", "runs on their computers", "(or yours)"], cls="hot", first="lg")
d.box(830, 40, 340, 220, ["200 OK, JSON", "{ model, created, usage,", "  choices: [{ message:", "    { content: \"{…}\" } }] }",
                          "saved to data/raw/llm/"], first="lg")
d.arrow([(370, 120), (450, 120)])
d.text(410, 110, "request", "muted", "middle")
d.arrow([(750, 180), (830, 180)], hot=True)
d.text(790, 170, "response", "muted hot", "middle")
d.text(10, 290, "As in week 5: an address, a key in a header, JSON back, 429 when you are too fast, and every response saved.", "muted")
d.save("diagram-model-api")

# 2c. Structured output: the schema turns a paragraph into a row.
d = Diagram(1180, 330, "Structured output: a description and a schema go in; JSON that fits the schema comes "
                       "out, and becomes one row of the table; the schema fixes the form, not the truth")
d.text(10, 22, "FREE TEXT", "head")
d.text(290, 22, "THE LLM, WITH A SCHEMA", "head hot")
d.text(560, 22, "JSON THAT FITS THE SCHEMA", "head")
d.text(850, 22, "ONE ROW OF THE TABLE", "head")
d.box(10, 40, 230, 170, ["Description", "“Nan King, an oyster girl,", "is captivated by … Kitty", "Butler … in Canterbury.”"], first="lg")
d.box(290, 40, 220, 170, ["The form", "fiction: true / false", "audience: one of 4", "place: text or null", "period: one of 4"], cls="hot", first="lg")
d.raw('<rect class="box" x="560" y="40" width="240" height="170" rx="6"/>')
for k, line in enumerate(['{', '  "fiction": true,', '  "audience": "adult",', '  "place": "Canterbury",', '  "period": "past"', '}']):
    d.raw(f'<text class="mono" x="580" y="{72 + 24 * k}" xml:space="preserve">{escape(line)}</text>')
d.raw('<rect class="box" x="850" y="40" width="320" height="170" rx="6"/>')
cols = [("fiction", "TRUE", 870), ("audience", "adult", 945), ("place", "Canterbury", 1030), ("period", "past", 1120)]
for name, val, x in cols:
    d.text(x, 108, name, "muted")
    d.text(x, 144, val, "")
d.raw('<line x1="862" y1="120" x2="1158" y2="120" class="edge"/>')
d.arrow([(240, 125), (290, 125)])
d.arrow([(510, 125), (560, 125)], hot=True)
d.arrow([(800, 125), (850, 125)])
d.text(290, 250, "THE SCHEMA FIXES", "head")
d.text(290, 274, "the fields, their types and the allowed values:", "muted")
d.text(290, 294, "every answer can be read by code and counted.", "muted")
d.text(760, 250, "IT DOES NOT FIX", "head hot")
d.text(760, 274, "whether the values are right:", "muted hot")
d.text(760, 294, "that still needs checking.", "muted hot")
d.save("diagram-structured")

# 3. The agentic loop, with the ReAct names: reason, act, observe.
d = Diagram(1180, 440, "The agentic loop (ReAct: reason, act, observe): the LLM either answers or asks for "
                       "a tool; your code runs the tool and adds the result to the conversation; repeat, at "
                       "most a fixed number of rounds")
t = 60                                                     # room above for the way back
d.box(10, t + 130, 170, 100, ["Task", "“find the cheapest", "Travel book …”"], first="lg")
d.box(260, t + 130, 220, 100, ["Reason", "the LLM reads the", "conversation, decides"], cls="hot", first="lg")
d.box(560, t + 130, 200, 100, ["Asks for a tool?", "or writes an answer"], first="lg")
d.box(860, t + 20, 300, 100, ["Act", "your code runs the tool:", "fetch_page(url)"], first="lg")
d.box(860, t + 250, 300, 100, ["Answer", "the loop stops"], cls="solid")
d.arrow([(180, t + 180), (260, t + 180)])
d.arrow([(480, t + 180), (560, t + 180)])
d.arrow([(760, t + 155), (810, t + 155), (810, t + 70), (860, t + 70)], hot=True)
d.text(818, t + 145, "tool call", "muted hot")
d.arrow([(760, t + 205), (810, t + 205), (810, t + 300), (860, t + 300)])
d.text(818, t + 230, "no tool call", "muted")
d.arrow([(1010, t + 20), (1010, 30), (370, 30), (370, t + 130)], hot=True)
d.text(690, 22, "Observe: the result is added to the conversation, and round again", "hot", "middle")
d.text(260, t + 290, "GUARDRAILS", "head")
d.text(260, t + 314, "at most 8 rounds · tools that only read", "muted")
d.text(260, t + 334, "one site only · every step saved to a file", "muted")
d.save("diagram-agent-loop")

# 4. Run once, report reads files.
d = Diagram(1180, 300, "Run the LLM once, in a script, and save every response; the report only reads "
                       "the saved table and never calls the model")
d.text(10, 22, "ONCE, BY YOU: scripts/extract.py", "head hot")
d.text(10, 196, "EVERY RENDER, ALSO ON GITHUB: report.qmd", "head")
d.box(10, 40, 210, 100, ["books.csv", "+ prompts/books.txt", "+ the schema"], first="lg")
d.box(290, 40, 200, 100, ["The LLM", "one request", "per book"], cls="hot", first="lg")
d.box(560, 40, 270, 100, ["data/raw/llm/*.json", "every response,", "exactly as received"], first="lg")
d.box(900, 40, 270, 100, ["data/llm-labels.csv", "one row per book,", "built from the files"], first="lg")
d.arrow([(220, 90), (290, 90)])
d.arrow([(490, 90), (560, 90)], hot=True)
d.arrow([(830, 90), (900, 90)])
d.box(560, 214, 270, 76, ["report.qmd", "tables, figures, text"], first="lg")
d.arrow([(1035, 140), (1035, 252), (830, 252)])
d.text(1045, 200, "reads", "muted")
d.raw('<line class="edge dashed" x1="10" y1="170" x2="520" y2="170"/>')
d.text(10, 270, "No key, no LLM, no internet: the same numbers every render.", "muted")
d.save("diagram-run-once")

# 4b. From video to a table: code turns sound and pictures into text; the LLM reads the text.
d = Diagram(1180, 360, "From video to a table: code extracts the sound and stills; speech-to-text makes a "
                       "transcript with timestamps; code splits it; the LLM fills in a form for each part")
d.text(10, 22, "CODE", "head")
d.text(250, 22, "SPEECH TO TEXT", "head")
d.text(500, 22, "CODE", "head")
d.text(740, 22, "LLM", "head hot")
d.box(10, 40, 190, 120, ["Video", "plants.webm", "5 minutes"], first="lg")
d.box(250, 40, 200, 120, ["Transcript", "Whisper, on your laptop", "or through an API"], first="lg")
d.box(500, 40, 190, 120, ["Segments", "with start and end", "times; cleaned"], first="lg")
d.box(740, 40, 200, 120, ["Fill in the form", "one request", "per part"], cls="hot", first="lg")
d.box(990, 40, 180, 120, ["One table", "a row per thing", "said, with times"], cls="solid")
d.arrow([(200, 100), (250, 100)])
d.arrow([(450, 100), (500, 100)])
d.arrow([(690, 100), (740, 100)], hot=True)
d.arrow([(940, 100), (990, 100)])
d.box(250, 210, 200, 110, ["Stills", "one frame every", "few seconds"], first="lg")
d.box(500, 210, 190, 110, ["Text on screen", "names, numbers:", "OCR first"], first="lg")
d.arrow([(105, 160), (105, 265), (250, 265)])
d.arrow([(450, 265), (500, 265)])
d.arrow([(690, 265), (840, 265), (840, 160)], dashed=True)
d.text(850, 250, "only what OCR can't read", "muted")
d.text(850, 270, "goes to an LLM that reads images", "muted")
d.text(10, 350, "Speech-to-text is a model too: it mishears names and numbers, so its output is data to check, like the LLM's.", "muted")
d.save("diagram-video")

# 5. The checks: form, stability, correctness.
d = Diagram(1180, 250, "Four checks on an LLM's answers: validate (form), rerun (stability), compare and "
                       "read by hand (correctness)")
checks = [("FORM", "1  Validate", "does every answer", "finish and fit", "the schema?"),
          ("STABILITY", "2  Rerun", "the same texts again:", "do the answers", "stay the same?"),
          ("CORRECTNESS", "3  Compare", "with a column you", "already trust, if", "there is one"),
          ("CORRECTNESS", "4  Read", "a random sample by", "hand: how often is", "the model right?")]
for k, (head, *lines) in enumerate(checks):
    x = 10 + k * 295
    d.text(x + 135, 22, head, "head hot" if head == "CORRECTNESS" else "head", "middle")
    d.box(x, 36, 270, 140, lines, cls="hot" if k == 3 else "", first="lg")
    if k:
        d.arrow([(x - 25, 106), (x, 106)])
d.text(10, 214, "Cheap and automatic, but a stable answer can still be wrong", "muted")
d.text(1170, 214, "Slow, but it works when no column can tell you what is right", "muted hot", "end")
d.save("diagram-checks")

print("diagrams written")

# ---------------------------------------------------------------------------------------------
# The data: only if scripts/week6_collect.py has run.
if not (DATA / "books.csv").exists():
    raise SystemExit("no data yet: run scripts/week6_collect.py first")

books = pd.read_csv(DATA / "books.csv")
print("books:", len(books), " empty descriptions:", (books["description"].fillna("") == "").sum())
print("categories:", books["category"].value_counts().to_dict())
print("description length, characters:", books["description"].str.len().describe().round(0).to_dict())

FIELDS = ["fiction", "audience", "place", "period"]


def load(variant):
    rows = []
    for path in sorted((DATA / "llm" / variant).glob("*.json")):
        resp = json.loads(path.read_text())
        content = resp["choices"][0]["message"]["content"]
        try:
            answer = json.loads(content)
            ok = set(answer) == set(FIELDS)
        except json.JSONDecodeError:
            answer, ok = {}, False
        rows.append({"book_id": path.stem, "valid": ok, "model": resp.get("model"),
                     "created": resp.get("created"),
                     "tokens": (resp.get("usage") or {}).get("total_tokens"), **answer})
    return pd.DataFrame(rows)


main = load("main")
print("\nmain run:", len(main), "answers, valid:", main["valid"].sum(),
      " models:", main["model"].value_counts().to_dict())
print("tokens per book: mean", round(main["tokens"].mean()), " total", main["tokens"].sum())
if "created" in main and main["created"].notna().any():
    print("run dates:", pd.to_datetime(main["created"], unit="s").dt.date.min(), "to",
          pd.to_datetime(main["created"], unit="s").dt.date.max())
m = books.merge(main, on="book_id")
for f in ["fiction", "audience", "period"]:
    print(f, m[f].value_counts(dropna=False).to_dict())
print("place named:", m["place"].notna().sum(), "of", len(m))
pd.set_option("display.width", 200, "display.max_colwidth", 60)
print(m[["title", "category", "fiction", "audience", "place", "period"]].to_string())

# Compare `fiction` with the site's category, where the category settles it.
FICTION = {"Fiction", "Mystery", "Historical Fiction", "Sequential Art", "Romance", "Fantasy",
           "Science Fiction", "Young Adult", "Childrens", "Womens Fiction", "Horror",
           "Thriller", "Suspense", "Short Stories", "Classics", "Contemporary", "Novels",
           "Paranormal", "Christian Fiction", "Adult Fiction", "Crime", "New Adult"}
NONFICTION = {"Nonfiction", "History", "Travel", "Science", "Business", "Self Help", "Politics",
              "Psychology", "Music", "Food and Drink", "Health", "Spirituality", "Religion",
              "Philosophy", "Autobiography", "Biography", "Art", "Sports and Games", "Humor",
              "Parenting", "Cultural", "Academic", "Erotica"}
m["site_fiction"] = np.where(m["category"].isin(FICTION), "fiction",
                             np.where(m["category"].isin(NONFICTION), "nonfiction", "unsettled"))
print("\nsite category settles fiction?", m["site_fiction"].value_counts().to_dict())
print("unsettled categories:", sorted(m.loc[m["site_fiction"] == "unsettled", "category"].unique()))
known = m[m["site_fiction"] != "unsettled"].copy()
known["model_fiction"] = np.where(known["fiction"], "fiction", "nonfiction")
print(pd.crosstab(known["site_fiction"], known["model_fiction"]))
dis = known[known["site_fiction"] != known["model_fiction"]]
print("disagree:", len(dis), "of", len(known))
print(dis[["title", "category", "fiction", "description"]].to_string(max_colwidth=160))

# The noise: the same 12 books, 4 times at temperature 1, and once with a short prompt.
variants = sorted(p.name for p in (DATA / "llm").iterdir() if p.name.startswith("rerun"))
runs = [main.assign(run="0 first")] + [load(v).assign(run=v) for v in variants]
short = load("short-prompt")
ids = runs[1]["book_id"] if len(runs) > 1 else []
allruns = pd.concat(runs)
allruns = allruns[allruns["book_id"].isin(ids)]
print("\nreruns:", variants, " books:", len(ids))
print("invalid in reruns:", (~allruns["valid"]).sum(), "of", len(allruns))


def norm(v):
    return "null" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v).strip().lower()


grid = {}
for f in FIELDS:
    distinct = allruns.groupby("book_id")[f].agg(lambda s: len({norm(v) for v in s}))
    grid[f] = distinct
    print(f"{f}: books with the same answer in all {len(runs)} runs:",
          (distinct == 1).sum(), "of", len(distinct))
grid = pd.DataFrame(grid).reindex(ids)
for bid in ids:
    sub = allruns[allruns["book_id"] == bid]
    changed = [f for f in FIELDS if grid.loc[bid, f] > 1]
    if changed:
        print(" ", bid, {f: [norm(v) for v in sub[f]] for f in changed})

if len(short):
    s = main.set_index("book_id").loc[short["book_id"]]
    sh = short.set_index("book_id")
    print("\nshort prompt: valid", sh["valid"].sum(), "of", len(sh))
    for f in FIELDS:
        same = sum(norm(a) == norm(b) for a, b in zip(s[f], sh[f]))
        print(f"  {f}: same as the full prompt for", same, "of", len(sh))
    print(pd.concat({"full": s[FIELDS], "short": sh[FIELDS]}, axis=1).to_string())

# Figure: for each of the 12 books and each field, the answers of the five runs.
if len(ids):
    titles = books.set_index("book_id").loc[ids, "title"].str.slice(0, 38)
    fig, axes = plt.subplots(1, len(FIELDS), figsize=(10, 4.6), sharey=True)
    for ax, f in zip(axes, FIELDS):
        for i, bid in enumerate(ids):
            answers = [norm(v) for v in allruns[allruns["book_id"] == bid].sort_values("run")[f]]
            first = answers[0]
            for j, a in enumerate(answers):
                ax.plot(j, i, "o", ms=9, color=RED if a != first else LIGHT)
        ax.set_title(f, color=INK, fontsize=11)
        ax.set_xticks(range(len(runs)), ["first"] + [str(k) for k in range(1, len(runs))], fontsize=9)
        ax.set_xlim(-.6, len(runs) - .4)
        for side in ["left", "bottom"]:
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_yticks(range(len(ids)), titles, fontsize=9)
    axes[0].invert_yaxis()
    save(fig, "reruns")
    print("figure: reruns")

# The agent's trace.
trace_path = DATA / "agent" / "trace.json"
if trace_path.exists():
    trace = json.loads(trace_path.read_text())
    print("\nagent:", trace["task"])
    total = 0
    for s in trace["steps"]:
        tok = (s.get("usage") or {}).get("total_tokens") or 0
        total += tok
        print(f"  step {s['step']}: tokens {tok}, calls {[c['arguments'] for c in s['tool_calls']]}, "
              f"says: {(s['content'] or '')[:300]}")
    print("  total tokens:", total)
    travel = books[books["category"] == "Travel"]
    print("  Travel books in our 40:", travel[["title", "price_gbp"]].to_dict("records"))

# The video: claims from the transcript, and whether each quote is really in it.
import re


def norm(text):
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


parts_path = DATA / "video" / "parts.json"
if parts_path.exists():
    parts = {p["part"]: p for p in json.loads(parts_path.read_text())}
    rows = []
    for path in sorted((DATA / "video" / "llm").glob("part-*.json")):
        k = int(path.stem.split("-")[1])
        resp = json.loads(path.read_text())
        choice = resp["choices"][0]
        claims = json.loads(choice["message"]["content"])["claims"] if choice["finish_reason"] == "stop" else []
        for c in claims:
            rows.append({"part": k, "start": parts[k]["start"], **c,
                         "quote_found": norm(c["quote"]) in norm(parts[k]["text"])})
    claims = pd.DataFrame(rows)
    print("\nvideo: model", resp.get("model"), " parts", len(parts), " claims", len(claims))
    print(claims["kind"].value_counts().to_dict())
    print("quotes found in the transcript:", claims["quote_found"].sum(), "of", len(claims))
    pd.set_option("display.max_colwidth", 140)
    print(claims[["part", "start", "kind", "claim", "quote_found"]].to_string())
    print(claims.loc[~claims["quote_found"], ["part", "quote"]].to_string())
