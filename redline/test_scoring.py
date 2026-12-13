"""Prevent false wins from presentation bias or dropped technical conditions."""

import pytest
from desk import check
from reader import verdict
from recast import from_notes

pytestmark = pytest.mark.cpu


def test_first_position_bias_cannot_win():
    assert verdict("A", "A")[0] == 0
    assert verdict("B", "B")[0] == 0
    assert verdict("A", "B")[0] == 1
    assert verdict("B", "A")[0] == -1
    assert verdict("A", "B because...")[0] == 0


def test_answer_with_wrong_number_or_missing_identifier_cannot_pass():
    task = ("edit", 15, "--after|--before", "Use --after 30 and --before 60.")
    assert check(task, "Set --after to 30 and --before to 60.")
    assert not check(task, "Set --after to 30 and --before to 90.")
    assert not check(task, "Set --after to 30 and finish before 60.")


def test_reconstruction_cannot_silently_drop_a_technical_exception():
    draft = "You can use --wait 30 to wait 30 seconds. With --wait 0 the timer is disabled."
    incomplete = {"stop": "stop", "text": "--wait 30: 30 seconds"}
    assert from_notes(draft, incomplete).endswith(draft)
    full = {"stop": "stop", "text": "--wait 30: 30 seconds; --wait 0 disables timer"}
    assert from_notes(draft, full).endswith(full["text"])
    assert from_notes(draft, {**full, "stop": "length"}).endswith(draft)
