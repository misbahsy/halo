"""Abstain on incomplete drafts or changed protected tokens; never claim semantic equivalence."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from mine import NUM
from reader import read

LITERALS = re.compile(r"`[^`\n]+`|(?<!\w)--[\w-]+|\b[A-Z]{2,}\b")


def literals(t):
    return set(NUM.findall(t)) | set(LITERALS.findall(t))


def risk(original, answer):
    if answer["stop"] != "stop" or not answer["text"].strip():
        return "incomplete"
    out = answer["text"]
    if literals(original) != literals(out):
        return "literal"
    if Counter(NUM.findall(original)) != Counter(NUM.findall(out)):
        return "quantity count"
    if out.count("`") % 2:
        return "unpaired backtick"
    return ""


def changed(a, b):
    if set(NUM.findall(a)) != set(NUM.findall(b)):
        return "number"

    def tokens(s):
        return set(re.findall(r"\b[A-Z]{2,}\b|(?<!\w)--[\w-]+", s))

    if tokens(a) != tokens(b):
        return "abbreviation/option"

    def code(s):
        return {re.sub(r"\s+", "", c) for c in re.findall(r"`([^`\n]+)`", s)}

    if any(c not in re.sub(r"\s+", "", b) for c in code(a)):
        return "missing code"
    if any(c not in re.sub(r"\s+", "", a) for c in code(b)):
        return "new code"
    return "surface only"


def report(folder, models):
    from score8 import samples, sari  # noqa: PLC0415

    rows = read(folder / "edition", "key")
    ids = [i for i, r in enumerate(rows) if r["kind"] == "assistant"]
    subset = [rows[i] for i in ids]
    weights = samples(subset)
    results = {}
    for name in models:
        answers = read(folder, "cut8." + name)
        guarded = []
        flags = Counter()
        breakdown = Counter()
        for i in ids:
            a, b = rows[i]["rough"], answers[i]
            why = risk(a, b)
            if why:
                flags[why] += 1
                guarded.append({"text": a, "stop": "stop"})
            else:
                guarded.append(b)
            ref = rows[i]["target"]
            if literals(ref) != literals(b["text"]):
                breakdown[changed(ref, b["text"])] += 1
        scores, _ = sari(subset, guarded, weights)
        results[name] = {"flags": flags, "breakdown": breakdown, "guarded_sari": float(scores[0])}
    (folder / "guard8.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]), sys.argv[2:])
