"""Run CPU checks on a local disk snapshot, preserving filenames and symlinks."""

import io
import subprocess
import sys
import tarfile
from pathlib import Path

import modal

app = modal.App("halo-redline-checks")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"PYTHONPATH": "/tmp/halo:/tmp/halo/redline"})
)


@app.function(image=image, timeout=1500, cpu=6, memory=24576, retries=0)
def verify(snapshot: bytes):
    work = Path("/tmp/halo")
    work.mkdir()
    with tarfile.open(fileobj=io.BytesIO(snapshot)) as tar:
        tar.extractall(work, filter="data")
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    subprocess.run(["git", "add", "-f", "."], cwd=work, check=True)
    subprocess.run(["ruff", "check", "redline"], cwd=work, check=True)
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=short", "-m", "cpu", "tests/cpu/conventions", "redline/test_scoring.py"],
        cwd=work,
        check=True,
    )


@app.local_entrypoint()
def main():
    root = Path(__file__).resolve().parents[1]
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    paths = {root / name for name in files if name}
    paths.update(p for p in (root / "redline").iterdir() if p.suffix in {".py", ".md", ".html", ".json"})
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for p in sorted(paths):
            tar.add(p, arcname=str(p.relative_to(root)), recursive=False)
    verify.remote(buf.getvalue())
