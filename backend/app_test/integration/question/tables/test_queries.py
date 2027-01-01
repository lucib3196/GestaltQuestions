from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import event
from sqlmodel import Session

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor
from app_test.support.tables import (
    MakeTableCollection,
    MakeTableQuestion,
    make_table_collection as make_table_collection,
    make_table_question as make_table_question,
)
from backend.accounts import ValidInstitutions
from backend.collections.models import QuestionCollectionLink
from backend.question.models import QType, QuestionType, Topic
from backend.question.tables import QuestionTables
from backend.question.tables.lists.in_collection import CollectionQuestionSearch
from backend.question.tables.lists.owned import OwnedQuestionSearch
from backend.question.tables.lists.published import PublishedQuestionSearch
from backend.question.tables.lists.shared_with_me import SharedWithMeQuestionSearch
from backend.resources import AccessLevel, ResourceAccess, ResourceStatus, ResourceType
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime


def test_projection_returns_question_and_resource_metadata(
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_question: MakeTableQuestion,
) -> None:
    owner_id = dev_owner.profile.id
    created = datetime(2026, 1, 1, tzinfo=UTC)
    updated = datetime(2026, 1, 2, tzinfo=UTC)
    question = make_table_question(
        owner_id,
        title="Projectile motion",
        status=ResourceStatus.PUBLISHED,
        created_at=created,
        updated_at=updated,
        is_adaptive=True,
        ai_generated=True,
    )
    question.topics = [Topic(name="Physics"), Topic(name="Mechanics")]
    question.qType = [QuestionType(name=QType.NUM), QuestionType(name=QType.MC)]
    db_session.add_all(
        [
            QuestionRuntime(
                question_id=question.id,
                language=RuntimeLanguage.PYTHON,
                entry="main.py",
            ),
            QuestionRuntime(
                question_id=question.id,
                language=RuntimeLanguage.JAVASCRIPT,
                entry="main.js",
                enabled=False,
            ),
        ]
    )
    db_session.commit()
    no_metadata = make_table_question(owner_id)
    make_table_question(owner_id, resource_type=ResourceType.COLLECTION)

    tables = QuestionTables(db_session)
    rows = tables.owned(owner_id)
    assert {row.question_id for row in rows} == {question.id, no_metadata.id}
    (row,) = tables.owned(owner_id, OwnedQuestionSearch(question_id=question.id))
    assert row.title == "Projectile motion"
    assert row.status == ResourceStatus.PUBLISHED
    assert row.created_at is not None and row.created_at.replace(tzinfo=UTC) == created
    assert row.updated_at is not None and row.updated_at.replace(tzinfo=UTC) == updated
    assert row.isAdaptive
    assert row.ai_generated
    assert set(row.topics or ()) == {"Physics", "Mechanics"}
    assert set(row.question_type or ()) == {QType.NUM, QType.MC}
    assert row.available_runtimes == [RuntimeLanguage.PYTHON]
    (empty_row,) = tables.owned(
        owner_id, OwnedQuestionSearch(question_id=no_metadata.id)
    )
    assert (
        not empty_row.topics
        and not empty_row.question_type
        and not empty_row.available_runtimes
    )
    assert tables.owned(owner_id, OwnedQuestionSearch(question_id=uuid4())) == []

    params = OwnedQuestionSearch(
        search="PROJECTILE",
        status=ResourceStatus.PUBLISHED,
        topic=" physics ",
        qtype=[QType.NUM],
        language=RuntimeLanguage.PYTHON,
        isAdaptive=True,
        ai_generated=True,
    )
    assert tables.owned(owner_id, params) == [row]
    params.language = RuntimeLanguage.JAVASCRIPT
    assert tables.owned(owner_id, params) == []


def test_owned_search_can_intersect_membership_and_paginate(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    owner_id = dev_owner.profile.id
    older = make_table_question(owner_id, updated_at=datetime(2026, 1, 1, tzinfo=UTC))
    newer = make_table_question(owner_id, updated_at=datetime(2026, 1, 2, tzinfo=UTC))
    foreign = make_table_question(dev_other.profile.id)
    collection = make_table_collection(owner_id, older, foreign)
    tables = QuestionTables(db_session)

    page = tables.owned(owner_id, OwnedQuestionSearch(limit=1))
    assert [row.question_id for row in page] == [newer.id]
    next_page = tables.owned(owner_id, OwnedQuestionSearch(limit=1, offset=1))
    assert [row.question_id for row in next_page] == [older.id]
    members = tables.owned(owner_id, OwnedQuestionSearch(collection_id=collection.id))
    assert [row.question_id for row in members] == [older.id]


def test_collection_visibility_filters_before_pagination(
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """Hidden rows cannot consume a page or be requested by ID."""
    owner_id = dev_owner.profile.id
    older, newer = [
        make_table_question(
            owner_id,
            status=ResourceStatus.PUBLISHED,
            updated_at=datetime(2026, 1, day, tzinfo=UTC),
        )
        for day in (1, 2)
    ]
    hidden = make_table_question(owner_id, updated_at=datetime(2026, 1, 3, tzinfo=UTC))
    collection = make_table_collection(owner_id, older, newer, hidden)
    tables = QuestionTables(db_session)
    for offset, question in enumerate((newer, older)):
        params = CollectionQuestionSearch(
            collection_id=collection.id, limit=1, offset=offset
        )
        page = tables.in_collection(None, params)
        assert [row.question_id for row in page] == [question.id]
    params = CollectionQuestionSearch(
        collection_id=collection.id, question_ids=[hidden.id]
    )
    assert tables.in_collection(None, params) == []
    assert tables.in_collection(owner_id, params)[0].question_id == hidden.id


def test_published_search_returns_available_creator_details_and_filters_them(
    db_session: Session,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
    make_table_question: MakeTableQuestion,
) -> None:
    creator = make_user(email="creator@example.com", institution=ValidInstitutions.UCR)
    creator_profile = make_developer_profile(creator)
    unlisted_creator = make_user(email="no-institution@example.com")
    unlisted_profile = make_developer_profile(unlisted_creator)
    published = make_table_question(creator_profile.id, status=ResourceStatus.PUBLISHED)
    ownerless = make_table_question(status=ResourceStatus.PUBLISHED)
    no_institution = make_table_question(
        unlisted_profile.id, status=ResourceStatus.PUBLISHED
    )
    make_table_question(creator_profile.id, status=ResourceStatus.DRAFT)

    tables = QuestionTables(db_session)
    rows = {row.question_id: row for row in tables.published()}
    assert set(rows) == {published.id, ownerless.id, no_institution.id}
    row = rows[published.id]
    assert row.user_id == creator.id
    assert row.created_by_email == creator.email
    assert row.institution == ValidInstitutions.UCR
    assert rows[ownerless.id].user_id is None
    assert rows[ownerless.id].created_by_email is None
    assert rows[no_institution.id].institution is None
    assert tables.published(
        PublishedQuestionSearch(institution=ValidInstitutions.UCR)
    ) == [row]
    assert tables.published(PublishedQuestionSearch(created_by_email=" CREATOR@ ")) == [
        row
    ]
    remaining = tables.published(PublishedQuestionSearch(question_ids=[ownerless.id]))
    assert remaining == [rows[ownerless.id]]
    assert tables.published(PublishedQuestionSearch(question_ids=[])) == []


def test_shared_search_scopes_grants_by_direction_and_groups_mixed_levels(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
    make_table_question: MakeTableQuestion,
) -> None:
    owner_id = dev_owner.profile.id
    other_id = dev_other.profile.id
    third_user = make_user(email="third@example.com")
    third_id = make_developer_profile(third_user).id
    unrelated_id = make_developer_profile(make_user()).id
    outgoing = make_table_question(owner_id)
    incoming = make_table_question(other_id)
    missing_grantor = make_table_question(other_id)
    first_shared_at = datetime(2026, 2, 1, tzinfo=UTC)
    second_shared_at = datetime(2026, 2, 2, tzinfo=UTC)
    db_session.add_all(
        [
            ResourceAccess(
                resource_id=outgoing.id,
                granted_by_id=owner_id,
                granted_to_id=other_id,
                access_level=AccessLevel.VIEW,
                created_at=first_shared_at,
            ),
            ResourceAccess(
                resource_id=outgoing.id,
                granted_by_id=owner_id,
                granted_to_id=third_id,
                access_level=AccessLevel.EDIT,
                created_at=second_shared_at,
            ),
            ResourceAccess(
                resource_id=outgoing.id,
                granted_by_id=other_id,
                granted_to_id=unrelated_id,
                access_level=AccessLevel.FULL,
            ),
            ResourceAccess(
                resource_id=incoming.id,
                granted_by_id=other_id,
                granted_to_id=owner_id,
                access_level=AccessLevel.EDIT,
            ),
            ResourceAccess(
                resource_id=missing_grantor.id,
                granted_to_id=owner_id,
                access_level=AccessLevel.VIEW,
            ),
        ]
    )
    db_session.commit()

    tables = QuestionTables(db_session)
    (sent,) = tables.shared_by_me(owner_id)
    assert sent.question_id == outgoing.id
    assert sent.granted_by_email == dev_owner.user.email
    assert set(sent.granted_to_emails) == {dev_other.user.email, third_user.email}
    assert set(sent.member_ids) == {dev_other.user.id, third_user.id}
    assert set(sent.access_levels) == {AccessLevel.VIEW, AccessLevel.EDIT}
    assert (
        sent.shared_at is not None
        and sent.shared_at.replace(tzinfo=UTC) == first_shared_at
    )

    received = {row.question_id: row for row in tables.shared_with_me(owner_id)}
    assert set(received) == {incoming.id, missing_grantor.id}
    assert received[incoming.id].granted_by_email == dev_other.user.email
    assert received[incoming.id].granted_to_emails == [dev_owner.user.email]
    assert received[incoming.id].access_levels == [AccessLevel.EDIT]
    assert received[missing_grantor.id].granted_by_email is None
    assert received[missing_grantor.id].access.direct == AccessLevel.VIEW
    assert received[missing_grantor.id].shared_at is not None
    (other_row,) = tables.shared_with_me(other_id)
    assert other_row.question_id == outgoing.id
    assert other_row.granted_to_emails == [dev_other.user.email]
    assert other_row.access_levels == [AccessLevel.VIEW]


def test_shared_by_me_requires_current_visibility_after_ownership_changes(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
    make_table_question: MakeTableQuestion,
) -> None:
    """An outgoing grant alone cannot keep a private question visible."""
    grantor_id = dev_owner.profile.id
    recipient_id = dev_other.profile.id
    new_owner_id = make_developer_profile(make_user()).id
    question = make_table_question(grantor_id)
    db_session.add(
        ResourceAccess(
            resource_id=question.id,
            granted_by_id=grantor_id,
            granted_to_id=recipient_id,
            access_level=AccessLevel.VIEW,
        )
    )
    db_session.commit()
    tables = QuestionTables(db_session)
    assert [row.question_id for row in tables.shared_by_me(grantor_id)] == [question.id]

    question.resource.owner_id = new_owner_id
    db_session.commit()
    assert tables.shared_by_me(grantor_id) == []
    assert [row.question_id for row in tables.shared_with_me(recipient_id)] == [
        question.id
    ]

    question.resource.status = ResourceStatus.PUBLISHED
    db_session.commit()
    assert [row.question_id for row in tables.shared_by_me(grantor_id)] == [question.id]


def test_incoming_requires_current_owner_contribution_and_caller_access(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """Exclude stale grants, invalid contributions and unrelated collections."""
    owner = dev_owner.profile.id
    actor = dev_other.profile.id
    third = make_developer_profile(make_user()).id
    question = make_table_question(owner)
    own = make_table_question(actor)
    public = make_table_question(owner, status=ResourceStatus.PUBLISHED)
    mine = make_table_collection(actor)
    unrelated = make_table_collection(owner, status=ResourceStatus.PUBLISHED)
    link = QuestionCollectionLink(
        question_id=question.id, collection_id=mine.id, contributed_by_id=third
    )
    db_session.add_all(
        [
            link,
            QuestionCollectionLink(
                question_id=own.id, collection_id=mine.id, contributed_by_id=actor
            ),
            QuestionCollectionLink(
                question_id=question.id,
                collection_id=unrelated.id,
                contributed_by_id=owner,
            ),
            QuestionCollectionLink(
                question_id=public.id,
                collection_id=unrelated.id,
                contributed_by_id=owner,
            ),
            ResourceAccess(
                resource_id=own.id, granted_to_id=actor, access_level=AccessLevel.VIEW
            ),
            ResourceAccess(
                resource_id=unrelated.id,
                granted_to_id=third,
                access_level=AccessLevel.FULL,
            ),
        ]
    )
    db_session.commit()
    tables = QuestionTables(db_session)
    assert tables.shared_with_me(actor) == []

    link.contributed_by_id = owner
    db_session.commit()
    (row,) = tables.shared_with_me(actor)
    assert row.question_id == question.id
    assert row.access.direct is None
    assert row.access.effective == AccessLevel.EDIT
    assert [path.id for path in row.access.paths] == [mine.id]

    question.resource.owner_id = third
    db_session.commit()
    assert tables.shared_with_me(actor) == []


def test_incoming_pages_are_stable_and_use_at_most_two_reads(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """Page by question ID on equal dates, regardless of overlapping shares."""
    owner = dev_owner.profile.id
    actor = dev_other.profile.id
    stamp = datetime(2026, 1, 1, tzinfo=UTC)
    questions = [
        make_table_question(
            owner, title=f"Beam {i}", created_at=stamp, updated_at=stamp
        )
        for i in range(26)
    ]
    ids = sorted(q.id for q in questions)
    for level in (AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.FULL):
        collection = make_table_collection(owner)
        db_session.add(
            ResourceAccess(
                resource_id=collection.id, granted_to_id=actor, access_level=level
            )
        )
        db_session.add_all(
            QuestionCollectionLink(
                question_id=qid, collection_id=collection.id, contributed_by_id=owner
            )
            for qid in ids
        )
    db_session.add(
        ResourceAccess(
            resource_id=ids[0], granted_to_id=actor, access_level=AccessLevel.VIEW
        )
    )
    db_session.commit()
    tables = QuestionTables(db_session)
    statements: list[str] = []

    def record(_conn: object, _cursor: object, sql: str, *_args: object) -> None:
        """Count statements only during the table call."""
        statements.append(sql.lstrip().split()[0].upper())

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", record)
    try:
        for offset, expected in [(0, ids[:25]), (25, ids[25:]), (26, [])]:
            statements.clear()
            page = tables.shared_with_me(
                actor, SharedWithMeQuestionSearch(offset=offset)
            )
            assert statements == ["SELECT"] * (2 if expected else 1)
            assert [row.question_id for row in page] == expected
            for row in page:
                assert row.access.effective == AccessLevel.EDIT
                assert row.access.source == "collection"
                assert sorted(path.level for path in row.access.paths) == [
                    "edit",
                    "edit",
                    "view",
                ]
    finally:
        event.remove(connection, "before_cursor_execute", record)

    params = SharedWithMeQuestionSearch(
        question_ids=[questions[0].id, questions[1].id], search="beam 1", limit=1
    )
    (match,) = tables.shared_with_me(actor, params)
    assert match.question_id == questions[1].id
    params.status = ResourceStatus.PUBLISHED
    assert tables.shared_with_me(actor, params) == []
