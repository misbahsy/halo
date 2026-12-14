"""Mix clarity, fluency, simplification and paragraph revisions without crossing test sets."""

import json
import logging
import random
import re
import sys
from collections import Counter
from pathlib import Path

from cutline import input_text
from folio import EDIT, FLUENT, RUBRIC, SLASH, TASK, blocked, reserved
from mine import fingerprint
from pairs import read_rows
from reader import read
from split8 import freeze


def damage(b, key):
    swaps = [
        (" is ", " are "),
        (" are ", " is "),
        (" has ", " have "),
        (" have ", " has "),
        (" the ", " "),
        (" an ", " a "),
        (" of ", " "),
        (" to ", " "),
        (" in ", " on "),
        (" and ", " and and "),
    ]
    options = [p for p in swaps if p[0] in b]
    if not options:
        return None
    a, c = options[key % len(options)]
    return b.replace(a, c, 1)


def clean(b):
    return not (
        blocked(b)
        or re.search(
            r'[^\x20-\x7e’‘“”–—]|\s"\s|\b(?:state-of-the art|[A-Z]\s\.\s[A-Z])\b|\b\w{3,}[a-z](?:We|The|This|For|Our)\b|\b(?:We|This|The|In)[A-Z][a-z]+\b',
            b,
        )
        or b.count("(") != b.count(")")
    )


def select(folder):
    rng = random.Random(42)
    seen = reserved(folder)
    sizes = Counter()
    rows = []

    def add(r, kind, task):
        a, b = r["rough"], r["target"]
        if not a or a == b or blocked(a) or not clean(b) or seen.collides(a) or seen.collides(b):
            return
        if r["snapshot"] >= "2022-11-01" or fingerprint(b) != r["id"]:
            raise ValueError("Provenance")
        seen.add(a)
        seen.add(b)
        sizes[kind] += 1
        rows.append(
            dict(r, kind=kind, messages=[{"role": "user", "content": task + a}, {"role": "assistant", "content": b}])
        )

    pairs = read(folder / "edition", "folio.checked")
    rng.shuffle(pairs)
    for r in pairs:
        key = int(r["id"][:8], 16)
        k = r["kind"]
        if min(r["forward"], r["backward"]) < (0.85 if k == "simple" else 0.78):
            continue
        if k == "simple":
            if sizes[k] < 850:
                add(
                    r,
                    k,
                    TASK
                    if key % 4
                    else "Simplify the language without changing the meaning. Return just the revision.\n\n",
                )
        else:
            prompt = RUBRIC.format(k) if key % 4 else (FLUENT if k == "fluency" else EDIT)
            add(r, k, prompt)
    for pack in ("press", "round3", "edition"):
        source = read_rows(folder / pack / "selected.jsonl")
        rng.shuffle(source)
        for r in source:
            if not r.get("rough") or r["project"] == "IteraTeR":
                continue
            if pack == "edition":
                if r["kind"] != "assistant" or sizes["manual"] >= 370:
                    continue
                add(r, "manual", input_text("assistant", "") if sizes["manual"] % 3 else EDIT)
            else:
                add(r, "general", SLASH if sizes["general"] % 3 else EDIT)
    extras = [r for r in pairs if min(r["forward"], r["backward"]) > 0.72]
    extras.extend(read_rows(folder / "news" / "selected.jsonl"))
    rng.shuffle(extras)
    for r in extras:
        if sizes["repair"] >= 290:
            break
        a = damage(r["target"], int(r["id"][:8], 16))
        if a and len(a.split()) < 55:
            add(dict(r, rough=a), "repair", FLUENT)
    rng.shuffle(rows)
    logging.info("%s conversations, %s", len(rows), sizes)
    return rows


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    rows = select(folder)
    freeze(folder / "folio" / "selected.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
