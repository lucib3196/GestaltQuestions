# Question repository refactor

| Previous method | Where the behavior lives now |
| --- | --- |
| `QuestionReader.get_question` and `QuestionDB.get_question` | `QuestionRepository.get` takes a UUID and returns a record or `None`. Callers handle missing rows. |
| `QuestionReader.get_question_info` | `QuestionRepository.to_info` builds export metadata. The download workflow supplies runtime languages. |
| `QuestionReader.get_question_read` and `QuestionDB.get_question_data` | `QuestionRepository.to_read` builds the read response. |
| `QuestionReader.get_runtime` | `QuestionDownload` calls `QuestionRuntimeDB.list_question_runtimes` with `include_disabled=True` to preserve the export format. |
| `QuestionReader._resolve_question_id` | Callers normalize IDs with `convert_uuid` where they accept UUID strings. |
| `QuestionDB.create_question`, `update_question`, and `delete_question` | `QuestionManager` coordinates the operation and transaction. The repository stages the record through `add`, `edit`, or `delete`. |
| `QuestionDB.get_questions_by_creator` | Removed. No production callers were found. Revisit if another owner-scoped listing needs it. |
| `QuestionDB.get_all_questions` and `delete_all_questions` | Removed. No production callers were found. Review bulk operations separately if needed. |
| `QuestionDB.filter_questions` | The live owner-scoped filter temporarily lives in `DeveloperQuestionService.filter_questions`. Decide where that query should live when revisiting question lists. |
| `QuestionDB.validate_data` and `_validate_update_data` | Removed. Callers provide typed payloads, and the manager applies scalar fields and relationships. |
| `QuestionDB.get_question_relationship_data` and `_attach_question_relationships` | Module-level functions in `question/relationships.py`. Decide where taxonomy attachment belongs in a later pass. |
| `QuestionDB.get_question_path` and `set_question_path` | Both use a question UUID. The setter fetches the row and stages its normalized path in the caller's transaction. |

Topic lookup still uses the existing get-or-create helper. Question-type lookup
now uses `QuestionTypeRepository`. Startup calls `seed_question_types` and commits
the staged catalog entries together.

### Question access migration

Move question authorization to the shared `ResourceAccess` model once the
general access implementation is ready. Revisit how `Resource.owner_id`,
direct grants, inherited collection grants, and published-question view
access determine the developer profile’s effective level. Keep action
thresholds in `DeveloperQuestionPolicy`.

### Question copy

Revisit how to copy the metadata and files into a new resource owned by the
requesting developer. The copy endpoint returns HTTP 501 until then.

```python
    async def copy_question(self, qid: ID, storage_base_path: str) -> Question:
        try:
            question = self._repository.to_read(convert_uuid(qid))
            qdata = QuestionCreate(
                topics=question.topics,
                qType=question.qType,
                title=f"{question.title}_copy",
                ai_generated=question.ai_generated,
                isAdaptive=question.isAdaptive,
            )
            qfiles = await self.storage.get_filedata(qid)
            return await self.create_question(
                qdata, storage_base_path=storage_base_path, files=qfiles
            )
        except (QuestionManagerException, QuestionStorageException):
            raise
        except Exception as e:
            raise QuestionCopyFailure(
                reason="Failed to copy question ", details=str(e)
            ) from e
```
