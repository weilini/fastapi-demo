"""Test settings, loaded by pytest before the app is imported."""

import os

os.environ["SECRET_KEY"] = "test-only-key-that-is-not-used-anywhere-else"
