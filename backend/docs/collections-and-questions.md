# Collections and Questions

Status: Working draft — behavior and use cases under review
Reviewed: December 16, 2026
Scope: Current backend implementation and confirmed intended behavior.
Frontend behavior is not verified.

## Purpose

Define how collections organize questions, what actions affect linked
questions today, and which product rules still need decisions.

The examples describe current behavior. Open decisions appear in section 7.

## Confirmed decisions and test scope

- Collection sharing extends to contributions made by the current question
  owner. The authorizer resolves inherited access without creating question
  grant rows.
- Each question retains its own status and access rules. Publishing a
  collection leaves its questions' statuses unchanged.
- Published resources are intended to be public, including to anonymous
  readers. Section 4 describes which HTTP routes still require sign-in.
- Question and collection operations commit independently. A later operation
  failing does not undo an earlier successful operation.
- Each operation handles rollback and applicable file cleanup for its own
  failure. Combined-operation transactions are outside the current scope.
- Generated-instance lifecycle and deletion behavior remain undefined and
  are excluded from the current test-refactoring scope.

## 1. Relationship model

A collection groups existing questions through membership links.

- A collection can contain multiple questions.
- A question can belong to multiple collections.
- Adding a question creates a link to the original question.
- Linking a question does not transfer ownership.
- Collections and questions each have their own resource status of
  DRAFT, PUBLISHED, or ARCHIVED.

### Example of a shared question

- Collection A → Question 1
- Collection B → Question 1

Both collections reference the same question. There is no separate
question snapshot for each collection.

## 2. Current membership behavior

### Add a question

The HTTP endpoint checks that the acting developer can read the question.
The collection manager checks that the developer has at least EDIT access
to the collection.

When the question owner adds the question, the link records their developer
profile ID in `contributed_by_id`. A link created by another developer has
no contributor ID. The manager rejects duplicate memberships and preserves
the question's status and owner. Adding a link creates no direct grants.

### Remove a question

A collection editor or the recorded contributor who still owns the question
can remove the link. This ends access inherited through that link. Direct
grants and inheritance through other eligible collections still apply.

The question continues to exist, and its memberships in other collections
remain intact. Removing an absent membership returns false.

## 3. Current status behavior

Changing a collection's status updates the collection resource only.

| Collection action | Effect on linked questions |
|---|---|
| Publish | Question statuses stay unchanged. |
| Return to draft | Question statuses stay unchanged. |
| Archive | Question statuses stay unchanged. |

A published collection can contain draft or archived questions. Each
question's own access rules determine whether a reader can see it.

## 4. Current reading and sharing behavior

### Question visibility

A reader must be able to view the collection before searching its questions.
The backend then checks each question independently. Collection details,
search results and bookmarked collections include only visible question IDs.
The question table applies the same rule before pagination.

| How the reader can access the question | Published | Draft | Archived |
|---|---|---|---|
| Publication alone | Visible | Hidden | Hidden |
| Question ownership | Visible | Visible | Visible |
| Direct question grant of VIEW or higher | Visible | Visible | Visible |
| Inherited question access of VIEW or higher | Visible | Visible | Visible |

Publication permits reading details. Copying, reading source files and
downloading still require separate authorization. Published question search
allows anonymous requests. Question and collection detail routes, collection
search and bookmarks still require sign-in.

Unpublishing hides the question on the next read for anyone who relied on
publication alone. Memberships and bookmarks remain stored. Readers can
bookmark only questions they can view. Hidden bookmarks reappear when the
reader regains access.

**Shared By Me** lists questions the developer shared and can still view.
After an ownership change, an outgoing grant can remain in the database.
It does not give the former owner permission to view the question.

### Inherited access

A link delegates access only while its recorded contributor matches the
question's current owner. The reader must own that collection or have a
direct collection grant. Public visibility of the collection alone gives
no inherited question access.

| Collection access | Inherited question access |
|---|---|
| VIEW | VIEW |
| EDIT, FULL or OWNER | EDIT |

The question authorizer uses the strongest direct or inherited permission
across all eligible collections. A question can therefore be visible in one
collection through access inherited from another. The resource-access
reporting endpoint reports ownership and direct grants only.

### Collection permissions

| Action | Minimum access |
|---|---|
| Read a private collection | VIEW |
| List full question records through the collection manager | VIEW through ownership or a direct grant |
| Add or remove questions | EDIT, with the contributor withdrawal exception in section 2 |
| Edit metadata or status | FULL |
| Delete or share the collection | OWNER |

Higher access levels also satisfy lower requirements. The manager filters
full question records using the same question visibility rules as the grid.

## 5. Current deletion and nesting behavior

Deleting a collection removes its membership links and preserves the questions.

For an existing collection tree, deletion also removes descendant
collections. The manager rejects deletion when it encounters a descendant
owned by another developer.

The database supports parent-child collection relationships. The current
collection create and update schemas do not expose setting, moving, or
removing a parent.

Changing a parent collection's status does not automatically change child
collection statuses or question statuses.

## 6. Visibility examples

| Scenario | Result |
|---|---|
| A reader without a developer profile opens a published collection containing drafts. | The reader sees published questions only. |
| An editor contributes a draft they own. | The collection owner inherits EDIT access to that question. |
| An editor links another developer's published question. | If the question returns to draft, the link alone gives the collection owner no access. |
| A collaborator loses a collection grant but retains a direct question grant. | They can still open the question. Their access to the collection is checked separately. |
| A contributor withdraws a question from one of two collections. | Only access inherited through the removed link ends. |

## 7. Open decisions and proposed follow-ups

- Make bulk question publishing an explicit action.
- Check permissions on every question affected by a bulk action.
- Decide whether published collections represent live content or
  fixed releases.
- Decide whether reusing a question should ever require a copy.
- Confirm whether deleting a collection should also delete its descendants.

## 8. Verification notes

- [Visibility tests](../app_test/integration/question/resolvers/test_visibility.py)
  compare listing visibility with the question authorizer and exercise grant
  revocation and membership removal.
- [Table tests](../app_test/integration/question/tables/test_queries.py)
  cover filtering before pagination and Shared By Me after ownership changes.
- [API tests](../app_test/e2e/api/collections/test_question_visibility.py)
  check collection responses and bookmarks after unpublishing and revocation.

## 9. Implementation references

Paths below are relative to this document.

- [Collection and membership models](../src/backend/collections/models.py)
- [Collection manager](../src/backend/collections/manager/manager.py)
- [Collection permissions](../src/backend/collections/manager/authorization.py)
- [Collection queries](../src/backend/collections/repository/collections.py)
- [Collection HTTP routes](../src/backend/api/collections/router.py)
- [Question authorization](../src/backend/question/manager/authorizer.py)
- [Published detail access](../src/backend/resources/authorizer/authorizer.py)
- [Question visibility](../src/backend/question/resolvers/visibility.py)
- [Inherited question access](../src/backend/question/resolvers/collection_access.py)
- [Shared resource lifecycle](../src/backend/resources/manager/manager.py)
- [Membership tests](../app_test/integration/collections/manager/test_manager_memberships.py)
- [Hierarchy tests](../app_test/integration/collections/manager/test_manager_hierarchy.py)
