"""Verify direct grant previews without opening a database session."""

from uuid import uuid4

import pytest

from backend.question.access_breakdown.models import (
    AccessChangePreview,
    CollectionAccessPath,
    QuestionAccessBreakdown,
)
from backend.question.resolvers.question_access import ResolvedQuestionAccess
from backend.resources import AccessLevel


@pytest.mark.parametrize(
    ("direct", "inherited", "proposed", "before", "after", "changed"),
    [
        (
            AccessLevel.VIEW,
            AccessLevel.EDIT,
            None,
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="collection"),
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="collection"),
            False,
        ),
        (
            AccessLevel.FULL,
            AccessLevel.EDIT,
            None,
            ResolvedQuestionAccess(level=AccessLevel.FULL, source="direct"),
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="collection"),
            True,
        ),
        (
            AccessLevel.EDIT,
            AccessLevel.VIEW,
            None,
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="direct"),
            ResolvedQuestionAccess(level=AccessLevel.VIEW, source="collection"),
            True,
        ),
        (
            AccessLevel.EDIT,
            AccessLevel.EDIT,
            None,
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="direct"),
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="collection"),
            False,
        ),
        (
            AccessLevel.FULL,
            AccessLevel.EDIT,
            AccessLevel.VIEW,
            ResolvedQuestionAccess(level=AccessLevel.FULL, source="direct"),
            ResolvedQuestionAccess(level=AccessLevel.EDIT, source="collection"),
            True,
        ),
    ],
)
def test_preview_with_inherited_access(
    direct: AccessLevel,
    inherited: AccessLevel,
    proposed: AccessLevel | None,
    before: ResolvedQuestionAccess,
    after: ResolvedQuestionAccess,
    changed: bool,
) -> None:
    """Distinguish a change in effective level from a change in source."""
    path = CollectionAccessPath(uuid4(), "Statics", inherited)
    breakdown = QuestionAccessBreakdown(
        direct, (path,), is_owner=False, is_published=False
    )

    preview = breakdown.preview_change(proposed)

    assert preview == AccessChangePreview(before, after, is_published=False)
    assert preview.effective_changed is changed
    assert breakdown.direct == direct


@pytest.mark.parametrize("published", [False, True])
def test_removing_last_grant_preserves_publication(published: bool) -> None:
    """Keep public visibility separate from individual permissions."""
    breakdown = QuestionAccessBreakdown(
        AccessLevel.VIEW, (), is_owner=False, is_published=published
    )

    preview = breakdown.preview_change(None)

    assert preview == AccessChangePreview(
        current=ResolvedQuestionAccess(level=AccessLevel.VIEW, source="direct"),
        proposed=None,
        is_published=published,
    )
    assert preview.effective_changed is True
    assert preview.outcome == ("public_only" if published else "none")


def test_preview_keeps_equal_and_weaker_paths() -> None:
    """Keep all collection paths when resolving the strongest fallback."""
    paths = (
        CollectionAccessPath(uuid4(), "Statics", AccessLevel.EDIT),
        CollectionAccessPath(uuid4(), "Mechanics", AccessLevel.EDIT),
        CollectionAccessPath(uuid4(), "Dynamics", AccessLevel.VIEW),
    )
    breakdown = QuestionAccessBreakdown(
        AccessLevel.FULL, paths, is_owner=False, is_published=False
    )

    preview = breakdown.preview_change(None)

    assert preview.proposed == ResolvedQuestionAccess(
        level=AccessLevel.EDIT, source="collection"
    )
    assert breakdown.inherited == paths


@pytest.mark.parametrize(
    ("direct", "is_owner", "proposed", "message"),
    [
        (None, True, None, "Owner access cannot be modified"),
        (AccessLevel.VIEW, False, AccessLevel.OWNER, "Ownership cannot be granted"),
        (None, False, None, "Direct access does not exist"),
    ],
)
def test_preview_rejects_invalid_changes(
    direct: AccessLevel | None,
    is_owner: bool,
    proposed: AccessLevel | None,
    message: str,
) -> None:
    """Only allow updates or removals of existing non-owner direct grants."""
    path = CollectionAccessPath(uuid4(), "Statics", AccessLevel.EDIT)
    breakdown = QuestionAccessBreakdown(
        direct, (path,), is_owner=is_owner, is_published=False
    )

    with pytest.raises(ValueError, match=message):
        breakdown.preview_change(proposed)
