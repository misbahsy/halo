"""Audit the exact final input before a run, with no model calls."""

import hashlib
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from corpus import HOLDOUT, fingerprint
from pairs import read_rows
from snapshots import PINS


def spans(text):
    terms = re.findall(r"\w+", text.casefold())
    return {tuple(terms[i : i + 12]) for i in range(len(terms) - 11)}


def verify(folder):
    pool = {row["id"]: row for row in read_rows(folder / "review.jsonl")}
    held = read_rows(folder / "holdout.jsonl")
    reserved = set().union(*(spans(row["target"]) for row in held))
    path = folder / "selected.jsonl"
    selected = read_rows(path)
    seen = set()
    for row in selected:
        key = row["id"]
        author = pool[key]
        user, reply = row["messages"]
        if row["project"] == HOLDOUT or row["snapshot"] >= "2022-11-01":
            raise ValueError(f"Incorrect split or date {key}")
        if row["source"] != author["source"] or f"/blob/{PINS[row['project']]}/" not in row["source"]:
            raise ValueError(f"Provenance mismatch {key}")
        if not (
            user["role"] == "user"
            and reply["role"] == "assistant"
            and reply["content"] == author["target"] == row["target"]
        ):
            raise ValueError(f"Changed target {key}")
        if fingerprint(row["target"]) != key or key in seen or spans(row["target"]) & reserved:
            raise ValueError(f"Corruption, duplicate or shared span {key}")
        seen.add(key)
    counts = Counter(row["project"] for row in selected)
    if not held or not selected or max(counts.values()) * 6 > len(selected):
        raise ValueError("Missing holdout, empty data or excessive source concentration")
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "selected": len(selected),
        "holdout": len(held),
        "sources": counts,
        "tasks": Counter(row["mode"] for row in selected),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("%s", json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
