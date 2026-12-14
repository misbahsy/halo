"""A reproducible, single-GPU Halo SFT or SMPO run over historical targets."""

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


def train(source: Path, output: Path, method: str = "sft"):
    if output.exists():
        raise FileExistsError(output)
    subprocess.run(["nvidia-smi", "--query-gpu=name,memory.free", "--format=csv"], check=True)
    if torch.cuda.mem_get_info()[0] < 90 * 2**30:
        raise RuntimeError("The recipe targets at least 90 GiB of free GPU memory")
    logging.info("Host memory: %s", Path("/proc/meminfo").read_text().splitlines()[:3])
    model = prepare()
    tokenizer = AutoTokenizer.from_pretrained(model)
    config = yaml.safe_load(RECIPE.read_text())
    aligned = method in ("aligned", "cutline", "lineedit")
    cutline = method == "cutline"
    rows = []
    for line in source.read_text().splitlines():
        row = json.loads(line)
        messages = row["messages"]
        if row["snapshot"] >= "2022-11-01" or row["project"] == "denoland/manual":
            raise ValueError("Out of window or evaluation document")
        if method in ("lineedit", "cutline") and row["project"] in {
            "prometheus/docs",
            "pallets/click",
            "python/cpython",
        }:
            raise ValueError("Held-out project")
        if hashlib.sha256(messages[-1]["content"].encode()).hexdigest() != row["id"]:
            raise ValueError("Target changed")
        text = tokenizer.apply_chat_template(messages, tokenize=False, reasoning_effort="none" if aligned else None)
        if text.count(config["assistant_message_template"]) != 1 or len(tokenizer.encode(text)) > 1024:
            raise ValueError(f"Check training row {row['id']}")
        if method in ("smpo", "lineedit"):
            if method == "lineedit" and row["kind"] not in ("assistant", "clutter"):
                raise ValueError("Unexpected pair")
            if method == "smpo" and row["mode"] not in {"edit", "human-edit"}:
                continue
            rough = messages[0]["content"].split("\n\n", 1)[1]
            if rough == messages[1]["content"]:
                raise ValueError("Identical candidates")
            pair = {
                "prompt": messages[:1],
                "chosen": messages[1:],
                "rejected": [{"role": "assistant", "content": rough}],
            }
            if method == "lineedit":
                pair["effort"] = "none"
            rows.append(json.dumps(pair))
        else:
            item = {"messages": messages}
            if aligned:
                item["effort"] = "none"
            rows.append(json.dumps(item))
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
    if aligned:
        config.update(reasoning_effort_field="effort")
    if cutline:
        config.update(
            max_length=4096,
            per_device_train_batch_size=1,
            gradient_accumulation_steps=1,
            num_train_epochs=1,
            learning_rate=0.000065,
            warmup_steps=6,
        )
    script = "scripts/training/sft.py"
    if method in ("smpo", "lineedit"):
        script = "scripts/training/preference/smpo.py"
        for field in ("assistant_message_template", "conversation_field", "packing"):
            config.pop(field)
        config.update(
            max_length=1536,
            max_prompt_length=768,
            learning_rate=0.000045,
            num_train_epochs=1,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=2,
            chosen_sft_ratio=1.0,
            beta=0.35,
            initial_margin=0.0,
            target_margin=0.12,
            loss_type="smooth_lower_bound",
        )
    if method == "lineedit":
        config.update(
            per_device_train_batch_size=6,
            gradient_accumulation_steps=1,
            learning_rate=0.000032,
            warmup_steps=6,
            chosen_sft_ratio=0.6,
            beta=0.5,
        )
    config_path = output / "train.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False))
    logging.info("Data SHA256 %s, %s rows before split", hashlib.sha256(source.read_bytes()).hexdigest(), len(rows))
    subprocess.run([sys.executable, script, str(config_path.resolve())], cwd="/workspace", check=True)
    if not list((output / "adapter").rglob("adapter_model.safetensors")):
        raise RuntimeError("No adapter saved")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    train(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
