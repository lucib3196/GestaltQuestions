"""Classify backend tests without importing application fixtures."""

from pathlib import Path

import pytest

TEST_ROOT = Path(__file__).resolve().parent
CATEGORIES = {"unit", "integration", "e2e"}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Assign each test its directory-based category."""
    for item in items:
        relative_path = item.path.resolve().relative_to(TEST_ROOT)
        category = relative_path.parts[0]
        if category not in CATEGORIES:
            raise pytest.UsageError(
                "Place executable tests under unit, integration, or e2e: "
                f"{relative_path}"
            )
        item.add_marker(getattr(pytest.mark, category))
