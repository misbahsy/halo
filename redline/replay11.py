"""Exercise the actual CLI with saved batch responses. Never change an existing response."""

import json
import logging
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import launch
from eval10 import grade, tasks
from guard8 import risk
from reader import read


def replay(folder, tag):
    raw = {m: read(folder, tag + "." + m) for m in ("base", "cut08")}
    requests = read(folder, tag + ".request")["prompts"]
    rows = tasks(folder, tag)
    if any(len(v) != len(rows) for v in [requests, *raw.values()]):
        raise ValueError("Row mismatch")
    calls = Counter()

    def recorded(data, run):
        if json.loads(data)["prompts"] != [requests[_i]]:
            raise ValueError("Prompt drift")
        calls[run] += 1
        return json.dumps([raw[run][_i]])

    outputs = []
    with tempfile.TemporaryDirectory() as tmp, patch.object(launch.generate, "remote", side_effect=recorded):
        root = Path(tmp)
        src, dst = root / "input", root / "edited"
        for _i, row in enumerate(rows):
            src.write_text(row["rough"])
            mode = row.get("kind") or {"asset": "simplify", "jf10": "correct"}[tag]
            launch.edit(str(src), str(dst), "desk11", mode)
            answer = {"text": dst.read_text().removesuffix("\n"), "stop": "stop"}
            dst.unlink()
            if risk(row["rough"], answer) and answer["text"] != row["rough"]:
                raise ValueError("Protection failed")
            outputs.append(answer)
        for filename in (tag + ".base.json", "asset.sources.json" if tag == "asset" else tag + ".key.json"):
            (root / filename).symlink_to(folder / filename)
        (root / (tag + ".desk11.json")).write_text(json.dumps(outputs))
        results = grade(root, tag, ("base", "desk11"))["desk11"]
        results["calls"] = dict(calls)
        results["withheld"] = sum(
            bool(risk(r["rough"], a) and risk(r["rough"], b))
            for r, a, b in zip(rows, raw["base"], raw["cut08"], strict=True)
        )
        return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.ERROR)
    folder = Path(sys.argv[1]).resolve()
    result = {tag: replay(folder, tag) for tag in ("itera", "intent", "asset", "jf10")}
    (folder / "desk11.report.json").write_text(json.dumps(result, indent=2) + "\n")
