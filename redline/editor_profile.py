"""Exploratory, single-pass editing profile. Compare it on both frozen and tuned weights."""
import json
import sys
from pathlib import Path

from reader import read

PROFILE = """Edit as the person who wrote the draft. Imagine one reader asked you about this and is waiting for the answer.

Read once for the point. Set aside the wording. Write the answer afresh, beginning with the useful part.
If the draft is advice, say what to do and put each exception beside the action it changes.
If it is an explanation, let the reader see what happens and why. If it is a story, keep the telling detail.
Preserve the speaker's viewpoint, names, literal commands, quantities, uncertainty and all facts.
Give the reader credit: make each point once. End the moment there's nothing new to say.
Use ordinary words. Let short sentences sit beside longer ones. No stock opening, recap or moral.
Don't add personal history, new examples or chatty decorations. Don't talk about the edit.
Follow the assignment below. If asked only to proofread and there are no errors, copy the text exactly.
Return the finished writing only.

"""


def prepare(folder):
    for src,dest in (("public","rewrite"),("desk","practice")):
        data=read(folder,src+".request")
        data["prompts"]=[PROFILE+p for p in data["prompts"]]
        if src=="desk":
            data["prompts"].append(PROFILE+"Edit this for a developer:\n\n"+(folder/"larch.txt").read_text())
        (folder/f"{dest}.request.json").write_text(json.dumps(data))


if __name__=="__main__":
    prepare(Path(sys.argv[1]))
