"""Join inputs to immutable reference text and reject weak or contaminated pairs."""

import argparse
import json
import logging
import re
from collections import Counter, defaultdict
from pathlib import Path

from corpus import fingerprint

PREFIX = {
    "edit": "Edit the draft into one clear paragraph. Keep the facts, qualifications, and voice. Return the paragraph only.",
    "draft": "Write a clear standalone paragraph from the notes. Use the facts supplied. Return only the paragraph.",
    "keep": "Proofread this paragraph. If it reads well, leave it unchanged. Return only the paragraph.",
}


# Exclude fragments, time-bound anecdotes and ambiguous claims seen in the sample audit.
EXCLUDE = {
    "01963e7ae242db3d",
    "02808504df2eb627",
    "02c8a2375304709b",
    "03795773439a8a95",
    "04d4d9e92682b981",
    "050638a5f1808f24",
    "069065092d96cea6",
    "0717f5fe9e7631d1",
    "0944edc994f629f8",
    "0b439041a545950e",
    "0cb339b6f2401350",
    "0cfb6e78cddb654f",
    "0e05654806f6f448",
    "1231bb736023d45c",
    "1263d473e5ba42c7",
    "13892ce1c93f7cb1",
    "1438db6d917dfb30",
    "1549b309e5435199",
    "176e15e36ccf62b4",
    "183da92f75e2baaa",
    "1990fc8f795b77ef",
    "1a552bf71ab87402",
    "1a585441cf62581c",
    "229cc75bae639c2a",
    "2731ed416426f87a",
    "29833ec7322c9f67",
    "2cb659c05f386e2c",
    "2f233275222b1b9a",
    "331d69e9d78f12d2",
    "33836441fe887d41",
    "356f34cc81293f55",
    "3b16145aa3512f70",
    "44f1aa038785b660",
    "463ecce2b32083ef",
    "4c05e02b64b20ba9",
    "52a834b804d96bc9",
    "5877e827f7667511",
    "5dc86f3f1fc61242",
    "6ce2f4f5199c8f43",
    "94bec6ea3f594d21",
    "bae65f2306bd0b8e",
    "f94825c35288d76a",

    "00ea15c31a63ea18",
    "0182938b4cac8a0c",
    "01d0c74083a30c35",
    "0246970b72dddb67",
    "025a95859c14915a",
    "02e1575103099763",
    "0376ae9a54469bb5",
    "04057d42cb414eee",
    "051cf18d95fb3d70",
    "05633bc4d9838018",
    "0577d63333e45b5f",
    "05b3f30203bc4ba8",
    "05d3275676f93a20",
    "05f608fb61a2646a",
    "0602571419f9db02",
    "071df18231803120",
    "073ba0818df04b62",
    "0775f0d0e361570e",
    "082268dfdae62f53",
    "08e9d5babcc13eb0",
    "0926b530c9f170a8",
    "0927aadf7dd3bfcf",
    "0936a41f652d5e85",
    "09b9663aab2cfc7c",
    "09bd1d2daf665989",
    "09bf077dc5a83d94",
    "09feaf1edcbc09f3",
    "0a0b210191545625",
    "0a4c448930ac4300",
    "0c344b2fd0e64de2",
    "0cd2ad5d9eb16bc0",
    "0d1d1b0bd5504d62",
    "0d2cea7e4e132b21",
    "0d7f38b671dfbdca",
    "0da2efb23f08d085",
    "0e16e443ab197152",
    "0edf353933651f66",
    "0ef5f6b5f53d329c",
    "0fbd2565d87dfa28",
    "10c27653e23877c8",
    "14586a8be98447d6",
    "1475f6ee55ae794b",
    "1599754ec2693348",
    "15a340ec3c1527a7",
    "16c5be65e121c602",
    "16d4b0ea7023b3a6",
    "17f6a4a353d18c95",
    "19f041f42fb233b2",
    "1c5b8cf1ac8cfc18",
    "1f791261c113f7ac",
    "2c45edee2f9575c8",
    "2cea915138209011",
    "2d7b8a13a92a1879",
    "300248671af02f8b",
    "302bc45ed49c6425",
    "328759cec4a9251e",
    "335a40b9c6fd47d9",
    "34db74fcd077ef99",
    "37ff259a291d2cbb",
    "3b2bf07df5dcb99c",
    "3ca44f5b18df9f90",
    "437624f383b02f95",
    "469e904ca38d1911",
    "49188bc7857fd30b",
    "4bbcee8a3fc42dc3",
    "4d6e71fe8289c5d4",
    "51b96855035fe669",
    "52b974c3d2d922f3",
    "55e005cdfc3f158a",
    "56a012c3961a9473",
    "59cf82fb37c0b133",
    "5ed505d30fac9c96",
    "6080da110cd8aeb0",
    "60fa8f5621e804fa",
    "650ee8e955a8c067",
    "6b2fb0a96b54952f",
    "6e58f13b2fa1a79e",
    "6fdf70fb122bb419",
    "70f80affe1a59460",
    "75e173aba3b62207",
    "81c946787c28a0d0",
    "99ba1ed930c375e0",
    "a2f8fcf1902150a6",
    "b624c6bda811ea5b",
    "db3705214fb532d1",
    "e79fa145f419e789",
    "f435c279015f77af",
}


# Keep the archived text intact. Only the user message gets the extra words.
LEADS = (
    "Before we dive in, let’s take a closer look at what’s going on here.",
    "There are a few important points worth highlighting in this context.",
    "The following paragraph provides a comprehensive overview of the topic.",
    "To put this into perspective, consider the following explanation.",
    "Here’s what you need to know to get started.",
    "Let’s walk through this step by step.",
    "At a high level, the key idea can be summarized as follows.",
    "For those who may be unfamiliar with this, here is a quick explanation.",
)
TAILS = (
    "This is an important consideration to keep in mind.",
    "Ultimately, understanding this is key to making informed decisions.",
    "As you can see, there are a number of factors at play here.",
    "This highlights the importance of taking a thoughtful approach.",
    "It’s a small detail, but one that can make a big difference.",
    "This should give you a better understanding of the subject.",
    "Taking the time to understand these nuances is essential.",
    "The bottom line is that context matters.",
)


def padded(row):
    key = int(row["id"][:8], 16)
    text = row["target"]
    lead = LEADS[key % len(LEADS)]
    tail = TAILS[(key >> 8) % len(TAILS)]
    parts = re.split(r"(?<=\.) (?=[A-Z])", text, maxsplit=1)
    variants = [f"{lead} {text}", f"{text} {tail}", f"{lead}\n\n{text}\n\n{tail}"]
    if len(parts) == 2:
        variants.extend([f"{parts[0]} {tail} {parts[1]}", f"{parts[0]} {text}"])
    return variants[(key >> 16) % len(variants)]


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def numbers(text):
    return set(re.findall(r"(?<!\w)\d+(?:[.,]\d+)*%?", text))


def evaluate(row, candidate):
    text = candidate["input"]
    target = row["target"]
    if fingerprint(target) != row["id"]:
        raise ValueError("Corrupted reference")
    if not text or "reject" in text[:25].lower():
        return "editor"
    if re.search(r"(?i)as an ai|<\||the supplied (passage|paragraph)|\b(brief|draft|output):|^here (is|are)", text):
        return "preamble"
    if numbers(target) != numbers(text):
        return "number"
    code = re.findall(r"`([^`]+)`", target)
    if any(item not in text for item in code):
        return "identifier"
    terms = {word for word in words(target) if len(word) > 4}
    if len(terms.intersection(words(text))) < 0.38 * len(terms):
        return "coverage"
    if candidate["mode"] == "draft":
        if not 0.20 < len(text) / len(target) < 0.95:
            return "notes"
    elif not 1.0 < len(text) / len(target) < 1.75 or text == target:
        return "draft"
    return "ok"


def read_rows(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def collect(folder):
    pool = {r["id"]: r for r in read_rows(folder / "review.jsonl")}
    prompts = read_rows(folder / "prompts.jsonl")
    if set(pool) != {p["id"] for p in prompts} or len(prompts) != len(pool):
        raise ValueError("Missing or duplicated prompts")
    decisions = {r["id"]: r["label"] for r in json.loads((folder / "verdicts.json").read_text())}
    audit = Counter()
    groups = defaultdict(list)
    fallback = defaultdict(list)
    for item in prompts:
        row = pool[item["id"]]
        if row["id"][:16] in EXCLUDE:
            audit["sample_review"] += 1
            continue
        label = decisions.get(row["id"])
        if label == "B":
            fallback[row["project"]].append(row)
        if label != "A":
            audit["review"] += 1
            continue
        reason = evaluate(row, item)
        audit[reason] += 1
        if reason == "ok":
            groups[row["project"]].append((row, item))
    # A strong reference with a flawed generated prompt can still teach restraint.
    # Discard its generated input and use a reversible insertion or an unchanged paragraph.
    for project, candidates in fallback.items():
        for i, row in enumerate(sorted(candidates, key=lambda r: r["id"])[:16]):
            mode = "keep" if i % 4 == 0 else "padded"
            groups[project].append((row, {"mode": mode, "input": row["target"] if mode == "keep" else padded(row)}))
    logging.info("Filter: %s", audit)
    logging.info("Before balancing: %s", {k: len(v) for k, v in groups.items()})
    size = sum(map(len, groups.values()))
    limit = max(1, size // 7)
    while limit > 1 and limit * 6 > sum(min(limit, len(g)) for g in groups.values()):
        limit -= 1
    for group in groups.values():
        for row, item in sorted(
            group, key=lambda pair: (pair[1]["mode"] in {"keep", "padded"}, fingerprint(pair[0]["id"]))
        )[:limit]:
            mode = item["mode"]
            text = row["target"] if mode == "keep" else item["input"]
            request = PREFIX["edit" if mode in {"keep", "padded"} else mode] + "\n\n" + text
            yield {
                **row,
                "mode": mode,
                "messages": [
                    {"role": "user", "content": request},
                    {"role": "assistant", "content": row["target"]},
                ],
            }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    samples = sorted(collect(folder), key=lambda row: row["id"])
    logging.info("Selected: %s; %s", len(samples), Counter(r["mode"] for r in samples))
    if len(samples) < 50:
        raise ValueError("Too few examples after filtering")
    (folder / "selected.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in samples))
