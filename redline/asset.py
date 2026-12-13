"""ASSET, Alva-Manchego et al. (ACL 2020), CC BY-NC 4.0. Evaluation only."""

import json
import logging
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from audit import spans
from reader import BASES, read

PIN = "9d659040d0d8942dbc4cd65cf357563b43fd9ab4"
URL = f"https://raw.githubusercontent.com/facebookresearch/asset/{PIN}/dataset/asset.test."
TASK = """Rewrite this for someone who finds complicated English hard to read. Use familiar words and simple sentences. Split long sentences where it helps. Keep the meaning. Return only the rewritten text.

"""


def prepare(folder):
    docs = []
    for suffix in ["orig", *[f"simp.{i}" for i in range(10)]]:
        with urllib.request.urlopen(URL + suffix, timeout=20) as stream:
            lines = stream.read().decode().splitlines()
        if len(lines) != 359:
            raise ValueError(suffix)
        docs.append(lines)
    reserved = set()
    for doc in docs:
        for s in doc:
            reserved.update(spans(s))
    for name in ["clean", "round3"]:
        for line in (folder / name / "selected.jsonl").read_text().splitlines():
            for msg in json.loads(line)["messages"]:
                if spans(msg["content"]) & reserved:
                    raise ValueError("Overlap: " + name)
    (folder / "asset.sources.json").write_text(json.dumps(docs))
    task = {"prompts": [TASK + s for s in docs[0]], "params": {"max_tokens": 160}, "batch": 32}
    (folder / "asset.request.json").write_text(json.dumps(task))


def counts(original, answer, references):
    from sacrebleu.tokenizers.tokenizer_13a import Tokenizer13a  # noqa: PLC0415

    tokenize = Tokenizer13a()
    tokens = [tokenize(s.lower()).split() for s in [original, answer, *references]]
    for n in range(1, 5):
        source, output, *refs = [Counter(tuple(line[i : i + n]) for i in range(len(line) - n + 1)) for line in tokens]
        expected = sum(refs, Counter())
        add = output.keys() - source.keys()
        want = expected.keys() - source.keys()
        yield len(add & want), len(add), len(want)
        s, o = [Counter({k: v * len(refs) for k, v in counter.items()}) for counter in [source, output]]
        for actual, target in [(s & o, s & expected), (s - o, s - expected)]:
            yield (actual & target).total(), actual.total(), target.total()


def grade(folder, names):
    import numpy as np  # noqa: PLC0415

    source, *refs = read(folder, "asset.sources")
    rows = {}
    result = {}
    complete = np.ones(len(source), dtype=bool)
    for name in ["copy", *BASES, *names]:
        items = read(folder, "asset." + name) if name != "copy" else [{"text": s, "stop": "stop"} for s in source]
        complete &= np.array([x["stop"] == "stop" and bool(x["text"]) for x in items])
        stats = [list(counts(s, x["text"], gold)) for s, x, *gold in zip(source, items, *refs, strict=True)]
        rows[name] = np.array(stats).reshape(len(items), 4, 3, 3)
        result[name] = {
            "copies": sum(x["text"] == s for s, x in zip(source, items, strict=True)),
            "incomplete": sum(x["stop"] != "stop" or not x["text"] for x in items),
        }
    rng = np.random.default_rng(31415)
    weights = rng.multinomial(len(source), [1 / len(source)] * len(source), size=5000)
    samples = {}
    for name, stats in rows.items():
        totals = np.vstack([stats.sum(0).reshape(1, -1), weights @ stats.reshape(len(source), -1)])
        correct, predicted, wanted = totals.reshape(-1, 4, 3, 3).transpose(3, 0, 1, 2)
        ops = (200 * correct / np.maximum(predicted + wanted, 1)).mean(axis=1)
        samples[name] = ops.mean(axis=1)
        if not complete.any():
            raise ValueError("No common completed sentences")
        c, y, t = stats[complete].sum(axis=0).transpose(2, 0, 1)
        result[name]["complete_n"] = int(complete.sum())
        result[name]["complete_only"] = float((200 * c / np.maximum(1, y + t)).mean())
        result[name].update(zip(["add", "keep", "delete"], ops[0].tolist(), strict=True))
        result[name]["sari"] = float(samples[name][0])
    for name in names:
        result[name]["delta95"] = {
            b: np.percentile(samples[name][1:] - samples[b][1:], [2.5, 97.5]).tolist() for b in BASES
        }
    path = folder / ("asset-" + "-".join(names) + ".report.json")
    path.write_text(json.dumps(result, indent=2))
    for key, scores in result.items():
        logging.info("%s %.3f %d %d", key, round(scores["sari"], 3), scores["copies"], scores["incomplete"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(folder)
    else:
        grade(folder, sys.argv[2:])
