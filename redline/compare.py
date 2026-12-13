"""Generate matched, single-draft samples for review, not an aggregate quality score."""

import json
import sys
from pathlib import Path

import torch
from peft import PeftModel
from pilot import prepare
from transformers import AutoTokenizer, Inkling2LoopForConditionalGeneration

CASES = [
    ("edit", "3657db30", "Edit this documentation. Keep the facts and exact flags. Return one paragraph."),
    (
        "edit",
        "feaba1cd",
        "Rewrite for a developer new to Deno. Return one paragraph. Keep the option name and default.",
    ),
    ("edit", "5e4a3952", "Make this manual entry clearer. Keep each detail. Return only the edited paragraph."),
    (
        "draft",
        "cli",
        "Write one paragraph for developers from these notes: Pine CLI; pine export writes CSV to stdout; --out PATH chooses a file; existing files are preserved unless --replace is set. No additional features.",
    ),
    (
        "draft",
        "mail",
        "Draft a short email to project contributors. Friday demo moved to Monday at 10 am PT. Same meeting link. People who can't attend can comment in the issue by noon Monday. No invented details.",
    ),
    (
        "keep",
        "clean",
        "Edit this if it needs work. Return just the text.\n\nThe ferry leaves at noon. Buy your ticket before you board.",
    ),
]


def compare(holdout, adapter):
    source = {r["id"][:8]: r["target"] for r in holdout}
    model_path = prepare()
    tokenizer = AutoTokenizer.from_pretrained(model_path, padding_side="left")
    tokenizer.pad_token = "<|endoftext|>"
    model = (
        Inkling2LoopForConditionalGeneration.from_pretrained(
            model_path, dtype=torch.bfloat16, attn_implementation="eager"
        )
        .to("cuda")
        .eval()
    )
    records = []
    prompts = []
    for mode, key, instruction in CASES:
        prompt = instruction + ("\n\n" + source[key] if mode == "edit" else "")
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(messages, tokenize=False, reasoning_effort="none")
        prompts.append(text + "<|message_model|><|content_text|>")
        records.append({"case": key, "mode": mode, "prompt": prompt})
    batch = tokenizer(
        prompts, return_tensors="pt", padding=True, add_special_tokens=False, return_token_type_ids=False
    ).to("cuda")
    width = batch.input_ids.shape[1]
    for name in ["base", "redline"]:
        if name == "redline":
            model = PeftModel.from_pretrained(model, adapter).eval()
        with torch.inference_mode():
            outputs = model.generate(
                **batch,
                max_new_tokens=160,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
                eos_token_id=[
                    tokenizer.convert_tokens_to_ids(k) for k in ("<|end_message|>", "<|content_model_end_sampling|>")
                ],
            )
        for row, result in zip(
            records, tokenizer.batch_decode(outputs[:, width:], skip_special_tokens=True), strict=True
        ):
            row[name] = result.strip()
    return records


if __name__ == "__main__":
    candidates = list(Path(sys.argv[1]).rglob("adapter_model.safetensors"))
    checkpoints = [p for p in candidates if p.parent.name.startswith("checkpoint-")]
    final = max(checkpoints, key=lambda p: int(p.parent.name.split("-")[-1])) if checkpoints else candidates[0]
    samples = compare(json.loads(Path(sys.argv[2]).read_text()), final.parent)
    Path(sys.argv[3]).write_text(json.dumps(samples, indent=2, ensure_ascii=False))
