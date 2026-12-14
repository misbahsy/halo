"""Frozen paired comparisons for general and technical editing."""

import json
import logging
import re
import sys
from pathlib import Path

import numpy as np
from asset import counts
from reader import read
from score8 import ci, diagnostics, samples, score

MODELS = ("base", "cut08", "folio10")


def tasks(folder, task):
    if task in ("itera", "intent"):
        return [dict(r, refs=[r["target"]]) for r in read(folder, task + ".key")]
    if task == "jf10":
        cases = read(folder, "jf10.key")
    elif task == "asset":
        cases = list(zip(*read(folder, "asset.sources"), strict=True))
    else:
        raise ValueError(task)
    return [
        {"rough": a, "target": refs[0], "refs": refs, "project": task, "file": str(i)}
        for i, (a, *refs) in enumerate(cases)
    ]


def normalized(s):
    return re.findall(r"\w+|[^\w\s]", s.casefold())


def grade(folder, task, models):
    rows = tasks(folder, task)
    weights = samples(rows)
    series = {}
    report = {}
    for name in models:
        items = read(folder, task + "." + name)
        stats = [list(counts(r["rough"], o["text"], r["refs"])) for r, o in zip(rows, items, strict=True)]
        totals = weights @ np.asarray(stats).reshape(len(rows), -1)
        good, pred, expected = totals.reshape(-1, 4, 3, 3).transpose(3, 0, 1, 2)
        series[name] = (200 * good / np.maximum(1, pred + expected)).mean(axis=(1, 2))
        result = diagnostics(rows, items)
        any_match = 0
        for r, o in zip(rows, items, strict=True):
            any_match += int(any(normalized(o["text"]) == normalized(ref) for ref in r["refs"]))
        report[name] = {
            "sari": float(series[name][0]),
            "normalized_exact": any_match,
            **{k: result[k] for k in ("n", "copies", "incomplete", "input_words", "output_words")},
        }
    for m in models:
        report[m]["delta"] = {b: ci(series[m] - series[b]) for b in models if b != m}
    return report


def main(folder):
    output = {}
    for task in ("itera", "asset", "jf10"):
        t = grade(folder, task, MODELS)
        logging.info(
            "%s %s", task, [(n, round(x["sari"], 2), x["normalized_exact"], x["incomplete"]) for n, x in t.items()]
        )
        logging.info("Folio paired intervals: %s", t["folio10"]["delta"])
        output[task] = t
    output["technical"] = score(folder, MODELS, "line9")
    logging.info(
        "Draft SARI: %s",
        [(n, round(x["sari"], 2), x["literals"]) for n, x in output["technical"]["assistant"].items()],
    )
    (folder / "folio10.report.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
