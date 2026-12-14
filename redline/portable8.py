"""Offline scoring in the stock Halo image, with no extra packages."""

import json
import re
import string
import sys
from collections import Counter
from pathlib import Path

from guard8 import literals

PUNCT = set(string.punctuation) - set("',.-")


def tokenize(text):
    """13a punctuation conventions on lowercased English."""
    s = text.lower().replace("<skipped>", "").replace("-\n", "").replace("\n", " ")
    for name, ch in (("&quot;", '"'), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">")):
        s = s.replace(name, ch)
    s = " " + "".join(" " + ch + " " if ch in PUNCT else ch for ch in s) + " "
    s = re.sub(r"([^0-9])([.,])", r"\1 \2 ", s)
    s = re.sub(r"([.,])([^0-9])", r" \1 \2", s)
    s = re.sub(r"([0-9])-", r"\1 - ", s)
    return s.split()


def counts(source, output, target):
    tok = list(map(tokenize, (source, output, target)))
    for n in range(1, 5):
        a, b, c = [Counter(zip(*(s[i:] for i in range(n)), strict=False)) for s in tok]
        added = b.keys() - a.keys()
        want = c.keys() - a.keys()
        yield len(added & want), len(added), len(want)
        for actual, expected in ((a & b, a & c), (a - b, a - c)):
            yield (actual & expected).total(), actual.total(), expected.total()


def grade(rows, replies):
    paired = list(zip(rows, replies, strict=True))
    result = {
        "incomplete": sum(o["stop"] != "stop" or not o["text"] for _, o in paired),
        "literals": sum(literals(r["target"]) != literals(o["text"]) for r, o in paired),
    }
    for group in ["assistant", "history", "clutter", "proof"]:
        cases = [(r["rough"], o["text"], r["target"]) for r, o in paired if r["kind"] == group]
        if group in ("assistant", "history"):
            stats = [list(counts(*case)) for case in cases]
            operations = [list(map(sum, zip(*triples, strict=True))) for triples in zip(*stats, strict=True)]
            if len(operations) != 12:
                raise ValueError(group)
            result[group] = sum(200 * g / max(p + w, 1) for g, p, w in operations) / 12
        else:
            result[group] = sum(b == c for _, b, c in cases)
    return result


if __name__ == "__main__":
    key, out = map(Path, sys.argv[1:])
    result = grade(json.loads(key.read_text()), json.loads(out.read_text()))
    sys.stdout.write(json.dumps(result) + "\n")
