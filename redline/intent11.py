"""Confirm the proposed intent switch on unused documents, without reference access at inference."""

import json
import logging
import sys
from pathlib import Path

from folio import RUBRIC, blocked
from pairs import read_rows
from reader import read
from split8 import Index, freeze


def prepare(folder):
    idx = Index()
    for name in ["edition", "folio"]:
        for r in read_rows(folder / name / "selected.jsonl"):
            idx.add(r["rough"])
            idx.add(r["target"])
    test = read(folder, "itera.key")
    for r in test:
        idx.add(r["rough"])
        idx.add(r["target"])
    seen = {r["file"] for r in test}
    rows, prompts = [], []
    for r in read_rows(folder / "folio" / "iter-dev.jsonl"):
        kind, doc = r["labels"], str(r["doc_id"])
        if kind not in ("clarity", "fluency") or doc in seen:
            continue
        a, b = r["before_sent"], r["after_sent"]
        if not a.strip() or not b.strip() or blocked(a + " " + b) or idx.collides(a) or idx.collides(b):
            continue
        rows.append({"rough": a, "target": b, "kind": kind, "file": doc, "project": "IteraTeR"})
        prompts.append(RUBRIC.format(kind) + a)
    logging.info("%s rows, %s documents", len(rows), len({r["file"] for r in rows}))
    freeze(folder / "intent.key.json", json.dumps(rows))
    freeze(
        folder / "intent.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 160}, "batch": 32})
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    prepare(Path(sys.argv[1]))
