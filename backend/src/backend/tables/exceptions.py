class TableError(Exception):
    """Base exception for generic table query and execution errors."""


class TableExecutionError(TableError):
    """Raised when a table query cannot be executed."""


class TableRowValidationError(TableError):
    """Raised when query rows cannot be validated against the row model."""
