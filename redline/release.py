"""Export the two PEFT files from a completed private Modal run to a portable folder."""

import hashlib
import json
import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path

MODEL = "thinkingmachines/Inkling-2-Mini"
REVISION = "5703cc202c340ac1bfcaa761345d5fd4cfc1d21c"


def export(folder, run):
    if not run.isalnum():
        raise ValueError(run)
    prefix = [shutil.which("uvx") or str(Path.home() / ".local/bin/uvx"), "--python", "3.12", "modal", "volume"]
    volume = "halo-redline-cache"
    location = "/runs/" + run + "/adapter"
    data = subprocess.check_output([*prefix, "ls", volume, location], text=True)
    step = max(map(int, re.findall(r"checkpoint-(\d+)", data)))
    dest = folder / run
    dest.mkdir(parents=True, exist_ok=False)
    for file in ("adapter_model.safetensors", "adapter_config.json"):
        subprocess.run([*prefix, "get", volume, f"{location}/checkpoint-{step}/{file}", str(dest / file)], check=True)
    cfg = dest / "adapter_config.json"
    meta = json.loads(cfg.read_text())
    if meta["peft_type"] != "LORA" or meta["r"] != 16:
        raise ValueError("Unexpected adapter")
    meta.update(base_model_name_or_path=MODEL, revision=REVISION)
    cfg.write_text(json.dumps(meta, indent=2) + "\n")
    weights = (dest / "adapter_model.safetensors").read_bytes()
    header = json.loads(weights[8 : 8 + int.from_bytes(weights[:8], "little")])
    tensors = [v for k, v in header.items() if k != "__metadata__"]
    if max(v["data_offsets"][1] for v in tensors) + 8 + int.from_bytes(weights[:8], "little") != len(weights):
        raise ValueError("Incomplete file")
    digest = hashlib.sha256(weights).hexdigest()
    (dest / "SHA256SUMS").write_text(digest + "  adapter_model.safetensors\n")
    logging.info("%s %d tensors %s", dest, len(tensors), digest)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    export(Path(sys.argv[1]), sys.argv[2])
