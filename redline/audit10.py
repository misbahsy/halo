"""Validate the actual training bytes against source records and holdouts."""

import hashlib
import json
import logging
import sys
from collections import Counter
from pathlib import Path

from folio import norm, reserved
from mine import fingerprint
from pairs import read_rows


def audit(folder):
    d = folder / "folio"
    source = d / "selected.jsonl"
    items = read_rows(source)
    idx = reserved(folder)
    previous = {
        (r["source"], r["target"], r["snapshot"])
        for pack in ("round3", "press", "news", "edition")
        for r in read_rows(folder / pack / "selected.jsonl")
    }
    wiki = {r["row"] for r in items if r["project"] == "WikiAuto"}
    with (d / "train.tsv").open() as f:
        manual = {i: norm(line.strip().split("\t")[-1]) for i, line in enumerate(f) if i in wiki}
    it = read_rows(d / "iter-train.jsonl")
    excluded = {r["doc_id"] for part in ("dev", "test") for r in read_rows(d / f"iter-{part}.jsonl")}
    for r in items:
        y = r["target"]
        if r["project"] == "IteraTeR":
            orig = it[r["row"]]
            if orig["doc_id"] in excluded or norm(orig["after_sent"]) != y:
                raise ValueError("Shared document or target drift")
        elif r["project"] == "WikiAuto":
            if manual[r["row"]] != y:
                raise ValueError("Wrong archive target")
        elif (r["source"], y, r["snapshot"]) not in previous:
            raise ValueError("Missing paragraph source")
        q, answer = r["messages"]
        if (
            r["snapshot"] >= "2022-11-01"
            or not q["content"].endswith(r["rough"])
            or answer["content"] != y
            or fingerprint(y) != r["id"]
        ):
            raise ValueError("Changed target or prompt")
        if idx.collides(r["rough"]) or idx.collides(y):
            raise ValueError("Overlap")
        idx.add(r["rough"])
        idx.add(y)
    return {
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "rows": len(items),
        "projects": Counter(r["project"] for r in items),
        "tasks": Counter(r["kind"] for r in items),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("%s", json.dumps(audit(Path(sys.argv[1]))))
