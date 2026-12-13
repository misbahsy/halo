"""The fixed public comparison. Do not train on the contents of these files."""

import hashlib
import json
import sys
from pathlib import Path


def public(path):
    source = (path / "prose-test.json").read_bytes()
    if hashlib.sha256(source).hexdigest() != "a2bf4686664f5ba19af364ec9cb4e4366e82aca5d27171a3cd0cf119ec2eee43":
        raise ValueError("Prose data changed")
    data = json.loads(source)
    return {"prompts": [data["instruction"] + row["draft"] for row in data["items"]], "params": {}}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "public.request.json").write_text(json.dumps(public(folder)))
