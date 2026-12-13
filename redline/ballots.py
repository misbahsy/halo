"""Collapse independent ballots into one net vote per prompt and rival."""

import hashlib
import json
import logging
import sys
from collections import defaultdict
from pathlib import Path

from reader import BASES, describe, read


def tally(folder, run, ballots):
    items = read(folder, "prose-test")["items"]
    opponents = set(BASES) | set(items[0]["replies"])
    by_task = {k: defaultdict(list) for k in opponents}
    seen = set()
    for ballot in ballots:
        data = json.loads(ballot.read_text())
        key = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).digest()
        if key in seen or len(data) != len(items) or sorted(r["i"] for r in data) != list(range(len(items))):
            raise ValueError(f"Duplicate or incomplete set of cards: {ballot.name}")
        seen.add(key)
        for row in data:
            i, systems, vote = row["i"], row["systems"], row["vote"]
            if row["id"] != items[i]["id"] or len(systems) != 2 or systems.count(run) != 1:
                raise ValueError("Wrong system or task")
            other = systems[1 - systems.index(run)]
            if other not in opponents or vote not in [None, -1, 0, 1]:
                raise ValueError("Unknown rival or invalid choice")
            if vote is not None:
                by_task[other][i].append(0 if vote == -1 else 1 if systems[vote] == run else -1)
    result = {}
    for other, task in sorted(by_task.items()):
        scores = [sum(v) for v in task.values()]
        result[other] = {
            "covered": len(task),
            "minimum_votes": min(len(task.get(i, [])) for i in range(len(items))),
            "votes": sum(map(len, task.values())),
            **describe([(v > 0) - (v < 0) for v in scores]),
        }
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) < 4:
        sys.exit("Specify the data directory, run, and ballot filenames")
    logging.info("%s", json.dumps(tally(Path(sys.argv[1]), sys.argv[2], list(map(Path, sys.argv[3:]))), indent=2))
