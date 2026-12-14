"""Assemble a private reproducibility bundle. No network writes."""

import hashlib
import json
import logging
import shutil
import sys
from pathlib import Path

from audit8 import verify
from pairs import read_rows
from release import MODEL, REVISION
from repeat8 import load_inputs
from split8 import freeze


def prepare_data(folder):
    report = verify(folder)
    load_inputs(folder)
    data = folder / "kit" / "data"
    if not (data / "SOURCES.md").is_file():
        raise ValueError("Run notices8.py")
    (data / "edition").mkdir(exist_ok=True)
    for name in ("edition/selected.jsonl", "edition/key.json", "cut8.request.json"):
        freeze(data / name, (folder / name).read_text())
    freeze(data / "manifest.json", json.dumps(report, indent=2) + "\n")
    rows = read_rows(data / "edition" / "selected.jsonl")
    rendered = "".join(json.dumps({"messages": r["messages"], "effort": "none"}) + "\n" for r in rows)
    freeze(data / "train.jsonl", rendered)
    card = """---
pretty_name: Redline Cutline — archived technical editing
language: en
license: other
task_categories:
- text-generation
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
---

# Redline Cutline

For the White Circle Halo Competition, ft-inkling. Private research build by @misbahsy. English, paragraph-level editing. Follow [source attribution and licenses](SOURCES.md); the collection has no single blanket license.

The default split is exactly the 1,641 conversations passed to Halo before its 4% development split. The assistant side is normalized, archived documentation dated before 2022-11-01 UTC. Dates are a heuristic, not proof of authorship. Only the draft or notes may be synthesized. This does not rule out public pretraining overlap.

- 868 Qwen-expanded drafts, 74 Qwen note sets, 310 actual Git revisions, 175 scripted filler insertions, 214 clean controls. For source metadata, see edition/selected.jsonl in the same order.
- Held out: 150 Gemma-expanded drafts, 30 historical edits, 60 controlled insertions and 60 clean paragraphs. Prompts: cut8.request.json. Sources and references: edition/key.json. Never train on these files.
- Prepared with Qwen/Qwen3-30B-A3B-Instruct-2507, google/gemma-4-26B-A4B-it and MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli. Model screening is fallible. Reference answers are one possible edit. Historic examples can describe obsolete software.
- The code in redline/ records the extraction, split, deduplication and grading rules. File hashes and project counts are in manifest.json. Read the metadata and license of each upstream work before reuse.
"""
    (data / "README.md").write_text(card)


def prepare_adapter(folder):
    dest = folder / "kit" / "model"
    dest.mkdir(exist_ok=True)
    src = folder / "cut08"
    for f in ("adapter_model.safetensors", "adapter_config.json", "SHA256SUMS"):
        shutil.copyfile(src / f, dest / f)
    digest = hashlib.sha256((dest / "adapter_model.safetensors").read_bytes()).hexdigest()
    if digest != (dest / "SHA256SUMS").read_text().split()[0]:
        raise ValueError("Hash mismatch")
    card = f"""---
base_model: {MODEL}
library_name: peft
language: en
pipeline_tag: text-generation
tags:
- lora
- technical-writing
---

# Redline Cutline · cut08

For the White Circle Halo Competition, ft-inkling. Private research build by @misbahsy.

This rank-16 LoRA adapter needs {MODEL} at revision {REVISION}. It updates 7,716,864 attention parameters; it is not a standalone model. Trained with Halo on a single H200 in bfloat16, one epoch, seed 42, learning rate 0.000065, maximum packed length 4096. Use the base model's tokenizer with reasoning effort none. Use the templates in redline/cutline.py for rewriting, proofreading or drafting from notes.

Dataset: misbahsy/redline-cutline. Intended for reviewing English developer documentation. Review rewrites before use: even an edit with identical numbers can change a condition or actor. Training references reflect historical projects. No claim of human authorship, human preference, search visibility or detector performance.

SHA256 of adapter_model.safetensors: {digest}.
"""
    (dest / "README.md").write_text(card)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    {"data": prepare_data, "model": prepare_adapter}[sys.argv[2]](Path(sys.argv[1]))
