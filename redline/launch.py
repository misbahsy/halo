"""Launch the private Inkling pilot from MPL mini with modal run redline/launch.py."""

import json
import logging
import subprocess
import sys
import urllib.request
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


@app.function(
    image=image.add_local_file(HERE / "author.py", "/opt/redline/author.py").add_local_file(
        HERE / "review.py", "/opt/redline/review.py"
    ),
    gpu="H100",
    cpu=6,
    memory=49152,
    timeout=1200,
    retries=0,
    max_containers=1,
)
def make_inputs(shortlist: str, module: str = "author") -> str:
    if module not in ("author", "review"):
        raise ValueError(module)
    source = Path("/tmp/shortlist.jsonl")
    source.write_text(shortlist)
    output = Path("/tmp/prompts.jsonl")
    subprocess.run([sys.executable, f"/opt/redline/{module}.py", str(source), str(output)], check=True)
    return output.read_text()


@app.local_entrypoint()
def inputs(folder: str):
    path = Path(folder)
    result = make_inputs.remote((path / "review.jsonl").read_text())
    (path / "prompts.jsonl").write_text(result)


@app.function(
    image=image.add_local_file(HERE / "train.py", "/opt/redline/train.py"),
    gpu="H200",
    cpu=8,
    memory=98304,
    timeout=5400,
    max_containers=1,
    retries=0,
    volumes={"/mnt/redline": cache},
)
def fit(selected: str, name: str, method: str = "sft"):
    if method not in ("sft", "smpo", "aligned", "cutline", "lineedit"):
        raise ValueError(method)
    if not name.isalnum():
        raise ValueError("Use a short alphanumeric run name")
    source = Path(f"/tmp/{name}.jsonl")
    source.write_text(selected)
    output = Path("/mnt/redline/runs") / name
    subprocess.run([sys.executable, "/opt/redline/train.py", str(source), str(output), method], check=True)
    cache.commit()


@app.local_entrypoint()
def train(folder: str, name: str, method: str = "sft"):
    fit.remote((Path(folder) / "selected.jsonl").read_text(), name, method)


@app.local_entrypoint()
def review(folder: str):
    path = Path(folder)
    pool = {r["id"]: r for r in map(json.loads, (path / "review.jsonl").read_text().splitlines())}
    items = [
        {**p, "target": pool[p["id"]]["target"]}
        for p in map(json.loads, (path / "prompts.jsonl").read_text().splitlines())
        if "reject" not in p["input"][:25].lower()
    ]
    result = make_inputs.remote(json.dumps(items), "review")
    (path / "verdicts.json").write_text(result)


@app.function(
    image=image.add_local_file(HERE / "compare.py", "/opt/redline/compare.py"),
    gpu="H200",
    cpu=8,
    memory=98304,
    timeout=900,
    max_containers=1,
    retries=0,
    volumes={"/mnt/redline": cache},
)
def sample(name: str, heldout: str) -> str:
    if not name.isalnum():
        raise ValueError("Invalid run name")
    source = Path("/tmp/heldout.json")
    source.write_text(heldout)
    output = Path("/tmp/examples.json")
    run = Path("/mnt/redline/runs") / name / "adapter"
    subprocess.run([sys.executable, "/opt/redline/compare.py", str(run), str(source), str(output)], check=True)
    return output.read_text()


@app.local_entrypoint()
def compare(folder: str, name: str):
    path = Path(folder)
    rows = list(map(json.loads, (path / "holdout.jsonl").read_text().splitlines()))
    (path / f"examples-{name}.json").write_text(sample.remote(name, json.dumps({"holdout": rows})))


GUIDES = [
    [
        "petergyang/no-ai-slop",
        "000650b156983f5159695b441477f4e63b25dc85",
        "skills/no-ai-slop/SKILL.md",
        "skills/no-ai-slop/eval.md",
    ],
    [
        "hardikpandya/stop-slop",
        "8da1f030185bdfe8471220585162991eaeb970e9",
        "SKILL.md",
        "references/phrases.md",
        "references/structures.md",
        "references/examples.md",
    ],
]


@app.local_entrypoint()
def skills(folder: str):
    path = Path(folder)
    rows = list(map(json.loads, (path / "holdout.jsonl").read_text().splitlines()))
    guides = {}
    for repo, revision, *files in GUIDES:
        content = []
        for file in files:
            url = f"https://raw.githubusercontent.com/{repo}/{revision}/{file}"
            with urllib.request.urlopen(url, timeout=20) as stream:
                content.append(stream.read().decode("utf-8"))
        guides[repo.split("/")[-1]] = "\n\n".join(content)
    payload = json.dumps({"holdout": rows, "guides": guides})
    (path / "examples-skills.json").write_text(sample.remote("skills", payload))


@app.function(
    image=image.add_local_file(HERE / "writer.py", "/opt/redline/writer.py"),
    gpu="H200",
    volumes={"/mnt/redline": cache},
    timeout=1500,
    cpu=8,
    memory=98304,
    max_containers=6,
    retries=0,
)
def generate(request: str, run: str):
    if not run.isalnum():
        raise ValueError(run)
    task = Path("/tmp/task.json")
    task.write_text(request)
    output = Path("/tmp/result.json")
    subprocess.run([sys.executable, "/opt/redline/writer.py", str(task), run, str(output)], check=True)
    return output.read_text()


def queue(folder: str, name: str, run: str = "base", guide: str = ""):
    path = Path(folder)
    spec = json.loads((path / f"{name}.request.json").read_text())
    if guide:
        repo, revision, *files = next(r for r in GUIDES if r[0].endswith("/" + guide))
        content = []
        for file in files:
            with urllib.request.urlopen(
                f"https://raw.githubusercontent.com/{repo}/{revision}/{file}", timeout=20
            ) as stream:
                content.append(stream.read().decode())
        pre = (
            "\n\n".join(content)
            + "\n\n## Current task\nUse the guidance above. Return only the finished text, without notes, self-evaluation, or a change summary.\n\n"
        )
        spec["prompts"] = [pre + p for p in spec["prompts"]]
        spec["batch"] = 8
    dest = path / f"{name}.{run}{guide}.json"
    if dest.exists():
        raise FileExistsError(dest)
    return dest, generate.spawn(json.dumps(spec), run)


@app.local_entrypoint()
def write(folder: str, name: str, run: str = "base", guide: str = ""):
    guides = ["", "stop-slop", "no-ai-slop"] if guide == "all" else [guide]
    calls = [queue(folder, n, run, g) for g in guides for n in name.split(",")]
    errors = []
    for dest, job in calls:
        try:
            dest.write_text(job.get())
        except Exception as exc:
            errors.append(exc)
    if errors:
        raise ExceptionGroup("Writer job failures", errors)


@app.local_entrypoint()
def edit(source: str, dest: str, run: str, mode: str = "edit"):
    """Write a separate file. Only the named input text goes to the inference container."""
    instructions = {
        "edit": "Rewrite this in plain English. Keep the facts and the author's voice. Return only the revision.",
        "draft": "Write a clear standalone paragraph from these notes. Use only the facts supplied. Return only the paragraph.",
        "proof": "Proofread only. If it is already clear, return the original exactly. No commentary.",
    }
    original = Path(source).read_text()
    output = Path(dest)
    if output.exists():
        raise FileExistsError(output)
    if not original.strip() or len(original.split()) > 250:
        raise ValueError("Supply a nonempty passage of at most 250 words")
    sys.path.insert(0, str(HERE))
    from editor_profile import PROFILE  # noqa: PLC0415
    from lessons import PRESS  # noqa: PLC0415
    from recast import NOTES, anchors, from_notes  # noqa: PLC0415

    desk = run == "desk11"
    if desk:
        from desk11 import TASKS, general_risk  # noqa: PLC0415

        if mode not in TASKS:
            raise ValueError("Choose a Desk task: " + ", ".join(TASKS))
        run = TASKS[mode]
    if mode in ("cutline", "notes", "copyedit", "safe", "retry"):
        from cutline import input_text  # noqa: PLC0415

        prompt = input_text("proof" if mode == "copyedit" else mode, original)
    elif mode in ("general", "clarity", "fluency", "simplify", "correct", "natural"):
        from folio import EDIT, FLUENT, RUBRIC, SLASH, TASK  # noqa: PLC0415

        prompt = {
            "general": EDIT,
            "clarity": RUBRIC.format("clarity"),
            "fluency": RUBRIC.format("fluency"),
            "simplify": TASK,
            "correct": FLUENT,
            "natural": SLASH,
        }[mode] + original
    elif mode == "recast":
        outline = {"prompts": [NOTES + original], "params": {"max_tokens": 512}}
        note = json.loads(generate.remote(json.dumps(outline), "base"))[0]
        prompt = from_notes(original, note)
        if prompt.endswith(original):
            logging.warning("Incomplete notes: using the full draft")
    elif mode == "tight":
        from tight import prompt as concise  # noqa: PLC0415

        prompt = concise(original)
    elif mode in ("press", "brief"):
        prompt = (PRESS if mode == "press" else PROFILE) + "Edit this for a developer:\n\n" + original
    else:
        prompt = instructions[mode] + "\n\n" + original
    request = {
        "prompts": [prompt],
        "params": {"max_tokens": {"tight": 180, "recast": 512, "retry": 320}.get(mode, 600)},
    }
    if desk and mode == "general":
        from plain11 import PLAIN  # noqa: PLC0415

        request["prompts"] = [PLAIN + original]
    if desk and mode in ("general", "natural"):
        request["params"]["max_tokens"] = 512
    answer = json.loads(generate.remote(json.dumps(request), run))[0]
    if desk and mode == "general":
        if general_risk(original, answer):
            logging.info("Retrying with a lighter edit.")
            request["prompts"] = [prompt]
            answer = json.loads(generate.remote(json.dumps(request), "base"))[0]
    elif desk and run == "base":
        from guard8 import risk  # noqa: PLC0415

        if risk(original, answer):
            logging.info("Checking an alternative for an incomplete edit or changed literal.")
            answer = json.loads(generate.remote(json.dumps(request), "cut08"))[0]
    if mode == "retry" or (desk and mode == "natural"):
        from routes9 import choose, retry  # noqa: PLC0415

        if retry(original, answer):
            alternate = json.loads(generate.remote(json.dumps(request), "base"))[0]
            answer, route = choose(original, answer, alternate)
            logging.info("Second pass decision: %s", route)
            if route == "original":
                logging.warning("Withholding both edits; saving the original.")
                with output.open("x") as out:
                    out.write(original)
                return
    if mode == "safe" or desk:
        from guard8 import risk  # noqa: PLC0415

        reason = general_risk(original, answer) if desk and mode == "general" else risk(original, answer)
        if reason:
            logging.warning("Edit withheld (%s); saving the original.", reason)
            with output.open("x") as out:
                out.write(original)
            return
    if not answer["text"] or answer["stop"] != "stop":
        raise ValueError("Incomplete generation")
    if anchors(original) - anchors(answer["text"]):
        logging.warning("Check for omitted numbers, options or code before using the draft.")
    with output.open("x") as out:
        out.write(answer["text"] + "\n")


@app.local_entrypoint()
def matched(folder: str, run: str):
    """Schedule control and adapter together for three seeded batch orderings."""
    tasks = [queue(folder, f"rep{seed}", name) for seed in (42, 43, 44) for name in ("base", run)]
    failures = []
    for dest, job in tasks:
        try:
            data = job.get()
            if len(json.loads(data)) != 300:
                raise ValueError(dest)
            with dest.open("x") as f:
                f.write(data)
        except Exception as exc:
            failures.append(exc)
    if failures:
        raise ExceptionGroup("Matched study", failures)


@app.local_entrypoint()
def paired(folder: str, name: str, run: str):
    """Compare one adapter and the base model in one Modal app."""
    tasks = [queue(folder, name, candidate) for candidate in ("base", run)]
    for dest, job in tasks:
        data = job.get()
        with dest.open("x") as out:
            out.write(data)
