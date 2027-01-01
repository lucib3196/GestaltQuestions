"""Connect explicit question-list statements to their validated executors."""

from uuid import UUID

from sqlmodel import Session

from backend.question.queries.shared_access import read_shared_paths
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import select_strongest_access
from backend.question.tables.lists.accessible import (
    AccessibleQuestionRow,
    AccessibleQuestionSearch,
    accessible_questions_statement,
)
from backend.question.tables.lists.bookmarked import (
    BookmarkedQuestionRow,
    BookmarkedQuestionSearch,
    bookmarked_questions_statement,
)
from backend.question.tables.lists.in_collection import (
    CollectionQuestionRow,
    CollectionQuestionSearch,
    collection_questions_statement,
)
from backend.question.tables.lists.owned import (
    OwnedQuestionRow,
    OwnedQuestionSearch,
    owned_questions_statement,
)
from backend.question.tables.lists.published import (
    PublishedQuestionRow,
    PublishedQuestionSearch,
    published_questions_statement,
)
from backend.question.tables.lists.shared_by_me import (
    SharedByMeQuestionSearch,
    SharedByMeQuestionTableRow,
    shared_by_me_questions_statement,
)
from backend.question.tables.lists.shared_with_me import (
    IncomingQuestionRow,
    SharedQuestionAccessRead,
    SharedWithMeQuestionSearch,
    SharedWithMeQuestionTableRow,
    shared_with_me_questions_statement,
)
from backend.tables import Table
from backend.tables.exceptions import TableRowValidationError


class QuestionTables:
    """Expose question lists with a declared response format for each search."""

    def __init__(self, session: Session) -> None:
        """Configure response validation for the request's database session."""
        self._session = session
        self._dialect = session.get_bind().dialect.name
        self._owned_rows = Table(session, OwnedQuestionRow)
        self._published_rows = Table(session, PublishedQuestionRow)
        self._incoming_rows = Table(session, IncomingQuestionRow)
        self._outgoing_rows = Table(session, SharedByMeQuestionTableRow)
        self._collection_rows = Table(session, CollectionQuestionRow)
        self._accessible_rows = Table(session, AccessibleQuestionRow)
        self._bookmarked_rows = Table(session, BookmarkedQuestionRow)

    def owned(
        self, owner_id: UUID, params: OwnedQuestionSearch | None = None
    ) -> list[OwnedQuestionRow]:
        """Search the developer's questions, optionally within a collection."""
        statement = owned_questions_statement(
            owner_id, params or OwnedQuestionSearch(), dialect=self._dialect
        )
        return self._owned_rows.execute(statement)

    def published(
        self, params: PublishedQuestionSearch | None = None
    ) -> list[PublishedQuestionRow]:
        """Search published questions and their available owner details."""
        statement = published_questions_statement(
            params or PublishedQuestionSearch(), dialect=self._dialect
        )
        return self._published_rows.execute(statement)

    def shared_with_me(
        self, actor_id: UUID, params: SharedWithMeQuestionSearch | None = None
    ) -> list[SharedWithMeQuestionTableRow]:
        """Return one row per shared question with all of the caller's paths."""
        statement = shared_with_me_questions_statement(
            actor_id, params or SharedWithMeQuestionSearch(), dialect=self._dialect
        )
        rows = self._incoming_rows.execute(statement)
        by_question = read_shared_paths(
            self._session, actor_id, [row.question_id for row in rows]
        )
        result: list[SharedWithMeQuestionTableRow] = []
        for row in rows:
            paths = by_question.get(row.question_id, [])
            direct = next(iter(row.access_levels), None)
            inherited = CollectionInheritancePolicy.strongest_level(
                path.level for path in paths
            )
            resolved = select_strongest_access(direct, inherited)
            if resolved is None or resolved.source == "owner":
                raise TableRowValidationError("Inconsistent incoming question access")

            access = SharedQuestionAccessRead(
                direct=direct,
                effective=resolved.level,
                source=resolved.source,
                paths=paths,
            )
            result.append(
                SharedWithMeQuestionTableRow(**row.model_dump(), access=access)
            )
        return result

    def shared_by_me(
        self, actor_id: UUID, params: SharedByMeQuestionSearch | None = None
    ) -> list[SharedByMeQuestionTableRow]:
        """Search outgoing shares the developer can still view."""
        statement = shared_by_me_questions_statement(
            actor_id, params or SharedByMeQuestionSearch(), dialect=self._dialect
        )
        return self._outgoing_rows.execute(statement)

    def in_collection(
        self, actor_id: UUID | None, params: CollectionQuestionSearch
    ) -> list[CollectionQuestionRow]:
        """Search visible members after the caller checks collection access."""
        statement = collection_questions_statement(
            actor_id, params, dialect=self._dialect
        )
        return self._collection_rows.execute(statement)

    def accessible(
        self, actor_id: UUID | None, params: AccessibleQuestionSearch | None = None
    ) -> list[AccessibleQuestionRow]:
        """Search all questions the reader can currently view."""
        statement = accessible_questions_statement(
            actor_id, params or AccessibleQuestionSearch(), dialect=self._dialect
        )
        return self._accessible_rows.execute(statement)

    def bookmarked(
        self,
        user_id: UUID,
        actor_id: UUID | None,
        params: BookmarkedQuestionSearch | None = None,
    ) -> list[BookmarkedQuestionRow]:
        """Search this account's visible bookmarks, newest bookmarks first."""
        statement = bookmarked_questions_statement(
            user_id,
            actor_id,
            params or BookmarkedQuestionSearch(),
            dialect=self._dialect,
        )
        return self._bookmarked_rows.execute(statement)
