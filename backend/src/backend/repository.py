from uuid import UUID

from sqlmodel import Session, SQLModel

from backend.interfaces.repository import Repository


class SQLModelRepository[RecordT: SQLModel](Repository[RecordT]):
    """Stage changes using the caller's session and transaction."""

    def __init__(self, session: Session, model: type[RecordT]) -> None:
        self._session = session
        self._model = model

    def add(self, record: RecordT) -> RecordT:
        self._session.add(record)
        return record

    def edit(self, record: RecordT) -> RecordT:
        """Use the session's change tracking for an attached record."""
        if record not in self._session:
            raise ValueError("Edit requires a record attached to this session")
        return record

    def delete(self, record: RecordT) -> None:
        self._session.delete(record)

    def get(self, record_id: UUID) -> RecordT | None:
        return self._session.get(self._model, record_id)
