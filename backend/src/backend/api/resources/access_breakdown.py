"""Assemble the owner-facing question access response."""

from collections import defaultdict
from collections.abc import Collection
from uuid import UUID

from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.question.queries.access_breakdown import (
    get_direct_grants,
    get_eligible_collection_paths,
    get_visible_recipients,
)
from backend.question.resolvers.access_breakdown import (
    CollectionAccessPath,
    QuestionAccessBreakdown,
)
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import resolve_effective_access
from backend.resources import AccessLevel, ResourceStatus
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound

from .schema import CollectionPathRead, QuestionAccessRead, QuestionCollaboratorRead


class QuestionAccessBreakdownService:
    """Explain all visible collaborators in a single read snapshot."""

    def __init__(self, session: Session) -> None:
        """Bind the current request's read session."""
        self._session = session

    def get_breakdown(
        self, actor: DeveloperProfile, question_id: UUID
    ) -> QuestionAccessRead:
        """Resolve effective permissions before filtering private source details."""
        grants = self._session.execute(get_direct_grants(question_id, actor.id)).all()
        if not grants:
            raise ResourceNotFound(str(question_id))
        if grants[0].owner_id != actor.id:
            raise ResourceAccessDenied("Only the owner can inspect access")

        published = grants[0].status == ResourceStatus.PUBLISHED
        direct = {
            row.granted_to_id: row.access_level
            for row in grants
            if row.granted_to_id is not None
        }
        recipients = self._session.execute(
            get_visible_recipients(question_id, actor.id, direct.keys())
        ).all()
        paths, visible = self._collection_paths(
            question_id, actor.id, {row.profile_id for row in recipients}
        )
        people = []
        for row in recipients:
            breakdown = QuestionAccessBreakdown(
                direct=direct.get(row.profile_id),
                inherited=tuple(paths[row.profile_id].values()),
                is_owner=False,
                is_published=published,
            )
            access = resolve_effective_access(
                breakdown.direct, breakdown.inherited_level
            )
            if access is None or access.source == "owner":
                continue
            allowed = [
                CollectionPathRead(
                    id=path.collection_id, title=path.collection_title, level=path.level
                )
                for path in breakdown.inherited
                if path.collection_id in visible
            ]
            people.append(
                QuestionCollaboratorRead(
                    user_id=row.user_id,
                    name=f"{row.first_name} {row.last_name}".strip(),
                    direct=breakdown.direct,
                    effective=access.level,
                    source=access.source,
                    source_restricted=(
                        access.source == "collection"
                        and not any(path.level == access.level for path in allowed)
                    ),
                    paths=allowed,
                )
            )
        return QuestionAccessRead(
            owner_user_id=actor.user_id,
            published=published,
            direct_count=len(direct),
            people=people,
        )

    def _collection_paths(
        self, question_id: UUID, actor_id: UUID, recipient_ids: Collection[UUID]
    ) -> tuple[dict[UUID, dict[UUID, CollectionAccessPath]], set[UUID]]:
        """Deduplicate each recipient's paths and mark inspectable collections."""
        paths: dict[UUID, dict[UUID, CollectionAccessPath]] = defaultdict(dict)
        visible: set[UUID] = set()
        rows = self._session.execute(
            get_eligible_collection_paths(question_id, actor_id, recipient_ids)
        )
        for row in rows:
            if row.owner_id == actor_id:
                visible.add(row.collection_id)
            for profile_id, role in (
                (row.granted_to_id, row.access_level),
                (row.owner_id, AccessLevel.OWNER),
            ):
                if profile_id not in recipient_ids:
                    continue
                level = CollectionInheritancePolicy.resolve(role)
                if level is not None:
                    paths[profile_id][row.collection_id] = CollectionAccessPath(
                        row.collection_id, row.title, level
                    )
        return paths, visible
