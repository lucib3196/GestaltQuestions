from unittest.mock import Mock

import pytest
from sqlmodel import Session

from backend.accounts import InstitutionDB, InstitutionValidationError


@pytest.mark.asyncio
async def test_get_institution_with_none_identifier_raises_validation_error() -> None:
    """Reject a missing identifier before querying storage."""
    session = Mock(spec=Session)
    repository = InstitutionDB(session)
    with pytest.raises(
        InstitutionValidationError,
        match="Institution identifier cannot be None",
    ):
        await repository.get_institution(None)
    session.exec.assert_not_called()
