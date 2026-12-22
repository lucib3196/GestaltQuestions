"""Verify collection-to-question permission mapping."""

import pytest

from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.resources import AccessLevel


@pytest.mark.parametrize(
    ("collection_level", "expected"),
    [
        (AccessLevel.VIEW, AccessLevel.VIEW),
        (AccessLevel.EDIT, AccessLevel.EDIT),
        (AccessLevel.FULL, AccessLevel.EDIT),
        (AccessLevel.OWNER, AccessLevel.EDIT),
    ],
)
def test_collection_access_maps_to_question_permission(
    collection_level: AccessLevel,
    expected: AccessLevel,
) -> None:
    """Limit inherited question permissions to EDIT."""
    assert CollectionInheritancePolicy.resolve(collection_level) == expected
