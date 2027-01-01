"""Check incoming row validation independently of the database driver."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.question.tables.lists.shared_with_me import (
    IncomingQuestionRow,
    SharedWithMeQuestionTableRow,
)
from backend.resources import AccessLevel


@pytest.fixture
def incoming_mapping() -> dict[str, object]:
    """Represent a page row with no matching direct grant."""
    return {
        "question_id": uuid4(),
        "title": "Beam Deflection",
        "isAdaptive": False,
        "status": "draft",
        "topics": None,
        "question_type": None,
        "available_runtimes": None,
        "access_levels": None,
        "granted_by_email": None,
        "granted_to_emails": None,
        "shared_at": None,
    }


@pytest.mark.parametrize(
    ("levels", "emails"),
    [
        ('["VIEW"]', '["quinn@example.test"]'),
        (["VIEW"], ["quinn@example.test"]),
        (["view"], ["quinn@example.test"]),
    ],
)
def test_incoming_normalizes_json_and_native_arrays(
    incoming_mapping: dict[str, object], levels: object, emails: object
) -> None:
    """Accept SQLite JSON and PostgreSQL-style arrays with enum names or values."""
    row = IncomingQuestionRow.model_validate(
        {**incoming_mapping, "access_levels": levels, "granted_to_emails": emails}
    )
    assert row.access_levels == [AccessLevel.VIEW]
    assert row.granted_to_emails == ["quinn@example.test"]


def test_incoming_row_requires_resolved_access(
    incoming_mapping: dict[str, object],
) -> None:
    """Only the intermediate row may omit the access explanation."""
    row = IncomingQuestionRow.model_validate(incoming_mapping)
    assert row.access_levels == row.granted_to_emails == []
    with pytest.raises(ValidationError, match="access"):
        SharedWithMeQuestionTableRow.model_validate(row.model_dump())


@pytest.mark.parametrize("levels", [["OWNER"], ["unknown"], ["VIEW", "EDIT"]])
def test_incoming_rejects_invalid_question_grants(
    incoming_mapping: dict[str, object], levels: list[str]
) -> None:
    """Reject ownership and inconsistent roles before selecting a permission."""
    with pytest.raises(ValidationError, match="access_levels"):
        IncomingQuestionRow.model_validate(
            {**incoming_mapping, "access_levels": levels}
        )
