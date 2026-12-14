"""Tally downloaded Cutline rounds. Do not turn repeated ratings into independent items."""

import hashlib
import json
import logging
import sys
from collections import Counter, defaultdict
from pathlib import Path

from reader import BASES, read


def tally(folder, files):
    ids = [r["id"] for r in read(folder / "edition", "key") if r["kind"] == "assistant"]
    seen = set()
    votes = defaultdict(lambda: defaultdict(list))
    for file in files:
        items = json.loads(file.read_text())
        if not isinstance(items, list) or len(items) not in (12, 15):
            raise ValueError("Wrong round")
        signature = [(r["i"], r["id"], r["systems"]) for r in items]
        digest = hashlib.sha256(json.dumps(signature).encode()).hexdigest()
        if digest in seen or len({r["id"] for r in items}) != len(items):
            raise ValueError("Duplicate ballot, earlier save of a round or repeated item")
        seen.add(digest)
        counts = Counter()
        for r in items:
            i, pair, vote = r["i"], r["systems"], r["vote"]
            if type(i) is not int or not 0 <= i < len(ids) or ids[i] != r["id"]:
                raise ValueError("Wrong item")
            if len(pair) != 2 or pair.count("cut08") != 1:
                raise ValueError("Missing model")
            rival = pair[1 - pair.index("cut08")]
            if rival not in BASES:
                raise ValueError("Wrong opponent")
            counts[rival] += 1
            if vote is None:
                continue
            if type(vote) is not int or vote not in (-1, 0, 1):
                raise ValueError("Bad vote")
            votes[rival][i].append(0 if vote == -1 else 1 if pair[vote] == "cut08" else -1)
        if counts not in (Counter(base=12), Counter(dict.fromkeys(BASES, 3))):
            raise ValueError("Unbalanced round")
    summary = {}
    for rival, by_item in votes.items():
        net = [sum(group) for group in by_item.values()]
        summary[rival] = {
            "rated_tasks": len(net),
            "total_tasks": len(ids),
            "ratings": sum(map(len, by_item.values())),
            "wins": sum(v > 0 for v in net),
            "ties": sum(v == 0 for v in net),
            "losses": sum(v < 0 for v in net),
        }
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("%s", json.dumps(tally(Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]])))
