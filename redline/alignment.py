"""Use a separate natural-language inference model to screen the two directions of an edit."""

import json
import logging
import re
from pathlib import Path

import modal

app = modal.App("redline-support")
image = modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0").entrypoint([])
MODEL = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
REV = "b3546ea6b0346eb6f8d5d68b13c7dc6d0376b3d7"


@app.function(image=image, gpu="H100", memory=24576, timeout=600, retries=0)
def predict(pairs):
    import torch  # noqa: PLC0415
    from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: PLC0415

    tok = AutoTokenizer.from_pretrained(MODEL, revision=REV)
    model = (
        AutoModelForSequenceClassification.from_pretrained(MODEL, revision=REV, use_safetensors=True).eval().to("cuda")
    )
    if model.config.id2label[0].lower() != "entailment":
        raise ValueError(model.config.id2label)
    values = []
    with torch.inference_mode():
        for i in range(0, len(pairs), 24):
            a, b = zip(*pairs[i : i + 24], strict=True)
            batch = tok(list(a), list(b), padding=True, truncation=False, return_tensors="pt")
            valid = batch.attention_mask.sum(dim=1) <= 512
            data = {k: v[:, :512].to("cuda") for k, v in batch.items()}
            probs = model(**data).logits.float().softmax(-1)[:, 0].cpu()
            values.extend((probs * valid).tolist())
    return values


@app.local_entrypoint()
def main(folder: str):
    root = Path(folder)
    candidates = json.loads((root / "combined.json").read_text())
    approved = set(json.loads((root / "sieve.ids.json").read_text()))
    pairs = []
    records = []
    for row in candidates:
        if row["id"] not in approved:
            continue
        a = row["rough"]
        b = row["target"]
        if re.search(
            r"(?i)\b(?:personal (?:perspective|observations?|experience)|original (?:meaning|text|message)|(?:details|conditions|perspective|meaning|facts|code|numbers|names|information).{0,60}(?:remain unchanged|preserved|retained|maintained|intact)|this (?:response|paraphrase|rewrite)|no new advice|as requested|word count|the (?:author|writer) states)",
            a,
        ):
            continue
        choices = [a]
        # Permit deleting one unsupported synthetic coda only; never alter the dated target.
        if row["project"] != "IteraTeR":
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", a)
            if len(sentences) > 2:
                shorter = a[: a.rfind(sentences[-1])].strip()
                if len(shorter) > 1.05 * len(b):
                    choices.append(shorter)
        for rough in choices:
            pairs.extend([(rough, b), (b, rough)])
            records.append({"id": row["id"], "rough": rough, "trim": rough != a})
    scores = predict.remote(pairs)
    for record, forward, reverse in zip(records, scores[::2], scores[1::2], strict=True):
        record.update(forward=forward, reverse=reverse)
    logging.info("Scored %d pairs", len(records))
    (root / "alignment.json").write_text(json.dumps(records))


def claims(s):
    return [c for c in re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", s.strip()) if len(c.split()) >= 4]


@app.local_entrypoint()
def inspect_edits(folder: str):
    """Flag uncertain claims for review. Do not remove or modify the candidate response."""
    path = Path(folder)
    items = json.loads((path / "prose-test.json").read_text())["items"]
    names = ["base", "choice03", "againchoice03", "againnews07", "basestop-slop", "baseno-ai-slop", "cadence", "nemo"]
    pairs = []
    keys = []
    result = {}
    for name in names:
        data = json.loads((path / f"public.{name}.json").read_text())
        result[name] = []
        for i, (item, out) in enumerate(zip(items, data, strict=True)):
            a, b = item["draft"], out["text"]
            result[name].append({"revision": [], "source": []})
            for role, premise, hyp in [("revision", a, b), ("source", b, a)]:
                for claim in claims(hyp):
                    pairs.append((premise, claim))
                    keys.append((name, i, role, claim))
    scores = predict.remote(pairs)
    for (name, i, role, claim), score in zip(keys, scores, strict=True):
        result[name][i][role].append({"text": claim, "support": score})
    (path / "claim-audit.json").write_text(json.dumps(result))


@app.local_entrypoint()
def edition(folder: str, split: str):
    path = Path(folder) / "edition"
    source = json.loads((path / f"{split}.pending.json").read_text())
    pairs = []
    for r in source:
        a, b = r["rough"], r["target"]
        pairs.extend([(a, b), (b, a)])
    if not pairs:
        raise ValueError("No candidates")
    values = predict.remote(pairs)
    for item, left, right in zip(source, values[::2], values[1::2], strict=True):
        item.update(forward=left, backward=right)
    (path / f"{split}.checked.json").write_text(json.dumps(source))
