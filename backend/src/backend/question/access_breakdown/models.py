"""Describe individual question permissions and preview direct grant changes."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import (
    ResolvedQuestionAccess,
    select_strongest_access,
)
from backend.resources import AccessLevel
from backend.resources.access.authorizer import ACCESS_RANK

AccessChangeOutcome = Literal[
    "unchanged",
    "reduced",
    "increased",
    "public_only",
    "none",
]


@dataclass(frozen=True, slots=True)
class CollectionAccessPath:
    """Represent question access inherited through a collection."""

    collection_id: UUID
    collection_title: str
    level: AccessLevel


@dataclass(frozen=True, slots=True)
class AccessChangePreview:
    """Describe the consequences of modifying a direct permission."""

    current: ResolvedQuestionAccess
    proposed: ResolvedQuestionAccess | None
    is_published: bool

    @property
    def effective_changed(self) -> bool:
        """Determine whether the effective permission level changes."""
        if self.proposed is None:
            return True

        return self.current.level != self.proposed.level

    @property
    def outcome(self) -> AccessChangeOutcome:
        """Describe the resulting change in question access."""
        if self.proposed is None:
            return "public_only" if self.is_published else "none"

        if not self.effective_changed:
            return "unchanged"

        current_rank = ACCESS_RANK[self.current.level]
        proposed_rank = ACCESS_RANK[self.proposed.level]

        if proposed_rank < current_rank:
            return "reduced"

        return "increased"


@dataclass(frozen=True, slots=True)
class QuestionAccessBreakdown:
    """Represent a developer's individual access to a question."""

    direct: AccessLevel | None
    inherited: tuple[CollectionAccessPath, ...]
    is_owner: bool
    is_published: bool

    @property
    def inherited_level(self) -> AccessLevel | None:
        """Return the strongest inherited question permission."""
        return CollectionInheritancePolicy.strongest_level(
            path.level for path in self.inherited
        )

    @property
    def effective_access(self) -> ResolvedQuestionAccess | None:
        """Determine the strongest individual question permission."""
        direct = AccessLevel.OWNER if self.is_owner else self.direct
        return select_strongest_access(direct, self.inherited_level)

    def preview_change(
        self,
        proposed_direct: AccessLevel | None,
    ) -> AccessChangePreview:
        """Preview a direct permission change without modifying access."""
        if self.is_owner:
            raise ValueError("Owner access cannot be modified")

        if proposed_direct == AccessLevel.OWNER:
            raise ValueError("Ownership cannot be granted")

        if self.direct is None:
            raise ValueError("Direct access does not exist")

        current = self.effective_access

        if current is None:
            raise ValueError("Current access could not be determined")

        proposed = select_strongest_access(proposed_direct, self.inherited_level)

        return AccessChangePreview(
            current=current,
            proposed=proposed,
            is_published=self.is_published,
        )
