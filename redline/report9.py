"""Offline display of paired inputs with the same instruction and all follow-up scores."""

import sys
from pathlib import Path

from reader import read
from report8 import LABELS, render
from routes9 import choose
from switch import cases


def build(folder):
    names = {**LABELS, "line09": "Line edit 09"}
    rendered = {n: names[n] for n in ("cut08", "line09", "base", "cadence", "nemo")}
    rendered["retry"] = "Cutline + retry"
    paired = read(folder, "switch.report")
    switches = [["Editor", "Archive intact", "Draft shortened", "Both", "Flags on archive"]]
    cards = [
        {
            "orig": r["target"],
            "draft": r["rough"],
            "url": r["source"],
            "source": r["project"] + " contributors · " + r["license"],
        }
        for _, _, r in cases(folder)
    ]
    outputs = {}
    for name, label in rendered.items():
        s = paired[name]
        switches.append([label, s["intact"], s["shorter"], s["both"], s["literal_on_clean"]])
        if name != "retry":
            rough = {k: read(folder, k + "." + name) for k in ("cut8", "line9")}
            outputs[name] = [
                (c, rough[k][i]) for (k, i, _), c in zip(cases(folder), read(folder, "switch." + name), strict=True)
            ]
        else:
            outputs[name] = [
                (choose(card["orig"], a, b)[0], choose(card["draft"], x, y)[0])
                for card, (a, x), (b, y) in zip(cards, outputs["cut08"], outputs["base"], strict=True)
            ]
        for c, (a, b) in zip(cards, outputs[name], strict=True):
            c[name] = [a["text"], b["text"]]
    line = read(folder, "line9.report")
    trial = [["Editor", "Drafts · 120", "Copies · 120", "Clean · 40", "Recovery · 40", "Flags · 200"]]
    main = read(folder, "cut8-cut08-line09.report")
    asset = read(folder, "asset-cut08-line09.report")
    transfer = read(folder, "itera.report")["all"]
    general = [["Editor", "Main drafts", "Real edits", "ASSET", "IteraTeR"]]
    for name, label in names.items():
        r = line["assistant"][name]
        trial.append(
            [
                label,
                round(r["sari"], 2),
                r["copies"],
                line["proof"][name]["exact"],
                line["clutter"][name]["exact"],
                line["all"][name]["literals"],
            ]
        )
        general.append(
            [
                label,
                *[
                    round(t[name]["sari"], 2) if name in t else "—"
                    for t in (main["assistant"], main["history"], asset, transfer)
                ],
            ]
        )
    render(
        folder,
        "report9.html",
        "redline-restraint.html",
        {"switches": switches, "trial": trial, "general": general, "labels": rendered, "cards": cards},
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
