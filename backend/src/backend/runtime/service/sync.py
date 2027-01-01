from collections.abc import Sequence
from uuid import UUID

from sqlmodel import Session

from backend.runtime.configuration import (
    DEFAULT_RUNTIME_LANGUAGE,
    RuntimeConfig,
    RuntimeConfigCreate,
    RuntimeConfigSource,
    RuntimeLanguage,
)
from backend.runtime.exceptions import ConfigurationError
from backend.runtime.models import QuestionRuntime
from backend.runtime.repository import QuestionRuntimeRepository
from backend.runtime.service.resolver import RuntimeResolver


class RuntimeSync:
    """Flush runtime changes within the caller's transaction.

    The caller owns commit and rollback. The session and repository must share
    the same transaction. Each operation returns all resulting runtime rows.
    """

    def __init__(self, session: Session, runtimes: QuestionRuntimeRepository) -> None:
        """Use the same session as the runtime repository."""
        self._session = session
        self._runtimes = runtimes

    # Public methods

    def sync_from_filenames(
        self,
        question_id: UUID,
        filenames: Sequence[str],
        *,
        overwrite_manual: bool = False,
    ) -> list[QuestionRuntime]:
        """Refresh inferred settings from a complete list of question filenames.

        Manual entries survive unless overwrite_manual is enabled and discovery
        finds a conventional generator for the same language.
        """
        discovered = RuntimeResolver.discover_runtimes(filenames)
        existing = self._load(question_id)
        desired = self._merge_configurations(
            discovered, existing, overwrite_manual=overwrite_manual
        )
        return self._apply(question_id, existing, desired, filenames)

    def configure_runtime(
        self,
        question_id: UUID,
        configuration: RuntimeConfig,
        filenames: Sequence[str],
    ) -> list[QuestionRuntime]:
        """Set one manual entry and keep the current default unless explicitly selected."""
        existing = self._load(question_id)
        desired = [
            self._copy(row)
            for row in existing
            if row.language != configuration.language
        ]
        desired.append(self._manual(configuration))
        preferred = configuration.language if configuration.is_default else None
        return self._apply(
            question_id, existing, desired, filenames, preferred=preferred
        )

    def replace_configurations(
        self,
        question_id: UUID,
        configurations: Sequence[RuntimeConfig],
        filenames: Sequence[str],
    ) -> list[QuestionRuntime]:
        """Replace all settings with manual definitions. An empty list clears them."""
        desired = [self._manual(config) for config in configurations]
        RuntimeResolver.validate_configurations(desired, filenames)
        self._select_default(desired, None)
        return self._persist_configurations(
            question_id, self._load(question_id), desired
        )

    def set_default(
        self, question_id: UUID, language: RuntimeLanguage
    ) -> list[QuestionRuntime]:
        """Select an enabled language without changing its source or entry."""
        existing = self._load(question_id)
        desired = [self._copy(row) for row in existing]
        self._select_default(desired, language)
        return self._persist_configurations(question_id, existing, desired)

    def reset_to_inferred(
        self,
        question_id: UUID,
        language: RuntimeLanguage,
        filenames: Sequence[str],
    ) -> list[QuestionRuntime]:
        """Restore one conventional entry and leave other languages configured."""
        discovered = RuntimeResolver.discover_runtimes(filenames)
        inferred = next((row for row in discovered if row.language == language), None)
        if inferred is None:
            raise ConfigurationError(f"No conventional generator for '{language}'.")

        existing = self._load(question_id)
        desired = [self._copy(row) for row in existing if row.language != language]
        inferred.is_default = False
        desired.append(inferred)
        return self._apply(question_id, existing, desired, filenames)

    # Private helpers

    def _load(self, question_id: UUID) -> Sequence[QuestionRuntime]:
        """Include disabled settings so discovery cannot silently re-enable them."""
        return self._runtimes.list_for_question(question_id, include_disabled=True)

    def _merge_configurations(
        self,
        discovered: Sequence[RuntimeConfigCreate],
        existing: Sequence[QuestionRuntime],
        *,
        overwrite_manual: bool,
    ) -> list[RuntimeConfigCreate]:
        """Rebuild inferred entries, then overlay manual and legacy settings."""
        # Discovery only sees conventional files. Choose the default after merging.
        desired = {
            config.language: config.model_copy(update={"is_default": False})
            for config in discovered
        }
        for row in existing:
            if row.source == RuntimeConfigSource.INFERRED:
                continue
            if overwrite_manual and row.language in desired:
                continue
            desired[row.language] = self._manual(row)
        return list(desired.values())

    def _apply(
        self,
        question_id: UUID,
        existing: Sequence[QuestionRuntime],
        desired: list[RuntimeConfigCreate],
        filenames: Sequence[str],
        *,
        preferred: RuntimeLanguage | None = None,
    ) -> list[QuestionRuntime]:
        """Preserve an available default and validate before changing stored rows."""
        if preferred is None:
            available = {config.language for config in desired if config.enabled}
            preferred = next(
                (
                    row.language
                    for row in existing
                    if row.enabled and row.is_default and row.language in available
                ),
                None,
            )
        self._select_default(desired, preferred)
        RuntimeResolver.validate_configurations(desired, filenames)
        return self._persist_configurations(question_id, existing, desired)

    def _persist_configurations(
        self,
        question_id: UUID,
        existing: Sequence[QuestionRuntime],
        desired: Sequence[RuntimeConfigCreate],
    ) -> list[QuestionRuntime]:
        """Flush changes in place and remove languages omitted from the desired set."""
        existing_by_language = {runtime.language: runtime for runtime in existing}
        desired_by_language = {runtime.language: runtime for runtime in desired}

        # Flush the previous default first so row ordering cannot violate the
        # unique index when another runtime becomes the enabled default.
        cleared_default = False
        for runtime in existing:
            replacement = desired_by_language.get(runtime.language)
            retains_default = (
                replacement is not None
                and replacement.enabled
                and replacement.is_default
            )
            if runtime.enabled and runtime.is_default and not retains_default:
                runtime.is_default = False
                self._runtimes.edit(runtime)
                cleared_default = True
        if cleared_default:
            self._session.flush()

        changed = False
        for runtime in existing:
            if runtime.language not in desired_by_language:
                self._runtimes.delete(runtime)
                changed = True

        persisted: list[QuestionRuntime] = []
        for configuration in desired:
            runtime = existing_by_language.get(configuration.language)
            values = configuration.model_dump()
            if runtime is None:
                runtime = self._runtimes.add(
                    QuestionRuntime(question_id=question_id, **values)
                )
                changed = True
            elif any(
                getattr(runtime, field) != value for field, value in values.items()
            ):
                runtime.sqlmodel_update(values)
                self._runtimes.edit(runtime)
                changed = True
            persisted.append(runtime)

        if changed:
            self._session.flush()

        return persisted

    # Static methods

    @staticmethod
    def _select_default(
        desired: Sequence[RuntimeConfigCreate],
        preferred: RuntimeLanguage | None,
    ) -> None:
        """Select an explicit, existing, or automatically preferred runtime."""
        enabled = [config for config in desired if config.enabled]
        if preferred is not None:
            if not any(config.language == preferred for config in enabled):
                raise ConfigurationError(f"No enabled runtime for '{preferred}'.")
        elif len(enabled) == 1:
            preferred = enabled[0].language
        elif any(config.is_default for config in enabled):
            return
        elif any(config.language == DEFAULT_RUNTIME_LANGUAGE for config in enabled):
            preferred = DEFAULT_RUNTIME_LANGUAGE
        else:
            return

        for config in enabled:
            config.is_default = config.language == preferred

    @staticmethod
    def _copy(row: QuestionRuntime) -> RuntimeConfigCreate:
        """Copy stored settings without modifying an attached database row."""
        return RuntimeConfigCreate.model_validate(row, from_attributes=True)

    @staticmethod
    def _manual(config: RuntimeConfig) -> RuntimeConfigCreate:
        """Copy only configurable fields and mark their source as manual."""
        return RuntimeConfigCreate(
            **config.model_dump(include=set(RuntimeConfig.model_fields)),
            source=RuntimeConfigSource.MANUAL,
        )
