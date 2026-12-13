"""Conventions and Redline scoring checks inside the matching training image."""

import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("halo-redline-checks")
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"PYTHONPATH": "/workspace:/workspace/redline"})
    .add_local_dir(Path(__file__).parent, remote_path="/workspace/redline", ignore=["__pycache__", "*.pyc"])
)


for tree in (
    "halo",
    "tests",
    "human-docs",
    "agent-docs",
    "examples",
    "scripts",
    "skills",
    "packages",
    "launcher-configs",
    ".github",
):
    image = image.add_local_dir(
        Path(__file__).parents[1] / tree, remote_path="/workspace/" + tree, ignore=["__pycache__", "*.pyc"]
    )
for file in ("AGENTS.md", "CLAUDE.md", "README.md", "pyproject.toml", "Makefile"):
    image = image.add_local_file(Path(__file__).parents[1] / file, remote_path="/workspace/" + file)


@app.function(image=image, timeout=480, cpu=6, memory=24576, retries=0)
def verify():
    subprocess.run(["ruff", "check", "redline"], cwd="/workspace", check=True)
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-m", "cpu", "tests/cpu/conventions", "redline/test_scoring.py"],
        cwd="/workspace",
        check=True,
    )


@app.local_entrypoint()
def main():
    verify.remote()
