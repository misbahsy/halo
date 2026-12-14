"""Redline: evaluate a pinned checkpoint or edit one technical paragraph."""

import argparse
import hashlib
import json
import logging
import sys
from pathlib import Path

from guard8 import risk
from huggingface_hub import hf_hub_download, snapshot_download
from repeat8 import run

DATA = "misbahsy/redline-docs"
MODEL = "misbahsy/redline-inkling"
DATA_REVISION = "ec04160d99fff6a5c17ef531c035323748bd4dad"
MODEL_REVISION = "cbbda67fe325102a3fd7386dee991e921d57eedc"
WEIGHTS = "ea05c354850821380c8d43d68f72562815b41026be5e795d691434e51159d64e"


def checkpoint():
    for name in ("adapter_config.json", "adapter_model.safetensors"):
        path = Path(hf_hub_download(MODEL, name, revision=MODEL_REVISION, token=False)).parent
    if hashlib.sha256((path / "adapter_model.safetensors").read_bytes()).hexdigest() != WEIGHTS:
        raise ValueError("Incorrect adapter")
    return str(path)


def edit(args):
    from pilot import MODEL as BASE  # noqa: PLC0415
    from pilot import REVISION  # noqa: PLC0415
    from writer import draft  # noqa: PLC0415

    text = args.source.read_text()
    if not text.strip() or len(text.split()) > 250 or args.dest is None or args.dest.exists():
        raise ValueError("Pass one paragraph of 1–250 words and a new --dest filename.")
    instructions = {
        "edit": "Edit the technical paragraph. Get to the point, cut filler and repetition, and keep all facts, examples, conditions, names, quantities and code. Return only the revised paragraph.",
        "proof": "Correct spelling or grammar mistakes only. If there are no mistakes, return the paragraph exactly as written. No commentary.",
    }
    base = snapshot_download(BASE, revision=REVISION, ignore_patterns=["mtp.safetensors"], token=False)
    request = {"prompts": [instructions[args.mode] + "\n\n" + text], "params": {"max_tokens": 320}}
    output = draft(request, "base", model_path=base, adapter=args.adapter)[0]
    issue = risk(text, output)
    with args.dest.open("x") as f:
        f.write(text if issue else output["text"].rstrip() + "\n")
    logging.info("Withheld: %s" if issue else "Edited: %s", issue or args.dest)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--adapter", default="cut08", help="base, cut08 or a local PEFT directory")
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--save")
    cli.add_argument("--source", type=Path)
    cli.add_argument("--dest", type=Path)
    cli.add_argument("--mode", choices=["edit", "proof"], default="edit")
    args = cli.parse_args()
    if args.adapter == "cut08":
        args.adapter = checkpoint()
    if args.source:
        if args.adapter == "base":
            cli.error("Use cut08 or an adapter directory for editing")
        edit(args)
        return
    for name in ("edition/key.json", "cut8.request.json"):
        path = hf_hub_download(DATA, name, repo_type="dataset", revision=DATA_REVISION, token=False)
    args.data = str(Path(path).parent)
    sys.stdout.write(json.dumps(run(args), indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
