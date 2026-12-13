"""Use the specialists' released briefs and their saved replies, without author names or targets."""

import json
import sys
from pathlib import Path

from archive import fetch

TWEETS = (
    "https://huggingface.co/datasets/poseljacob/tweet-human-vs-ai-v5/resolve/"
    "e31c49de50777fc188d217996922206bbc128463/eval_traces/writer_v5_eval_rest_final.json"
)
SCRIPTS = (
    "https://huggingface.co/datasets/swunicorn/ugc-script-arena-v1/resolve/"
    "053da9d79b147c5c19714007043376b27ae63cf3/test_arena.jsonl"
)


def collect(folder):
    tweets = json.loads(fetch(TWEETS))["results"]
    scripts = [json.loads(s) for s in fetch(SCRIPTS).decode().splitlines()]
    if (len(tweets), len(scripts)) != (71, 59):
        raise ValueError("Unexpected benchmark sizes")
    prompts = []
    rivals = []
    for r in tweets:
        task = "Write one short, natural tweet in your own words from these notes. Do not invent details. Output only the tweet."
        if r["post_type"] == "quote":
            task = "Write one short, natural quote-tweet comment based only on these notes. Output only your comment."
        prompts.append(task + "\n\n" + r["spark"])
        rivals.append({"tweet-v5": r["draft"]})
    for r in scripts:
        prompts.append(
            "Write just the words a creator would say in a short TikTok video. Stick to the brief.\n\n" + r["brief"]
        )
        rivals.append(
            {
                "ugc-first": r["writer_round3_drafts"][0],
                "ugc-picked": r["writer_round3_best_of_8"],
                "claude-social": r["claude_opus_5_5_blind"],
            }
        )
    if not all(isinstance(v, str) for r in rivals for v in r.values()):
        raise ValueError("Unexpected saved reply")
    (folder / "social.request.json").write_text(
        json.dumps({"prompts": prompts, "params": {"max_tokens": 200}, "batch": 24})
    )
    (folder / "social.rivals.json").write_text(json.dumps(rivals))


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
