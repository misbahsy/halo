"""Filter a new candidate using independent bidirectional entailment and explicit exclusions."""

import hashlib
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from audit import spans
from check_revision import verify
from pairs import numbers, read_rows
from reader import read
from revision import INSTRUCTIONS, screened

# Reviewed rows referring to absent material, questionable claims or unhelpful prose.
EXCLUDE = {
    1,
    2,
    5,
    7,
    9,
    10,
    11,
    13,
    16,
    25,
    29,
    30,
    32,
    36,
    40,
    44,
    47,
    50,
    52,
    56,
    62,
    63,
    64,
    69,
    70,
    71,
    72,
    73,
    74,
    84,
    88,
    90,
    96,
    98,
    101,
    105,
    106,
    109,
    115,
    116,
    117,
    123,
    132,
    134,
    135,
    136,
    141,
    145,
    146,
    153,
    158,
    159,
    160,
    161,
    163,
    165,
    171,
}


def clean(folder):
    path = folder / "round3" / "selected.jsonl"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "7a0b93b7ca943a139b6bdf5561ae284e946ac5b4c07fd1f5bcea2498d7440e4d"
    ):
        raise ValueError("Needs the frozen third pool")
    first = read_rows(path)
    omit = {first[i]["id"] for i in EXCLUDE}
    approved = screened(folder) - omit
    support = {}
    for item in read(folder, "alignment"):
        score = min(item["forward"], item["reverse"])
        k = item["id"]
        if score >= 0.65 and k in approved and (k not in support or support[k][0] < score):
            support[k] = score, item
    pool = []
    for row, label in zip(read(folder, "combined"), read(folder, "regate.review"), strict=True):
        k = row["id"]
        if k not in support or label["text"].strip().partition("\n")[0].strip() != "A":
            continue
        score, item = support[k]
        text = item["rough"]
        target = row["target"]
        if numbers(text) != numbers(target) or any(
            word not in text for word in re.findall(r"\x60([^\x60]+)\x60", target)
        ):
            continue
        mode = "human-edit" if row["project"] == "IteraTeR" else "edit"
        user = INSTRUCTIONS[int(k[6:12], 16) % len(INSTRUCTIONS)] + "\n\n" + text
        pool.append(
            {
                **row,
                "mode": mode,
                "rough": text,
                "support": score,
                "trim": item["trim"],
                "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": target}],
            }
        )
    seen = set()
    used = set()
    selected = []
    counts = Counter()
    for row in [r for r in first if r["mode"] in {"keep", "draft"}] + sorted(pool, key=lambda r: -r["support"]):
        terms = spans(row["target"]) | spans(row["messages"][0]["content"].split("\n\n", 1)[-1])
        if row["id"] in used or terms & seen or counts[row["project"]] >= 16 or counts[row["source"]] >= 3:
            continue
        seen.update(terms)
        counts.update([row["project"], row["source"]])
        used.add(row["id"])
        selected.append(row)
    result = folder / "clean"
    result.mkdir(exist_ok=True)
    selected.sort(key=lambda r: hashlib.sha256(r["id"].encode()).hexdigest())
    (result / "selected.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in selected))
    verify(folder, "clean")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    clean(Path(sys.argv[1]))
