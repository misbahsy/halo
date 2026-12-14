"""Select historical edits for a general editor. All positives trace to archived text."""

import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from asset import TASK as TASK
from mine import BAN, check, fingerprint
from pairs import read_rows
from reader import read
from sources10 import ITER, WIKI
from split8 import Index, freeze

FLUENT = "Correct grammar, spelling and awkward wording. Preserve the meaning, voice, names and numbers. Return only the corrected sentence.\n\n"
EDIT = "Edit for clarity and flow. Keep the author's voice, meaning, qualifications and details. Return only the edited text.\n\n"
SLASH = "Humanize the draft below into natural prose.\n\nDRAFT TO HUMANIZE:\n"
BLOCK = re.compile(
    r"(?i)\b(?:guns?|cannon|missile|ammunition|cartridge|nuclear|killing|explosion|germs?|infection|assault|terrorist|ransom|violent|suicide|pistol|poison|cocaine|pathogen|raid|porn\w*|munition\w*|diagnosis|drug|bomb\w*|rape|trojan|denial of service|SQL injection|toxins?|vaccine|plasmid|antibody|culturing|cancer|murders?|chemical warfare)\b"
)
RUBRIC = "Edit this sentence for {}. Make the smallest change that improves it. Keep all facts, names, quantities and terminology. Return only the revised sentence.\n\n"


def jf(d):
    data = [(d / ("jf." + suffix)).read_text().splitlines() for suffix in ("src", "ref0", "ref1", "ref2", "ref3")]
    if not all(len(col) == 747 for col in data):
        raise ValueError("Bad JFLEG files")
    return list(zip(*data, strict=True))


def blocked(s):
    return BAN.search(s) or BLOCK.search(s)


def test(folder):
    rows = [list(x) for x in jf(folder / "folio") if all(y.strip() and not blocked(y) for y in x)]
    req = {"prompts": [FLUENT + x[0] for x in rows], "batch": 48, "params": {"max_tokens": 128}}
    freeze(folder / "jf10.request.json", json.dumps(req))
    freeze(folder / "jf10.key.json", json.dumps(rows))
    p = read(folder, "prose-test")
    if read(folder, "public.request")["prompts"] != [SLASH + x["draft"] for x in p["items"]]:
        raise ValueError("Prompt drift")
    logging.info("%s JFLEG rows", len(rows))


def reserved(folder):
    idx = Index()
    for row in jf(folder / "folio"):
        for s in row:
            idx.add(s)
    for k in ("dev", "test"):
        for r in read_rows(folder / "folio" / f"iter-{k}.jsonl"):
            idx.add(r["before_sent"])
            idx.add(r["after_sent"])
    for x in read(folder, "prose-test")["items"]:
        for s in (x["draft"], x["source"]["text"], *[v["text"] for v in x["replies"].values()]):
            idx.add(s)
    for d in ("edition", "lineedit"):
        for x in read(folder / d, "key"):
            idx.add(x["target"])
            idx.add(x["rough"])
    for refs in read(folder, "asset.sources"):
        for s in refs:
            idx.add(s)
    for task in ("traps8", "desk"):
        for prompt in read(folder, task + ".request")["prompts"]:
            idx.add(prompt.split("\n\n")[-1])
    return idx


def norm(s):
    s = " ".join(s.split())
    s = re.sub(r" +([.,:;!?%)])", r"\1", s)
    s = re.sub(r"\( +", "(", s)
    return re.sub(r" (['’](?:s|ve|re|d|ll|m)|n't)\b", r"\1", s)


def valid(a, b):
    if a == b or not 7 <= len(b.split()) <= 62 or len(a.split()) > 75 or not 0.62 < len(b) / max(len(a), 1) < 1.28:
        return False
    if blocked(a + " " + b) or not check(a, b):
        return False
    if re.search(
        r"(?i)https?:|[<>{}\[\]|\\~]|\b(?:URL|CITATION|REF|UNK|REMOVED|LIST|FIGURE|table \d+)\b|\.{2,}|\s[.;,]|\b(\w+) \1\b",
        b,
    ):
        return False
    if re.search(r"\b[a-z]+[A-Z][a-z]+[A-Z]?[a-z]*\b", b) and not re.search(r"\b[a-z]+[A-Z]", a):
        return False
    return b[0].isupper() and b[-1] in ".!?" and b.count("(") == b.count(")") and b.count('"') % 2 == 0


def candidates(folder):
    d = folder / "folio"
    forbidden = {x["doc_id"] for part in ("dev", "test") for x in read_rows(d / f"iter-{part}.jsonl")}
    rows = []
    seen = set()

    def keep(a, b, kind, project, source, i, license_name):
        if a in seen or b in seen:
            return False
        rows.append(
            {
                "rough": a,
                "target": b,
                "id": fingerprint(b),
                "source": source,
                "row": i,
                "kind": kind,
                "project": project,
                "license": license_name,
                "snapshot": "2022-10-24",
            }
        )
        seen.update((a, b))
        return True

    for i, r in enumerate(read_rows(d / "iter-train.jsonl")):
        if r["doc_id"] in forbidden or r["labels"] not in {"clarity", "fluency", "style", "coherence"}:
            continue
        a, b = norm(r["before_sent"]), norm(r["after_sent"])
        if valid(a, b) and keep(
            a,
            b,
            r["labels"],
            "IteraTeR",
            f"https://huggingface.co/datasets/wanyu/IteraTeR_human_sent/blob/{ITER}/train.json",
            i,
            "Apache-2.0",
        ):
            rows[-1]["doc"] = r["doc_id"]
    n = 0
    with (d / "train.tsv").open() as f:
        for i, line in enumerate(f):
            if len(line) > 830 or line.count("\t") != 1 or i % 4 != 2:
                continue
            a, b = map(norm, line.rstrip().split("\t"))
            if not 0.68 < len(b) / max(1, len(a)) < 1.04 or not valid(a, b):
                continue
            aw, bw = [set(re.findall(r"\w+", s.lower())) for s in (a, b)]
            if len(bw - aw) < 1 or len(aw - bw) < 2 or len(aw & bw) < 0.62 * len(bw):
                continue
            if re.search(r"\b(?:born|died|population|county|province|football|municipality|professional|census)\b", b):
                continue
            if keep(
                a,
                b,
                "simple",
                "WikiAuto",
                f"https://huggingface.co/datasets/GEM/wiki_auto_asset_turk/blob/{WIKI}/train.tsv",
                i,
                "Wikipedia CC BY-SA",
            ):
                n += 1
            if n >= 3400:
                break
    logging.info("%s", Counter(r["kind"] for r in rows))
    freeze(folder / "edition" / "folio.pending.json", json.dumps(rows))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    {"test": test, "candidates": candidates}[sys.argv[2]](Path(sys.argv[1]))
