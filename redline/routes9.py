"""Secondary deployment test. Keep the two raw model results separate."""

import json
import logging
import sys
from collections import Counter
from pathlib import Path

from guard8 import risk
from reader import read


def retry(text, output):
    return bool(risk(text, output)) or output["text"].strip() == text.strip()


def choose(text, first, second):
    if not retry(text, first):
        return first, "first"
    if not retry(text, second):
        return second, "retry"
    return {"text": text, "stop": "stop"}, "original"


def simulate(folder):
    from score8 import diagnostics, samples, sari  # noqa: PLC0415

    rows = read(folder / "lineedit", "key")[:120]
    if not all(r["kind"] == "assistant" for r in rows):
        raise ValueError("Order mismatch")
    weights = samples(rows)
    main = read(folder, "line9.cut08")[:120]
    report = {}
    for name in ("line09", "base"):
        secondary = read(folder, "line9." + name)[:120]
        answers = []
        tally = Counter()
        for r, first, second in zip(rows, main, secondary, strict=True):
            out, reason = choose(r["rough"], first, second)
            answers.append(out)
            tally[reason] += 1
        stats = diagnostics(rows, answers)
        scores, _ = sari(rows, answers, weights)
        stats.update(sari=float(scores[0]), routes=tally)
        report[name] = stats
    logging.info("%s", report)
    (folder / "routes9.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    simulate(Path(sys.argv[1]))
