"""Sanity checks on the configuration constants."""

from config import ALGORITHM_PARAMS, S3_CONFIG


def test_algorithm_params_present():
    expected = {
        "W_LIKE",
        "W_DISLIKE",
        "DECAY_FACTOR",
        "BASELINE",
        "RECENCY_WEIGHT",
        "EXPLORATION_FACTOR",
    }
    assert expected.issubset(ALGORITHM_PARAMS.keys())


def test_like_weight_positive_dislike_weight_negative():
    assert ALGORITHM_PARAMS["W_LIKE"] > 0
    assert ALGORITHM_PARAMS["W_DISLIKE"] < 0


def test_decay_factor_between_zero_and_one():
    assert 0 < ALGORITHM_PARAMS["DECAY_FACTOR"] <= 1


def test_s3_config_shape():
    assert S3_CONFIG["bucket_name"]
    assert S3_CONFIG["prefix"].endswith("/")
