"""Extract aligned, standalone documentation edits and dated paragraphs."""

import hashlib
import io
import json
import logging
import re
import sys
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path

from library import CATALOG, DEPTH, TEST, git

BAN = re.compile(
    r"(?i)\b(?:weapon\w*|firearm\w*|rifle\w*|explosive\w*|virus\w*|vaccine\w*|bacteri\w*|pathogen\w*|malware|payload|exploits?|vulnerab\w*|intrusion|attack\w*|passwords?|secrets?|breach\w*|injection|bypass\w*|hacking|phishing|pentest\w*|shellcode|ransomware|toxins?|biological|sexual|suicide|ammunition)\b"
)
NUM = re.compile(r"\d+(?:[.:]\d+)*%?")
CODE = re.compile(r"`[^`\n]+`|(?<!\w)--[\w-]+|\b\w+(?:[_.]\w+)+\b|\b[A-Z]{2,}\b")


def fingerprint(s):
    return hashlib.sha256(s.encode()).hexdigest()


def clean(s, minimum):
    if len(s) > 1400 or BAN.search(s):
        return ""
    if re.search(
        r"(?m)^\s*(?:[>#*+|:-] |\d+\. |\.\. |\{|\\|<|~~~|::|`{3})|https?://|/\*|\{\{|\}\}|<[^>]+>|[{}|]|\.{3}", s
    ):
        return ""
    s = " ".join(s.split())
    s = re.sub(r"\[([^\[\]]+)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", s)
    s = re.sub(r":(?:[\w-]+:)?[\w-]+:`([^<`>]+)`", r"`\1`", s)
    s = re.sub(r"``([^`]+)``", r"`\1`", s)
    s = re.sub(r"(?<!\w)\*{1,2}([A-Za-z][- a-zA-Z]+)\*{1,2}(?!\w)", r"\1", s)
    if not minimum <= len(s.split()) <= 120 or s[-1] not in ".?!" or s.count("`") % 2:
        return ""
    if not re.match(r"^[A-Z]", s) or re.search(
        r"[\[\]<>\\]|::|\*\*|__|(?<!\w)\*|`_|`~|:\w+:|\$|[^\x00-\x7f’‘“”–—]", s
    ):
        return ""
    if re.search(
        r"(?i)\b(?:preceding|above|below|following example|next chapter|table \d|figure \d|previous section|as follows|listing \d|see also|in this chapter)\b",
        s,
    ):
        return ""
    if re.match(
        r"(?:These|That|Those|They|It|Here|For example|Next|In this|As (?:we|you)|So|This (?:is|will|means|can|would)|Then|However)\b",
        s,
    ):
        return ""
    if len(CODE.findall(s)) > max(3, len(s.split()) // 7):
        return ""
    return s


def check(a, b):
    return (
        set(NUM.findall(a)) == set(NUM.findall(b))
        and set(CODE.findall(a)) == set(CODE.findall(b))
        and all(
            bool(re.search(r"\b" + x + r"\b", a.lower())) == bool(re.search(r"\b" + x + r"\b", b.lower()))
            for x in ("not", "unless", "never", "only", "must", "may", "cannot", "without")
        )
    )


def pair(item):
    deleted, added = item
    a = clean(" ".join(deleted), 8)
    b = clean(" ".join(added), 8)
    if not a or not b or a == b or not check(a, b):
        return None
    if not 0.57 <= len(b) / len(a) <= 1.18:
        return None
    ratio = SequenceMatcher(None, a, b, autojunk=False).ratio()
    if not 0.55 <= ratio <= 0.993:
        return None
    return a, b


def revisions(repo, info):
    p = info["project"]
    prefix, ext, _ = CATALOG[p]
    patch = git(
        repo,
        "log",
        "--no-merges",
        "--no-renames",
        "--no-ext-diff",
        "-p",
        "--unified=0",
        "--format=@@REDLINE %H %at %ct",
        info["sha"],
        "--",
        prefix + "*." + ext,
    )
    for chunk in patch.decode(errors="replace").split("@@REDLINE ")[1:]:
        head, _, diff = chunk.partition("\n")
        sha, at, ct = head.split()
        date = datetime.fromtimestamp(max(int(at), int(ct)), UTC).isoformat()
        if date >= "2022-11-01":
            continue
        for file in diff.split("diff --git ")[1:]:
            m = re.search(r"^\+\+\+ b/(.+)$", file, re.M)
            if not m:
                continue
            path = m[1]
            if path not in info["files"]:
                continue
            for hunk in re.split(r"(?m)^@@ [^\n]*\n", file)[1:]:
                lines = hunk.splitlines()
                if len(lines) > 35:
                    continue
                result = pair([[s[1:] for s in lines if s.startswith(c)] for c in "-+"])
                if result:
                    yield {
                        "source": f"https://github.com/{p}/commit/{sha}",
                        "file": path,
                        "snapshot": date,
                        "rough": result[0],
                        "target": result[1],
                    }


def passages(repo, info):
    project = info["project"]
    sha = info["sha"]
    stream = io.BytesIO(git(repo, "cat-file", "--batch", payload=("\n".join(info["files"].values()) + "\n").encode()))
    for path, key in info["files"].items():
        header = stream.readline().decode().split()
        if header[:2] != [key, "blob"]:
            raise ValueError(header)
        raw = stream.read(int(header[2])).decode(errors="replace")
        stream.read(1)
        if re.search(
            r"(^|/)(?:index\.rst|_includes|_layouts|changes|releases?|changelog|fr|de|cn|es|ja|ko|zh|news|versions?|vendored|whatsnew)(/|$)",
            path,
            re.I,
        ):
            continue

        raw = re.sub(r"(?ms)^ *(`{3,}|~{3,})[^\n]*\n.*?^ *\1 *$", "\n\n", raw)
        for i, s in enumerate(re.split(r"\n\s*\n", raw)):
            t = clean(s, 27)
            if t:
                yield {
                    "source": f"https://github.com/{project}/blob/{sha}/{path}",
                    "file": path,
                    "snapshot": info["snapshot"],
                    "target": t,
                    "paragraph": i,
                }


def mine(folder):
    d = folder / "edition"
    seen = set()
    with (d / "archive.jsonl").open("w") as out:
        for style in ["history", "manual"]:
            for p in sorted(CATALOG, key=lambda p: (p not in TEST, p)):
                if style == "history" and p not in DEPTH:
                    continue
                info = json.loads((d / "indexes" / (p.replace("/", "_") + ".json")).read_text())
                n = 0
                rows = (revisions if style == "history" else passages)(d / "repos" / p, info)
                for rec in rows:
                    key = fingerprint(rec["target"])
                    if key in seen:
                        continue
                    seen.add(key)
                    out.write(json.dumps(dict(rec, id=key, project=p, license=info["license"], mode=style)) + "\n")
                    n += 1
                logging.info("%s %s %d", p, style, n)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    mine(Path(sys.argv[1]))
