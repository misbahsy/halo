"""Fresh cases for a policy that distinguishes publishable edits from copies."""

import json
import logging
import sys
from collections import Counter
from pathlib import Path

from cutline import input_text
from pairs import read_rows
from reader import read
from split8 import checked, freeze, pool, reserve, surround


def prepare(folder):
    d = folder / "edition"
    dest = folder / "lineedit"
    dest.mkdir(exist_ok=True)
    idx = reserve(folder)
    original = read_rows(d / "selected.jsonl")
    for r in original + read(d, "key"):
        idx.add(r["target"])
        idx.add(r["rough"])
    held = []
    manuals = pool(folder, True)
    for kind, n, cap in (("assistant", 120, 60), ("clutter", 40, 20), ("proof", 40, 20)):
        c = Counter()
        for row in checked(folder, True) if kind == "assistant" else manuals:
            if row.get("kind", kind) != kind or c[row["project"]] >= cap:
                continue
            a = surround(row, True) if kind == "clutter" else row.get("rough", row["target"])
            if idx.collides(row["target"]) or idx.collides(a):
                continue
            held.append(dict(row, rough=a, kind=kind))
            idx.add(row["target"])
            idx.add(a)
            c[row["project"]] += 1
            if sum(c.values()) == n:
                break
        logging.info("%s %s", kind, c)
        if sum(c.values()) != n:
            raise ValueError(kind)
    selected = []
    sizes = Counter()
    for r in original:
        kind = r["kind"]
        if kind not in ("assistant", "clutter") or sizes[kind] >= (640 if kind == "assistant" else 120):
            continue
        if sizes[r["project"]] >= 95 or len(r["rough"]) > 950:
            continue
        if kind == "assistant" and len(r["rough"]) / len(r["target"]) < 1.27:
            continue
        sizes.update([kind, r["project"]])
        selected.append(r)
    logging.info("Preferences %s", sizes)
    freeze(dest / "selected.jsonl", "".join(json.dumps(r) + "\n" for r in selected))
    freeze(dest / "key.json", json.dumps(held))
    freeze(
        folder / "line9.request.json",
        json.dumps(
            {"prompts": [input_text(r["kind"], r["rough"]) for r in held], "params": {"max_tokens": 320}, "batch": 32}
        ),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    prepare(Path(sys.argv[1]))
