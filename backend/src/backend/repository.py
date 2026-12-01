from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Session, SQLModel

from backend.interfaces.repository import Repository


class SQLModelRepository[RecordT: SQLModel, UpdateT: BaseModel](
    Repository[RecordT, UpdateT]
):
    """Stage changes using the caller's session and transaction."""

    def __init__(self, session: Session, model: type[RecordT]) -> None:
        self._session = session
        self._model = model


    def add(self, record: RecordT) -> RecordT:
        self._session.add(record)
        return record

    def edit(self, record: RecordT, update: UpdateT | None = None) -> RecordT:
        """Use the session's change tracking for an attached record."""
        if record not in self._session:
            raise ValueError("Edit requires a record attached to this session")

        if update is not None:
            changes = update.model_dump(exclude_unset=True)
            record.sqlmodel_update(changes)
        return record

    def delete(self, record: RecordT) -> None:
        self._session.delete(record)

    def get(self, record_id: UUID) -> RecordT | None:
        return self._session.get(self._model, record_id)
    
    @property
    def model(self) -> type[RecordT]:
        """Return the mapped table class for this repository."""
        return self._model
