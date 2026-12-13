"""Run the follow-up experiments without changing any original test prompt or answer."""

import json
import logging
import sys
from pathlib import Path

from desk import main as desk
from experiment import remote
from panel import build
from questions import create
from questions import score as quiz
from reader import BASES, JUDGES, match, read, score
from recovery import report


def project(folder, variant):
    # Preserve the original, prefixed prompt and the additional demo in the source file.
    run = "base" if variant == "pressbase" else variant
    for src, dest in [("column", "public"), ("columnwork", "desk"), ("columnplain", "asset")]:
        if not (folder / f"{src}.{run}.json").exists():
            continue
        data = read(folder, src + "." + run)
        if len(data) != len(read(folder, src + ".request")["prompts"]):
            raise ValueError(src)
        if dest == "desk":
            data = data[:-1]
        f = folder / f"{dest}.{variant}.json"
        if f.exists() and json.loads(f.read_text()) != data:
            raise FileExistsError(f)
        f.write_text(json.dumps(data))


def prepare(folder, variants):
    tasks = []
    for name in variants:
        if name.startswith("press"):
            project(folder, name)
        build(folder, name)
        match(folder, "public", name)
        tasks.append("public-" + name)
    report(folder, variants, "recovery-extra.json")
    desk_models = [n for n in variants if (folder / f"desk.{n}.json").exists()]
    if desk_models:
        desk(folder, [*BASES, *desk_models], "desk-extra.report.json")
        create(folder, "facts-extra", desk_models)
        tasks.append("facts-extra")
    spec = {"prompts": [], "params": {"max_tokens": 4}}
    for t in tasks:
        spec["prompts"].extend(read(folder, t + ".request")["prompts"])
    (folder / "extra.request.json").write_text(json.dumps(spec))
    (folder / "extra.keys.json").write_text(json.dumps(tasks))


def grade(folder):
    tasks = read(folder, "extra.keys")
    for judge in JUDGES:
        rows = read(folder, "extra." + judge)
        for task in tasks:
            n = len(read(folder, task + ".request")["prompts"])
            dest = folder / f"{task}.{judge}.json"
            if dest.exists() and read(folder, task + "." + judge) != rows[:n]:
                raise FileExistsError(dest)
            dest.write_text(json.dumps(rows[:n]))
            rows = rows[n:]
        if rows:
            raise ValueError("Extra answers")
    for task in tasks:
        if task == "facts-extra":
            quiz(folder, task, JUDGES)
        else:
            score(folder, "public", task.removeprefix("public-"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    path = Path(sys.argv[1])
    if sys.argv[2] == "grade":
        grade(path)
    elif sys.argv[2] == "judge":
        if any((path / f"extra.{judge}.json").exists() for judge in JUDGES):
            raise FileExistsError("Judging started")
        prepare(path, sys.argv[3:])
        remote("engine", "main", "--folder", path, "--name", "extra", "--model", ",".join(JUDGES))
        grade(path)
    elif sys.argv[2] == "project":
        for v in sys.argv[3:]:
            project(path, v)
    else:
        raise ValueError(sys.argv[2])
