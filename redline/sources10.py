"""Fetch pre-November 2022 data files without running dataset loaders."""

import hashlib
import logging
import shutil
import sys
import urllib.request
from pathlib import Path

ITER = "e22e0371dac444239b944f9293f5b491d62b73f0"
WIKI = "a7cc8c6bd2f5738386363dd48fb97dfbfd37da69"
JF = "d63069bc9dab8abd68055f243ca96abc45e5a5b4"


def fetch(folder):
    d = folder / "folio"
    d.mkdir(exist_ok=True)
    paths = {
        "train.tsv": f"https://huggingface.co/datasets/GEM/wiki_auto_asset_turk/resolve/{WIKI}/train.tsv",
        **{
            f"iter-{k}.jsonl": f"https://huggingface.co/datasets/wanyu/IteraTeR_human_sent/resolve/{ITER}/{k}.json"
            for k in ["train", "dev", "test"]
        },
        **{
            f"jf.{k}": f"https://raw.githubusercontent.com/keisks/jfleg/{JF}/test/test.{k}"
            for k in ["src", "ref0", "ref1", "ref2", "ref3"]
        },
    }
    for f, url in paths.items():
        p = d / f
        if not p.exists():
            with urllib.request.urlopen(url, timeout=90) as r, p.with_suffix(".part").open("wb") as out:
                shutil.copyfileobj(r, out)
            p.with_suffix(".part").rename(p)
        with p.open("rb") as stream:
            logging.info("%s %s %s", f, p.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    fetch(Path(sys.argv[1]))
