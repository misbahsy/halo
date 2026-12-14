"""Recombine saved responses by requested task; no reference or score is used in selection."""

import json
import logging
import sys
from pathlib import Path

from eval10 import MODELS
from reader import read
from score8 import ci, diagnostics, samples, sari


def grade(folder, label):
    key = read(folder, label + ".key")
    all_outputs = {m: read(folder, label + "." + m) for m in MODELS}
    if any(len(items) != len(key) for items in all_outputs.values()):
        raise ValueError("Output count")
    all_outputs["intent"] = [
        all_outputs[{"clarity": "base", "fluency": "cut08"}[r["kind"]]][i] for i, r in enumerate(key)
    ]
    result = {}
    for group in ["all", "clarity", "fluency"]:
        ids = [i for i, r in enumerate(key) if group in ("all", r["kind"])]
        rows = [key[i] for i in ids]
        weights = samples(rows)
        scores = {}
        table = {}
        for m, predictions in all_outputs.items():
            outputs = [predictions[i] for i in ids]
            scores[m], _ = sari(rows, outputs, weights)
            table[m] = dict(diagnostics(rows, outputs), sari=float(scores[m][0]))
        table["intent"]["vs"] = {m: ci(scores["intent"] - scores[m]) for m in MODELS}
        result[group] = table
        logging.info("%s %s %s", label, group, {m: round(r["sari"], 2) for m, r in table.items()})
    logging.info("Combined: %s", result["all"]["intent"]["vs"])
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    results = {tag: grade(folder, tag) for tag in ["itera", "intent"]}
    (folder / "intent11.report.json").write_text(json.dumps(results, indent=2) + "\n")
