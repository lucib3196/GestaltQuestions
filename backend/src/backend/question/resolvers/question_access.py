from typing import override
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel, AccessLevelProvider
from backend.resources.access.authorizer import ACCESS_RANK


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
        actor: DeveloperProfile|None ,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Return the strongest applicable question permission."""
        
        direct = self._direct.level_for(actor, resource_id)

        if direct in (AccessLevel.OWNER, AccessLevel.FULL):
            return direct

        inherited = self._inherited.level_for(actor, resource_id)

        return max(
            (level for level in (direct, inherited) if level is not None),
            key=ACCESS_RANK.__getitem__,
            default=None,
        )
