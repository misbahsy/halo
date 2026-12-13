"""Check every final positive target against its source pool, and both pair sides against test tasks."""

import hashlib
import json
import logging
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from audit import spans
from lessons import PRESS, curated
from pairs import read_rows
from reader import read
from recast import WRITE


def verify(folder, run):
    pool = read(folder, "candidates")
    pool += read_rows(folder / "selected.jsonl")
    pool += [r for r in read(folder, "pending") if r["project"] == "IteraTeR"]
    if run == "press":
        pool += curated(folder / "sources")
    source = {row["id"]: row for row in pool}
    docs = set()
    for task in ("desk", "social", "public"):
        for prompt in read(folder, task + ".request")["prompts"]:
            docs.update(spans(prompt))
    for row in read(folder, "prose-test")["items"]:
        docs.update(spans(row["source"]["text"]))
        for ans in row["replies"].values():
            docs.update(spans(ans["text"]))
    for r in read_rows(folder / "holdout.jsonl"):
        docs.update(spans(r["target"]))
    path = folder / run / "selected.jsonl"
    rows = read_rows(path)
    seen = set()
    used = set()
    for row in rows:
        key = row["id"]
        ref = source[key]
        date = datetime.fromisoformat(row["snapshot"])
        user, answer = row["messages"]
        body = user["content"].removeprefix(PRESS)
        if row["mode"] == "notes":
            if not body.startswith(WRITE):
                raise ValueError("Unrecognized notes template")
            body = body.removeprefix(WRITE)
        else:
            body = body.split("\n\n", 1)[-1]
        terms = spans(answer["content"]) | spans(body)
        if key in used or terms & (seen | docs):
            raise ValueError(f"Overlapping document {key}")
        if not (
            date < datetime(2022, 11, 1, tzinfo=UTC)
            and answer["content"] == row["target"] == ref["target"]
            and hashlib.sha256(answer["content"].encode()).hexdigest() == key
            and user["role"] == "user"
            and answer["role"] == "assistant"
            and all(row[k] == ref[k] for k in ("source", "license", "snapshot", "project"))
        ):
            raise ValueError(f"Provenance mismatch {key}")
        if row["mode"] == "human-edit" and row["rough"] != ref["rough"]:
            raise ValueError("Historical input changed")
        used.add(key)
        seen.update(terms)
    if not used:
        raise ValueError("No data")
    report = {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "n": len(rows),
        "sources": Counter(r["project"] for r in rows),
        "modes": Counter(r["mode"] for r in rows),
        "unique_files": len({r["source"].split("#")[0] for r in rows}),
    }
    logging.info("%s", json.dumps(report))
    (path.parent / "audit.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    verify(Path(sys.argv[1]), sys.argv[2])
