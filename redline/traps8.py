"""Separate test of who did what, when, and under what condition."""

import json
import logging
import sys
from pathlib import Path

from cutline import input_text
from desk import CASES
from questions import FACTS
from reader import read
from split8 import freeze

EXTRA = [
    (
        "When it comes to the subject of permissions, it is worth remembering that a board owner may invite a guest to a board. It is the guest, and not the owner, who has to accept the invitation within 48 hours.",
        [
            "Who can invite someone?|board owner|guest",
            "Who must accept?|guest|board owner",
            "What has a deadline?|acceptance|sending the invitation",
        ],
    ),
    (
        "As far as the relationship between the two services is concerned, it is important to be aware that Atlas reads jobs from Finch. It is also worth noting that Finch never reads jobs from Atlas, although it does read receipts from Atlas.",
        [
            "Who reads the jobs?|Atlas|Finch",
            "Who reads receipts?|Finch|Atlas",
            "Does Finch read jobs from Atlas?|no|yes",
        ],
    ),
    (
        "For the purpose of understanding the file size limit, it should be made clear that a file that is exactly 8 MB in size is accepted. Files larger than 8 MB are split. Splitting happens after compression, so the limit applies to the compressed size.",
        [
            "Is exactly 8 MB accepted without splitting?|yes|no",
            "Which size is checked?|compressed|uncompressed",
            "Which operation happens first?|compression|splitting",
        ],
    ),
    (
        "Whenever an item is moved between two folders, a notice is sent to the owner of the folder the item leaves. It is worth emphasizing that the owner of the destination folder gets no notice, unless the move fails. A failed move notifies both owners.",
        [
            "Who is notified on success?|source owner only|both owners",
            "Is the destination owner notified on failure?|yes|no",
            "Who is notified on failure?|both owners|destination owner only",
        ],
    ),
    (
        "In the interest of making the default behavior clear, the following distinction should be made. Omitting the limit asks the server to choose a page size. A limit of 0, on the other hand, asks it to return the item count alone, with no items.",
        [
            "What happens when limit is omitted?|server chooses size|count only",
            "Does a zero limit return items?|no|yes",
            "What does 0 request?|count only|default page",
        ],
    ),
    (
        "There is one particular case that warrants further explanation. If you don't set a region, Lark uses the account region. If you set a region that Lark does not recognize, it stops with an error instead of using the account region.",
        [
            "Which region is used if none is set?|account region|nearest region",
            "Does an unknown region fall back?|no|yes",
            "What happens with an unknown region?|error|success",
        ],
    ),
]


def prepare(folder):
    prompts = [input_text("notes" if c[0] == "draft" else "assistant", c[3]) for c in CASES]
    prompts.extend(input_text("assistant", s) for s, _ in EXTRA)
    freeze(
        folder / "traps8.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 220}, "batch": 24})
    )


def quiz(folder, models):
    from questions import RUBRIC  # noqa: PLC0415

    inputs = [c[3] for c in CASES] + [s for s, _ in EXTRA]
    texts = {"source": inputs, "blank": ["No details given."] * len(inputs)}
    for name in models:
        texts[name] = [r["text"] for r in read(folder, "traps8." + name)]
    prompts = []
    key = []
    # The six extra clean controls do not have factual questions.
    tests = FACTS + [[] for c in CASES if c[0] == "keep"] + [v for _, v in EXTRA]
    for name, passages in texts.items():
        for i, (s, facts) in enumerate(zip(passages, tests, strict=True)):
            for j, fact in enumerate(facts):
                q, a, b = fact.split("|")
                for x, y, k in [(a, b, "A"), (b, a, "B")]:
                    prompts.append(RUBRIC % (s, q, x, y))
                    key.append((name, i, j, k if name != "blank" else "U"))
    freeze(folder / "quiz8.key.json", json.dumps(key))
    freeze(folder / "quiz8.request.json", json.dumps({"prompts": prompts, "params": {"max_tokens": 5}}))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    folder = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(folder)
    else:
        quiz(folder, sys.argv[2:])
