"""Secondary check: give repeated IteraTeR source sentences a single vote each."""

import json
import logging
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from asset import counts
from reader import read
from score8 import ci, samples


def grade(folder, names):
    key = read(folder, "itera.key")
    groups = defaultdict(list)
    for i, r in enumerate(key):
        groups[r["kind"], " ".join(r["rough"].split())].append(i)
    # Fixed before scoring: earliest input occurrence, all distinct references.
    cases = []
    for ids in groups.values():
        refs = sorted({" ".join(key[i]["target"].split()) for i in ids})
        cases.append(dict(key[ids[0]], i=ids[0], refs=refs))
    report = {}
    for label in ["all", "clarity", "fluency"]:
        items = [r for r in cases if label in ("all", r["kind"])]
        weights = samples(items)
        scores = {}
        result = {}
        for name in names:
            replies = read(folder, "itera." + name)
            if len(replies) != len(key):
                raise ValueError(name)
            details = [list(counts(r["rough"], replies[r["i"]]["text"], r["refs"])) for r in items]
            totals = weights @ np.asarray(details).reshape(len(items), -1)
            good, made, want = totals.reshape(-1, 4, 3, 3).transpose(3, 0, 1, 2)
            scores[name] = (200 * good / np.maximum(made + want, 1)).mean(axis=(1, 2))
            result[name] = {"sari": float(scores[name][0]), "n": len(items)}
        for name in names:
            result[name]["vs_base"] = ci(scores[name] - scores["base"])
        report[label] = result
        logging.info("%s %s tasks: %s", label, len(items), {m: round(r["sari"], 2) for m, r in result.items()})
    (folder / "itera.unique.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    grade(Path(sys.argv[1]), sys.argv[2:])
