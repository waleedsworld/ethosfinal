"""Shared pytest fixtures for the ethos style-preference API test suite.

The application module (``style_algorithm``) performs some work at import
time (it reads/creates a CSV "database" directory taken from the ``DATA_DIR``
environment variable).  To keep tests hermetic we point ``DATA_DIR`` at a
throwaway temporary directory *before* the application is ever imported, and
we stub out the S3 layer so nothing touches the network.
"""

import os
import sys
import tempfile

import pytest

# Make the project root importable regardless of where pytest is invoked from.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Redirect the CSV "database" to a temp dir *before* importing the app module,
# so the real ``data/`` directory is never read from or written to by tests.
_TMP_DATA_DIR = tempfile.mkdtemp(prefix="ethos_test_data_")
os.environ["DATA_DIR"] = _TMP_DATA_DIR


@pytest.fixture
def fake_images():
    """A small in-memory catalogue mapping style -> list of image keys.

    The keys match the six mandatory styles the algorithm cycles through so
    that the first selections are deterministic in shape (a known style with a
    known image), even though which of the six is chosen first is random.
    """
    return {
        "classic": ["Styles/women/classic-style/a.jpg", "Styles/women/classic-style/b.jpg"],
        "creative": ["Styles/women/creative-style/c.jpg"],
        "fashionista": ["Styles/women/fashionista-style/d.jpg"],
        "modern": ["Styles/women/modern-style/e.jpg"],
        "sophisticated": ["Styles/women/sophisticated-style/f.jpg"],
        "street": ["Styles/women/street-style/g.jpg"],
    }


@pytest.fixture
def stub_s3(monkeypatch, fake_images):
    """Replace S3Handler with a network-free stub for the whole app.

    Patching the methods on the class object affects every instance, including
    the ones ``StylePreferenceAlgorithm`` creates internally.
    """
    import s3_handler

    def fake_init(self):
        self.bucket_name = "test-bucket"
        self.prefix = "Styles/"
        self.s3_client = None

    def fake_get_available_images(self, gender):
        # Return a fresh copy so per-request mutation never leaks between tests.
        return {style: list(keys) for style, keys in fake_images.items()}

    def fake_get_image_url(self, image_key):
        return f"https://example.test/{image_key}"

    monkeypatch.setattr(s3_handler.S3Handler, "__init__", fake_init)
    monkeypatch.setattr(s3_handler.S3Handler, "get_available_images", fake_get_available_images)
    monkeypatch.setattr(s3_handler.S3Handler, "get_image_url", fake_get_image_url)
    return s3_handler.S3Handler


@pytest.fixture
def app(stub_s3, monkeypatch):
    """A fresh Flask app with isolated in-memory dataframes per test."""
    import importlib

    import style_algorithm

    # Reset the module-level dataframes so state never bleeds across tests.
    style_algorithm.preferences_df = style_algorithm.preferences_df.iloc[0:0]
    style_algorithm.selections_df = style_algorithm.selections_df.iloc[0:0]
    style_algorithm.profiles_df = style_algorithm.profiles_df.iloc[0:0]

    application = style_algorithm.create_app()
    application.config.update(TESTING=True)
    return application


@pytest.fixture
def client(app):
    return app.test_client()
