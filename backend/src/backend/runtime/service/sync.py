from collections.abc import Sequence
from uuid import UUID

from sqlmodel import Session

from backend.runtime.configuration import (
    RuntimeConfig,
    RuntimeConfigCreate,
    RuntimeConfigSource,
)
from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
)
from backend.runtime.models import QuestionRuntime
from backend.runtime.repository import QuestionRuntimeRepository
from backend.runtime.service.discovery import discover_runtimes


class RuntimeSync:
    """Replace or synchronize runtime metadata and commit the supplied session."""

    def __init__(
        self,
        session: Session,
        runtimes: QuestionRuntimeRepository,
    ) -> None:
        """Use a runtime repository bound to the supplied session."""
        self._session = session
        self._runtimes = runtimes

    # Public methods
    async def replace_configurations(
        self,
        question_id: UUID,
        configurations: Sequence[RuntimeConfig],
        filenames: Sequence[str],
    ) -> list[QuestionRuntime]:
        """Replace all configurations with manual definitions in one transaction.

        Retained languages preserve their row identities. Omitted languages are
        removed, so an empty collection clears all runtimes. A sole enabled
        runtime becomes the default. Commit and rollback affect the supplied
        session, including any other pending changes.
        """
        try:
            desired = [
                RuntimeConfigCreate(
                    **configuration.model_dump(exclude={"source"}),
                    source=RuntimeConfigSource.MANUAL,
                )
                for configuration in configurations
            ]
            self._validate_configurations(desired, filenames)
            enabled = [runtime for runtime in desired if runtime.enabled]
            if len(enabled) == 1:
                enabled[0].is_default = True
            existing = await self._runtimes.list_for_question(
                question_id, include_disabled=True
            )
            persisted = await self._persist_configurations(
                question_id, existing, desired
            )
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return persisted

    async def sync_from_filenames(
        self,
        question_id: UUID,
        filenames: Sequence[str],
        *,
        overwrite_manual: bool = False,
    ) -> list[QuestionRuntime]:
        """Synchronize runtime configurations and commit the changes.

        Manual configurations survive unless a discovered configuration replaces
        the same language with overwrite_manual enabled. File-derived settings,
        including enabled flags, follow the supplied files. Database changes
        commit on success and roll back on failure, including other pending
        changes in the supplied session.
        """
        try:
            discovered = discover_runtimes(filenames)
            existing = await self._runtimes.list_for_question(
                question_id, include_disabled=True
            )
            desired = self._merge_configurations(
                discovered,
                existing,
                overwrite_manual=overwrite_manual,
            )

            self._validate_configurations(desired, filenames)

            persisted = await self._persist_configurations(
                question_id,
                existing,
                desired,
            )
            self._session.commit()

        except Exception:
            self._session.rollback()
            raise

        return persisted

    # Private helpers

    def _validate_configurations(
        self,
        configurations: Sequence[RuntimeConfigCreate],
        filenames: Sequence[str],
    ) -> None:
        """Validate language uniqueness, enabled defaults, and generator entries."""
        names = set(filenames)
        if len(names) != len(filenames):
            raise InvalidFilePayloadError("Question files contain duplicate filenames.")
        languages = [runtime.language for runtime in configurations]
        if len(languages) != len(set(languages)):
            raise ConfigurationError("Configure at most one runtime per language.")
        enabled = [runtime for runtime in configurations if runtime.enabled]
        if sum(runtime.is_default for runtime in enabled) > 1:
            raise ConfigurationError("Configure at most one enabled default runtime.")
        for runtime in enabled:
            if runtime.entry not in names:
                raise InvalidEntryError(
                    f"Runtime entry '{runtime.entry}' was not found in the question files."
                )
            if not runtime.func_name.strip():
                raise ConfigurationError(
                    f"Runtime '{runtime.language}' needs a function name."
                )

    def _merge_configurations(
        self,
        discovered: Sequence[RuntimeConfigCreate],
        existing: Sequence[QuestionRuntime],
        *,
        overwrite_manual: bool,
    ) -> list[RuntimeConfigCreate]:
        """Preserve manual definitions and reconcile the effective default."""
        desired = {runtime.language: runtime.model_copy() for runtime in discovered}

        for runtime in existing:
            if runtime.source == RuntimeConfigSource.INFERRED:
                continue
            if overwrite_manual and runtime.language in desired:
                continue
            configuration = RuntimeConfigCreate.model_validate(
                runtime, from_attributes=True
            )
            # Preserve legacy config-file settings as manual definitions.
            configuration.source = RuntimeConfigSource.MANUAL
            desired[runtime.language] = configuration

        enabled = [runtime for runtime in desired.values() if runtime.enabled]
        manual_defaults = [
            runtime
            for runtime in enabled
            if runtime.source == RuntimeConfigSource.MANUAL and runtime.is_default
        ]
        if len(manual_defaults) > 1:
            raise ConfigurationError(
                "Configure at most one enabled manual default runtime."
            )

        if len(enabled) == 1:
            enabled[0].is_default = True
        elif len(enabled) > 1:
            default_language = (
                manual_defaults[0].language
                if manual_defaults
                else next(
                    (
                        row.language
                        for row in existing
                        if row.enabled and row.is_default
                    ),
                    None,
                )
            )
            for runtime in enabled:
                runtime.is_default = runtime.language == default_language

        return list(desired.values())

    async def _persist_configurations(
        self,
        question_id: UUID,
        existing: Sequence[QuestionRuntime],
        desired: Sequence[RuntimeConfigCreate],
    ) -> list[QuestionRuntime]:
        """Update retained rows and delete obsolete file-derived configurations."""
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
