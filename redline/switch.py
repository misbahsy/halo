"""Can the editor distinguish wordy and clean versions with identical instructions?

Reuse the two archival evaluation samples as an exploratory counterfactual check.
Never send both versions to a model in the same conversation.
"""

import json
import logging
import sys
from pathlib import Path

from cutline import input_text
from guard8 import literals
from reader import read
from routes9 import choose
from split8 import freeze


def cases(folder):
    return [
        (task, i, r)
        for task, d in [("cut8", "edition"), ("line9", "lineedit")]
        for i, r in enumerate(read(folder / d, "key"))
        if r["kind"] == "assistant"
    ]


def prepare(folder):
    prompts = [input_text("assistant", r["target"]) for _, _, r in cases(folder)]
    if len(prompts) != 270:
        raise ValueError("Study mismatch")
    freeze(
        folder / "switch.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 320}, "batch": 32})
    )


def summary(folder, names):
    pairs = cases(folder)
    outputs = {}
    for name in names:
        rough = {k: read(folder, k + "." + name) for k in ("cut8", "line9")}
        originals = read(folder, "switch." + name)
        outputs[name] = [(rough[k][i], c) for (k, i, r), c in zip(pairs, originals, strict=True)]
    outputs["retry"] = [
        (choose(r["rough"], a, b)[0], choose(r["target"], x, y)[0])
        for (_, _, r), (a, x), (b, y) in zip(pairs, outputs["cut08"], outputs["base"], strict=True)
    ]
    table = {}
    for name, items in outputs.items():
        flags = []
        for (_, _, r), (draft, clean) in zip(pairs, items, strict=True):
            edited = draft["text"]
            intact = clean["text"] == r["target"] and clean["stop"] == "stop"
            shorter = len(edited.split()) < len(r["rough"].split()) and draft["stop"] == "stop" and bool(edited)
            changed = literals(edited) != literals(r["target"])
            flags.append(
                {
                    "intact": intact,
                    "shorter": shorter,
                    "both": intact and shorter and not changed,
                    "literal_on_clean": literals(clean["text"]) != literals(r["target"]),
                    "incomplete_clean": clean["stop"] != "stop" or not clean["text"],
                }
            )
        table[name] = {k: sum(int(row[k]) for row in flags) for k in flags[0]}
    logging.info("%s", table)
    (folder / "switch.report.json").write_text(json.dumps(table, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(folder)
    else:
        summary(folder, sys.argv[2:])
