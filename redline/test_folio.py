"""Reader study safeguards. Never save test votes in a live study."""

import json
from collections import Counter

import pytest
from blind10 import RIVALS, assign, tally

pytestmark = pytest.mark.cpu


def test_complete_balanced_opponents():
    plan = assign("fixed fixture")
    matchups = set()
    for label in "ABC":
        cards = plan[label]
        assert len({i for i, _, _ in cards}) == 30
        assert Counter((n, side) for _, n, side in cards) == {(m, p): 5 for m in RIVALS for p in [0, 1]}
        matchups.update((i, m) for i, m, _ in cards)
    assert len(matchups) == 90


def test_reject_duplicate_panel_and_pilot(tmp_path):
    f = tmp_path / "folio"
    f.mkdir()
    k = {str(i): {"task": i, "rival": m, "side": s, "label": "A"} for i, m, s in assign("fixed fixture")["A"]}
    (f / "private-key.json").write_text(json.dumps(k))
    votes = {token: {"vote": "AB"[r["side"]]} for token, r in k.items()}
    ballot = tmp_path / "fixture.json"
    ballot.write_text(json.dumps({"label": "A", "votes": votes}))
    results = tally(tmp_path, [ballot])
    assert all(r["win"] == 10 and r["loss"] == 0 for r in results["comparisons"].values())
    with pytest.raises(ValueError):
        tally(tmp_path, [ballot, ballot])
    ballot.write_text(json.dumps({"label": "pilot", "votes": votes}))
    with pytest.raises(ValueError):
        tally(tmp_path, [ballot])
