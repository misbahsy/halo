"""Offline inspection of every draft and anonymous matched ballots."""

import json
import sys
from pathlib import Path

from cutline import input_text
from guard8 import literals
from reader import read
from repeat8 import aggregate, load_inputs

LABELS = {
    "cut08": "Cutline 08",
    "base": "Inkling",
    "baseno-ai-slop": "No AI Slop",
    "basestop-slop": "Stop Slop",
    "cadence": "Cadence 9B",
    "nemo": "Nemotron 3.5",
}
GROUPS = {
    "assistant": "Reconstructed draft",
    "proof": "Proofread only",
    "clutter": "Inserted filler",
    "history": "Historical edit",
}


def render(folder, template, dest, payload):
    text = Path(__file__).with_name(template).read_text()
    if text.count("DATA_HERE") != 1:
        raise ValueError("Missing template slot")
    (folder / dest).write_text(text.replace("DATA_HERE", json.dumps(payload).replace("<", r"\u003c")))


def build(folder):
    key, _ = load_inputs(folder)
    replies = {n: read(folder, "cut8." + n) for n in LABELS}
    study = []
    cards = []
    for i, r in enumerate(key):
        group = r["kind"]
        source = {"author": r["project"] + " contributors", "license": r["license"], "url": r["source"]}
        answers = {name: items[i] for name, items in replies.items()}
        for o in answers.values():
            o["flag"] = literals(r["target"]) != literals(o["text"])
        cards.append(
            {
                "rough": r["rough"],
                "target": r["target"],
                "kind": group,
                "answers": answers,
                "author": source["author"] + " · " + source["license"],
                "url": source["url"],
            }
        )
        if group == "assistant":
            study.append(
                {
                    "id": r["id"],
                    "task": input_text(group, r["rough"]),
                    "answers": {k: v["text"] for k, v in answers.items()},
                    "source": source,
                }
            )
    payload = {
        "scores": read(folder, "cut8-cut08.report"),
        "repeat": aggregate(folder),
        "cards": cards,
        "groups": GROUPS,
        "labels": LABELS,
    }
    render(folder, "report8.html", "redline-cutline.html", payload)
    render(folder, "panel8.html", "redline-cutline-ballot.html", {"cards": study, "run": "cut08"})


if __name__ == "__main__":
    build(Path(sys.argv[1]))
