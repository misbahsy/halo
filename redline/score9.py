"""Report each measure and evaluate the preregistered guardrails."""

import json
import logging
import sys
from pathlib import Path

from reader import BASES
from score8 import score


def verdict(t, name):
    a = t["assistant"][name]
    d = a["vs"]["base"]
    return {
        "positive_primary": d["sentence95"][0] > 0,
        "positive_file": d["file95"][0] > 0,
        "literals_primary": a["literals"] <= t["assistant"]["base"]["literals"],
        "literals_total": t["all"][name]["literals"] <= t["all"]["base"]["literals"],
        "restraint": t["proof"][name]["exact"] >= t["proof"]["base"]["exact"] - 0.05 * t["proof"]["base"]["n"],
    }


def main(folder):
    table = score(folder, [*BASES, "cut08", "line09"], "line9")
    for name, r in table["assistant"].items():
        logging.info(
            "%s SARI %.2f flags %d/120, %d/200 total; copies %d; proof %d; clutter %d; words %d",
            name,
            r["sari"],
            r["literals"],
            table["all"][name]["literals"],
            r["copies"],
            table["proof"][name]["exact"],
            table["clutter"][name]["exact"],
            r["output_words"],
        )
    logging.info("vs base: %s gates: %s", table["assistant"]["line09"]["vs"]["base"], verdict(table, "line09"))
    (folder / "line9.report.json").write_text(json.dumps(table, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
