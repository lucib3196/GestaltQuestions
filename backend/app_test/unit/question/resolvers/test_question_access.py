"""Verify direct and inherited question permission resolution."""

from unittest.mock import Mock
from uuid import uuid4

import pytest

from app_test.support.authorizers import FixedAccess
from backend.developer.model import DeveloperProfile
from backend.question.resolvers.question_access import QuestionAccessResolver
from backend.resources import AccessLevel
from backend.resources.authorizer.authorizer import AccessLevelResolver


@pytest.mark.parametrize(
    ("direct", "inherited", "expected"),
    [
        (None, None, None),
        (None, AccessLevel.VIEW, AccessLevel.VIEW),
        (None, AccessLevel.EDIT, AccessLevel.EDIT),
        (AccessLevel.VIEW, None, AccessLevel.VIEW),
        (AccessLevel.VIEW, AccessLevel.VIEW, AccessLevel.VIEW),
        (AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.EDIT),
        (AccessLevel.EDIT, None, AccessLevel.EDIT),
        (AccessLevel.EDIT, AccessLevel.VIEW, AccessLevel.EDIT),
        (AccessLevel.EDIT, AccessLevel.EDIT, AccessLevel.EDIT),
    ],
)
def test_resolves_strongest_available_permission(
    direct: AccessLevel | None,
    inherited: AccessLevel | None,
    expected: AccessLevel | None,
) -> None:
    """Combine direct and inherited permissions without downgrading access."""
    actor = Mock(spec=DeveloperProfile, id=uuid4())
    resolver = QuestionAccessResolver(
        direct=FixedAccess(direct),
        inherited=FixedAccess(inherited),
    )

    result = resolver.resolve_access_level(actor, uuid4())

    assert result == expected


@pytest.mark.parametrize("level", [AccessLevel.FULL, AccessLevel.OWNER])
def test_strong_direct_access_skips_inherited_resolution(
    level: AccessLevel,
) -> None:
    """Avoid unnecessary collection queries for FULL and OWNER access."""
    actor = Mock(spec=DeveloperProfile, id=uuid4())
    inherited = Mock(spec=AccessLevelResolver)
    resolver = QuestionAccessResolver(
        direct=FixedAccess(level),
        inherited=inherited,
    )

    result = resolver.resolve_access_level(actor, uuid4())

    assert result == level
    inherited.resolve_access_level.assert_not_called()
