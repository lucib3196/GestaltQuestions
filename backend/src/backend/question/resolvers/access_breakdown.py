"""Explain question permissions and preview direct grant changes in memory."""

from typing import NamedTuple
from uuid import UUID

from backend.question.resolvers.question_access import (
    ResolvedQuestionAccess,
    resolve_effective_access,
)
from backend.resources import AccessLevel
from backend.resources.access.authorizer import ACCESS_RANK


class CollectionAccessPath(NamedTuple):
    """Describe the question level delegated through an eligible collection."""

    collection_id: UUID
    collection_title: str
    level: AccessLevel


class QuestionAccessBreakdown(NamedTuple):
    """Describe direct and inherited question permissions."""

    direct: AccessLevel | None
    inherited: tuple[CollectionAccessPath, ...]
    is_owner: bool
    is_published: bool

    @property
    def inherited_level(self) -> AccessLevel | None:
        """Return the strongest inherited permission."""
        return max(
            (path.level for path in self.inherited),
            key=ACCESS_RANK.__getitem__,
            default=None,
        )


class AccessChangePreview(NamedTuple):
    """Describe the expected effect of a direct grant change."""

    current: ResolvedQuestionAccess | None
    proposed: ResolvedQuestionAccess | None
    effective_changed: bool
    is_published: bool


def preview_access_change(
    breakdown: QuestionAccessBreakdown,
    proposed_direct: AccessLevel | None,
) -> AccessChangePreview:
    """Calculate a permission change without modifying grants."""
    if breakdown.is_owner:
        raise ValueError("Owner access cannot be modified")

    if proposed_direct == AccessLevel.OWNER:
        raise ValueError("Ownership cannot be granted")

    if breakdown.direct is None:
        raise ValueError("Direct access does not exist")

    inherited = breakdown.inherited_level
    current = resolve_effective_access(breakdown.direct, inherited)
    proposed = resolve_effective_access(proposed_direct, inherited)

    return AccessChangePreview(
        current=current,
        proposed=proposed,
        effective_changed=(
            (current.level if current else None)
            != (proposed.level if proposed else None)
        ),
        is_published=breakdown.is_published,
    )
