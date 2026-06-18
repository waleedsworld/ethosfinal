"""Unit tests for components.image_selector.ImageSelector."""

from collections import defaultdict

import pytest

from components.image_selector import ImageSelector
from config import ALGORITHM_PARAMS


@pytest.fixture
def selector():
    return ImageSelector(dict(ALGORITHM_PARAMS))


@pytest.fixture
def available_images():
    return {
        "classic": ["c1.jpg", "c2.jpg"],
        "modern": ["m1.jpg"],
        "street": ["s1.jpg", "s2.jpg"],
    }


def test_select_image_returns_a_known_image_and_marks_it_shown(selector, available_images):
    img = selector.select_image(available_images, "classic")
    assert img in available_images["classic"]
    assert img in selector.shown_images


def test_select_image_never_repeats_within_a_style(selector, available_images):
    first = selector.select_image(available_images, "classic")
    second = selector.select_image(available_images, "classic")
    assert {first, second} == set(available_images["classic"])
    # Style is now exhausted; a third request yields None.
    assert selector.select_image(available_images, "classic") is None


def test_select_image_returns_none_for_empty_style(selector):
    assert selector.select_image({"empty": []}, "empty") is None


def test_calculate_exploration_scores_covers_all_styles(selector, available_images):
    style_scores = defaultdict(float)
    interaction = defaultdict(int)
    last_shown = defaultdict(float)

    scores, current_time = selector.calculate_exploration_scores(
        available_images, style_scores, interaction, last_shown
    )

    assert set(scores.keys()) == set(available_images.keys())
    # Every exploration score is non-negative and includes the exploration bonus.
    for style, score in scores.items():
        assert score >= 0
    assert current_time > 0


def test_exploration_bonus_favours_unseen_styles(selector, available_images):
    style_scores = defaultdict(float)
    last_shown = defaultdict(float)
    interaction = defaultdict(int)
    interaction["classic"] = 10  # heavily interacted with

    scores, _ = selector.calculate_exploration_scores(
        available_images, style_scores, interaction, last_shown
    )
    # The untouched style carries a larger exploration bonus than the
    # heavily-interacted one when base scores are equal.
    assert scores["modern"] > scores["classic"]


def test_select_style_returns_a_valid_key(selector, available_images):
    scores = {"classic": 1.0, "modern": 2.0, "street": 0.5}
    chosen = selector.select_style(scores, available_images)
    assert chosen in available_images


def test_select_style_handles_all_zero_scores(selector, available_images):
    scores = {style: 0.0 for style in available_images}
    chosen = selector.select_style(scores, available_images)
    assert chosen in available_images
