"""Chain private Modal runs and scoring on the coordinator, without publishing."""

import argparse
import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

from check_revision import verify
from desk import main as desk
from panel import build
from questions import create
from questions import score as comprehension
from reader import BASES, JUDGES, match, score
from recovery import report

HERE = Path(__file__).parent.resolve()


def remote(module, entry, *args):
    uvx = shutil.which("uvx") or str(Path.home() / ".local/bin/uvx")
    subprocess.run(
        [uvx, "--python", "3.12", "modal", "run", f"{HERE}/{module}.py::{entry}", *map(str, args)], check=True
    )


def experiment(folder, run, method, phase, training):
    folder = folder.resolve()
    verify(folder, training)
    if phase == "train":
        remote("launch", "train", "--folder", folder / training, "--name", run, "--method", method)
    if phase in ("train", "generate"):
        remote("launch", "write", "--folder", folder, "--name", "public,desk,social", "--run", run)
    tags = ["public-" + run, "social-" + run, "quiz-" + run]
    if phase != "score":
        for task in ("public", "social"):
            match(folder, task, run)
        create(folder, tags[-1], [run])
        build(folder, run)
        desk(folder, [*BASES, run], f"desk-{run}.report.json")
        report(folder, [run], f"recovery-{run}.json")
        remote("engine", "main", "--folder", folder, "--name", ",".join(tags), "--model", ",".join(JUDGES))
    for task in ("public", "social"):
        score(folder, task, run)
    comprehension(folder, tags[-1], JUDGES)
    summary = {tag: json.loads((folder / f"{tag}.report.json").read_text()) for tag in tags}
    summary["desk"] = json.loads((folder / f"desk-{run}.report.json").read_text())[run]
    (folder / f"{run}.results.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("run")
    parser.add_argument("method", choices=("sft", "smpo"))
    parser.add_argument("--phase", choices=("train", "generate", "judge", "score"), default="train")
    parser.add_argument("--training", choices=("round3", "clean"), default="round3")
    args = parser.parse_args()
    if not args.run.isalnum():
        sys.exit("Use an alphanumeric run name")
    experiment(args.folder, args.run, args.method, args.phase, args.training)
