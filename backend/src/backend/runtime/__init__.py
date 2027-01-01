"""Public interface for discovering, configuring and executing question generators.

Import persisted tables from backend.runtime.models and database adapters
from backend.runtime.repository. The service modules implement this interface.
"""

from .configuration import (
    RuntimeConfig,
    RuntimeConfigCreate,
    RuntimeConfigRead,
    RuntimeConfigSource,
    RuntimeConfigUpdate,
    RuntimeEntryPoint,
    RuntimeLanguage,
    RuntimeSelection,
    RuntimeSettings,
)
from .exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
    MissingQuestionFileError,
    MissingRuntimeOutputError,
    RuntimeExecutionError,
    RuntimePrepareError,
    RuntimeResolutionError,
)
from .execution import (
    PreparedAdaptiveQuestion,
    PreparedQuestion,
    PreparedStaticQuestion,
    QuestionFiles,
    RenderedQuestion,
    RuntimeExecutionPayload,
)
from .service.renderer import TemplateRenderer, TemplateRendererConfig
from .service.resolver import RuntimeResolver
from .service.runner import QuestionRunner
from .service.sync import RuntimeSync

__all__ = [
    "ConfigurationError",
    "InvalidEntryError",
    "InvalidFilePayloadError",
    "MissingQuestionFileError",
    "MissingRuntimeOutputError",
    "PreparedAdaptiveQuestion",
    "PreparedQuestion",
    "PreparedStaticQuestion",
    "QuestionFiles",
    "QuestionRunner",
    "RenderedQuestion",
    "RuntimeConfig",
    "RuntimeConfigCreate",
    "RuntimeConfigRead",
    "RuntimeConfigSource",
    "RuntimeConfigUpdate",
    "RuntimeEntryPoint",
    "RuntimeExecutionError",
    "RuntimeExecutionPayload",
    "RuntimeLanguage",
    "RuntimePrepareError",
    "RuntimeResolutionError",
    "RuntimeResolver",
    "RuntimeSelection",
    "RuntimeSettings",
    "RuntimeSync",
    "TemplateRenderer",
    "TemplateRendererConfig",
]
