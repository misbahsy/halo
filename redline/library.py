"""Materialize only historical prose blobs. Never check out or execute upstream code."""

import concurrent.futures
import json
import logging
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from snapshots import PINS

REVS = {
    "django/django": "970f61fefb148284fb2af63b5cc844279254111a",
    "python/cpython": "fc94d55ff453a3101e4c00a394d4e38ae2fece13",
    "kubernetes/website": "51c0799d868fa0fc3cd7506127b9c3dcea6c6224",
    "pandas-dev/pandas": "d97e7bed65b1389ad669f7b8d028f603e8760f2a",
    "nodejs/node": "cca44bc50cdf21676997c394756b2482cfb5fa22",
    "docker/docs": "8a2a6f8bd6b7a2f24a7bd847cc015a5ac13acb0c",
    "golang/website": "2a3345891024291858719558fb264fed9e20215a",
    "rails/rails": "823c2883e3c926353a07b35af0121daabe3d3b47",
    "scikit-learn/scikit-learn": "083ab6fcb6bfe2b4f454befcb1c585267b39e5fc",
    "mdn/content": "5248ce9519bddd51f3280159d4a71904fd3b73d5",
    "numpy/numpy": "0380f1cfd36786bcb4832b93524d1a4dc131f84c",
    "sphinx-doc/sphinx": "4bf9f65680e37038315f6b15ad4467a0a5033f75",
    "psf/requests": "53a0562331c4a825036a347e77984d68b310fcf3",
    "pallets/flask": "e7c82f9c47083b513b1f1b4cbc383c82c3084669",
    "pallets/click": "2b60d8163a45a6feeb55001da40dd4f23e5241e0",
    "rust-lang/reference": "5d9300ce4271e612fc8d7454a28c185692efb245",
    "prometheus/docs": "9f705a7423f1f6e76ddf2501cad4f9506e7993a7",
    "rust-lang/cargo": "738f0846c9f7c7105ba549ce971b1dc1048620e8",
    "github/docs": "01edcd8091933f8489487c1cd45b157ede149631",
    "hashicorp/terraform": "74e6bf08f1d341ecb747081817a224da43da4689",
} | PINS
CATALOG = {
    "django/django": ["docs/", "txt", "BSD-3-Clause"],
    "python/cpython": ["Doc/", "rst", "PSF-2.0"],
    "kubernetes/website": ["content/en/docs/", "md", "CC-BY-4.0"],
    "pandas-dev/pandas": ["doc/source/", "rst", "BSD-3-Clause"],
    "nodejs/node": ["doc/api/", "md", "MIT"],
    "rails/rails": ["guides/source/", "md", "CC-BY-SA-4.0"],
    "scikit-learn/scikit-learn": ["doc/", "rst", "BSD-3-Clause"],
    "numpy/numpy": ["doc/source/", "rst", "BSD-3-Clause"],
    "sphinx-doc/sphinx": ["doc/", "rst", "BSD-2-Clause"],
    "rust-lang/cargo": ["src/doc/src/", "md", "MIT OR Apache-2.0"],
    "docker/docs": ["", "md", "Apache-2.0"],
    "golang/website": ["_content/", "md", "CC-BY-4.0"],
    "github/docs": ["content/", "md", "CC-BY-4.0"],
    "hashicorp/terraform": ["website/docs/", "mdx", "MPL-2.0"],
    "mdn/content": ["files/en-us/web/", "md", "CC-BY-SA-2.5 OR later"],
    "rust-lang/book": ["src/", "md", "MIT OR Apache-2.0"],
    "prometheus/docs": ["content/", "md", "Apache-2.0"],
    "pallets/flask": ["docs/", "rst", "BSD-3-Clause"],
    "pallets/click": ["docs/", "rst", "BSD-3-Clause"],
    "psf/requests": ["docs/", "rst", "Apache-2.0"],
    "rust-lang/reference": ["src/", "md", "MIT OR Apache-2.0"],
    "google/eng-practices": ["review/", "md", "CC-BY-3.0"],
}
DEPTH = {
    "rust-lang/book": 2500,
    "prometheus/docs": 1600,
    "pallets/flask": 1200,
    "pallets/click": 1000,
    "psf/requests": 1400,
    "rust-lang/reference": 1600,
    "google/eng-practices": 300,
}
TEST = {"prometheus/docs", "pallets/click", "python/cpython"}


def git(repo, *args, payload=None):
    return subprocess.run(
        ["git", "--git-dir", str(repo), *args], input=payload, stdout=subprocess.PIPE, check=True, timeout=540
    ).stdout


def materialize(d, project):
    sha = REVS[project]
    repo = d / "repos" / project
    if not (repo / "config").is_file():
        repo.mkdir(parents=True, exist_ok=True)
        git(repo, "init", "-q", "--bare")
        git(repo, "remote", "add", "origin", f"https://github.com/{project}.git")
    if git(repo, "remote", "get-url", "origin").decode().strip() != f"https://github.com/{project}.git":
        raise ValueError(project)
    if subprocess.run(["git", "--git-dir", str(repo), "cat-file", "-e", sha], capture_output=True).returncode:
        git(
            repo,
            "fetch",
            "--no-tags",
            f"--depth={DEPTH.get(project, 1)}",
            "--filter=blob:limit=240k" if project in DEPTH else "--filter=blob:none",
            "origin",
            sha,
        )
    times = git(repo, "show", "-s", "--format=%at %ct", sha).split()
    date = datetime.fromtimestamp(max(map(int, times)), UTC).isoformat()
    if date >= "2022-11-01":
        raise ValueError(project)
    prefix, ext, license_name = CATALOG[project]
    chunks = {}
    for line in git(repo, "ls-tree", "-r", sha).decode().splitlines():
        info, path = line.split("\t", 1)
        if not info.startswith("100644 blob "):
            continue
        if (
            path.startswith(prefix)
            and path.endswith("." + ext)
            and not re.search(
                r"(?i)(?:release|changelog|security|hacking|vulnerabil|attack|malware|firearm|vendor/|node_modules|/news/|/migration/)",
                path,
            )
        ):
            chunks[path] = info.split()[-1]
    if project not in DEPTH:
        blobs = list(set(chunks.values()))
        for i in range(0, len(blobs), 2000):
            git(
                repo,
                "fetch",
                "--quiet",
                "--no-tags",
                "--no-write-fetch-head",
                "--recurse-submodules=no",
                "origin",
                "--stdin",
                payload=("\n".join(blobs[i : i + 2000]) + "\n").encode(),
            )
    dest = d / "indexes" / (project.replace("/", "_") + ".json")
    dest.write_text(
        json.dumps({"project": project, "snapshot": date, "sha": sha, "license": license_name, "files": chunks})
    )
    logging.info("%s %d files", project, len(chunks))


def fetch(folder):
    d = folder / "edition"
    (d / "indexes").mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        jobs = {pool.submit(materialize, d, p): p for p in CATALOG}
        for f in concurrent.futures.as_completed(jobs):
            try:
                f.result()
            except Exception:
                logging.exception("Failed %s", jobs[f])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    fetch(Path(sys.argv[1]))
