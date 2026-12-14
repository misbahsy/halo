"""Independent checks of the exact messages, references and project boundaries before fitting."""

import json
import logging
import sys
from collections import Counter
from pathlib import Path

from cutline import input_text
from library import CATALOG, REVS, TEST
from mine import fingerprint
from pairs import read_rows
from reader import read
from split8 import reserve


def verify(folder):
    d = folder / "edition"
    archive = read_rows(d / "archive.jsonl") + read(d, "real")

    def record(r):
        return (
            r["source"],
            r["file"],
            r["snapshot"],
            r["target"],
            r["project"],
            r["license"],
            r["mode"],
            r.get("paragraph"),
        )

    known = {record(r) for r in archive}
    held = read(d, "key")
    source = d / "selected.jsonl"
    train = read_rows(source)
    index = reserve(folder)
    for prompt in read(folder, "traps8.request")["prompts"]:
        index.add(prompt.split("\n\n", 1)[1])
    for test, rows in [(True, held), (False, train)]:
        for r in rows:
            p = r["project"]
            if (
                record(r) not in known
                or (p in TEST) != test
                or r["snapshot"] >= "2022-11-01"
                or CATALOG[p][2] != r["license"]
            ):
                raise ValueError("Unknown source, wrong date or split")
            if r["mode"] == "manual" and r["source"] != f"https://github.com/{p}/blob/{REVS[p]}/{r['file']}":
                raise ValueError("Manual revision mismatch")
            a, b = r["rough"], r["target"]
            if fingerprint(b) != r["id"] or index.collides(a) or index.collides(b):
                raise ValueError("Duplicate, overlap or target mismatch")
            index.add(a)
            index.add(b)
            if not test and r["messages"] != [
                {"role": "user", "content": input_text(r["kind"], a)},
                {"role": "assistant", "content": b},
            ]:
                raise ValueError("Wrong training messages")
    if [input_text(r["kind"], r["rough"]) for r in held] != read(folder, "cut8.request")["prompts"]:
        raise ValueError("Prompt mismatch")
    projects = Counter(r["project"] for r in train)
    if not train or max(projects.values()) * 6 > len(train):
        raise ValueError("Project concentration")
    return {
        "rows": len(train),
        "sha256": fingerprint(source.read_text()),
        "test_sha256": fingerprint((d / "key.json").read_text()),
        "projects": projects,
        "tasks": Counter(r["kind"] for r in train),
        "files": len({(r["project"], r["file"]) for r in train}),
        "range": [min(r["snapshot"] for r in train), max(r["snapshot"] for r in train)],
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("%s", json.dumps(verify(Path(sys.argv[1]))))
