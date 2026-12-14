"""Single task switch, plus a guarded retry for explicit rewrites. No judging or reference access."""

import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from blind10 import build, check_sources
from guard8 import risk
from reader import read
from routes9 import choose
from split8 import freeze

TASKS = {
    "clarity": "base",
    "fluency": "base",
    "general": "base",
    "correct": "base",
    "simplify": "base",
    "safe": "cut08",
    "natural": "folio10",
}


STANCE = (
    re.compile(r"\b(?:I|we)\s+(?:think|believe|suspect|suggest|recommend|propose)\b", re.I),
    re.compile(r"\b(?:probably|possibly|perhaps|maybe|might|may|could|likely|unlikely)\b", re.I),
)


def general_risk(original, answer):
    issue = risk(original, answer)
    if issue:
        return issue
    for markers in STANCE:
        if markers.search(original) and not markers.search(answer["text"]):
            return "lost qualification"
    return ""


def prepare(folder):
    trial = folder / "desk11"
    (trial / "folio").mkdir(parents=True, exist_ok=True)
    for name in ("prose-test.json", "public.request.json"):
        freeze(trial / name, (folder / name).read_text())
    cases = check_sources(trial)
    first = read(folder, "public.folio10")
    alternate = read(folder, "public.base")
    routes = Counter()
    outputs = []
    for case, a, b in zip(cases, first, alternate, strict=True):
        answer, route = choose(case["draft"], a, b)
        routes[route] += 1
        outputs.append(answer)
    logging.info("Secondary panel: %s", routes)
    freeze(trial / "public.desk11.json", json.dumps(outputs))
    build(trial, "desk11")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    prepare(Path(sys.argv[1]))
