"""Create a narrow editorial comparison from the frozen archive01 corpus."""

import json
import logging
import shutil
import sys
from collections import Counter
from pathlib import Path

from audit import verify
from pairs import PREFIX, evaluate, read_rows


def build(parent: Path):
    plan = json.loads(Path(__file__).with_suffix(".json").read_text())
    rows = []
    for row in read_rows(parent / "selected.jsonl"):
        instruction = plan.get(row["id"])
        if instruction is None:
            continue
        if instruction == "draft":
            if row["mode"] != "draft":
                raise ValueError("Missing original note")
        else:
            mode = "keep" if instruction == "keep" else "edit"
            text = row["target"] if mode == "keep" else instruction
            if mode == "edit":
                reason = evaluate(row, {"input": text, "mode": mode})
                if reason != "ok":
                    raise ValueError(f"{row['id']}: {reason}")
            row["mode"] = mode
            row["messages"][0]["content"] = PREFIX["edit"] + "\n\n" + text
        rows.append(row)
    if len({row["source"] for row in rows}) != len(rows) or len(rows) != len(plan):
        raise ValueError("Missing passage or reused file")
    owners = Counter(row["project"].split("/")[0] for row in rows)
    if len(owners) < 8 or 6 * max(owners.values()) > len(rows):
        raise ValueError(f"Source imbalance: {owners}")
    out = parent / "editorial"
    out.mkdir(exist_ok=True)
    for name in ("review.jsonl", "holdout.jsonl"):
        shutil.copyfile(parent / name, out / name)
    (out / "selected.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
    logging.info("%s", json.dumps(verify(out), sort_keys=True))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    build(Path(sys.argv[1]))
