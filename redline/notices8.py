"""Keep upstream notices, source links and the nature of the changes beside the private data."""

import concurrent.futures
import json
import logging
import sys
import urllib.request
from pathlib import Path

from library import CATALOG, REVS
from pairs import read_rows
from reader import read

FILENAMES = {
    "django/django": "LICENSE LICENSE.python",
    "docker/docs": "LICENSE",
    "github/docs": "LICENSE LICENSE-CODE",
    "google/eng-practices": "LICENSE",
    "kubernetes/website": "LICENSE",
    "nodejs/node": "LICENSE",
    "numpy/numpy": "LICENSE.txt",
    "pallets/click": "LICENSE.rst docs/license.rst",
    "pallets/flask": "LICENSE.rst docs/license.rst",
    "pandas-dev/pandas": "LICENSE",
    "prometheus/docs": "LICENSE NOTICE",
    "psf/requests": "LICENSE NOTICE",
    "python/cpython": "LICENSE Doc/copyright.rst Doc/license.rst",
    "rust-lang/book": "COPYRIGHT LICENSE-APACHE LICENSE-MIT",
    "rust-lang/cargo": "LICENSE-APACHE LICENSE-MIT",
    "rust-lang/reference": "LICENSE-APACHE LICENSE-MIT",
    "scikit-learn/scikit-learn": "COPYING",
    "sphinx-doc/sphinx": "LICENSE",
}


def fetch(dest, project):
    links = []
    for name in FILENAMES[project].split():
        local = Path("notices") / project / name
        f = dest / local
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            with urllib.request.urlopen(
                f"https://raw.githubusercontent.com/{project}/{REVS[project]}/{name}", timeout=20
            ) as res:
                data = res.read()
            if not data.strip():
                raise ValueError(name)
            f.write_bytes(data)
        links.append(f"[{name}]({local})")
    return (
        f"- [{project} contributors](https://github.com/{project}/tree/{REVS[project]}) · {CATALOG[project][2]} · "
        + ", ".join(links)
    )


def notices(folder, dest):
    rows = read_rows(folder / "edition" / "selected.jsonl") + read(folder / "edition", "key")
    projects = sorted({r["project"] for r in rows})
    with concurrent.futures.ThreadPoolExecutor(5) as ex:
        tasks = [ex.submit(fetch, dest, p) for p in projects]
        lines = [job.result() for job in tasks]
    pre = """# Sources

Documentation by the contributors of the projects below. Each record gives the source URL, project, date and path. For history rows, use the commit link and the path to inspect the diff. Dates mark the commit or snapshot; the passage may be older. Notices correspond to the pinned project snapshots. Original rights remain with the respective authors.

Changes: excerpts selected, whitespace normalized and some markup removed. See the kind field for synthetic expansions, notes, filler and unchanged copies. Historical edits come from Git. The archived answers are not current guidance. No endorsement implied.

"""
    (dest / "SOURCES.md").write_text(pre + "\n".join(lines) + "\n")
    (dest / "sources.json").write_text(json.dumps({p: REVS[p] for p in projects}, indent=2) + "\n")
    logging.info("Notices for %s projects", len(lines))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    notices(folder, folder / "kit" / "data")
