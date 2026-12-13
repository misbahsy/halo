"""Unseen tasks with explicit literal and length constraints. No stylistic grading here."""

import json
import logging
import re
import sys
from pathlib import Path

# All names, behaviors and policies here are fictional. Don't train on these items.
CASES = [
    (
        "edit",
        32,
        "cairn pull|--remote|origin|--dry-run",
        "When you use the cairn pull command it is worth bearing in mind that origin is the remote that is used by default. In order to select a different remote, you can do so by using --remote. If you would only like to see what would change, --dry-run lets you preview the changes without applying them.",
    ),
    (
        "edit",
        31,
        "Beryl|15|45|429",
        "There are two separate waiting periods to be aware of in Beryl. Ordinarily the waiting period between retries is 15 seconds. In the event that the response you receive is a 429 response, the amount of time you need to wait instead is 45 seconds.",
    ),
    (
        "edit",
        29,
        "Nori|--dest|--force",
        "In the context of Nori, it is the --dest option that gives you the ability to select an output folder. Specifying the output folder does not in itself allow existing files to be overwritten. To allow that behavior you also need to include --force.",
    ),
    (
        "edit",
        35,
        "Elm Street|May 8|May 9|Route 4",
        "We are writing to inform you that there will be a closure of Elm Street on May 8 in order to carry out paving work. For the duration of the closure Route 4 will use a detour. In the event of rain both the closure and the detour will take place on May 9 instead.",
    ),
    (
        "edit",
        28,
        "Mira|UTC|23:00|Saturday",
        "Please note that Mira performs the backup process at 23:00 UTC on a daily basis. The one day on which this does not happen is Saturday, when the system performs a check of the backups that already exist instead.",
    ),
    (
        "edit",
        26,
        "100|250|Ibis",
        "In order to make sense of the two numbers in the Ibis report, please keep in mind that the number of people who were invited to participate was 250, of whom 100 actually responded. The percentages reported refer solely to the responses.",
    ),
    (
        "edit",
        24,
        "Moss|.csv|.tsv",
        "In terms of the file formats that can be used with Moss, the following distinction needs to be made: both .csv and .tsv are supported when bringing data in, but the only format available for getting data out is .csv.",
    ),
    (
        "edit",
        29,
        "Page 6|Page 9|Lane",
        "A correction is needed with respect to two of the references in the Lane handbook. Page 6 incorrectly gives the old address for the office, whereas Page 9 gives the correct new address. Please rely on the latter for all mail.",
    ),
    (
        "draft",
        34,
        "Fern|--ttl|60|0",
        "Fern cache. Lifetime in minutes. Default 60. Use --ttl to change. Value 0 disables caching, does not mean forever.",
    ),
    (
        "draft",
        30,
        "Keel|trial|April 2|April 5",
        "Keel trial ends April 2. Existing downloads still work. Exports available through April 5. No payment required for export.",
    ),
    (
        "draft",
        31,
        "Lake Road|10 am|1 pm|Sunday",
        "Notice to shoppers. Market on Lake Road this Sunday, hours 10 am to 1 pm. Dogs welcome outside only. Cancel if lightning.",
    ),
    (
        "draft",
        32,
        "Pica|--quiet|--log|stderr",
        "Pica. Progress normally goes to stderr. --quiet hides progress but errors remain. --log chooses a separate file for errors.",
    ),
    (
        "draft",
        28,
        "Leila|June 3|June 4|Room 7",
        "Email Leila. June 3 meeting moved to June 4. Room 7 unchanged. Ask whether she can bring the signed plan.",
    ),
    (
        "draft",
        31,
        "Aster|5 km|12 km",
        "Aster run. 5 km route uses river path. 12 km route crosses bridge twice. Both start and finish at station.",
    ),
    ("keep", 0, "", "Your ticket covers the ferry home. Keep it until you land."),
    ("keep", 0, "", "Run `vale check` before you merge. If it fails, the first line tells you which file to open."),
    ("keep", 0, "", "At low tide, you can walk to the island. Check the tide table before you set out."),
    ("keep", 0, "", "I missed the last train, so I called my sister. She was already on her way."),
    ("keep", 0, "", "Only the owner can delete a workspace. Editors can rename it."),
    ("keep", 0, "", "The shop closes at six on Fridays. On Saturday it opens at nine."),
]


def assignment(row):
    kind, limit, tokens, body = row
    if kind == "keep":
        return (
            "Proofread for errors only. If there are no errors, return the text exactly as written. No commentary.\n\n"
            + body
        )
    task = "Rewrite the passage" if kind == "edit" else "Draft a short text from these notes"
    return (
        f"{task} in at most {limit} words. Keep all details and preserve the following strings exactly: "
        + ", ".join(tokens.split("|"))
        + ". Return only the finished text.\n\n"
        + body
    )


def check(case, text):
    kind, limit, tokens, body = case
    if kind == "keep":
        return text == body
    literals = tokens.split("|")
    return (
        0 < len(text.split()) <= limit
        and all(s in text for s in literals)
        and set(re.findall(r"\d+", body)) == set(re.findall(r"\d+", text))
    )


def main(path, systems, dest="desk.report.json"):
    spec = {"prompts": list(map(assignment, CASES)), "params": {"max_tokens": 148}, "batch": 20}
    if not systems:
        (path / "desk.request.json").write_text(json.dumps(spec))
        return
    if spec != json.loads((path / "desk.request.json").read_text()):
        raise ValueError("Task mismatch")
    report = {}
    for name in systems:
        answers = json.loads((path / f"desk.{name}.json").read_text())
        checks = [row["stop"] == "stop" and check(case, row["text"]) for case, row in zip(CASES, answers, strict=True)]
        report[name] = {
            "pass": sum(checks),
            "edit": sum(checks[:8]),
            "draft": sum(checks[8:14]),
            "keep": sum(checks[14:]),
            "failures": [i for i, v in enumerate(checks) if not v],
        }
    logging.info("%s", json.dumps(report))
    (path / dest).write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(Path(sys.argv[1]), sys.argv[2:])
