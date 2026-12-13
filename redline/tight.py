"""Short developer notes: new, unscored examples for direct comparison and review."""

import json
import sys
from pathlib import Path

TIGHT = """Write the paragraph a developer would want beside the command. Lead with the behavior, not a setup. Keep each condition with the result it changes. Preserve all technical literals, quantities, units and exceptions. Use as few words as accuracy permits. Return only the paragraph, ideally under {budget} words.

"""
SAMPLES = [
    "When it comes to importing an archive in Hush, it is important to be aware of how existing entries are handled. By default the import leaves those entries alone. You can choose to replace entries that have the same key by passing --replace. Even when you choose this option, Hush will not touch any keys that are missing from the archive.",
    "There are a couple of things to know about Stripeleaf's cursor. The cursor returned by the API is valid for 15 minutes after the most recent successful request. Each successful request restarts this period. In the event that you send a request after the cursor expires, you receive a 410 response and need to start the export over.",
    "It is worth noting that, although you can make changes to the configuration file at any point, Vale does not automatically apply those changes to connections that are already open. Running vale reload will cause new connections to pick up the changes. If the new file is invalid the command fails and Vale continues using the old file.",
    "By default, the Shore client checks for messages every 5 seconds. While the disconnected state persists, the client doubles the interval after each failure until it reaches 80 seconds. Once the client successfully retrieves messages, even if the response is an empty list, it goes back to the original interval.",
    "One of the options available to you when using the Loom scheduler is the ability to set the --zone flag. The flag changes which local time the scheduler uses to interpret your schedule. It is important to understand that log timestamps will continue to be displayed in UTC regardless of the value of this flag.",
]


def prompt(text):
    return TIGHT.format(budget=max(24, round(0.48 * len(text.split())))) + text


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    drafts = [(folder / "larch.txt").read_text(), *SAMPLES]
    task = {"prompts": list(map(prompt, drafts)), "params": {"max_tokens": 180}}
    (folder / "tight.request.json").write_text(json.dumps(task))
