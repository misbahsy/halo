"""A reproducible, single-GPU Halo SFT run over historical targets."""

import hashlib
import json
import logging
import subprocess
import sys
from pathlib import Path

import torch
import yaml
from pilot import RECIPE, prepare
from transformers import AutoTokenizer


def train(source: Path, output: Path):
    if output.exists():
        raise FileExistsError(output)
    subprocess.run(["nvidia-smi", "--query-gpu=name,memory.free", "--format=csv"], check=True)
    if torch.cuda.mem_get_info()[0] < 90 * 2**30:
        raise RuntimeError("The recipe targets at least 90 GiB of free GPU memory")
    logging.info("Host memory: %s", Path("/proc/meminfo").read_text().splitlines()[:3])
    model = prepare()
    tokenizer = AutoTokenizer.from_pretrained(model)
    config = yaml.safe_load(RECIPE.read_text())
    rows = []
    for line in source.read_text().splitlines():
        row = json.loads(line)
        messages = row["messages"]
        if row["snapshot"] >= "2022-11-01" or row["project"] == "denoland/manual":
            raise ValueError("Out of window or evaluation document")
        if hashlib.sha256(messages[-1]["content"].encode()).hexdigest() != row["id"]:
            raise ValueError("Target changed")
        text = tokenizer.apply_chat_template(messages, tokenize=False)
        if text.count(config["assistant_message_template"]) != 1 or len(tokenizer.encode(text)) > 1024:
            raise ValueError(f"Check training row {row['id']}")
        rows.append(json.dumps({"messages": messages}))
    output.mkdir(parents=True)
    path = output / "train.jsonl"
    path.write_text("\n".join(rows) + "\n")
    config.update(
        model_name_or_path=model,
        dataset=[str(path.resolve())],
        dataset_num_proc=2,
        test_size=0.04,
        packing=True,
        max_length=1024,
        gradient_accumulation_steps=1 if len(rows) <= 48 else 4,
        num_train_epochs=2.0,
        learning_rate=0.00008,
        warmup_steps=3,
        seed=42,
        report_to="none",
        eval_strategy="epoch",
        save_strategy="epoch",
        save_only_model=True,
        output_dir=str((output / "adapter").resolve()),
    )
    config_path = output / "train.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False))
    logging.info("Data SHA256 %s, %s rows before split", hashlib.sha256(source.read_bytes()).hexdigest(), len(rows))
    subprocess.run(
        [sys.executable, "scripts/training/sft.py", str(config_path.resolve())], cwd="/workspace", check=True
    )
    if not list((output / "adapter").rglob("adapter_model.safetensors")):
        raise RuntimeError("No adapter saved")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    train(Path(sys.argv[1]), Path(sys.argv[2]))
