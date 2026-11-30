import pytest
from sqlmodel import Session, select

from backend.question import QType, QuestionType
from backend.question.repository import QuestionTypeRepository, seed_question_types


@pytest.fixture
def qtype_repository(db_session: Session) -> QuestionTypeRepository:
    return QuestionTypeRepository(db_session)


def test_add_and_get_question_type(
    qtype_repository: QuestionTypeRepository, db_session: Session
) -> None:
    created = qtype_repository.add(
        QuestionType(name=QType.MC, display_name=QType.MC.display_name)
    )
    created_id = created.id
    db_session.commit()
    db_session.expunge_all()

    found = qtype_repository.get(created_id)
    assert found is not None
    assert found.name == QType.MC
    assert found.display_name == QType.MC.display_name
    assert found.description is None


def test_seed_question_types_is_idempotent(
    qtype_repository: QuestionTypeRepository, db_session: Session
) -> None:
    seed_question_types(qtype_repository)
    db_session.commit()

    ids = {}
    for qtype in QType:
        found = qtype_repository.get_by_name(qtype.value.upper())
        assert found is not None
        assert found.name == qtype
        assert found.display_name == qtype.display_name
        assert found.description
        ids[qtype] = found.id

    seed_question_types(qtype_repository)
    db_session.commit()
    db_session.expire_all()

    saved = db_session.exec(select(QuestionType)).all()
    assert len(saved) == len(ids)
    assert {entry.name: entry.id for entry in saved} == ids
