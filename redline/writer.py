"""Batch generation using the same Inkling chat convention with or without a Halo checkpoint."""

import json
import logging
import sys
from pathlib import Path

import torch
from peft import PeftModel
from pilot import prepare
from transformers import AutoTokenizer, Inkling2LoopForConditionalGeneration


def draft(request, run, *, model_path=None, adapter=None):
    base = model_path or prepare()
    torch.manual_seed(request.get("seed", 42))
    tok = AutoTokenizer.from_pretrained(base, padding_side="left")
    tok.pad_token = "<|endoftext|>"
    model = (
        Inkling2LoopForConditionalGeneration.from_pretrained(base, dtype=torch.bfloat16, attn_implementation="eager")
        .to("cuda")
        .eval()
    )
    if adapter is not None:
        model = PeftModel.from_pretrained(model, adapter).eval()
    elif run != "base":
        candidates = (Path("/mnt/redline/runs") / run / "adapter").glob("checkpoint-*/adapter_model.safetensors")
        last = max(candidates, key=lambda p: int(p.parent.name.split("-")[-1]))
        model = PeftModel.from_pretrained(model, last.parent).eval()
    stop = [tok.convert_tokens_to_ids(k) for k in ("<|end_message|>", "<|content_model_end_sampling|>")]
    results = []
    size = request.get("batch", 16)
    for start in range(0, len(request["prompts"]), size):
        texts = []
        for prompt in request["prompts"][start : start + size]:
            text = tok.apply_chat_template(
                [{"role": "user", "content": prompt}], tokenize=False, reasoning_effort=request.get("effort", "none")
            )
            texts.append(text + "<|message_model|><|content_text|>")
        batch = tok(
            texts, return_tensors="pt", padding=True, add_special_tokens=False, return_token_type_ids=False
        ).to("cuda")
        with torch.inference_mode():
            out = model.generate(
                **batch,
                max_new_tokens=request["params"].get("max_tokens", 512),
                do_sample=False,
                pad_token_id=tok.pad_token_id,
                eos_token_id=stop,
            )
        for ids in out[:, batch.input_ids.shape[1] :].tolist():
            results.append(
                {
                    "text": tok.decode(ids, skip_special_tokens=True).strip(),
                    "stop": "stop" if set(ids).intersection(stop) else "length",
                }
            )
        logging.info("Completed %s samples", len(results))
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    rows = draft(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(rows, ensure_ascii=False))
