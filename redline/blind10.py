"""Randomize a private reader study. Only the opaque card identifiers leave the mini."""

import hashlib
import json
import logging
import random
import secrets
import sys
from collections import Counter, defaultdict
from pathlib import Path

from reader import read
from split8 import freeze

RIVALS = ("gpt-6.2-astra", "claude-opus-5.5", "gemini-4-neon")
PILOT = (7, 17, 20)
HASH = "a2bf4686664f5ba19af364ec9cb4e4366e82aca5d27171a3cd0cf119ec2eee43"


def check_sources(folder):
    if hashlib.sha256((folder / "prose-test.json").read_bytes()).hexdigest() != HASH:
        raise ValueError("Changed sources")
    study = read(folder, "prose-test")
    tasks = study["items"]
    if (
        len(tasks) != 30
        or [study["instruction"] + r["draft"] for r in tasks] != read(folder, "public.request")["prompts"]
    ):
        raise ValueError("Prompt mismatch")
    return tasks


def assign(seed):
    rng = random.Random(seed)
    ids = list(range(30))
    rng.shuffle(ids)
    plan = {}
    for offset, label in enumerate(["A", "B", "C"]):
        arrangements = {name: [0, 1] * 5 for name in RIVALS}
        for sides in arrangements.values():
            rng.shuffle(sides)
        rows = []
        for i, task in enumerate(ids):
            rival = RIVALS[(i + offset) % 3]
            rows.append((task, rival, arrangements[rival].pop()))
        rng.shuffle(rows)
        plan[label] = rows
    opp = list(RIVALS)
    rng.shuffle(opp)
    plan["pilot"] = [(i, name, rng.randrange(2)) for i, name in zip(PILOT, opp, strict=True)]
    return plan


def build(folder, candidate="folio10"):
    d = folder / "folio"
    study = d / "study"
    study.mkdir(exist_ok=True)
    seed_file = d / "study.seed"
    if not seed_file.exists():
        with seed_file.open("x") as f:
            f.write(secrets.token_hex(32))
    seed = seed_file.read_text()
    tasks = check_sources(folder)
    outputs = read(folder, "public." + candidate)
    if len(outputs) != 30:
        raise ValueError("Missing output")
    key = {}
    for label, rows in assign(seed).items():
        cards = []
        for i, rival, side in rows:
            r = tasks[i]
            answers = [outputs[i]["text"], r["replies"][rival]["text"]]
            if side:
                answers.reverse()
            token = hashlib.sha256(f"{seed}/{label}/{i}/{answers}".encode()).hexdigest()[:20]
            key[token] = {"task": r["id"], "rival": rival, "side": side, "label": label}
            src = r["source"]
            cards.append(
                {
                    "token": token,
                    "draft": r["draft"],
                    "answers": answers,
                    "by": src["author"],
                    "url": src["url"],
                    "license": src["license"],
                }
            )
        if label == "pilot":
            freeze(d / "pilot.json", json.dumps(cards))
            continue
        template = Path(__file__).with_name("blind10.html").read_text()
        if template.count("DATA_HERE") != 1:
            raise ValueError("Bad template")
        payload = json.dumps({"label": label, "cards": cards}).replace("<", r"\u003c")
        freeze(study / f"Reader-{label}.html", template.replace("DATA_HERE", payload))
    freeze(d / "private-key.json", json.dumps(key, indent=2) + "\n")


def tally(folder, files):
    key = read(folder / "folio", "private-key")
    used = set()
    counts = defaultdict(Counter)
    coverage = defaultdict(set)
    for path in files:
        vote = json.loads(path.read_text())
        label = vote["label"]
        if label not in ("A", "B", "C") or label in used:
            raise ValueError("Duplicate or unknown assignment; use only one save per reader")
        used.add(label)
        expected = {k for k, r in key.items() if r["label"] == label}
        if set(vote["votes"]) != expected or len(expected) != 30:
            raise ValueError("Cards from a different assignment")
        for k, item in vote["votes"].items():
            value = item["vote"]
            if value is None:
                continue
            if value not in ("A", "B", "tie", "neither"):
                raise ValueError("Unknown vote")
            r = key[k]
            bucket = value if value in ("tie", "neither") else ("win" if value == "AB"[r["side"]] else "loss")
            counts[r["rival"]][bucket] += 1
            coverage[r["rival"]].add(r["task"])
    return {
        "assignments": len(used),
        "comparisons": {
            name: {"covered": len(coverage[name]), **{k: counts[name][k] for k in ("win", "tie", "loss", "neither")}}
            for name in RIVALS
        },
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    if sys.argv[2] == "build":
        build(folder)
    elif sys.argv[2] == "tally":
        logging.info("%s", json.dumps(tally(folder, list(map(Path, sys.argv[3:])))))
    else:
        raise ValueError("Choose build or tally")
