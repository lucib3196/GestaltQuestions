from sqlmodel import Session, select

from backend.question.models import Topic
from backend.question.repository.topics import TopicRepository


def test_create_or_get_reuses_topic_regardless_of_case(db_session: Session) -> None:
    repository = TopicRepository(db_session)
    assert repository.get_by_name("Algebra") is None

    created = repository.create_or_get("Algebra")
    topic_id = created.id
    db_session.commit()
    db_session.expunge_all()

    found = repository.get_by_name("ALGEBRA")
    assert found is not None
    assert found.id == topic_id
    assert found.name == "Algebra"

    assert repository.create_or_get("algebra").id == topic_id
    db_session.commit()
    assert len(db_session.exec(select(Topic)).all()) == 1
