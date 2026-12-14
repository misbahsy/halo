"""Score every response, including unfinished ones; bootstrap matched contrasts."""

import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from asset import counts
from mine import NUM
from reader import BASES, read

LITERALS = re.compile(r"`[^`\n]+`|(?<!\w)--[\w-]+|\b[A-Z]{2,}\b")
CUES = re.compile(
    r"\b(?:not|no|if|unless|never|only|must|may|cannot|without|should|can|could|might|except|until|before|after)\b|n['’]t\b",
    re.I,
)


def literals(t):
    return set(NUM.findall(t)) | set(LITERALS.findall(t))


def cues(t):
    return {w.lower().replace("’", "'") for w in CUES.findall(t)}


def diagnostics(rows, outputs):
    totals = Counter(
        dict.fromkeys(
            (
                "n",
                "copies",
                "exact",
                "incomplete",
                "literals",
                "cues",
                "input_words",
                "output_words",
                "reference_words",
            ),
            0,
        )
    )
    for r, o in zip(rows, outputs, strict=True):
        a, b, c = r["rough"], o["text"], r["target"]
        totals.update(
            n=1,
            copies=int(a == b),
            exact=int(b == c),
            incomplete=int(o["stop"] != "stop" or not b.strip()),
            literals=int(literals(b) != literals(c)),
            cues=int(cues(b) != cues(c)),
            input_words=len(a.split()),
            output_words=len(b.split()),
            reference_words=len(c.split()),
        )
    return dict(totals)


def samples(rows):
    rng = np.random.default_rng(31415)

    def draws(n):
        return rng.multinomial(n, [1 / n] * n, size=5000)

    groups = [(r["project"], r["file"]) for r in rows]
    files = {k: i for i, k in enumerate(sorted(set(groups)))}
    clusters = draws(len(files))[:, [files[g] for g in groups]]
    return np.vstack(
        [
            np.ones(len(rows), dtype=int),
            np.random.default_rng(31415).multinomial(len(rows), [1 / len(rows)] * len(rows), size=5000),
            clusters,
        ]
    )


def sari(rows, outputs, weights):
    stats = np.array([list(counts(r["rough"], o["text"], [r["target"]])) for r, o in zip(rows, outputs, strict=True)])
    totals = weights @ stats.reshape(len(rows), -1)
    good, offered, expected = totals.reshape(-1, 4, 3, 3).transpose(3, 0, 1, 2)
    ops = (200 * good / np.maximum(1, offered + expected)).mean(axis=1)
    return ops.mean(axis=1), ops[0].tolist()


def ci(diff):
    return {
        "delta": float(diff[0]),
        "sentence95": np.percentile(diff[1:5001], [2.5, 97.5]).tolist(),
        "file95": np.percentile(diff[5001:], [2.5, 97.5]).tolist(),
    }


def score(folder, models, study="cut8"):
    path, sizes = {
        "cut8": ("edition", {"assistant": 150, "clutter": 60, "proof": 60, "history": 30}),
        "line9": ("lineedit", {"assistant": 120, "clutter": 40, "proof": 40}),
    }[study]
    key = read(folder / path, "key")
    if Counter(r["kind"] for r in key) != sizes:
        raise ValueError("Wrong key")
    replies = {"copy": [{"text": r["rough"], "stop": "stop"} for r in key]}
    for name in models:
        replies[name] = read(folder, study + "." + name)
        if len(replies[name]) != len(key):
            raise ValueError(name)
    table = {}
    for group in ["all", *sizes]:
        ids = [i for i, r in enumerate(key) if r["kind"] == group or group == "all"]
        rows = [key[i] for i in ids]
        results = {}
        scores = {}
        weights = samples(rows) if group in ("assistant", "history") else None
        for name, all_outputs in replies.items():
            outputs = [all_outputs[i] for i in ids]
            results[name] = diagnostics(rows, outputs)
            if weights is not None:
                scores[name], ops = sari(rows, outputs, weights)
                results[name].update(sari=float(scores[name][0]), operations=ops)
        for name, values in scores.items():
            if name not in (*BASES, "copy"):
                results[name]["vs"] = {
                    other: ci(values - scores[other]) for other in scores if other not in (name, "copy")
                }
        table[group] = results
    return table


def main(folder, extra):
    table = score(folder, [*BASES, *extra])
    for name, r in table["assistant"].items():
        logging.info(
            "%s SARI %.2f errors %d/150 (%d/300 overall) proof %d clutter %d history %.2f",
            name,
            r["sari"],
            r["literals"],
            table["all"][name]["literals"],
            table["proof"][name]["exact"],
            table["clutter"][name]["exact"],
            table["history"][name]["sari"],
        )
        if "vs" in r:
            logging.info("%s vs base: %s", name, r["vs"]["base"])
    dest = folder / ("cut8-" + "-".join(extra) + ".report.json")
    dest.write_text(json.dumps(table, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]), sys.argv[2:])
