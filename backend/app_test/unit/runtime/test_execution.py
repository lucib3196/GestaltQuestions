"""Check prepared question serialization through the public interface."""

from uuid import uuid4

import pytest
from pydantic import TypeAdapter

from backend.question import QuestionRead
from backend.resources import ResourceStatus
from backend.runtime import (
    PreparedAdaptiveQuestion,
    PreparedQuestion,
    PreparedStaticQuestion,
    QuestionFiles,
    RuntimeExecutionPayload,
    RuntimeLanguage,
)
from backend.storage import FilePayload


@pytest.mark.parametrize("adaptive", [True, False])
def test_prepared_question_round_trip(adaptive: bool) -> None:
    """The kind field selects the matching concrete model on deserialization."""
    question = QuestionRead(
        id=uuid4(),
        title="Load",
        storage_type="local",
        status=ResourceStatus.DRAFT,
        isAdaptive=adaptive,
        ai_generated=False,
    )
    files = QuestionFiles.from_file_data(
        [
            FilePayload(filename="question.html", content=b"Load"),
            FilePayload(filename="server.py", content="def generate(): return {}"),
        ]
    )
    assert files.question_html == "Load"
    prepared: PreparedQuestion
    if adaptive:
        prepared = PreparedAdaptiveQuestion(
            qmeta=question,
            question_files=files,
            runtime=RuntimeExecutionPayload(
                language=RuntimeLanguage.PYTHON,
                entry="server.py",
                files=files.files,
            ),
        )
    else:
        prepared = PreparedStaticQuestion(qmeta=question, question_files=files)
    adapter = TypeAdapter(PreparedQuestion)
    restored = adapter.validate_json(adapter.dump_json(prepared))
    assert type(restored) is type(prepared)
    assert restored.model_dump(mode="json") == prepared.model_dump(mode="json")
