"""Verify accessible searches combine visibility paths before pagination."""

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
from backend.question.tables import QuestionTables
from backend.question.tables.lists.accessible import (
    AccessibleQuestionRow,
    AccessibleQuestionSearch,
)
from backend.resources import AccessLevel, ResourceAccess, ResourceStatus


@pytest.mark.parametrize("has_profile", [True, False])
def test_accessible_search_combines_visibility_without_duplicates(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
    has_profile: bool,
) -> None:
    """Visible rows from overlapping access paths occupy a single ordered page."""
    owner_id = dev_owner.profile.id
    reader_id = dev_other.profile.id
    owned = make_table_question(reader_id, updated_at=datetime(2026, 1, 1, tzinfo=UTC))
    published = make_table_question(
        owner_id,
        status=ResourceStatus.PUBLISHED,
        updated_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    direct = make_table_question(owner_id, updated_at=datetime(2026, 1, 3, tzinfo=UTC))
    inherited = make_table_question(
        owner_id, updated_at=datetime(2026, 1, 4, tzinfo=UTC)
    )
    hidden = make_table_question(owner_id, updated_at=datetime(2026, 1, 5, tzinfo=UTC))
    collection = make_table_collection(reader_id, inherited, direct)
    for question in (inherited, direct):
        link = db_session.get(
            QuestionCollectionLink,
            {"question_id": question.id, "collection_id": collection.id},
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
    db_session.commit()
    actor_id = reader_id if has_profile else None
    tables = QuestionTables(db_session)

    rows = tables.accessible(actor_id)
    expected = (
        [inherited.id, direct.id, published.id, owned.id]
        if has_profile
        else [published.id]
    )
    assert [row.question_id for row in rows] == expected
    assert all(isinstance(row, AccessibleQuestionRow) for row in rows)
    for offset, question_id in enumerate(expected):
        page = tables.accessible(
            actor_id, AccessibleQuestionSearch(limit=1, offset=offset)
        )
        assert [row.question_id for row in page] == [question_id]
    assert (
        tables.accessible(actor_id, AccessibleQuestionSearch(question_ids=[hidden.id]))
        == []
    )
    assert tables.accessible(actor_id, AccessibleQuestionSearch(question_ids=[])) == []
