"""Historical plain-language lessons. Select by the exact source pair and pinned commit."""

import hashlib
import io
import json
import re
import sys
import tarfile
from pathlib import Path

from audit import spans
from pairs import read_rows
from reader import read
from snapshots import git, source_info

PROJECT = "GSA/plainlanguage.gov"


def lessons(cache):
    repo, sha, date = source_info(cache, PROJECT)
    buf = git(repo, "archive", sha, "_pages/guidelines", "_pages/examples/before-and-after")
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(buf)) as archive:
        for entry in archive:
            if not entry.name.endswith(".md"):
                continue
            body = archive.extractfile(entry).read().decode()
            pairs = re.findall(r"(?ms)^\* #### Before\s+(.+?)\n\* #### After\s+(.+?)\n\{:", body)
            table = False
            for line in body.splitlines():
                if re.fullmatch(r"(?:Don't say|Before|Passive voice)\s*\|\s*(?:Say|After|Active voice)", line.strip()):
                    table = True
                elif not line.strip() or line.count("|") != 1:
                    table = False
                elif table and not line.lstrip().startswith("---"):
                    pairs.append(line.split("|"))
            for a, b in pairs:
                a, b = [" ".join(re.sub(r"\*{1,2}", "", s).split()) for s in [a, b]]
                if min(len(a.split()), len(b.split())) < 4 or max(len(a), len(b)) > 730:
                    continue
                if any(s in a + b for s in ["<", "|", "[", "####", "http", "{", "§"]) or b in seen:
                    continue
                seen.add(b)
                yield {
                    "project": PROJECT,
                    "source": f"https://github.com/{PROJECT}/blob/{sha}/{entry.name}",
                    "snapshot": date,
                    "rough": a,
                    "target": b,
                    "id": hashlib.sha256(b.encode()).hexdigest(),
                }


SELECTION = (0, 1, 9, 15, 20, 26, 28, 35, 38, 39, 42, 49, 57, 58, 59, 60, 63, 64, 65)
PRESS = """Write for one person who needs the answer. Start with what matters to them. Use everyday verbs and let the facts do the talking. Cut setup and recaps. Preserve the author's point of view, names, numbers, commands, examples and exceptions. No invented details. Return only the finished text.

"""


def curated(cache):
    rows = list(lessons(cache))
    if (
        hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        != "89e4fda8e17ab002810d8a0a7ce9a190f2ecf80e2f5242312fe17fea8ef95055"
    ):
        raise ValueError("Review examples again")
    return [dict(rows[i], license="CC0-1.0", mode="human-edit") for i in SELECTION]


def prepare(folder):
    rows = read_rows(folder / "clean" / "selected.jsonl")
    for row in curated(folder / "sources"):
        prompt = "Rewrite this in plain English for the person reading the notice."
        row["messages"] = [
            {"role": "user", "content": prompt + "\n\n" + row["rough"]},
            {"role": "assistant", "content": row["target"]},
        ]
        rows.append(row)
    reserved = {g for doc in read(folder, "asset.sources") for s in doc for g in spans(s)}
    for row in rows:
        if any(spans(m["content"]) & reserved for m in row["messages"]):
            raise ValueError("Test overlap")
        row["messages"][0]["content"] = PRESS + row["messages"][0]["content"]
    rows.sort(key=lambda x: hashlib.sha256(x["id"].encode()).hexdigest())
    out = folder / "press"
    out.mkdir(exist_ok=True)
    (out / "selected.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    for src, dest in [
        ("public", "column"),
        ("desk", "columnwork"),
        ("asset", "columnplain"),
        ("social", "columnsocial"),
    ]:
        data = read(folder, src + ".request")
        if src == "desk":
            data["prompts"].append("Edit this for a developer:\n\n" + (folder / "larch.txt").read_text())
        data["prompts"] = [PRESS + p for p in data["prompts"]]
        (folder / f"{dest}.request.json").write_text(json.dumps(data))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
