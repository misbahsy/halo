"""Extract prose from the exact historical Git objects; write data outside the repo."""

import argparse
import hashlib
import json
import logging
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from snapshots import PINS, git, source_info

ALLOW = {
    "18F/18f.gsa.gov": r"_posts/20\d\d-.+\.(md|markdown)",
    "18F/content-guide": r"_pages/.+\.md",
    "GSA/plainlanguage.gov": r"_pages/guidelines/.+\.md",
    "openstax/osbooks-astronomy": r"modules/m\d+/index\.cnxml",
    "openstax/osbooks-psychology": r"modules/m\d+/index\.cnxml",
    "google/eng-practices": r"review/.+\.md",
    "rust-lang/book": r"src/ch\d+[^/]+\.md",
    "fastapi/fastapi": r"docs/en/docs/(tutorial|advanced|deployment|async|python-types).*\.md",
    "vuejs/docs": r"src/guide/.+\.md",
    "denoland/manual": r"(getting_started|runtime|tools|node|testing|typescript|examples|basics|permissions)/.*\.md",
    "github/opensource.guide": r"_articles/[^/]+\.md",
    "jekyll/jekyll": r"docs/_docs/[^/]+\.md",
}
HOLDOUT = "denoland/manual"


def paragraphs(raw):
    text = re.sub(r"\A---\n.*?\n---\n", "\n", raw, flags=re.S)
    text = re.sub(r"(?ms)^ *(\x60{3,}|~{3,})[^\n]*\n.*?^ *\1 *$", "\n\n", text)
    text = re.sub(r"(?s)<!--.*?-->", "\n\n", text)
    section = ""
    for block in re.split(r"\n\s*\n", text):
        line = block.strip()
        if line.startswith("#"):
            section = re.sub(r"\s+\{.*", "", line.splitlines()[0].lstrip("# "))
            continue
        if re.search(r"(?m)^\s*(?:[>#*+-] |\d+\. |\||::|!!!|\[)|\{[%{]|<[^>]+>|https?://|\u200b|\ufeff", line):
            continue
        prose = re.sub(r"\s+", " ", line)
        prose = re.sub(r"\[([^\]]+)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", prose)
        if not 38 <= len(prose.split()) <= 145 or not re.match("[A-Z]", prose):
            continue
        if not prose.endswith((".", "?", "!")) or prose.count("`") % 2:
            continue
        if re.search(
            r"\[|\]|\*\*|\{\{|\}\}|\b(?:listing|figure|chapter) \d|\b(?:above|below|following example|previous section|earlier example)\b",
            prose,
            re.I,
        ):
            continue
        if re.match(
            r"(?:This|That|It|Here|These|Those|Next|Now|Finally|For example|However|In this|Notice|So)\b", prose
        ):
            continue
        yield section, prose


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


def lesson(content):
    doc = ET.fromstring(content)
    title = doc.findtext("{*}title") or ""
    if title in {"Preface", "Summary", "Review Questions", "Introduction to Psychology"}:
        return ""
    pieces = ["# " + title]
    # Skip quotes, captions, exercises, equations and third-party inserts.
    for path in ("{*}content/{*}para", "{*}content/{*}section/{*}para"):
        for paragraph in doc.findall(path):
            if all(child.tag.split("}")[-1] in {"para", "emphasis", "term", "foreign"} for child in paragraph.iter()):
                pieces.append("".join(paragraph.itertext()))
    return "\n\n".join(pieces)


def licensing(project):
    if project.startswith(("18F/", "GSA/")):
        return "CC0-1.0", "LICENSE.md"
    if project.startswith("openstax/") or project == "github/opensource.guide":
        return "CC-BY-4.0", "LICENSE"
    if project == "google/eng-practices":
        return "CC-BY-3.0", "LICENSE"
    return "MIT", "LICENSE-MIT" if project == "rust-lang/book" else "LICENSE"


def source_rows(cache, project):
    repo, sha, date = source_info(cache, project)
    for path in git(repo, "ls-tree", "-r", "--name-only", sha).decode().splitlines():
        if not re.fullmatch(ALLOW[project], path) or "code_of_conduct" in path:
            continue
        content = git(repo, "show", f"{sha}:{path}").decode()
        if re.search("automatically generated|auto-generated|do not edit", content[:600], re.I):
            continue
        if path.endswith(".cnxml"):
            content = lesson(content)
        if project == "18F/18f.gsa.gov" and not re.search(r"(?m)^authors?:\s+\S", content[:1400]):
            continue
        for section, target in paragraphs(content):
            yield {
                "id": fingerprint(target),
                "source": f"https://github.com/{project}/blob/{sha}/{path}",
                "snapshot": date,
                "project": project,
                "license": licensing(project)[0],
                "section": section,
                "target": target,
            }


def build(folder):
    cache = folder / "sources"
    seen = set()
    notices = folder / "licenses"
    notices.mkdir(exist_ok=True)
    # Give the unseen project priority in case of shared text.
    for project in sorted(PINS, key=lambda p: p != HOLDOUT):
        repo, sha, _ = source_info(cache, project)
        _, license_path = licensing(project)
        notice = git(repo, "show", f"{sha}:{license_path}").decode()
        if project == "github/opensource.guide":
            notice = git(repo, "show", f"{sha}:notices.md").decode() + "\n" + notice
        (notices / (project.replace("/", "-") + ".txt")).write_text(notice)
        for row in source_rows(cache, project):
            words = re.findall(r"\w+", row["target"].casefold())
            spans = {tuple(words[i : i + 12]) for i in range(len(words) - 11)}
            if not spans or seen.intersection(spans):
                continue
            seen.update(spans)
            yield row


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    parts = {"holdout": [], "pool": []}
    for row in build(folder):
        parts["holdout" if row["project"] == HOLDOUT else "pool"].append(row)
    for name, rows in parts.items():
        if not rows:
            raise ValueError(f"Empty {name} set")
        (folder / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        logging.info("%s: %s %s", name, len(rows), Counter(r["project"] for r in rows))
