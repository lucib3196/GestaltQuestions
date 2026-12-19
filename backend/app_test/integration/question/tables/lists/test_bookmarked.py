"""Verify bookmark searches respect account identity, visibility, and ordering."""

from datetime import UTC, datetime

import pytest
from sqlmodel import Session

from app_test.support.actors import DeveloperActor
from app_test.support.tables import (
    MakeTableCollection,
    MakeTableQuestion,
    make_table_collection as make_table_collection,
    make_table_question as make_table_question,
)
from backend.collections.models import QuestionCollectionLink
from backend.question.models import QuestionBookmark
from backend.question.tables import QuestionTables
from backend.question.tables.lists.bookmarked import (
    BookmarkedQuestionRow,
    BookmarkedQuestionSearch,
)
from backend.resources import AccessLevel, ResourceAccess, ResourceStatus


@pytest.mark.parametrize("has_profile", [True, False])
def test_bookmarked_search_pages_only_the_accounts_currently_visible_bookmarks(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
    has_profile: bool,
) -> None:
    """Hidden and other-account bookmarks cannot consume the returned page."""
    owner_id = dev_owner.profile.id
    reader_id = dev_other.profile.id
    user_id = dev_other.user.id
    published = make_table_question(owner_id, status=ResourceStatus.PUBLISHED)
    owned = make_table_question(reader_id)
    direct = make_table_question(owner_id)
    inherited = make_table_question(owner_id)
    hidden = make_table_question(owner_id)
    other_accounts_question = make_table_question(
        owner_id, status=ResourceStatus.PUBLISHED
    )
    collection = make_table_collection(reader_id, inherited)
    link = db_session.get(
        QuestionCollectionLink,
        {"question_id": inherited.id, "collection_id": collection.id},
    )
    assert link is not None
    link.contributed_by_id = owner_id
    db_session.add(
        ResourceAccess(
            resource_id=direct.id,
            granted_by_id=owner_id,
            granted_to_id=reader_id,
            access_level=AccessLevel.VIEW,
        )
    )
    for day, question in enumerate((published, owned, direct, inherited, hidden), 2):
        db_session.add(
            QuestionBookmark(
                user_id=user_id,
                question_id=question.id,
                created_at=datetime(2026, 1, day, tzinfo=UTC),
            )
        )
    db_session.add(
        QuestionBookmark(
            user_id=dev_owner.user.id,
            question_id=other_accounts_question.id,
            created_at=datetime(2026, 1, 7, tzinfo=UTC),
        )
    )
    db_session.commit()
    actor_id = reader_id if has_profile else None
    tables = QuestionTables(db_session)

    rows = tables.bookmarked(user_id, actor_id)
    expected = (
        [inherited.id, direct.id, owned.id, published.id]
        if has_profile
        else [published.id]
    )
    assert [row.question_id for row in rows] == expected
    assert all(isinstance(row, BookmarkedQuestionRow) for row in rows)
    for offset, question_id in enumerate(expected):
        page = tables.bookmarked(
            user_id, actor_id, BookmarkedQuestionSearch(limit=1, offset=offset)
        )
        assert [row.question_id for row in page] == [question_id]
    assert (
        tables.bookmarked(
            user_id, actor_id, BookmarkedQuestionSearch(question_ids=[hidden.id])
        )
        == []
    )
    assert (
        tables.bookmarked(user_id, actor_id, BookmarkedQuestionSearch(question_ids=[]))
        == []
    )
    assert tables.bookmarked(reader_id, actor_id) == []
    assert db_session.get(QuestionBookmark, (user_id, hidden.id)) is not None
