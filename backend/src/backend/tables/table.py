from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import Select
from sqlmodel import Session

from .exceptions import TableExecutionError, TableRowValidationError


class Table[RowModel: BaseModel]:
    """Execute statements and validate rows against a response model."""

    def __init__(
        self,
        session: Session,
        row_model: type[RowModel],
    ) -> None:
        """Bind execution to a database session and response model."""
        self._session = session
        self._row_model = row_model

    def execute(self, stmt: Select[Any]) -> list[RowModel]:
        """Execute a statement and validate each mapping with the row model."""
        try:
            rows = self._session.execute(stmt).mappings().all()

        except SQLAlchemyError as e:
            raise TableExecutionError(f"Failed to execute table query: {e}") from e

        try:
            return [self._row_model.model_validate(row) for row in rows]
        except ValidationError as e:
            raise TableRowValidationError(
                f"Failed to validate table rows with {self._row_model.__name__}: {e}"
            ) from e
