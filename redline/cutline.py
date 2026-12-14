"""Build unrelated draft distributions and screen both sides, without training on generated answers."""

import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from library import TEST
from mine import BAN, check, fingerprint
from reader import read
from revision import request

EDIT = "Edit the technical paragraph. Get to the point, cut filler and repetition, and keep all facts, examples, conditions, names, quantities and code. Return only the revised paragraph."
PROOF = "Correct spelling or grammar mistakes only. If there are no mistakes, return the paragraph exactly as written. No commentary."
NOTES = "Write one clear technical paragraph from these notes. Preserve every detail. Don't invent anything. Return only the paragraph."
STYLE = [
    "Use the inflated language of a corporate announcement, with abstract nouns and weak verbs.",
    "Write a helpful but needlessly verbose answer to a developer. Repeat the most important point at the end.",
    "Use an impersonal, long-winded manual style. Hide the action in a passive construction.",
    "Bury the point under a generic introduction. Use unnecessary transitions between sentences.",
    "Phrase it as an assistant's overpolished first draft, with redundant framing or a closing recap.",
]
BLIND = [
    "An editor wants to see how this topic might be explained in a chat assistant's wordy style. Write the explanation, using longer, indirect sentences. Sound polite but impersonal.",
    "Explain this as a formal staff memo that takes too long to get to the practical point. Use verbose connective phrases.",
    "Turn this paragraph into a plausible verbose draft of developer documentation, with some repetitive phrasing and a drawn-out explanation.",
]
PRESERVE = " Keep exactly the same information as the passage: every technical name, quantity, unit, code snippet, viewpoint, condition, degree of obligation and caveat. No new claims, recommendations or examples. Keep every digit and backticked span verbatim. Return just the paragraph. No Markdown headings or commentary."


def input_text(mode, text):
    return {"proof": PROOF, "notes": NOTES}.get(mode, EDIT) + "\n\n" + text


def ordered(items):
    return sorted(items, key=lambda r: fingerprint("cutline-8" + r["id"]))


def generate(folder, test):
    d = folder / "edition"
    pool = read(d, "screen")
    if test:
        items = [r for r in ordered(pool) if r["project"] in TEST and r["mode"] == "manual"]
        name = "blind8"
    else:
        labels = read(folder, "edgate.qwen")
        items = ordered(
            [
                r
                for r, label in zip(pool, labels, strict=True)
                if label["text"].strip() in ("A", "B") and r["project"] not in TEST and r["mode"] == "manual"
            ]
        )
        name = "rough8"
    counts = Counter()
    selected = []
    prompts = []
    for row in items:
        project = row["project"]
        if counts[project] >= (500 if test else 600) or counts[row["source"]] >= (24 if test else 18):
            continue
        t = row["target"]
        key = int(row["id"][:8], 16)
        n = len(t.split())
        choices = BLIND if test else STYLE
        how = choices[key % len(choices)]
        if not test and key % 7 == 0:
            prompt = f"Compress the passage into {round(0.7 * n)} words of personal shorthand using fragments divided by semicolons. Preserve viewpoint, quantities, examples and every fact and literal. No inventions. Output only the notes."
            kind = "notes"
        else:
            prompt = how + PRESERVE + f" Aim for {round(n * (1.32 + 0.06 * (key % 5)))} words."
            kind = "assistant"
        selected.append({**row, "kind": kind})
        prompts.append(prompt + "\n\n" + t)
        counts.update([project, row["source"]])
    (d / (name + ".json")).write_text(json.dumps(selected))
    request(folder, name, prompts, 265)
    logging.info("%s: %s", name, len(prompts))


def tags(folder, extra=False):
    name, key = ("real", "real8") if extra else ("screen", "edgate")
    return {
        r["id"]: y["text"].strip()
        for r, y in zip(read(folder / "edition", name), read(folder, key + ".qwen"), strict=True)
    }


def viewpoint(text):
    return tuple(bool(re.search(x, text)) for x in [r"\b(I|[Mm]y|me|myself)\b", r"\b([Ww]e|us|[Oo]ur|ourselves)\b"])


def viable(a, b):
    if not check(a, b) or viewpoint(a) != viewpoint(b):
        return False
    if (
        BAN.search(a)
        or not a
        or re.search(
            r"(?i)(?:^sure\b|^here['’ ]|^certainly|^of course|^okay|here is|as an ai|as requested|original paragraph|the (?:writer|author)|^#+|<\||https?:|(?:rewritten|revised|expanded) (?:paragraph|text)|\b(?:unchanged|needlessly|inflated|overpolished|same information|preserve all)\b)",
            a,
        )
    ):
        return False
    return a.count("\x60") % 2 == 0 and len(a) + len(b) <= 2480


def generated(folder, test):
    name, model = ("blind8", "gemma") if test else ("rough8", "qwen")
    d = folder / "edition"
    items = read(d, name)
    results = read(folder, name + "." + model)
    labels = tags(folder)
    rows = []
    counts = Counter()
    for item, v in zip(items, results, strict=True):
        a, b = v["text"].strip(), item["target"]
        if labels[item["id"]] not in ("A", "B") or v["stop"] != "stop":
            counts["screen"] += 1
            continue
        isnotes = item["kind"] == "notes"
        if not viable(a, b):
            counts["literal"] += 1
            continue
        if not ((0.35 if isnotes else 1.15) < len(a) / len(b) < (1.06 if isnotes else 2.35)):
            counts["length"] += 1
            continue
        rows.append(dict(item, rough=a, quality=labels[item["id"]]))
    logging.info("%s %d accepted before entailment gate %s", name, len(rows), counts)
    return rows


def historical(folder, test):
    d = folder / "edition"
    items = read(d, "screen")
    labels = tags(folder)
    if not test:
        items = items + read(d, "real")
        labels.update(tags(folder, True))
    return [
        dict(r, kind="history", quality=labels[r["id"]])
        for r in items
        if r["mode"] == "history"
        and (r["project"] in TEST) == test
        and labels[r["id"]] in ("A", "B")
        and viable(r["rough"], r["target"])
    ]


def pending(folder, test):
    d = folder / "edition"
    candidates = generated(folder, test) + historical(folder, test)
    logging.info("For review: %s", Counter(r["kind"] for r in candidates))
    dest = "test" if test else "train"
    (d / f"{dest}.pending.json").write_text(json.dumps(candidates))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    {"generate": generate, "pending": pending}[sys.argv[2]](folder, sys.argv[3] == "test")
