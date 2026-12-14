"""Mine and index genuine historical revisions from additional manuals."""

import concurrent.futures
import json
import logging
import re
import sys
from pathlib import Path

from gate8 import HISTORY
from library import CATALOG, REVS, git
from mine import fingerprint, revisions
from reader import read
from revision import request

MORE = {
    "docker/docs": 3000,
    "django/django": 6000,
    "sphinx-doc/sphinx": 2500,
    "numpy/numpy": 2800,
    "pandas-dev/pandas": 2500,
    "rust-lang/cargo": 2300,
    "nodejs/node": 3500,
    "scikit-learn/scikit-learn": 3000,
    "kubernetes/website": 2200,
}


def history(d, project):
    repo = d / "repos" / project
    sha = REVS[project]
    info = read(d / "indexes", project.replace("/", "_"))
    prefix, ext, _ = CATALOG[project]
    git(repo, "fetch", "--quiet", "--no-tags", f"--depth={MORE[project]}", "--filter=blob:none", "origin", sha)
    log = git(
        repo, "log", "--no-renames", "--no-merges", "--no-abbrev", "--format=", "--raw", sha, "--", prefix + "*." + ext
    )
    ids = sorted(set(re.findall(rb"\b[0-9a-f]{40}\b", log)) - {b"0" * 40})
    for i in range(0, len(ids), 1200):
        git(
            repo,
            "fetch",
            "--quiet",
            "--no-tags",
            "--no-write-fetch-head",
            "--recurse-submodules=no",
            "origin",
            "--stdin",
            payload=b"\n".join(ids[i : i + 1200]) + b"\n",
        )
    out = [
        dict(row, project=project, id=fingerprint(row["target"]), mode="history", license=info["license"])
        for row in revisions(repo, info)
    ]
    logging.info("%s %d revisions from %d blobs", project, len(out), len(ids))
    return out


def main(folder):
    d = folder / "edition"
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        jobs = [ex.submit(history, d, p) for p in MORE]
        results = [j.result() for j in jobs]
    pool = {r["id"]: r for rows in results for r in rows}
    rows = list(pool.values())
    (d / "real.json").write_text(json.dumps(rows))
    request(folder, "real8", [HISTORY + "BEFORE:\n" + r["rough"] + "\nAFTER:\n" + r["target"] for r in rows], 5)
    logging.info("%d candidate human revisions", len(rows))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]))
