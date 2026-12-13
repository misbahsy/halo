"""Tiny synthetic fixtures for the pipeline check. Do not use as evaluation data."""

import json
from pathlib import Path


def conversations():
    for program, option, count in [
        ("orbit", "--workers", 4),
        ("flint", "--jobs", 6),
        ("pine", "--concurrency", 8),
        ("tally", "--parallel", 2),
    ]:
        command = f"{program} sync {option} {count}"
        target = f"Run `{command}` to sync up to {count} files at once. The default is one file at a time."
        brief = (
            f"CLI: {program} sync. {option} N sets the maximum number of concurrent file transfers. "
            f"Default: 1. Example: {count}."
        )
        draft = (
            f"In order to unlock the ability to transfer up to {count} files simultaneously, "
            f"you can leverage the `{command}` command. It is important to note that by "
            "default the tool transfers one file at a time."
        )
        for request, answer in [
            (f"Write a quickstart paragraph from these notes:\n{brief}", target),
            (f"Edit this paragraph for a first-time user. Keep the command and default:\n{draft}", target),
            (
                f"Explain the flag to someone using the CLI for the first time.\n{brief}",
                f"`{option}` limits how many files can transfer at once. "
                f"With `{option} {count}`, the next file waits if {count} transfers are already running.",
            ),
            (f"Proofread this. Return the original if no edits are needed.\n{target}", target),
        ]:
            yield {"messages": [{"role": "user", "content": request}, {"role": "assistant", "content": answer}]}


def write_fixtures(path: Path) -> None:
    with path.open("w", encoding="utf-8") as output:
        for row in conversations():
            print(json.dumps(row), file=output)
