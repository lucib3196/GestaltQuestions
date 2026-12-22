"""Verify execution and validation independently of query construction."""

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy import literal, literal_column, select
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from backend.tables import Table
from backend.tables.exceptions import TableExecutionError, TableRowValidationError


class NumberRow(BaseModel):
    """Require an integer result from each executed statement."""

    value: int


def test_table_reuses_its_response_model_for_independent_statements(
    db_session: Session,
) -> None:
    """A configured executor validates different statements with the same model."""
    table = Table(db_session, NumberRow)

    assert table.execute(select(literal("42").label("value"))) == [NumberRow(value=42)]
    assert table.execute(select(literal(7).label("value"))) == [NumberRow(value=7)]


def test_table_reports_invalid_response_data(db_session: Session) -> None:
    """Rows outside the declared response contract produce a validation error."""
    table = Table(db_session, NumberRow)

    with pytest.raises(TableRowValidationError) as error:
        table.execute(select(literal("not an integer").label("value")))

    assert isinstance(error.value.__cause__, ValidationError)


def test_table_reports_database_execution_errors(db_session: Session) -> None:
    """Database failures retain the existing table execution error contract."""
    table = Table(db_session, NumberRow)

    with pytest.raises(TableExecutionError) as error:
        table.execute(select(literal_column("missing_column").label("value")))

    assert isinstance(error.value.__cause__, SQLAlchemyError)
