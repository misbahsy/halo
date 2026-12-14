"""Build the standalone evaluator without dependencies outside the stock Halo image."""

import hashlib
import logging
import sys
import zipfile
from pathlib import Path

MODULES = ("repeat8", "portable8", "guard8", "mine", "library", "snapshots", "reader", "writer", "pilot", "fixtures")


def pack(dest):
    with zipfile.ZipFile(dest, "w") as out:
        for name in (*MODULES, "run_redline"):
            file = Path(__file__).with_name(name + ".py")
            archive = "__main__.py" if name == "run_redline" else file.name
            out.writestr(zipfile.ZipInfo(archive), file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    logging.info("SHA256 %s", hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    pack(Path(sys.argv[1]))
