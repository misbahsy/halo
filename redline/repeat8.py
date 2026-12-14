"""Run the matched evaluation in the unmodified Halo image, or rescore saved predictions."""

import argparse
import hashlib
import json
import logging
import random
import sys
from pathlib import Path

from portable8 import grade
from reader import read

KEY = "1c44b2f4a55e90ea9811021e8e2d542476c9b20d8f66d9c6704a4be2494736cc"
PROMPTS = "13d1c486b86713bf3e844a23de7e37042ede105d2540b79e7c885d86d3aa9b8a"
SEEDS = (42, 43, 44)


def load_inputs(folder):
    for file, digest in [(folder / "edition" / "key.json", KEY), (folder / "cut8.request.json", PROMPTS)]:
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(file)
    return read(folder / "edition", "key"), read(folder, "cut8.request")


def shuffled(spec, seed):
    # Preserve the preregistered ordering on the first run. The other two
    # change the batch neighbors and left padding, not the decoding strategy.
    order = list(range(len(spec["prompts"])))
    if seed != 42:
        random.Random(seed).shuffle(order)
    prepared = dict(spec, seed=seed, prompts=[spec["prompts"][i] for i in order])
    return order, prepared


def restore(order, answers):
    return [a for _, a in sorted(zip(order, answers, strict=True))]


def run(args):
    from huggingface_hub import snapshot_download  # noqa: PLC0415
    from pilot import MODEL, REVISION  # noqa: PLC0415
    from writer import draft  # noqa: PLC0415

    data = Path(args.data)
    if not data.is_dir():
        data = Path(
            snapshot_download(args.data, repo_type="dataset", allow_patterns=["edition/key.json", "cut8.request.json"])
        )
    key, spec = load_inputs(data)
    order, request = shuffled(spec, args.seed)
    model = snapshot_download(MODEL, revision=REVISION, ignore_patterns=["mtp.safetensors"])
    adapter = None if args.adapter == "base" else args.adapter
    answers = restore(order, draft(request, "base", model_path=model, adapter=adapter))
    if args.save:
        with Path(args.save).open("x") as f:
            json.dump(answers, f)
    return grade(key, answers)


def pool(folder):
    from split8 import freeze  # noqa: PLC0415

    _, spec = load_inputs(folder)
    for seed in SEEDS:
        _, request = shuffled(spec, seed)
        freeze(folder / f"rep{seed}.request.json", json.dumps(request))


def aggregate(folder):
    key, spec = load_inputs(folder)
    table = {}
    for seed in SEEDS:
        order, _ = shuffled(spec, seed)
        for name in ("base", "cut08"):
            answers = restore(order, read(folder, f"rep{seed}.{name}"))
            table.setdefault(name, {})[seed] = grade(key, answers)
    return table


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--adapter", default="base")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--save")
    p.add_argument("--action", choices=["eval", "pool", "aggregate"], default="eval")
    args = p.parse_args()
    if args.action == "pool":
        pool(Path(args.data))
    else:
        sys.stdout.write(
            json.dumps(aggregate(Path(args.data)) if args.action == "aggregate" else run(args), indent=2) + "\n"
        )
