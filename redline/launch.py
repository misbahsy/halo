"""Launch the private Inkling pilot from MPL mini with modal run redline/launch.py."""

import subprocess
import sys
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
app = modal.App("halo-redline")
cache = modal.Volume.from_name("halo-redline-cache", create_if_missing=True, version=2)
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env(
        {
            "PYTHONPATH": "/workspace",
            "CUDA_DEVICE_MAX_CONNECTIONS": "1",
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
            "HF_HOME": "/mnt/redline/hf",
            "HALO_DATA_ROOT": "/mnt/redline",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "PYTHONUNBUFFERED": "1",
        }
    )
    .add_local_file(HERE / "pilot.py", "/opt/redline/pilot.py")
    .add_local_file(HERE / "fixtures.py", "/opt/redline/fixtures.py")
)


@app.function(image=image, volumes={"/mnt/redline": cache}, timeout=900, cpu=4, memory=16384)
def prepare():
    subprocess.run([sys.executable, "/opt/redline/pilot.py", "prepare"], check=True)
    cache.commit()


@app.function(
    image=image,
    volumes={"/mnt/redline": cache},
    gpu="H200",
    timeout=900,
    cpu=8,
    memory=98304,
    max_containers=1,
    retries=0,
)
def smoke():
    subprocess.run([sys.executable, "/opt/redline/pilot.py", "smoke"], check=True)


@app.local_entrypoint()
def main(cpu_only: bool = False):
    prepare.remote()
    if not cpu_only:
        smoke.remote()
