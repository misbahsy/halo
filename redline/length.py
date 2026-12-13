"""Exploratory, task-clustered analysis of preferences for longer answers."""

import json
import logging
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

from reader import read


def describe(groups):
    rng = random.Random(1312)
    all_votes = sum(groups, Counter())

    def difference(total):
        return (total["machine_long"] - total["human_long"]) / total["pairs"]

    boot = sorted(difference(sum(rng.choices(groups, k=len(groups)), Counter())) for _ in range(5000))
    return {
        **all_votes,
        "gap": difference(all_votes),
        "interval": [boot[124], boot[4874]],
        "tasks": len(groups),
        "positive_gap_tasks": sum(x["machine_long"] > x["human_long"] for x in groups),
        "median_gap": statistics.median(map(difference, groups)),
    }


def main(folder):
    items = read(folder, "prose-test")["items"]
    votes = read(folder, "public-calibration.votes")
    result = {}
    for subset in ("all", "without_prose"):
        groups = [Counter() for _ in items]
        for i, pair, _, verdict in votes:
            a, b = pair.split(":")
            if subset == "without_prose" and "prose" in {a, b}:
                continue
            src = items[i]
            assert src["reader_order"].index(a) < src["reader_order"].index(b)
            words = [len(src["replies"][m]["text"].split()) for m in (a, b)]
            gap = words[0] - words[1]
            vote = sum(verdict)
            if not vote * gap:
                continue
            groups[i].update(
                {"pairs": 1, "human_long": int(gap > 0), "machine_long": int(gap * vote > 0), "agree": int(vote > 0)}
            )
        result[subset] = describe([g for g in groups if g])
    logging.info("%s", result)
    (folder / "length.report.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
