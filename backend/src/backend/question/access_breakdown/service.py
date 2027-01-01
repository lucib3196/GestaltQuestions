"""Explain question permissions to owners and individual developers."""

from collections import defaultdict
from collections.abc import Collection
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import ResolvedQuestionAccess
from backend.resources import AccessLevel, Resource, ResourceStatus, ResourceType
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.repository import ResourceAccessRepository, ResourceRepository

from .models import CollectionAccessPath, QuestionAccessBreakdown
from .reader import AccessRecipient, QuestionAccessReader
from .schemas import (
    CollectionPathRead,
    MyQuestionAccessRead,
    QuestionAccessRead,
    QuestionCollaboratorRead,
    QuestionSharePreviewRead,
)


class QuestionAccessBreakdownService:
    """Explain question access and preview direct permission changes."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: ResourceAccessRepository,
        reader: QuestionAccessReader,
    ) -> None:
        """Bind the repositories and reader used to explain access."""
        self._resources = resources
        self._grants = grants
        self._reader = reader

    def get_breakdown(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
    ) -> QuestionAccessRead:
        """Explain the permissions of collaborators visible to the owner."""
        summary = self._grants.get_resource_with_grants(
            resource_id=question_id,
            actor_id=actor.id,
            resource_type=ResourceType.QUESTION,
        )
        if summary is None:
            raise ResourceNotFound(str(question_id))

        question = summary.resource
        if question.owner_id != actor.id:
            raise ResourceAccessDenied("Only the owner can inspect access")

        direct = {grant.granted_to_id: grant.access_level for grant in summary.grants}
        recipients = self._reader.list_visible_recipients(
            question_id=question_id,
            owner_id=actor.id,
            direct_profile_ids=direct.keys(),
        )
        paths, visible = self._collection_paths(
            question,
            {recipient.profile_id for recipient in recipients},
        )

        published = question.status == ResourceStatus.PUBLISHED
        people = []
        for recipient in recipients:
            breakdown = QuestionAccessBreakdown(
                direct=direct.get(recipient.profile_id),
                inherited=tuple(paths.get(recipient.profile_id, ())),
                is_owner=False,
                is_published=published,
            )
            collaborator = self._build_collaborator(recipient, breakdown, visible)
            if collaborator is not None:
                people.append(collaborator)

        return QuestionAccessRead(
            owner_user_id=actor.user_id,
            published=published,
            direct_count=len(direct),
            people=people,
        )

    def get_my_access(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
    ) -> MyQuestionAccessRead:
        """Explain the current developer's individual question access."""
        question = self._get_question(question_id)
        grant = self._grants.get_grant(
            grantee_id=actor.id,
            resource_id=question_id,
        )
        breakdown, _ = self._person_access(
            question,
            actor.id,
            grant.access_level if grant else None,
        )
        access = breakdown.effective_access
        if access is None:
            raise ResourceAccessDenied("No individual question access")

        return MyQuestionAccessRead(
            direct=breakdown.direct,
            effective=access.level,
            source=access.source,
            published=breakdown.is_published,
            paths=self._read_paths(breakdown.inherited),
        )

    def preview_change(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        target_user_id: UUID,
        proposed_direct: AccessLevel | None,
    ) -> QuestionSharePreviewRead:
        """Preview a direct permission change without saving it."""
        question = self._get_question(question_id)
        if question.owner_id != actor.id:
            raise ResourceAccessDenied("Only the owner can preview changes")

        grant = self._grants.get_grant_by_user_id(
            resource_id=question_id,
            user_id=target_user_id,
        )
        if grant is None or grant.granted_to_id == actor.id:
            raise ResourceNotFound("Direct grant not found")

        breakdown, visible = self._person_access(
            question,
            grant.granted_to_id,
            grant.access_level,
        )
        preview = breakdown.preview_change(proposed_direct)
        before = preview.current
        after = preview.proposed
        after_source = after.source if after is not None else None
        remaining = self._read_paths(breakdown.inherited, visible)

        if before.source == "owner" or after_source == "owner":
            raise ResourceNotFound("Direct grant not found")

        return QuestionSharePreviewRead(
            direct=grant.access_level,
            proposed_direct=proposed_direct,
            before=before.level,
            after=after.level if after else None,
            before_source=before.source,
            after_source=after_source,
            effective_changed=preview.effective_changed,
            published=preview.is_published,
            outcome=preview.outcome,
            source_restricted=self._is_source_restricted(after, remaining),
            remaining=remaining,
        )

    def _get_question(self, question_id: UUID) -> Resource:
        """Retrieve a resource and verify that it represents a question."""
        question = self._resources.get_for_authorization(question_id)
        if question is None or question.type != ResourceType.QUESTION:
            raise ResourceNotFound(str(question_id))
        return question

    def _person_access(
        self,
        question: Resource,
        profile_id: UUID,
        direct: AccessLevel | None,
    ) -> tuple[QuestionAccessBreakdown, set[UUID]]:
        """Build an access breakdown for one developer."""
        paths, visible = self._collection_paths(question, {profile_id})
        is_owner = question.owner_id == profile_id
        breakdown = QuestionAccessBreakdown(
            direct=None if is_owner else direct,
            inherited=tuple(paths.get(profile_id, ())),
            is_owner=is_owner,
            is_published=question.status == ResourceStatus.PUBLISHED,
        )
        return breakdown, visible

    def _collection_paths(
        self,
        question: Resource,
        profile_ids: Collection[UUID],
    ) -> tuple[dict[UUID, list[CollectionAccessPath]], set[UUID]]:
        """Group inherited permissions and identify owner-visible collections."""
        paths: dict[UUID, list[CollectionAccessPath]] = defaultdict(list)
        visible: set[UUID] = set()
        if question.owner_id is None:
            return paths, visible

        roles = self._reader.list_collection_roles(
            question_id=question.id,
            owner_id=question.owner_id,
            profile_ids=profile_ids,
        )
        for role in roles:
            level = CollectionInheritancePolicy.resolve(role.level)
            if level is None:
                continue

            if role.collection_owner_id == question.owner_id:
                visible.add(role.collection_id)

            paths[role.profile_id].append(
                CollectionAccessPath(
                    collection_id=role.collection_id,
                    collection_title=role.collection_title,
                    level=level,
                )
            )
        return paths, visible

    def _build_collaborator(
        self,
        recipient: AccessRecipient,
        breakdown: QuestionAccessBreakdown,
        visible: set[UUID],
    ) -> QuestionCollaboratorRead | None:
        """Build a collaborator response with private sources redacted."""
        access = breakdown.effective_access
        if access is None or access.source == "owner":
            return None

        paths = self._read_paths(breakdown.inherited, visible)
        return QuestionCollaboratorRead(
            user_id=recipient.user_id,
            name=f"{recipient.first_name} {recipient.last_name}".strip(),
            direct=breakdown.direct,
            effective=access.level,
            source=access.source,
            source_restricted=self._is_source_restricted(access, paths),
            paths=paths,
        )

    @staticmethod
    def _read_paths(
        paths: tuple[CollectionAccessPath, ...],
        visible: set[UUID] | None = None,
    ) -> list[CollectionPathRead]:
        """Return collection details the caller is permitted to inspect."""
        return [
            CollectionPathRead(
                id=path.collection_id,
                title=path.collection_title,
                level=path.level,
            )
            for path in paths
            if visible is None or path.collection_id in visible
        ]

    @staticmethod
    def _is_source_restricted(
        access: ResolvedQuestionAccess | None,
        paths: Collection[CollectionPathRead],
    ) -> bool:
        """Determine whether the effective collection source is hidden."""
        return (
            access is not None
            and access.source == "collection"
            and not any(path.level == access.level for path in paths)
        )
