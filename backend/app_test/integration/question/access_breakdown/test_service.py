"""Check eligibility and the number of queries for an owner breakdown."""

from sqlalchemy import event
from sqlmodel import Session

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor, DeveloperWithQuestion
from backend.api.resources.dependencies import begin_access_snapshot
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import QuestionCollectionCreate, QuestionCollectionLink
from backend.question.access_breakdown.reader import QuestionAccessReader
from backend.question.access_breakdown.service import QuestionAccessBreakdownService
from backend.resources import AccessLevel, ResourceAccess
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


def test_breakdown_excludes_ineligible_links_in_three_reads(
    db_session: Session,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
    collection_manager: CollectionManager,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> None:
    """Adding more recipients and collections must not add SQL round trips."""
    owner = dev_owner_with_question
    recipients = [make_developer_profile(make_user()) for _ in range(10)]
    for index in range(3):
        _, collection = collection_manager.create(
            owner.profile, QuestionCollectionCreate(title=f"Collection {index}")
        )
        db_session.add(
            QuestionCollectionLink(
                question_id=owner.question.id,
                collection_id=collection.id,
                contributed_by_id=owner.profile.id
                if index < 2
                else dev_other.profile.id,
            )
        )
        db_session.add_all(
            [
                ResourceAccess(
                    resource_id=collection.id,
                    granted_to_id=profile.id,
                    access_level=AccessLevel.VIEW,
                )
                for profile in recipients
            ]
        )
    db_session.commit()
    begin_access_snapshot(db_session)
    service = QuestionAccessBreakdownService(
        resources=ResourceRepository(db_session),
        grants=ResourceAccessRepository(db_session),
        reader=QuestionAccessReader(db_session),
    )
    statements: list[str] = []

    def record_sql(_conn: object, _cursor: object, sql: str, *_args: object) -> None:
        """Record every statement executed on this test's connection."""
        statements.append(sql)

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", record_sql)
    try:
        result = service.get_breakdown(owner.profile, owner.question.id)
    finally:
        event.remove(connection, "before_cursor_execute", record_sql)
    assert len(statements) == 3
    assert all(sql.lstrip().startswith("SELECT") for sql in statements)
    assert result.direct_count == 0
    assert len(result.people) == len(recipients)
    assert {person.user_id for person in result.people} == {
        profile.user_id for profile in recipients
    }
    for person in result.people:
        assert len(person.paths) == 2
        assert {path.title for path in person.paths} == {"Collection 0", "Collection 1"}
