from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel
from backend.resources.authorizer.authorizer import ACCESS_RANK, AccessLevelResolver


class QuestionAccessResolver:
    """Combine direct and inherited question permissions."""

    def __init__(
        self,
        direct: AccessLevelResolver[DeveloperProfile],
        inherited: AccessLevelResolver[DeveloperProfile],
    ) -> None:
        """Bind the available permission sources."""
        self._direct = direct
        self._inherited = inherited

    def resolve_access_level(
        self,
        actor: DeveloperProfile,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Return the strongest applicable question permission."""
        direct = self._direct.resolve_access_level(actor, resource_id)

        if direct in (AccessLevel.OWNER, AccessLevel.FULL):
            return direct

        inherited = self._inherited.resolve_access_level(actor, resource_id)

        return max(
            (level for level in (direct, inherited) if level is not None),
            key=ACCESS_RANK.__getitem__,
            default=None,
        )
