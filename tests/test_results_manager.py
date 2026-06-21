"""Unit tests for components.results_manager.ResultsManager."""

import pytest

from components.results_manager import ResultsManager


@pytest.fixture
def manager():
    return ResultsManager()


def test_empty_scores_returns_empty_list(manager):
    assert manager.normalize_scores({}) == []


def test_all_zero_scores_returns_sorted_pairs_untouched(manager):
    scores = {"classic": 0.0, "modern": 0.0}
    result = manager.normalize_scores(scores)
    assert sorted(style for style, _ in result) == ["classic", "modern"]
    assert all(value == 0.0 for _, value in result)


def test_top_score_normalizes_to_ten(manager):
    scores = {"classic": 5.0, "modern": 2.5, "street": 1.0}
    result = manager.normalize_scores(scores)
    # Highest raw score maps to 10 after normalisation.
    assert result[0][0] == "classic"
    assert result[0][1] == pytest.approx(10.0)


def test_returns_at_most_two_styles(manager):
    scores = {"a": 4.0, "b": 3.0, "c": 2.0, "d": 1.0}
    result = manager.normalize_scores(scores)
    assert len(result) == 2
    assert [s for s, _ in result] == ["a", "b"]


def test_results_are_sorted_descending(manager):
    scores = {"low": 1.0, "high": 9.0}
    result = manager.normalize_scores(scores)
    assert result[0][0] == "high"
    assert result[0][1] >= result[1][1]


def test_negative_scores_normalized_by_magnitude(manager):
    # max abs score is 4 (from -4), so it scales by 4.
    scores = {"liked": 2.0, "hated": -4.0}
    result = manager.normalize_scores(scores)
    values = dict(result)
    assert values["liked"] == pytest.approx(5.0)
    assert values["hated"] == pytest.approx(-10.0)
