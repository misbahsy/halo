"""Transfer from archived prose through notes which deliberately lose the surface wording."""

import hashlib
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from audit import spans
from pairs import numbers, read_rows
from reader import read
from recast import NOTES, WRITE, anchors
from revision import request
from sieve import BLOCK

SKIP = {1, 48, 67, 76, 81, 88, 91, 94, 105, 112}


def pool(folder):
    clean = read_rows(folder / "clean" / "selected.jsonl")
    skip = {r["id"] for i, r in enumerate(clean) if i in SKIP}
    good = {
        k
        for k, x in zip(read(folder, "sieve.ids"), read(folder, "sieve.qwen")[::2], strict=True)
        if x["text"].strip().startswith("YES")
    }
    rows = [
        r
        for r in read(folder, "candidates")
        if r["id"] in good - skip and not BLOCK.search(r["target"]) and 35 <= len(r["target"].split()) <= 155
    ]
    request(folder, "newsnotes", [NOTES + r["target"] for r in rows], 352)
    (folder / "newspool.json").write_text(json.dumps(rows))
    logging.info("%d candidates", len(rows))


def person(text):
    return {
        key
        for key, terms in [
            ("singular", r"\b(I|me|mine|myself|my)\b"),
            ("plural", r"\b([Ww]e|[Oo]ur|[Oo]urs|[Oo]urselves|us)\b"),
        ]
        if re.search(terms, text)
    }


def retry(folder):
    prompts = []
    for row in read(folder, "newspool"):
        src = row["target"]
        prompts.append(
            f"Compress this into shorthand in about {round(0.68 * len(src.split()))} words. Keep every fact, viewpoint, identifier and caveat. Retain first person if used. Do not infer or add anything. Use short fragments with semicolons. No labels or commentary.\n\n"
            + src
        )
    request(folder, "shortnotes", prompts, 256)


def prepare(folder):
    selected = []
    count = Counter()
    reserved = set()
    for text in (s for doc in read(folder, "asset.sources") for s in doc):
        reserved.update(spans(text))
    for task in ("social", "public", "desk"):
        for text in read(folder, task + ".request")["prompts"]:
            reserved.update(spans(text))
    for row in read(folder, "prose-test")["items"]:
        reserved.update(spans(row["source"]["text"]))
        for r in row["replies"].values():
            reserved.update(spans(r["text"]))
    for row in read_rows(folder / "holdout.jsonl"):
        reserved.update(spans(row["target"]))
    for row, note in zip(read(folder, "newspool"), read(folder, "shortnotes.qwen"), strict=True):
        a, b = note["text"], row["target"]
        if note["stop"] != "stop" or not 0.32 < len(a) / len(b) < 1.12 or a.strip() == b.strip():
            continue
        if numbers(a) != numbers(b) or anchors(b) - anchors(a) or person(a) != person(b):
            continue
        if re.search(r"(?i)as an ai|the (?:author|writer|speaker) (?:says|believes|notes)|<\||^here(?:'s| are)", a):
            continue
        if any(w in a.lower() and w not in b.lower() for w in ("i think", "i feel", "i believe", "personally")):
            continue
        terms = spans(a) | spans(b)
        if terms & reserved or count[row["project"]] >= 24 or count[row["source"]] >= 3:
            continue
        if hashlib.sha256(b.encode()).hexdigest() != row["id"]:
            raise ValueError("Source mismatch")
        count.update([row["project"], row["source"]])
        reserved.update(terms)
        selected.append(
            {
                **row,
                "mode": "notes",
                "messages": [{"role": "user", "content": WRITE + a}, {"role": "assistant", "content": b}],
            }
        )
    out = folder / "news"
    out.mkdir(exist_ok=True)
    (out / "selected.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in selected))
    logging.info("Retained %d: %s", len(selected), Counter(r["project"] for r in selected))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    {"pool": pool, "retry": retry, "prepare": prepare}[sys.argv[2]](Path(sys.argv[1]))
