from uuid import UUID

from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.resources import Resource, ResourceType


class CollectionContributionPolicy:
    """Define how developers contribute and withdraw questions."""

    @staticmethod
    def contributor_id(
        actor: DeveloperProfile,
        question: Resource | None,
    ) -> UUID | None:
        """Record delegation only when the question owner contributes."""
        if (
            question is not None
            and question.type == ResourceType.QUESTION
            and question.owner_id == actor.id
        ):
            return actor.id

        return None

    @classmethod
    def can_withdraw(
        cls,
        actor: DeveloperProfile,
        question: Resource | None,
        link: QuestionCollectionLink | None,
    ) -> bool:
        """Allow contributors to withdraw questions they still own."""
        return (
            link is not None
            and link.contributed_by_id == actor.id
            and cls.contributor_id(actor, question) == actor.id
        )
