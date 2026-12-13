"""Descriptive recovery of original phrasing. No detector, leaderboard claim or tuning."""

import json
import logging
import re
import statistics
import sys
from pathlib import Path

from reader import BASES, read


def phrases(text, n):
    words = re.findall(r"\w+(?:'\w+)?", text.casefold().replace("’", "'"))
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def overlap(a, b):
    if not a and not b:
        return 1.0
    return 2 * len(a & b) / (len(a) + len(b))


def restore(src, ref, answer):
    # F1 on word bigrams added, removed and retained relative to the public draft.
    start, true, out = (phrases(t, 2) for t in (src, ref, answer))
    return (
        overlap(true - start, out - start),
        overlap(start - true, start - out),
        overlap(true & start, out & start),
        overlap(true, out),
    )


def report(folder, runs, dest="recovery.json"):
    rows = read(folder, "prose-test")["items"]
    systems = {name: [r["replies"][name]["text"] for r in rows] for name in rows[0]["replies"]}
    systems["copy"] = [r["draft"] for r in rows]
    for name in (*BASES, *runs):
        systems[name] = [r["text"] for r in read(folder, "public." + name)]
    result = {}
    for name, answers in systems.items():
        scores = [restore(r["draft"], r["source"]["text"], s) for r, s in zip(rows, answers, strict=True)]
        result[name] = dict(
            zip(
                ["added", "removed", "kept", "all"],
                [round(100 * statistics.mean(c), 2) for c in zip(*scores, strict=True)],
                strict=True,
            )
        )
    logging.info("%s", result)
    (folder / dest).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    report(Path(sys.argv[1]), sys.argv[2:])
