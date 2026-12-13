"""Two-pass Redline: a writer sees facts, not the sentences from which they came."""

import json
import re
import sys
from pathlib import Path

from reader import read

NOTES = """You are the original author. Save your notes for rewriting this later, when you will no longer have the passage. Use compact fragments, not full sentences. Capture EVERY fact, number, unit, literal, exception, example and qualification. Record the point of view and any jokes or personal experiences; do not invent any. No headings or commentary. Do not carry over the wording. Keep technical names verbatim.

"""
WRITE = """Write the answer you would post in a discussion among people who care about this subject. You are the person whose notes follow. They are all you know. Use their perspective, uncertainty, examples and every factual detail, including quantities and conditions. Don't add anything.

Write in paragraphs, as though replying to someone who asked a good question. Get right to your point. Explain the part they might misunderstand. A little personality is fine when it comes from the notes. Don't impose a tone. Skip headings, summaries and filler. Return just the answer.

NOTES:
"""


def prepare(folder):
    items = read(folder, "public.request")["prompts"]
    texts = [p.split("\n\n", 1)[1].removeprefix("DRAFT TO HUMANIZE:\n") for p in items]
    texts.append((folder / "larch.txt").read_text())
    spec = {"prompts": [NOTES + t for t in texts], "params": {"max_tokens": 512}}
    (folder / "outline.request.json").write_text(json.dumps(spec))


def anchors(s):
    return set(re.findall(r"(?<!\w)--[a-z][-a-z]+|\d+(?:\.\d+)?%?|\x60[^\x60\n]+\x60", s))


def from_notes(src, note):
    if note["stop"] != "stop" or not note["text"] or anchors(src) - anchors(note["text"]):
        return WRITE + "Use this complete draft instead; the notes were incomplete:\n" + src
    return WRITE + note["text"]


def write(folder):
    texts = [s.removeprefix(NOTES) for s in read(folder, "outline.request")["prompts"]]
    results = read(folder, "outline.base")
    prompts = [from_notes(s, n) for s, n in zip(texts, results, strict=True)]
    (folder / "again.request.json").write_text(json.dumps({"prompts": prompts, "params": {"max_tokens": 512}}))


def assess(folder, run):
    texts = [s.removeprefix(NOTES) for s in read(folder, "outline.request")["prompts"]]
    out = read(folder, "again." + run)
    rows = []
    for s, p, r in zip(texts, read(folder, "again.request")["prompts"], out, strict=True):
        rows.append(
            {
                "source_fallback": p.endswith(s),
                "lost": sorted(anchors(s) - anchors(r["text"])),
                "added": sorted(anchors(r["text"]) - anchors(s)),
                "stop": r["stop"],
            }
        )
    (folder / f"again-{run}.audit.json").write_text(json.dumps(rows, indent=2))
    (folder / f"public.again{run}.json").write_text(json.dumps(out[:-1]))


if __name__ == "__main__":
    {"prepare": prepare, "write": write, "assess": assess}[sys.argv[2]](Path(sys.argv[1]), *sys.argv[3:])
