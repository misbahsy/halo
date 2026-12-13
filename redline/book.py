"""Build an offline results book; no remote data or telemetry in the page."""

import json
import sys
from pathlib import Path

from desk import CASES, check
from reader import BASES, read


def build(folder, models):
    p = read(folder, "prose-test")
    labels = {
        **p["models"],
        "base": "Inkling",
        "baseno-ai-slop": "No AI Slop",
        "basestop-slop": "Stop Slop",
        "cadence": "Cadence 9B",
        "nemo": "Nemotron",
        "pressbase": "Inkling + Press brief",
    }

    def table(task):
        return {m: read(folder, task + "." + m) for m in [*BASES, *models] if (folder / f"{task}.{m}.json").exists()}

    prose = table("public")
    for k in p["models"]:
        prose[k] = [{"text": q["replies"][k]["text"], "stop": "archived"} for q in p["items"]]
    desk = table("desk")
    stats = {}
    ctrl = read(folder, "controls.report")
    for k in desk:
        fact = ctrl
        for name in ["quiz-" + k, "facts-extra"]:
            if (folder / f"{name}.report.json").exists() and k in read(folder, name + ".report")["gemma"]:
                fact = read(folder, name + ".report")
        stats[k] = [
            sum(v["stop"] == "stop" and check(t, v["text"]) for t, v in zip(CASES, desk[k], strict=True)),
            fact["gemma"].get(k),
            fact["mistral"].get(k),
        ]
    votes = {}
    social = {}
    for k in models:
        if (folder / f"public-{k}.report.json").exists():
            votes[k] = read(folder, "public-" + k + ".report")["combined"]
        if (folder / f"social-{k}.report.json").exists():
            social[k] = read(folder, "social-" + k + ".report")["combined"]
    drafts = [
        {"draft": t["draft"], "source": {k: v for k, v in t["source"].items() if k != "text"}} for t in p["items"]
    ]
    sets = {
        "Developer": {
            "prompts": [{"draft": t} for t in read(folder, "tight.request")["prompts"]],
            "systems": table("tight"),
        },
        "Prose": {"prompts": drafts, "systems": prose},
        "Desk": {"prompts": [{"draft": t} for t in read(folder, "desk.request")["prompts"]], "systems": desk},
    }
    labels.update(
        {"againbase": "Inkling · 2 passes", "againchoice03": "choice03 · 2 passes", "againnews07": "news07 · 2 passes"}
    )
    asset = (
        read(folder, "asset-align05-pressbase-press06.report")
        if (folder / "asset-align05-pressbase-press06.report.json").exists()
        else {}
    )
    payload = {"sets": sets, "labels": labels, "stats": stats, "votes": votes, "social": social, "asset": asset}
    payload["review"] = read(folder, "claim-audit")
    template = Path(__file__).with_name("book.html").read_text()
    (folder / "redline-results.html").write_text(
        template.replace("DATA_HERE", json.dumps(payload).replace("<", r"\u003c"))
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2:])
