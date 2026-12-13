"""Pin historical snapshots. Run on the control host; no upstream code is executed."""

import argparse
import logging
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

BEFORE = datetime(2022, 11, 1, tzinfo=UTC)
PINS = {
    "18F/18f.gsa.gov": "541386f720967ab9a06555cb12bdd97ff5b01987",
    "GSA/plainlanguage.gov": "cafd918076d5d12b224cb23879ea2f3da30979c8",
    "18F/content-guide": "66441b70f91fee31a2fb82bf072f91510c4be0fc",
    "google/eng-practices": "537567e904000021505816594d4ba66d19224464",
    "openstax/osbooks-astronomy": "371880b8a7dc0d76aee45a3df3bf0b5fd13c4929",
    "openstax/osbooks-psychology": "1b9ed72e00eb77e8eddcd660aa12b484b7fd25b3",
    "rust-lang/book": "c72f969ffd2178b80f66f25c5ccc241c4da68631",
    "vuejs/docs": "30c3ea62a0132849c5f0153dc3440fcf325cb6d3",
    "fastapi/fastapi": "d0917ce01566c7b04f2c09fce81e87e122aa915c",
    "denoland/manual": "33d3dcb8cdf7deaae53f3216ea91a21ca8453a60",
    "jekyll/jekyll": "94028e7f4c572f17fe8693f20cd16daa229278e8",
    "github/opensource.guide": "1fa0abd0a557a359dd3fede0427240f6d5504dc2",
}


def git(repo, *args):
    return subprocess.check_output(["git", "--git-dir", str(repo), *args], timeout=180)


def source_info(cache, project):
    sha = PINS[project]
    repo = cache / project
    actual, author, commit = git(repo, "show", "-s", "--format=%H %at %ct", sha).decode().split()
    if actual != sha or max(int(author), int(commit)) >= BEFORE.timestamp():
        raise ValueError(f"Unverified or out-of-window snapshot: {project}")
    return repo, sha, datetime.fromtimestamp(int(commit), UTC).isoformat()


def download(cache, project):
    dest = cache / project
    if not dest.is_dir():
        subprocess.run(["git", "init", "--quiet", "--bare", str(dest)], check=True)
    sha = PINS[project]
    if subprocess.run(["git", "--git-dir", str(dest), "cat-file", "-e", sha], capture_output=True).returncode:
        git(
            dest,
            "fetch",
            "--no-tags",
            "--depth=1",
            "--filter=blob:limit=300k",
            f"https://github.com/{project}.git",
            sha,
        )
    return source_info(cache, project)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as workers:
        for info in workers.map(download, [args.cache] * len(PINS), PINS):
            logging.info("%s %s %s", *info)
