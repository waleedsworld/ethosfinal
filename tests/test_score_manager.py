"""Unit tests for components.score_manager.ScoreManager."""

import pytest

from components.score_manager import ScoreManager
from config import ALGORITHM_PARAMS


@pytest.fixture
def manager():
    return ScoreManager(dict(ALGORITHM_PARAMS))


def test_feedback_weight_like_and_dislike(manager):
    assert manager.get_feedback_weight("like") == ALGORITHM_PARAMS["W_LIKE"]
    assert manager.get_feedback_weight("dislike") == ALGORITHM_PARAMS["W_DISLIKE"]


def test_feedback_weight_unknown_defaults_to_like(manager):
    # Any unrecognised feedback falls back to the "like" weight.
    assert manager.get_feedback_weight("shrug") == ALGORITHM_PARAMS["W_LIKE"]


def test_calculate_decay_is_bounded(manager):
    import time

    now = time.time()
    # Never shown before -> ratio 0 -> clamped to the 0.5 floor.
    assert manager.calculate_decay("classic", now) == 0.5

    # Shown far in the past -> ratio huge -> clamped to the 1.0 ceiling.
    manager.style_last_shown["classic"] = now - 10 * 3600
    assert manager.calculate_decay("classic", now) == 1.0


def test_update_scores_like_increases_score(manager):
    weight = manager.update_scores("classic", "like")
    assert weight > 0
    assert manager.style_scores["classic"] > 0
    assert manager.style_interaction_count["classic"] == 1


def test_update_scores_dislike_is_negative(manager):
    weight = manager.update_scores("street", "dislike")
    assert weight < 0
    assert manager.style_scores["street"] < 0


def test_interaction_count_increments_across_calls(manager):
    manager.update_scores("modern", "like")
    manager.update_scores("modern", "like")
    manager.update_scores("modern", "like")
    assert manager.style_interaction_count["modern"] == 3


def test_diminishing_returns_on_repeated_likes(manager):
    # The interaction_factor shrinks with each interaction, so the adjusted
    # weight awarded on the second like is smaller than on the first.
    first = manager.update_scores("creative", "like")
    second = manager.update_scores("creative", "like")
    assert second < first


def test_other_styles_decay_when_a_different_style_is_updated(manager):
    manager.update_scores("classic", "like")
    score_before = manager.style_scores["classic"]
    # Updating a *different* style should decay classic's score downward.
    manager.update_scores("modern", "like")
    assert manager.style_scores["classic"] < score_before
