"""Check Halo's Inkling chat masking and run two LoRA steps. No publishing."""

import logging
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import torch
import yaml
from fixtures import conversations, write_fixtures
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

MODEL = "thinkingmachines/Inkling-2-Mini"
REVISION = "5703cc202c340ac1bfcaa761345d5fd4cfc1d21c"
RECIPE = Path("/workspace/examples/sft/inkling2/inkling2-mini-1gpu-lora.yaml")
CACHE = Path("/mnt/redline")


def prepare() -> str:
    free = shutil.disk_usage(CACHE).free
    logging.info("Cache capacity: %s GiB free", free // 2**30)
    if free < 45 * 2**30:
        raise RuntimeError("Not enough storage for Inkling")
    model = snapshot_download(MODEL, revision=REVISION, ignore_patterns=["mtp.safetensors"])
    tokenizer = AutoTokenizer.from_pretrained(model)
    marker = yaml.safe_load(RECIPE.read_text())["assistant_message_template"]
    lengths = []
    for row in conversations():
        messages = row["messages"]
        text = tokenizer.apply_chat_template(messages, tokenize=False)
        if text.count(marker) != 1 or messages[-1]["content"] not in text.split(marker)[1]:
            raise ValueError("Assistant content missing or ambiguous")
        lengths.append(len(tokenizer.encode(text, add_special_tokens=False)))
    logging.info("Validated %s rows; longest: %s tokens", len(lengths), max(lengths))
    if max(lengths) > 1024:
        raise ValueError("Row would be dropped by Halo")
    return model


def smoke() -> None:
    subprocess.run(["nvidia-smi", "--query-gpu=name,memory.free", "--format=csv"], check=True)
    if torch.cuda.mem_get_info()[0] < 90 * 2**30:
        raise RuntimeError("Insufficient free GPU memory for smoke run")
    logging.info("Host memory: %s", Path("/proc/meminfo").read_text().splitlines()[:3])
    model = prepare()
    with tempfile.TemporaryDirectory(dir=CACHE) as folder:
        work = Path(folder)
        rows = work / "train.jsonl"
        write_fixtures(rows)
        config = yaml.safe_load(RECIPE.read_text())
        config.update(
            model_name_or_path=model,
            dataset=[str(rows)],
            test_size=0.125,
            max_length=1024,
            packing=False,
            gradient_accumulation_steps=2,
            dataset_num_proc=1,
            max_steps=2,
            warmup_steps=0,
            report_to="none",
            eval_strategy="no",
            save_strategy="no",
            seed=42,
            output_dir=str(work / "out"),
        )
        path = work / "pilot.yaml"
        path.write_text(yaml.safe_dump(config, sort_keys=False))
        subprocess.run([sys.executable, "scripts/training/sft.py", str(path)], cwd="/workspace", check=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif sys.argv[1:] == ["smoke"]:
        smoke()
    else:
        raise SystemExit("Expected prepare or smoke")
