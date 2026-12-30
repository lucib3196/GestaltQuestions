"""Assemble the owner-facing question access response."""

from collections import defaultdict
from collections.abc import Collection
from uuid import UUID

from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.question.queries.access_breakdown import (
    get_account_grant,
    get_direct_grants,
    get_eligible_collection_paths,
    get_visible_recipients,
)
from backend.question.resolvers.access_breakdown import (
    CollectionAccessPath,
    QuestionAccessBreakdown,
    preview_access_change,
)
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import resolve_effective_access
from backend.resources import AccessLevel, Resource, ResourceStatus, ResourceType
from backend.resources.access.authorizer import ACCESS_RANK
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.repository import ResourceRepository

from .schema import (
    CollectionPathRead,
    MyQuestionAccessRead,
    QuestionAccessRead,
    QuestionCollaboratorRead,
    QuestionSharePreviewRead,
    QuestionSharePreviewRequest,
)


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
            allowed = self._read_paths(breakdown.inherited, visible)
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

    def get_my_access(
        self, actor: DeveloperProfile, question_id: UUID
    ) -> MyQuestionAccessRead:
        """Explain only the caller's grants and their own collection memberships."""
        question = self._question(question_id)
        is_owner = question.owner_id == actor.id
        grant = self._session.execute(
            get_account_grant(question_id, actor.user_id)
        ).one_or_none()
        direct = grant.access_level if grant and not is_owner else None
        breakdown, _ = self._person_access(question, actor.id, direct)
        access = resolve_effective_access(
            AccessLevel.OWNER if is_owner else direct, breakdown.inherited_level
        )
        if access is None:
            raise ResourceAccessDenied("No individual question access")
        return MyQuestionAccessRead(
            direct=direct,
            effective=access.level,
            source=access.source,
            published=breakdown.is_published,
            paths=self._read_paths(breakdown.inherited),
        )

    def preview_change(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        request: QuestionSharePreviewRequest,
    ) -> QuestionSharePreviewRead:
        """Preview one direct grant only after authorizing the question owner."""
        question = self._question(question_id)
        if question.owner_id != actor.id:
            raise ResourceAccessDenied("Only the owner can preview changes")
        grant = self._session.execute(
            get_account_grant(question_id, request.target_user_id)
        ).one_or_none()
        if grant is None or grant.granted_to_id == actor.id:
            raise ResourceNotFound("Direct grant not found")

        breakdown, visible = self._person_access(
            question, grant.granted_to_id, grant.access_level
        )
        preview = preview_access_change(breakdown, request.proposed_direct)
        before, after = preview.current, preview.proposed
        if before is None or before.source == "owner":
            raise ResourceNotFound("Direct grant not found")
        if after is None:
            outcome = "public_only" if preview.is_published else "none"
        elif not preview.effective_changed:
            outcome = "unchanged"
        elif ACCESS_RANK[after.level] < ACCESS_RANK[before.level]:
            outcome = "reduced"
        else:
            outcome = "increased"

        remaining = self._read_paths(breakdown.inherited, visible)
        return QuestionSharePreviewRead(
            direct=grant.access_level,
            proposed_direct=request.proposed_direct,
            before=before.level,
            after=after.level if after else None,
            before_source=before.source,
            after_source=after.source if after else None,
            effective_changed=preview.effective_changed,
            published=preview.is_published,
            outcome=outcome,
            source_restricted=(
                after is not None
                and after.source == "collection"
                and not any(path.level == after.level for path in remaining)
            ),
            remaining=remaining,
        )

    def _question(self, question_id: UUID) -> Resource:
        """Read current ownership and publication inside the access snapshot."""
        question = ResourceRepository(self._session).get_for_authorization(question_id)
        if question is None or question.type != ResourceType.QUESTION:
            raise ResourceNotFound(str(question_id))
        return question

    def _person_access(
        self, question: Resource, profile_id: UUID, direct: AccessLevel | None
    ) -> tuple[QuestionAccessBreakdown, set[UUID]]:
        """Use the current question owner's contributions for one person."""
        inherited: tuple[CollectionAccessPath, ...] = ()
        visible: set[UUID] = set()
        if question.owner_id is not None:
            paths, visible = self._collection_paths(
                question.id, question.owner_id, {profile_id}
            )
            inherited = tuple(paths[profile_id].values())
        return QuestionAccessBreakdown(
            direct=direct,
            inherited=inherited,
            is_owner=question.owner_id == profile_id,
            is_published=question.status == ResourceStatus.PUBLISHED,
        ), visible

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

    @staticmethod
    def _read_paths(
        paths: tuple[CollectionAccessPath, ...], visible: set[UUID] | None = None
    ) -> list[CollectionPathRead]:
        """Show a caller's own memberships or filter another person's paths."""
        return [
            CollectionPathRead(
                id=path.collection_id, title=path.collection_title, level=path.level
            )
            for path in paths
            if visible is None or path.collection_id in visible
        ]
