"""Verify the owned list's query and response contract."""

import pytest
from sqlmodel import Session

from app_test.support.actors import DeveloperActor
from app_test.support.tables import (
    MakeTableQuestion,
    make_table_question as make_table_question,
)
from backend.question.models import QType, QuestionType, Topic
from backend.question.tables import QuestionTables
from backend.question.tables.lists.owned import (
    OwnedQuestionRow,
    OwnedQuestionSearch,
    owned_questions_statement,
)
from backend.resources import ResourceStatus
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime


@pytest.mark.parametrize("id_filter", ["question_id", "question_ids"])
def test_owned_statement_id_filters_cannot_include_another_owners_question(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    id_filter: str,
) -> None:
    """Explicit IDs still intersect the required owner condition."""
    make_table_question(dev_owner.profile.id)
    foreign = make_table_question(dev_other.profile.id)
    params = OwnedQuestionSearch.model_validate(
        {id_filter: foreign.id if id_filter == "question_id" else [foreign.id]}
    )

    statement = owned_questions_statement(
        dev_owner.profile.id, params, dialect="sqlite"
    )

    assert db_session.execute(statement).mappings().all() == []


def test_owned_statement_filters_related_records_without_trimming_metadata(
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_question: MakeTableQuestion,
) -> None:
    """Related-record filters preserve complete metadata and one question row."""
    question = make_table_question(dev_owner.profile.id, title="Beam bending")
    question.topics = [Topic(name="Mechanics"), Topic(name="Structures")]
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
            ),
        ]
    )
    db_session.commit()
    make_table_question(dev_owner.profile.id, title="Unrelated question")
    params = OwnedQuestionSearch(
        search="BEAM",
        status=ResourceStatus.DRAFT,
        topic=" mechanics ",
        qtype=[QType.NUM],
        language=RuntimeLanguage.PYTHON,
        isAdaptive=False,
        ai_generated=False,
    )

    statement = owned_questions_statement(
        dev_owner.profile.id, params, dialect="sqlite"
    )
    (record,) = db_session.execute(statement).mappings().all()
    row = OwnedQuestionRow.model_validate(record)

    assert row.question_id == question.id
    assert set(row.topics or ()) == {"Mechanics", "Structures"}
    assert set(row.question_type or ()) == {QType.NUM, QType.MC}
    assert set(row.available_runtimes or ()) == {
        RuntimeLanguage.PYTHON,
        RuntimeLanguage.JAVASCRIPT,
    }


def test_owned_search_reuses_executor_without_retaining_search_conditions(
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_question: MakeTableQuestion,
) -> None:
    """Each search returns its declared response type with independent filters."""
    first = make_table_question(dev_owner.profile.id)
    second = make_table_question(dev_owner.profile.id)
    tables = QuestionTables(db_session)

    (row,) = tables.owned(
        dev_owner.profile.id, OwnedQuestionSearch(question_id=first.id)
    )
    assert isinstance(row, OwnedQuestionRow)
    assert row.question_id == first.id

    rows = tables.owned(dev_owner.profile.id)
    assert all(isinstance(item, OwnedQuestionRow) for item in rows)
    assert {item.question_id for item in rows} == {first.id, second.id}
    assert (
        tables.owned(dev_owner.profile.id, OwnedQuestionSearch(question_ids=[])) == []
    )
