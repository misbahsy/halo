"""Small development examples. Synthetic inputs only; no reference labels and no training."""

import json
import logging
import sys
from pathlib import Path

from folio import EDIT
from split8 import freeze

PLAIN = """Edit this passage for its intended reader. Return only the finished text.

Lead with the decision, action or fact the reader needs. Say it in the fewest ordinary words that sound natural in the author's voice. Cut throat-clearing, canned courtesy, vague commentary and repeated ideas. Use direct verbs and name who does what when the draft tells you. Keep useful context, warmth and personal details. Leave a sentence alone if you cannot improve it.
Preserve every fact, qualification, exception, deadline, number, name and exact code span. Keep uncertainty uncertain and promises no stronger than written. Add nothing. Preserve the original language and useful formatting.

Passage:
"""

DRAFTS = [
    "I wanted to take a moment to reach out and let you know that, due to the fact that the lift is currently out of service, we are going to be moving Thursday’s class to the library on the ground floor. We’ll still start at 6 pm. If you’ve already booked a place, there’s no need to do anything on your end. We don’t yet know whether the lift will be working by next week.",
    "We are excited to announce that, starting on 1 July, members will now have the ability to pause their subscription for up to 60 days at a time, provided that their account is not overdue. It is important to note that the pause does not apply to print delivery.",
    "The reason I'm writing is to see if it would be possible for you to take a look at the attached proof by noon on Friday. There's no need for you to worry about the photos at this point in time. Jo's checking those.",
    "In order to ensure that the import process completes successfully, it's essential that you run `sync --dry-run` before the first import. This step is optional for subsequent imports unless the schema has changed.",
    "I think we should probably hold off on shipping until we hear from Maya. She spotted a mismatch in 2 of the 18 invoices she checked. We don't yet know whether customers were charged twice.",
    "It is worth bearing in mind that some people may find the 8 am slot a bit challenging to make. If that is the case for you, feel free to join us at 4 pm instead, except on Wednesdays.",
    "When I was a kid, my father would let me hold the torch while he fixed the boiler. I wasn't much help, but it was the only time he ever let me stay up past ten.",
    "The library closes at 5 pm on Fridays.",
    "There are a number of reasons why the figures in this report may be subject to change. The main one is that we are still waiting for figures from 3 clinics. The estimate of 14% excludes those clinics.",
    "For anyone who may be wondering, the answer is no, you don't have to buy a new ticket. Your original ticket will be valid on any train after 7 pm tonight. You'll still need a reservation if you want a seat.",
]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    data = {"prompts": [p + s for p in (EDIT, PLAIN) for s in DRAFTS], "batch": 20, "params": {"max_tokens": 512}}
    freeze(Path(sys.argv[1]) / "plain11.request.json", json.dumps(data))
    freeze(Path(sys.argv[1]) / "plain11.drafts.json", json.dumps(DRAFTS))
