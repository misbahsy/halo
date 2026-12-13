"""Off-the-shelf inference for material preparation and comparisons. Training uses Halo."""

import json
import re
from pathlib import Path

import modal

app = modal.App("redline-readers")
cache = modal.Volume.from_name("halo-redline-cache", version=2)
image = modal.Image.debian_slim(python_version="3.12").uv_pip_install("vllm==0.35.0")
MODELS = {
    "small": ("Qwen/Qwen3-4B-Instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554"),
    "review": ("Qwen/Qwen3-14B", "40c069824f4251a91eefaf281ebe4c544efd3e18"),
    "mistral": ("mistralai/Mistral-Small-3.2-24B-Instruct-2506", "95a6d26c4bfb886c58daf9d3f7332c857cb27b43"),
    "cadence": ("abhisheke203/cadence-9b", "ae26f5b376361174b9a7d4cf7594e99c660a0f85"),
    "nemo": ("nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16", "a9904d24bcc1d289a1950fa9d2b978c47cf903b9"),
    "qwen": ("Qwen/Qwen3-30B-A3B-Instruct-2507", "0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe"),
    "gemma": ("google/gemma-4-26B-A4B-it", "4d7ae4984b7db7de8f8457170b3f1a419ee76d52"),
}


@app.function(
    image=image.env(
        {
            "HF_HOME": "/mnt/redline/hf",
            "VLLM_WORKER_MULTIPROC_METHOD": "spawn",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "VLLM_NO_USAGE_STATS": "1",
        }
    ),
    gpu="H200",
    cpu=10,
    memory=98304,
    timeout=1500,
    retries=0,
    volumes={"/mnt/redline": cache},
    max_containers=5,
)
def infer(model: str, prompts: list[str], params: dict):
    from vllm import LLM, SamplingParams  # noqa: PLC0415 -- GPU image only

    name, rev = MODELS[model]
    engine = LLM(
        model=name,
        revision=rev,
        max_model_len=8192,
        enforce_eager=True,
        max_num_seqs=96,
        gpu_memory_utilization=0.89,
        generation_config="vllm",
        seed=42,
    )
    cache.commit()
    tok = engine.get_tokenizer()
    texts = [
        tok.apply_chat_template(
            [{"role": "user", "content": p}], add_generation_prompt=True, tokenize=False, enable_thinking=False
        )
        for p in prompts
    ]
    answers = engine.generate(texts, SamplingParams(**params))
    return [{"text": a.outputs[0].text.strip(), "stop": a.outputs[0].finish_reason} for a in answers]


def start(folder, name, model):
    path = Path(folder)
    if model not in MODELS or not re.fullmatch("[a-z0-9_-]+", name):
        raise ValueError(name)
    spec = json.loads((path / f"{name}.request.json").read_text())
    dest = path / f"{name}.{model}.json"
    if dest.exists():
        raise FileExistsError(dest)
    opts = {"max_tokens": 512, "temperature": 0.0, "seed": 42}
    if model == "cadence":
        opts.update(temperature=0.9, min_p=0.05, repetition_penalty=1.02, stop_token_ids=[248046, 248044])
    if model == "nemo":
        opts.update(temperature=1.0, top_p=0.95)
    opts.update(spec["params"])
    job = infer.spawn(model, spec["prompts"], opts)
    return job, dest, len(spec["prompts"])


@app.local_entrypoint()
def main(folder: str, name: str, model: str):
    tasks = [start(folder, n, m) for n in name.split(",") for m in model.split(",")]
    collect(tasks)


def collect(tasks):
    failures = []
    for job, dest, size in tasks:
        try:
            answers = job.get()
            if len(answers) != size:
                raise ValueError("Dropped prompts")
            dest.write_text(json.dumps(answers, ensure_ascii=False))
        except Exception as exc:
            failures.append(exc)
    if failures:
        raise ExceptionGroup("Unfinished generation jobs", failures)


@app.local_entrypoint()
def batch(folder: str, pairs: str):
    collect([start(folder, *pair.split(":")) for pair in pairs.split(",")])
