# Question tables

The question table API accepts JSON search parameters at these POST routes.

| Route | Questions included |
| --- | --- |
| `/questions/tables/search` | Owned by the signed-in developer, optionally linked to a selected collection |
| `/questions/tables/published/search` | Published, with creator email and institution filters available |
| `/questions/tables/shared-by-me/search` | Directly shared by the signed-in developer |
| `/questions/tables/shared-with-me/search` | Directly shared with the signed-in developer |
| `/questions/tables/collections/search` | Linked to a collection the signed-in reader can view |

The collection search requires `collection_id`. Collection access covers all
linked questions, including drafts. Published Questions is available without
sign-in. Searches support question IDs, title, status, topics, question types,
enabled runtime languages, adaptive and AI flags, and pagination.

`projection.py` matches each question with its resource by ID and requires the
question resource type. Owner, status, and timestamps come from `Resource`.
Question fields and the topic, type, and enabled runtime aggregates come from
the question models. Shared lists join one grouped summary from
`ResourceAccess` per question. Published rows look up creator details from
the owner profile and account when available.

To add a list, define its SQL scope in `queries.py` and add a method on
`QuestionTables` that passes the scope, search schema, row schema, and filter
builder to `_search`. Apply any authorization in the caller before running
the query. To add a filter, define its input in `schemas.py` and add the
predicate to the appropriate builder in `filters.py`. Use a correlated
`EXISTS` for membership filters so rows remain unique.
