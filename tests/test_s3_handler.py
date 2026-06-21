"""Tests for the S3 path-parsing logic in s3_handler.S3Handler.

These exercise the pure key-parsing / grouping behaviour without any network
access by driving a fake paginator whose pages mimic ``list_objects_v2``.
"""

import pytest

from s3_handler import S3Handler


class _FakePaginator:
    def __init__(self, pages):
        self._pages = pages

    def paginate(self, **_kwargs):
        return self._pages


class _FakeS3Client:
    def __init__(self, pages):
        self._pages = pages
        self.presign_calls = []

    def get_paginator(self, _name):
        return _FakePaginator(self._pages)

    def generate_presigned_url(self, _op, Params, ExpiresIn):
        self.presign_calls.append((Params, ExpiresIn))
        return f"https://signed/{Params['Key']}?exp={ExpiresIn}"


def _make_handler(pages):
    handler = S3Handler.__new__(S3Handler)  # bypass boto3 client creation
    handler.bucket_name = "ethos-style-images"
    handler.prefix = "Styles/"
    handler.s3_client = _FakeS3Client(pages)
    return handler


def test_get_available_images_groups_by_style_and_strips_suffix():
    pages = [
        {
            "Contents": [
                {"Key": "Styles/women/classic-style/a.jpg"},
                {"Key": "Styles/women/classic-style/b.jpg"},
                {"Key": "Styles/women/street-style/c.jpg"},
            ]
        }
    ]
    handler = _make_handler(pages)
    result = handler.get_available_images("women")

    # "-style" suffix is stripped from the style name.
    assert set(result.keys()) == {"classic", "street"}
    assert len(result["classic"]) == 2
    assert result["street"] == ["Styles/women/street-style/c.jpg"]


def test_get_available_images_filters_by_gender():
    pages = [
        {
            "Contents": [
                {"Key": "Styles/women/classic-style/a.jpg"},
                {"Key": "Styles/men/classic-style/b.jpg"},
            ]
        }
    ]
    handler = _make_handler(pages)

    women = handler.get_available_images("women")
    assert women["classic"] == ["Styles/women/classic-style/a.jpg"]

    men = handler.get_available_images("men")
    assert men["classic"] == ["Styles/men/classic-style/b.jpg"]


def test_get_available_images_ignores_shallow_keys():
    pages = [
        {
            "Contents": [
                {"Key": "Styles/"},
                {"Key": "Styles/women/"},
                {"Key": "Styles/women/classic-style/a.jpg"},
            ]
        }
    ]
    handler = _make_handler(pages)
    result = handler.get_available_images("women")
    assert list(result.keys()) == ["classic"]
    assert result["classic"] == ["Styles/women/classic-style/a.jpg"]


def test_get_available_images_handles_empty_page():
    handler = _make_handler([{}])
    assert handler.get_available_images("women") == {}


def test_get_image_url_uses_presigned_url():
    handler = _make_handler([{}])
    url = handler.get_image_url("Styles/women/classic-style/a.jpg")
    assert url.startswith("https://signed/Styles/women/classic-style/a.jpg")
    # Presign was requested with the one-hour expiry the code specifies.
    assert handler.s3_client.presign_calls[0][1] == 3600
