from typing import Literal, NamedTuple, override
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel, AccessLevelProvider
from backend.resources.access.authorizer import ACCESS_RANK


class ResolvedQuestionAccess(NamedTuple):
    """Describe the strongest question permission and its source."""

    level: AccessLevel
    source: Literal["owner", "direct", "collection"]


def resolve_effective_access(
    direct: AccessLevel | None,
    inherited: AccessLevel | None,
) -> ResolvedQuestionAccess | None:
    """Resolve the strongest permission, preferring direct ties."""
    if direct == AccessLevel.OWNER:
        return ResolvedQuestionAccess(direct, "owner")

    if inherited is not None and (
        direct is None or ACCESS_RANK[inherited] > ACCESS_RANK[direct]
    ):
        return ResolvedQuestionAccess(inherited, "collection")

    if direct is not None:
        return ResolvedQuestionAccess(direct, "direct")

    return None


class QuestionAccessResolver(AccessLevelProvider[DeveloperProfile]):
    """Combine direct and inherited question permissions."""

    def __init__(
        self,
        direct: AccessLevelProvider[DeveloperProfile],
        inherited: AccessLevelProvider[DeveloperProfile],
    ) -> None:
        """Bind the available permission sources."""
        self._direct = direct
        self._inherited = inherited

    @override
    def level_for(
        self,
        actor: DeveloperProfile | None,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Return the strongest applicable question permission."""
        access = self.resolve(actor, resource_id)
        return access.level if access else None

    def resolve(
        self,
        actor: DeveloperProfile | None,
        resource_id: UUID,
    ) -> ResolvedQuestionAccess | None:
        """Resolve the effective permission, preferring direct grants on ties."""
        direct = self._direct.level_for(actor, resource_id)

        if direct in (AccessLevel.OWNER, AccessLevel.FULL):
            return resolve_effective_access(direct, None)

        inherited = self._inherited.level_for(actor, resource_id)
        return resolve_effective_access(direct, inherited)
