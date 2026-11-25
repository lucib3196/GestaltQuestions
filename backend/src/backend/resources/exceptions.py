from backend.authorization.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessError,
    ResourceAccessValidationError,
)

__all__ = [
    "ResourceAccessDenied",
    "ResourceAccessError",
    "ResourceAccessValidationError",
    "ResourceNotFound",
]


class ResourceNotFound(LookupError):
    """The requested resource or its subtype could not be loaded."""
