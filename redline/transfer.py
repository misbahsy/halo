"""External transfer check: Du et al., IteraTeR human sentence test only, 2022."""

import hashlib
import json
import logging
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from mine import BAN
from pairs import read_rows
from reader import read
from split8 import Index, freeze

URL = "https://huggingface.co/datasets/wanyu/IteraTeR_human_sent/resolve/e22e0371dac444239b944f9293f5b491d62b73f0/test.json"
SHA = "1a30452c33bd5379ff56159016d68ecd7e2669ede1e4ea77244c6e300952e9cb"


def prepare(folder):
    with urllib.request.urlopen(URL, timeout=20) as res:
        data = res.read()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected dataset change")
    idx = Index()
    for r in read_rows(folder / "edition" / "selected.jsonl"):
        idx.add(r["rough"])
        idx.add(r["target"])
    prompts = []
    cases = []
    rejected = Counter()
    for i, r in enumerate(map(json.loads, data.splitlines())):
        a, b, kind = r["before_sent"], r["after_sent"], r["labels"]
        if kind not in ("clarity", "fluency"):
            rejected["task"] += 1
            continue
        if BAN.search(a + " " + b) or idx.collides(a) or idx.collides(b):
            rejected["filtered"] += 1
            continue
        prompts.append(
            f"Edit this sentence for {kind}. Make the smallest change that improves it. Keep all facts, names, quantities and terminology. Return only the revised sentence.\n\n"
            + a
        )
        cases.append(
            {"rough": a, "target": b, "kind": kind, "file": str(r["doc_id"]), "project": "IteraTeR", "position": i}
        )
    logging.info("%s %s", Counter(r["kind"] for r in cases), rejected)
    freeze(folder / "itera.key.json", json.dumps(cases))
    freeze(folder / "itera.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 160}, "batch": 32}))


def grade(folder, models):
    from score8 import ci, diagnostics, samples, sari  # noqa: PLC0415

    cases = read(folder, "itera.key")
    report = {}
    for kind in ("all", "clarity", "fluency"):
        ids = [i for i, r in enumerate(cases) if kind in ("all", r["kind"])]
        rows = [cases[i] for i in ids]
        weights = samples(rows)
        results = {}
        scores = {}
        for name in ["copy", *models]:
            raw = (
                read(folder, "itera." + name)
                if name != "copy"
                else [{"text": r["rough"], "stop": "stop"} for r in cases]
            )
            if len(raw) != len(cases):
                raise ValueError(name)
            replies = [raw[i] for i in ids]
            results[name] = diagnostics(rows, replies)
            scores[name], _ = sari(rows, replies, weights)
            results[name]["sari"] = float(scores[name][0])
            results[name]["normalized_exact"] = sum(
                a["text"].lower().split() == r["target"].lower().split() for a, r in zip(replies, rows, strict=True)
            )
        for name in models:
            results[name]["vs_base"] = ci(scores[name] - scores["base"])
        report[kind] = results
        logging.info("%s %s", kind, {n: round(v["sari"], 2) for n, v in results.items()})
    (folder / "itera.report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(folder)
    else:
        grade(folder, sys.argv[2:])
