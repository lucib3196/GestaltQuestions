# Collections and Questions

Status: Working draft — behavior and use cases under review
Reviewed: December 15, 2026
Scope: Current backend implementation and confirmed intended behavior.
Frontend behavior is not verified.

## Purpose

Define how collections organize questions, what actions affect linked
questions today, and which product rules still need decisions.

Current behavior is descriptive, not an endorsement of the design.

## Confirmed decisions and test scope

- Collection sharing cascades to linked questions during access resolution,
  without creating individual question access-grant rows. An EDIT grant on
  a collection provides EDIT access to its linked questions.
- Collections are wrappers. Each question retains its own status and access
  rules; publishing a collection does not publish its questions.
- Published resources are public, including to anonymous readers.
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
- Adding a question creates a link; it does not copy the question.
- Linking a question does not transfer ownership.
- Collections and questions each have their own resource status:
  DRAFT, PUBLISHED, or ARCHIVED.

Example:

Collection A → Question 1
Collection B → Question 1

Both collections reference the same question. There is no separate
question snapshot for each collection.

## 2. Current membership behavior

### Add a question

The HTTP endpoint checks that the acting developer can read the question.
The collection manager checks that the developer has at least EDIT access
to the collection.

Adding the question:

- Creates a membership link.
- Preserves the question's status and owner.
- Does not create a question access grant for the collection owner.
- Rejects a duplicate membership.

The manager itself checks collection permissions; the additional question
read check happens in the HTTP endpoint.

### Remove a question

Removing a question deletes only that collection membership.

The question continues to exist, and its memberships in other collections
remain intact. Removing an absent membership returns false.

## 3. Current status behavior

Changing a collection's status updates the collection resource only.

| Collection action | Effect on linked questions |
|---|---|
| Publish | Question statuses stay unchanged. |
| Return to draft | Question statuses stay unchanged. |
| Archive | Question statuses stay unchanged. |

There is currently no validation requiring all linked questions to be
published before a collection can be published.

Therefore, a published collection can contain links to draft or archived
questions.

Keeping collection and question statuses independent is confirmed intended
behavior. A collection's publication does not make an unpublished question
public; that question's own access rules still apply.

## 4. Current reading and sharing behavior

Collection access and question access are separate in the active
authorization path.

- Both collection and question authorizers use PublishedResourceAccessResolver.
  Ownership and explicit grants retain their access levels; published resources
  provide VIEW access when the developer has no direct grant.
- Published collection details are readable without a direct grant.
- Developers can list a published collection's questions without a direct grant.
- On published questions, VIEW access also permits actions mapped to that level:
  copying, reading files, and downloading.
- The HTTP routes still require a signed-in user.
- Collection detail responses include linked question IDs without
  filtering them by question status or the reader's question permissions.
- Opening a question is subject to that question's own access rules.
- Sharing a collection does not automatically grant access to its
  linked questions in the currently wired question authorizer.

Consequently, someone may be able to see a collection and its question
IDs but be unable to open some of those questions.

Collection permissions currently require:

| Action | Minimum access |
|---|---|
| Read a private collection | VIEW |
| Add or remove questions | EDIT |
| Edit metadata or status | FULL |
| Delete or share the collection | OWNER |

Higher access levels also satisfy lower requirements.

There is an inherited collection access implementation in the source,
but it is not connected to the active question authorizer. Its presence
does not establish working permission inheritance.

The manager's question-listing method now accepts published collection access
through the resolver. After authorization, it returns all linked questions
without checking individual question access or status, including draft and
archived questions. This is broader than opening each question independently;
whether listing should filter unavailable questions remains an open decision.

The resource-access reporting endpoint still uses DirectResourceAccessResolver.
It can deny an access-level lookup for a developer whose only access comes from
publication, even though the collection or question authorizer allows VIEW.

## 5. Current deletion and nesting behavior

Deleting a collection removes its membership links, not the questions.

For an existing collection tree, deletion also removes descendant
collections. The manager rejects deletion when it encounters a descendant
owned by another developer.

The database supports parent-child collection relationships. The current
collection create and update schemas do not expose setting, moving, or
removing a parent.

Changing a parent collection's status does not automatically change child
collection statuses or question statuses.

## 6. Use cases to review

| Scenario | Current result | Decision or follow-up |
|---|---|---|
| Reuse one question in two collections | Both reference the same question. | Should some uses require a copy or fixed version? |
| Publish a collection containing drafts | Collection publishes; questions remain drafts. | Confirmed: collection is a wrapper; question status and access remain independent. |
| Another developer lists a published collection without a grant | Listing returns all linked questions, including drafts and archived questions. | Apply each question's access rules; define whether unavailable entries are hidden or represented as unavailable. |
| Return one of two collections to draft | Shared question remains unchanged. | Confirmed: preserve independent question statuses. |
| Share a collection with a collaborator | No automatic question access through the active authorizer. | Confirmed: resolve cascading access without question grant rows; implementation needs wiring. |
| Anonymous reader opens a published resource | HTTP routes still require sign-in; some action paths require a developer profile. | Confirmed: published resources are public to everyone; these access paths need alignment. |
| An editor adds their own private question | Membership is added; collection owner receives no new question grant. | Must the owner be able to open every linked question? |
| Remove a question from one collection | Question and other memberships survive. | Should any inherited access end when the link is removed? |
| Delete a collection | Questions survive; descendant collections are deleted. | Is recursive collection deletion the intended experience? |
| Edit a question used in several collections | Collections reference the same underlying question. | Should published collections use live content or fixed versions? |

## 7. Working recommendations — not yet accepted

- Make bulk question publishing an explicit action.
- Check permissions on every question affected by a bulk action.
- Define a consistent experience for unavailable questions.
- Decide whether published collections represent live content or
  fixed releases.

## 8. Verification notes

This draft is based on source inspection. After switching both authorizers to
PublishedResourceAccessResolver, the following checks passed:

- All 48 backend unit tests.
- All 44 collection manager access and membership integration tests, including
  listing a published collection's questions without a direct grant.
- 19 smoke assertions covering both authorizers' published access, private
  access denial, retained ownership and grant levels, and question VIEW actions.
- Lint checks for both authorizer files.

The full integration suite, HTTP workflows, and frontend behavior have not been
verified for this change. Some older question access tests require missing
legacy fixtures and were not used to verify the current authorizer wiring.

Some tests describe expected future behavior or reference older interfaces.
An xfail marker alone is not an accepted product requirement. Once the
behavior is agreed, test names, assertions, and markers should reflect it.

Status independence is confirmed. Its test should assert preservation of the
initial question status and verify that the collection reaches its target
status. Collection-sharing and anonymous-access tests must retain the confirmed
expectations even where the current implementation does not yet satisfy them.

## 9. Implementation references

Paths below are relative to this document.

- [Collection and membership models](../src/backend/collections/models.py)
- [Collection manager](../src/backend/collections/manager/manager.py)
- [Collection permissions](../src/backend/collections/manager/authorization.py)
- [Collection queries](../src/backend/collections/repository/collections.py)
- [Collection HTTP routes](../src/backend/api/collections/router.py)
- [Question authorization](../src/backend/question/manager/authorizer.py)
- [Published access resolution](../src/backend/resources/resolvers/published_access.py)
- [Shared resource lifecycle](../src/backend/resources/manager/manager.py)
- [Membership tests](../app_test/integration/collections/manager/test_manager_memberships.py)
- [Hierarchy tests](../app_test/integration/collections/manager/test_manager_hierarchy.py)
