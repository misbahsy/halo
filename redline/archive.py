"""Fetch attributed highly rated historical writing and a separate public evaluation."""

import hashlib
import html
import json
import logging
import re
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

SITES = (
    "english",
    "writing",
    "academia",
    "softwareengineering",
    "ux",
    "bicycles",
    "music",
    "photo",
    "gardening",
    "scifi",
    "outdoors",
    "stats",
    "physics",
    "earthscience",
    "worldbuilding",
    "math",
    "graphicdesign",
    "linguistics",
    "literature",
    "parenting",
)
CUTOFF = 1667260800


def fetch(url):
    with urllib.request.urlopen(url, timeout=18) as response:
        return response.read()


def parse(row, site):
    author = row["owner"].get("display_name")
    date = row.get("last_edit_date", row["creation_date"])
    if (
        not author
        or "user_id" not in row["owner"]
        or row["score"] < 25
        or max(row["last_activity_date"], date, row["creation_date"]) >= CUTOFF
        or not row.get("content_license", "").startswith("CC BY-SA")
    ):
        return
    body = row["body"]
    if re.search(
        r"<(?:pre|blockquote|img|table|code|ul|ol|li|h\d)\b|\$\$|\b(?:update|edit|source|tl;dr)\s*:", body, re.I
    ):
        return
    paras = [html.unescape(re.sub("<[^>]+>", "", p)).strip() for p in re.findall("<p>(.*?)</p>", body, re.S)]
    text = "\n\n".join(" ".join(p.split()) for p in paras if p)
    if not 48 <= len(text.split()) <= 160 or re.search(
        r"https?:|@\w|your question|other answers|as mentioned|^\W*as .*said\b", text, re.I
    ):
        return
    return {
        "project": site,
        "source": "https://" + site + ".stackexchange.com/a/" + str(row["answer_id"]),
        "license": row["content_license"],
        "author": html.unescape(author),
        "author_link": row["owner"].get("link"),
        "votes": row["score"],
        "snapshot": datetime.fromtimestamp(date, UTC).isoformat(),
        "target": text,
        "id": hashlib.sha256(text.encode()).hexdigest(),
    }


def gather(folder):
    public = folder / "prose-test.json"
    if not public.exists():
        public.write_bytes(fetch("https://labs.slashy.com/prose-test.json"))
    logging.info("Evaluation %s", hashlib.sha256(public.read_bytes()).hexdigest())
    for site in SITES:
        out = folder / f"archive-{site}.json"
        if out.exists():
            continue
        rows = []
        for page in range(1, 4):
            url = (
                f"https://api.stackexchange.com/2.3/answers?pagesize=100&page={page}"
                f"&order=desc&sort=votes&site={site}&filter=withbody&todate={CUTOFF - 1}"
            )
            try:
                data = json.loads(fetch(url))
            except OSError as exc:
                logging.warning("%s %s", site, exc)
                break
            rows.extend(x for r in data["items"] if (x := parse(r, site)))
            time.sleep(max(1.25, data.get("backoff", 0)))
            if data["quota_remaining"] < 8:
                raise RuntimeError("Low quota")
            if not data["has_more"] or len(rows) >= 45:
                break
        logging.info("%s %d", site, len(rows))
        if rows:
            out.write_text(json.dumps(rows, ensure_ascii=False))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    gather(Path(sys.argv[1]))
