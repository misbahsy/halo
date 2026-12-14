"""Secondary diagnostic: use the JFLEG authors' scorer on the filtered subset."""

import ast
import hashlib
import json
import logging
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from eval10 import MODELS
from reader import read
from sacrebleu.tokenizers.tokenizer_13a import Tokenizer13a
from sources10 import JF

DIGEST = "b8bf3605b3c23a899734b406855dcfd8404ec7d8aa84cdfb25114439e5af9c29"


def compare(folder):
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/keisks/jfleg/{JF}/eval/gleu.py", timeout=20) as f:
        source = f.read()
    if hashlib.sha256(source).hexdigest() != DIGEST:
        raise ValueError("Unexpected scorer")
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "gleu.py"
        script.write_bytes(source)
        tokenize = Tokenizer13a()
        rows = read(folder, "jf10.key")

        def save(name, lines):
            if len(lines) != len(rows):
                raise ValueError(name)
            path = Path(tmp) / name
            path.write_text("".join(tokenize(" ".join(s.split())) + "\n" for s in lines))
            return str(path)

        src, *refs = [save(str(i), col) for i, col in enumerate(zip(*rows, strict=True))]
        hyps = {m: save(m, [r["text"] for r in read(folder, "jf10." + m)]) for m in MODELS}
        files = {"copy": src, **hyps}
        args = [sys.executable, "-I", str(script), "-s", src, "-r", *refs, "--hyp", *files.values()]
        lines = subprocess.check_output(args, text=True, timeout=120).splitlines()
        if lines[::2] != list(files.values()):
            raise ValueError("Unexpected report")
        return {m: 100 * float(ast.literal_eval(line)[0][0]) for m, line in zip(files, lines[1::2], strict=True)}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    report = compare(folder)
    logging.info("%s", report)
    (folder / "folio10.gleu.json").write_text(json.dumps(report, indent=2) + "\n")
