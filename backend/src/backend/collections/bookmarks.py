import asyncio
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, col, select

from backend.collections.exceptions import (
    QuestionCollectionNotFoundError,
    QuestionCollectionOperationError,
)
from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionBookmark,
    QuestionCollectionRead,
)
from backend.collections.repository.collections import CollectionRepository
from backend.resources.models import Resource, ResourceStatus, ResourceType


class CollectionBookmarkService:
    """Manage account bookmarks for published collections."""

    def __init__(self, session: Session) -> None:
        """Bind bookmark operations to the caller's session."""
        self._session = session
        self._collections = CollectionRepository(session)

    async def list_bookmarks(self, user_id: UUID) -> Sequence[QuestionCollectionRead]:
        """Return the user's published collection bookmarks."""
        return await asyncio.to_thread(self._list_bookmarks, user_id)

    async def add_bookmark(self, user_id: UUID, collection_id: UUID) -> bool:
        """Ensure the user has bookmarked a published collection."""
        return await asyncio.to_thread(self._add_bookmark, user_id, collection_id)

    async def remove_bookmark(self, user_id: UUID, collection_id: UUID) -> bool:
        """Ensure the user's bookmark has been removed."""
        return await asyncio.to_thread(self._remove_bookmark, user_id, collection_id)

    def _list_bookmarks(self, user_id: UUID) -> Sequence[QuestionCollectionRead]:
        """Load published collection details ordered by bookmark recency."""
        try:
            stmt = (
                select(Resource, QuestionCollection)
                .join(
                    QuestionCollection, col(QuestionCollection.id) == col(Resource.id)
                )
                .join(
                    QuestionCollectionBookmark,
                    col(QuestionCollectionBookmark.collection_id)
                    == col(QuestionCollection.id),
                )
                .where(
                    col(QuestionCollectionBookmark.user_id) == user_id,
                    col(Resource.type) == ResourceType.COLLECTION,
                    col(Resource.status) == ResourceStatus.PUBLISHED,
                )
                .order_by(col(QuestionCollectionBookmark.created_at).desc())
            )
            return [
                QuestionCollectionRead.from_collection(
                    resource,
                    collection,
                    self._collections.list_question_ids(collection.id),
                )
                for resource, collection in self._session.exec(stmt)
            ]
        except SQLAlchemyError as exc:
            raise QuestionCollectionOperationError(
                "retrieve bookmarks", str(exc)
            ) from exc

    def _add_bookmark(self, user_id: UUID, collection_id: UUID) -> bool:
        """Check publication and insert the bookmark if necessary."""
        stmt = (
            select(col(QuestionCollection.id))
            .join(Resource, col(Resource.id) == col(QuestionCollection.id))
            .where(
                col(QuestionCollection.id) == collection_id,
                col(Resource.type) == ResourceType.COLLECTION,
                col(Resource.status) == ResourceStatus.PUBLISHED,
            )
        )
        if self._session.exec(stmt).one_or_none() is None:
            raise QuestionCollectionNotFoundError(str(collection_id))

        bookmark_id = (user_id, collection_id)
        if self._session.get(QuestionCollectionBookmark, bookmark_id) is not None:
            return True

        try:
            self._session.add(
                QuestionCollectionBookmark(
                    user_id=user_id,
                    collection_id=collection_id,
                )
            )
            self._session.commit()
            return True
        except SQLAlchemyError as e:
            self._session.rollback()
            raise QuestionCollectionOperationError("bookmark", str(e)) from e

    def _remove_bookmark(self, user_id: UUID, collection_id: UUID) -> bool:
        """Delete the user's bookmark if it exists."""
        bookmark = self._session.get(
            QuestionCollectionBookmark, (user_id, collection_id)
        )
        if bookmark is None:
            return True

        try:
            self._session.delete(bookmark)
            self._session.commit()
            return True
        except SQLAlchemyError as e:
            self._session.rollback()
            raise QuestionCollectionOperationError("remove bookmark", str(e)) from e
