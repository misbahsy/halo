"""Make a private, offline reader study from all 30 public drafts. Does not upload votes."""

import json
import sys
from pathlib import Path

from reader import BASES, read


def build(folder, run):
    data = read(folder, "prose-test")
    replies = {name: read(folder, "public." + name) for name in (*BASES, run)}
    cards = []
    for i, row in enumerate(data["items"]):
        authors = {k: v["text"] for k, v in row["replies"].items()}
        authors.update({k: v[i]["text"] for k, v in replies.items()})
        cards.append(
            {
                "id": row["id"],
                "task": data["instruction"] + row["draft"],
                "answers": authors,
                "source": {k: v for k, v in row["source"].items() if k != "text"},
            }
        )
    payload = json.dumps({"run": run, "cards": cards}, ensure_ascii=False).replace("<", r"\u003c")
    template = Path(__file__).with_name("panel.html").read_text()
    if template.count("DATA_HERE") != 1:
        raise ValueError("Template error")
    (folder / f"redline-{run}-panel.html").write_text(template.replace("DATA_HERE", payload))


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2])
