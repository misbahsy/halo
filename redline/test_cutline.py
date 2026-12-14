"""Tests for duplicate screening and contrasts under clustered sampling."""

import numpy as np
import pytest
from score8 import ci, diagnostics, samples, sari
from split8 import Index

pytestmark = pytest.mark.cpu


def test_near_copy_detected_despite_no_shared_twelve_word_span():
    index = Index()
    index.add("A large table keeps each record in a different row for each new customer.")
    assert index.collides("A large table keeps each record in a different row for every single customer.")
    assert not index.collides("A small table can fit only a few plates.")


def test_complete_reconstruction_and_matched_cluster_draws():
    pytest.importorskip("sacrebleu")
    rows = [
        {
            "rough": "An extremely long time ago, on a bright sunny morning, Jo went home.",
            "target": "One sunny day, Jo went home.",
            "project": "one",
            "file": str(i // 2),
        }
        for i in range(4)
    ]
    matrix = samples(rows)
    assert matrix.shape == (10001, 4)
    assert np.all(matrix[5001:, 0] == matrix[5001:, 1])
    assert np.any(matrix[1:5001, 0] != matrix[1:5001, 1])
    outputs = [{"text": r["target"], "stop": "stop"} for r in rows]
    scores, _ = sari(rows, outputs, matrix)
    assert np.allclose(scores, 100)
    assert ci(scores - scores)["file95"] == [0, 0]
    with pytest.raises(ValueError):
        sari(rows, outputs[:-1], matrix)


def test_missing_literal_and_truncated_output_are_counted():
    rows = [{"rough": "Use --limit 20. Never skip ID.", "target": "Use --limit 20. Never skip ID."}]
    obs = diagnostics(rows, [{"text": "Use --limit 10.", "stop": "length"}])
    assert obs["n"] == obs["incomplete"] == obs["literals"] == obs["cues"] == 1


def test_fallback_never_uses_invented_switch():
    from routes9 import choose  # noqa: PLC0415

    doc = "It is important to set the --ttl flag to 60."
    first = {"text": doc, "stop": "stop"}
    good = {"text": "Set --ttl to 60.", "stop": "stop"}
    bad = {"text": "Set --cache-ttl to 60.", "stop": "stop"}
    assert choose(doc, first, bad) == (first, "original")
    assert choose(doc, bad, good) == (good, "retry")
    assert choose(doc, good, bad) == (good, "first")
