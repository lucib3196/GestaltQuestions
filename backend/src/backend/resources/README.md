# Resource management

`backend.resources` manages ownership, access checks, and persistence for
questions and collections. Each subtype defines its own access policy and
supplies the logic for creating, editing, and cleaning up its records.

## How resources work

Each managed object has two rows with the same UUID. For example, publishing
a question changes its `Resource` row. Renaming it changes its `Question` row.
One call to `QuestionManager.update()` can do both in a single transaction.

```text
Resource (id, type, owner_id, status, created_at, updated_at)
    │
    ├── type = question    → Question   (same id, title, topics, storage path)
    └── type = collection  → Collection (same id, title, parent, customization)
```

By default, the resource starts as a draft owned by its creator. A separate
`ResourceAccess` row records each direct grant to another developer.

## Package structure

| Location | Responsibility |
| --- | --- |
| [models.py](models.py) | Shared tables, resource types, statuses, and access levels |
| [types.py](types.py) | Fields required on actors, subtype records, and update payloads |
| [manager/](manager/manager.py) | Lifecycle operations, transactions, and subtype hooks |
| [access/](access/) | Policies, authorization decisions, and direct grants |
| [providers/](providers/) | Look up the access level an actor has |
| [repository/](repository/repositories.py) | Read and stage changes to resources and grants |
| [exceptions.py](exceptions.py) | Missing resources, denied access, and invalid grants |

## Resource lifecycle

Use the concrete manager for the subtype. `create`, `get`, and `update` return
`(resource, record)`. `list_owned` returns only the actor's subtype records.

- **Create** assigns the owner and resource ID, then calls `_build_record`
  with that ID. The manager checks that both rows use the same ID.
- **Get** checks the resource type and authorizes the read before loading
  the subtype. The question and collection managers also offer `get_details`
  for reading published details without a grant.
- **Update** separates subtype changes from shared fields.

  ```text
  Load resource → authorize UPDATE → load subtype
      → _update_record(record, payload) → verify ID
      → apply status and timestamp changes → commit
  ```

  A `None` status preserves the current status. A change to the subtype
  advances the shared `updated_at` timestamp.
- **Delete** authorizes the request and calls `_prepare_delete` for optional
  cleanup. The manager deletes the subtype, flushes, then deletes the shared
  resource and any additional resources returned by the hook.

The manager commits each write and rolls back the session on failure. During
deletion, it also runs registered recovery callbacks after rollback. A
successful commit discards those callbacks.

## Authorization

An [access provider](providers/base.py) returns the actor's level. A
[policy](access/policy.py) defines the minimum level for the action. The
[authorizer](access/authorizer.py) allows the action when the actor's level
meets or exceeds that minimum.

```text
VIEW < EDIT < FULL < OWNER
```

| Action | Default minimum | [Collection policy](../collections/manager/authorization.py) |
| --- | --- | --- |
| View | `VIEW` | `VIEW` |
| Update | `EDIT` | `FULL` |
| Delete | `FULL` | `OWNER` |

Use `allows(actor, resource_id, action)` for a boolean decision and
`require(...)` to raise `ResourceAccessDenied` on denial. Each custom action
needs an explicit policy entry. For example, the [question policy](../question/manager/authorizer.py)
requires `VIEW` for `QuestionAction.READ_FILE` and `EDIT` for
`QuestionAction.WRITE_FILE`.

## Sharing resources

Only the owner can change direct grants through [ResourceGrantManager](access/grants.py).
Use `grant` to create a grant, `update` to change one, `upsert` for either case,
and `revoke` to remove one. Ownership comes from `Resource.owner_id`.

`DirectAccessProvider` checks ownership and direct grants. The question API
also considers [access inherited through collections](../question/resolvers/collection_access.py).
Revoking a direct grant leaves any inherited access in place.

## Adding a new resource

Suppose you want to add a `Document` with a title. The document manager only
needs to know how to build a document and change its title. The shared manager
already handles ownership, status, authorization, and deletion.

### 1. Register the resource type

Add `DOCUMENT` to the existing `ResourceType` enum in [models.py](models.py).

```python
class ResourceType(StrEnum):
    QUESTION = "question"
    COLLECTION = "collection"
    DOCUMENT = "document"
```

Include the new enum value and the document table below in a database
migration before using the manager.

### 2. Define the subtype and its payloads

Use the resource ID as the document's primary key. The update payload accepts
`status` because the shared manager applies it to the `Resource` row.

```python
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Field, SQLModel

from backend.resources import ResourceStatus


class Document(SQLModel, table=True):
    """Store the title under the shared resource ID."""

    id: UUID = Field(primary_key=True, foreign_key="resource.id")
    title: str


class DocumentCreate(BaseModel):
    """Require a title for new documents."""

    title: str


class DocumentUpdate(BaseModel):
    """Allow the title and status to change independently."""

    title: str | None = None
    status: ResourceStatus | None = None
```

### 3. Define the access policy

Documents use the default permissions for viewing, updating, and deleting.
Leave the custom action enum and mapping empty until you need another action.

```python
from backend.resources import CustomResourceAction, ResourceAccessPolicy


class DocumentAction(CustomResourceAction):
    """Define document-specific actions."""


DocumentPolicy = ResourceAccessPolicy[DocumentAction](
    action_type=DocumentAction,
    actions={},
)
```

### 4. Implement the manager

Implement the two required hooks. The base manager supplies the new ID on
creation and loads the authorized document on update.

```python
from typing import override

from backend.developer import DeveloperProfile
from backend.resources import ResourceManager


class DocumentManager(
    ResourceManager[
        DeveloperProfile, Document, DocumentCreate, DocumentUpdate, DocumentAction
    ]
):
    """Manage documents through the shared resource lifecycle."""

    @override
    def _build_record(
        self, actor: DeveloperProfile, resource_id: UUID, payload: DocumentCreate
    ) -> Document:
        """Build the document with its assigned ID."""
        return Document(id=resource_id, title=payload.title)

    @override
    def _update_record(self, record: Document, payload: DocumentUpdate) -> None:
        """Apply a title change when supplied."""
        if payload.title is not None:
            record.title = payload.title
```

A document has no extra cleanup, so it inherits the default deletion behavior.

### 5. Configure the manager

Use the same SQLModel `session` for all three repositories. The direct access
provider checks document ownership and direct grants. The authorizer applies
the document policy.

```python
from backend.repository import SQLModelRepository
from backend.resources import DirectAccessProvider, ResourceAuthorizer, ResourceType
from backend.resources.repository import ResourceAccessRepository, ResourceRepository

resources = ResourceRepository(session)
grants = ResourceAccessRepository(session)
provider = DirectAccessProvider(resources, grants, resource_type=ResourceType.DOCUMENT)
authorizer = ResourceAuthorizer(provider, DocumentPolicy)

manager = DocumentManager(
    session=session,
    resources=resources,
    records=SQLModelRepository(session, Document),
    authorizer=authorizer,
    resource_type=ResourceType.DOCUMENT,
)
```

### 6. Use the resource

With a saved `DeveloperProfile` as `actor`, create a draft, read it, then
rename and publish it in one update.

```python
resource, document = manager.create(actor, DocumentCreate(title="My document"))
assert resource.id == document.id

resource, document = manager.get(actor, document.id)
assert resource.status is ResourceStatus.DRAFT

resource, document = manager.update(
    actor,
    document.id,
    DocumentUpdate(title="Updated document", status=ResourceStatus.PUBLISHED),
)
assert document.title == "Updated document"
assert resource.status is ResourceStatus.PUBLISHED

manager.delete(actor, document.id)
```

## Implementation guidelines

- Use the assigned resource ID when building a subtype and preserve it on edit.
- Keep subtype changes in `_update_record`. Expose `status` on the update payload.
- Share one session across repositories and let the manager commit.
- Override `_prepare_delete` only for cleanup or additional resources. Register
  recovery callbacks before changing external state.
- Reuse existing access providers and declare a level for every custom action.
