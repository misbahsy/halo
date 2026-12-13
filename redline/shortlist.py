"""Select diverse, independent paragraphs before the editor review pass."""

import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

CAPS = {
    "rust-lang/book": 180,
    "fastapi/fastapi": 65,
    "vuejs/docs": 125,
    "jekyll/jekyll": 45,
    "github/opensource.guide": 115,
    "GSA/plainlanguage.gov": 105,
    "18F/content-guide": 65,
    "18F/18f.gsa.gov": 180,
    "google/eng-practices": 65,
    "openstax/osbooks-astronomy": 150,
    "openstax/osbooks-psychology": 145,
}
DEPENDENT = re.compile(
    r"\b(?:clear a set|what’s left|that we defined|these approaches|figure|chapter|listing|appendix|we just|previous|next section|see also|part [0-9]|"
    r"as we (?:saw|learned|did)|line [0-9]|page [0-9]|the diagram|this example|this post|"
    r"the preceding|et al|as shown|in this (?:book|section|chapter|series)|"
    r"subscribe|sign up|join us|last week|last month|this week|work with us|"
    r"this year|this code|this file|this article|press release|contact us|click here)\b"
    r"|^(?:We’ve|And|But|Either|Both|Instead|Similarly|Yet|Also|Another|Then|Thus|First|Second|In other words)\b"
    r"|[<>|{}@]|&\w+;|\(\s*\)|\b(?:19|20)\d\d\b|\.{3}|[\u200b\u202a-\u202e\U0001f300-\U0001faff]",
    re.I,
)


def select(rows):
    counts = Counter()
    per_file = Counter()
    for row in sorted(rows, key=lambda x: x["id"]):
        project = row["project"]
        prose = row["target"]
        if project not in CAPS or DEPENDENT.search(prose):
            continue
        if len(re.findall(r"[?!.](?: |$)", prose)) < 2 or len(prose.split()) > 118:
            continue
        if counts[project] >= CAPS[project] or per_file[row["source"]] >= 12:
            continue
        counts[project] += 1
        per_file[row["source"]] += 1
        yield row


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    pool = [json.loads(line) for line in (folder / "pool.jsonl").read_text().splitlines()]
    selected = list(select(pool))
    (folder / "review.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in selected))
    logging.info("%s candidates: %s", len(selected), Counter(r["project"] for r in selected))
