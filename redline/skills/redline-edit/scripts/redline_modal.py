"""Run one documentation edit from the user's Modal account."""

import hashlib
import logging
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("redline-docs")
volume = modal.Volume.from_name("halo-redline-cache", create_if_missing=True, version=2)
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"HF_HOME": "/mnt/redline/hf", "HF_HUB_DISABLE_TELEMETRY": "1"})
)


@app.function(image=image, volumes={"/mnt/redline": volume}, gpu="H200", cpu=8, memory=98304, timeout=1200, retries=0)
def revise(text, mode):
    from huggingface_hub import hf_hub_download  # noqa: PLC0415

    runner = Path(
        hf_hub_download(
            "misbahsy/redline-docs",
            "redline.pyz",
            repo_type="dataset",
            revision="2c4bd4bf34e53fcf7ac63d396173050f7847888f",
            token=False,
        )
    )
    if (
        hashlib.sha256(runner.read_bytes()).hexdigest()
        != "b72fff19db9329e12db0c147dd0fd5dd46bb8248d2baf86744d036dfbad5c95e"
    ):
        raise ValueError("Runner checksum mismatch")
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "draft", Path(d) / "revision"
        src.write_text(text)
        subprocess.run(
            [sys.executable, str(runner), "--source", str(src), "--dest", str(dst), "--mode", mode], check=True
        )
        return dst.read_text()


@app.local_entrypoint()
def main(source: str, dest: str, mode: str = "edit"):
    src, dst = Path(source), Path(dest)
    text = src.read_text()
    if mode not in ("edit", "proof") or not text.strip() or len(text.split()) > 250:
        raise ValueError("Use edit or proof and one paragraph (1–250 words).")
    if dst.exists():
        raise FileExistsError(dst)
    result = revise.remote(text, mode)
    with dst.open("x") as output:
        output.write(result)
    if text.strip() == result.strip():
        logging.info("Unchanged. Check the job log for a withheld edit.")
