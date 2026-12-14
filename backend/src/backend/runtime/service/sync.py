from collections.abc import Sequence
from uuid import UUID

from sqlmodel import Session

from backend.runtime.exceptions import ConfigurationError, InvalidEntryError
from backend.runtime.model import QuestionRunTime, RuntimeConfigSource
from backend.runtime.repository.runtime import QuestionRuntimeRepository
from backend.runtime.schema import QuestionRuntimeCreate
from backend.runtime.service.resolver import RuntimeResolver
from backend.storage import FilePayload


class RuntimeSync:
    """Synchronize runtime metadata and commit the supplied session."""

    def __init__(
        self,
        session: Session,
        runtimes: QuestionRuntimeRepository,
        resolver: RuntimeResolver,
    ) -> None:
        """Use a runtime repository bound to the supplied session."""
        self._session = session
        self._runtimes = runtimes
        self._resolver = resolver

    # Public methods
    async def sync_from_files(
        self,
        question_id: UUID,
        files: Sequence[FilePayload],
        *,
        overwrite_manual: bool = False,
    ) -> list[QuestionRunTime]:
        """Synchronize runtime configurations and commit the changes.

        Manual configurations survive unless a discovered configuration replaces
        the same language with overwrite_manual enabled. File-derived settings,
        including enabled flags, follow the supplied files. Database changes
        commit on success and roll back on failure, including other pending
        changes in the supplied session.
        """
        discovered = self._resolver.discover(files)

        try:
            existing = await self._runtimes.list_question_runtimes(
                question_id, include_disabled=True
            )
            desired = self._merge_configurations(
                discovered,
                existing,
                overwrite_manual=overwrite_manual,
            )

            filenames = {file.filename for file in files}
            for runtime in desired:
                if not runtime.enabled:
                    continue

                if runtime.entry not in filenames:
                    raise InvalidEntryError(
                        f"Runtime entry '{runtime.entry}' was not found "
                        "in the question files."
                    )

                if not runtime.func_name.strip():
                    raise ConfigurationError(
                        f"Runtime '{runtime.language}' needs a function name."
                    )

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

    def _merge_configurations(
        self,
        discovered: Sequence[QuestionRuntimeCreate],
        existing: Sequence[QuestionRunTime],
        *,
        overwrite_manual: bool,
    ) -> list[QuestionRuntimeCreate]:
        """Preserve manual definitions and reconcile the effective default."""
        desired = {runtime.language: runtime.model_copy() for runtime in discovered}

        for runtime in existing:
            if runtime.source != RuntimeConfigSource.MANUAL:
                continue
            if overwrite_manual and runtime.language in desired:
                continue
            desired[runtime.language] = QuestionRuntimeCreate.model_validate(
                runtime, from_attributes=True
            )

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

        if manual_defaults:
            default_language = manual_defaults[0].language
            for runtime in enabled:
                runtime.is_default = runtime.language == default_language
        elif sum(runtime.is_default for runtime in enabled) > 1:
            raise ConfigurationError("Configure at most one enabled default runtime.")

        if len(enabled) == 1:
            enabled[0].is_default = True

        return list(desired.values())

    async def _persist_configurations(
        self,
        question_id: UUID,
        existing: Sequence[QuestionRunTime],
        desired: Sequence[QuestionRuntimeCreate],
    ) -> list[QuestionRunTime]:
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

        persisted: list[QuestionRunTime] = []
        for configuration in desired:
            runtime = existing_by_language.get(configuration.language)
            values = configuration.model_dump()
            if runtime is None:
                runtime = self._runtimes.add(
                    QuestionRunTime(question_id=question_id, **values)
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
