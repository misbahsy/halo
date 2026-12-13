"""Prevent false wins from presentation bias or dropped technical conditions."""

import pytest
from desk import check
from reader import verdict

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
