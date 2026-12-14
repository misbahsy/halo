"""Freeze document-disjoint splits, keeping a provenance trail for every answer."""

import hashlib
import json
import logging
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from audit import spans
from cutline import input_text, ordered, tags
from library import TEST
from mine import fingerprint
from reader import read


def grams(text):
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + 4]) for i in range(len(words) - 3)}


class Index:
    def __init__(self):
        self.exact = set()
        self.keys = set()
        self.fuzzy = defaultdict(set)
        self.sizes = {}

    def collides(self, text):
        if fingerprint(text) in self.keys or self.exact.intersection(spans(text)):
            return True
        bits = grams(text)
        if len(bits) < 3:
            return False
        hits = Counter(key for g in bits for key in self.fuzzy.get(g, ()))
        return any(2 * v / (len(bits) + self.sizes[k]) >= 0.65 for k, v in hits.items())

    def add(self, text):
        self.exact.update(spans(text))
        key = fingerprint(text)
        self.keys.add(key)
        bits = grams(text)
        self.sizes[key] = len(bits)
        for g in bits:
            self.fuzzy[g].add(key)


# Pre-inference editorial review: ambiguous references, broken sentences, and semantic changes.
SKIP_TEST = {
    "d53a4cdb",
    "832fd643",
    "8da8dc93",
    "ed4dcef6",
    "b71296d2",
    "d10ee2b7",
    "a805a1d8",
    "616e64a0",
    "03fac92a",
    "28422495",
    "29258918",
    "d1f2b7e6",
    "a6ad3d90",
    "a9dbd5ce",
    "7cee10a4",
    "10eeff49",
    "3fa1ad0d",
    "b0a048bb",
    "279048f7",
}


def checked(folder, test):
    d = folder / "edition"
    group = "test" if test else "train"
    rows = read(d, group + ".checked")
    selected = []
    for r in rows:
        if test and r["id"][:8] in SKIP_TEST:
            continue
        a, b = r["rough"], r["target"]
        if min(r["forward"], r["backward"]) < (0.72 if r["kind"] != "notes" else 0.5):
            continue
        if r["kind"] == "history" and not (len(a.split()) >= 10 and len(b.split()) >= 9):
            continue
        if re.search(
            r"(?i)\b(important to note|worth noting|it is essential to|here's how|please note|in this section|in this tutorial|as mentioned|as discussed|in this example|this page|the following|this guide)\b",
            b,
        ):
            continue
        selected.append(r)
    return ordered(selected)


def pool(folder, test):
    d = folder / "edition"
    labels = tags(folder)
    return ordered(
        [
            r
            for r in read(d, "screen")
            if r["mode"] == "manual"
            and (r["project"] in TEST) == test
            and labels[r["id"]] == "A"
            and len(r["target"].split()) >= 32
            and not re.search(
                r"(?i)\b(?:please|below|section|tutorial|chapter|this page|as shown|this example|update|worth noting|you can see|important to note)\b",
                r["target"],
            )
        ]
    )


def surround(r, test):
    t = r["target"]
    patterns = (
        [
            "A little background information may be useful here. {}",
            "{} This is the main point to keep in mind on this topic.",
            "The relevant details can be summarized as follows. {}",
            "{} This explanation provides an overview of how this works.",
            "To clarify the situation, here are the details. {}",
            "{} That is what you need to know about this particular subject.",
        ]
        if test
        else [
            "Let us take a closer look at this topic. {}",
            "{} Hopefully this helps clarify things.",
            "For the sake of completeness, consider the following. {}",
            "{} It is important to be aware of this information.",
            "There are a few things to note here. {}",
            "{} This is worth bearing in mind.",
            "In terms of how this works, the explanation is fairly straightforward. {}",
            "{} The point bears repeating. " + t.split(". ")[0] + ("." if ". " in t else ""),
        ]
    )
    return patterns[int(r["id"][:8], 16) % len(patterns)].format(t)


def reserve(folder):
    index = Index()
    for line in (folder / "holdout.jsonl").read_text().splitlines():
        index.add(json.loads(line)["target"])
    for r in read(folder, "prose-test")["items"]:
        index.add(r["draft"])
    for group in read(folder, "asset.sources"):
        for text in group:
            index.add(text)
    return index


def training_quality(row, a, b):
    if re.search(
        r"(?i)\b(?:that is to say|examples? above|this document|this topic|this chapter|for more information|in this case|that means|the previous|the next section|in order to|it is important|simply|obviously|just click|for details|see the|we'll|we’ve|no longer|future release|previous versions?|as shown|you might recall|we can see|deprecated|for further|this release|this version|at this time|currently|very easy|that's it|that's all|exercise|feature gate|you just|credentials?|access tokens?|security|authorization|authentication|denial of service|encryption)\b",
        b,
    ):
        return False
    if re.search(
        r"^(?:Yes|No|In general|For information|For details|In summary|Specifically|Similarly|Alternatively|For more|Also|Now|Otherwise|Currently|We just|At this point|To do this|As a result|Let['’]s|See|Again|Why|There are several)\b|[.]{2}|[\x60]_[\s.,]",
        b,
    ):
        return False
    if row["mode"] == "history":
        # Restrict archival supervision to small changes. Avoid edits that
        # remove an entire clause or change a policy along with its wording.
        def words(s):
            return Counter(re.findall(r"\w+", s.lower()))

        x, y = words(a), words(b)
        if (x - y).total() + (y - x).total() > min(14, len(a.split()) * 0.38):
            return False
        if min(row["forward"], row["backward"]) < 0.90:
            return False
    return not (
        row.get("kind") == "assistant"
        and (min(row["forward"], row["backward"]) < 0.88 or len(a.split()) <= len(b.split()) + 6)
    )


def select(folder, test):
    index = reserve(folder)
    d = folder / "edition"
    if not test:
        for prompt in read(folder, "traps8.request")["prompts"]:
            index.add(prompt.split("\n\n", 1)[1])
        for r in read(d, "key"):
            index.add(r["rough"])
            index.add(r["target"])
    pairs = checked(folder, test)
    manuals = pool(folder, test)
    logging.info("available %s", Counter((r["kind"], r["project"]) for r in pairs))
    result = []
    counts = Counter()
    files = Counter()

    def take(kind, n, project_cap, file_cap):
        start = len(result)
        local = Counter()
        for row in manuals if kind in ("proof", "clutter") else pairs:
            if len(result) - start >= n:
                break
            if row.get("kind", kind) != kind:
                continue
            p = row["project"]
            source = (p, row["file"])
            if counts[p] >= (160 if test else 250) or local[p] >= project_cap or files[source] >= file_cap:
                continue
            t = row["target"]
            a = surround(row, test) if kind == "clutter" else row.get("rough", t)
            if not test and not training_quality(row, a, t):
                continue
            if index.collides(t) or index.collides(a):
                continue
            if fingerprint(t) != row["id"] or row["snapshot"] >= "2022-11-01" or (p in TEST) != test:
                raise ValueError(row["id"])
            index.add(t)
            index.add(a)
            result.append(dict(row, kind=kind, rough=a))
            local[p] += 1
            counts[p] += 1
            files[source] += 1
        logging.info("%s %s", kind, local)
        return len(result) - start

    if test:
        h = take("history", 30, 30, 30)
        take("assistant", 150, 75, 10)
        take("clutter", 60, 26, 14)
        take("proof", 90 - h, 40, 18)
        if len(result) != 300:
            raise ValueError(len(result))
    else:
        take("history", 360, 75, 12)
        take("notes", 180, 24, 14)
        take("assistant", 1250, 155, 16)
        take("clutter", round(0.14 * len(result)), 30, 18)
        take("proof", round(0.15 * len(result)), 40, 20)
    logging.info(
        "selected: %s from %s files / %s projects", Counter(r["kind"] for r in result), len(files), len(counts)
    )
    return ordered(result)


def freeze(path, payload):
    blob = payload.encode()
    if path.exists() and blob != path.read_bytes():
        raise FileExistsError(path)
    if not path.exists():
        with path.open("xb") as f:
            f.write(blob)
    logging.info("%s SHA256 %s", path, hashlib.sha256(blob).hexdigest())


def main(folder, test):
    rows = select(folder, test)
    d = folder / "edition"
    prompts = [input_text(r["kind"], r["rough"]) for r in rows]
    if test:
        freeze(d / "key.json", json.dumps(rows))
        freeze(
            folder / "cut8.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 320}, "batch": 32})
        )
    else:
        for r, prompt in zip(rows, prompts, strict=True):
            r["messages"] = [{"role": "user", "content": prompt}, {"role": "assistant", "content": r["target"]}]
        freeze(d / "selected.jsonl", "".join(json.dumps(r) + "\n" for r in rows))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]), {"test": True, "train": False}[sys.argv[2]])
