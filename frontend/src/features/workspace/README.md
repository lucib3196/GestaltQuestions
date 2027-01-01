# Workspace

The workspace owns navigation and page layout under `/question_builder`.
Each feature owns its page content, actions, and data.

## Proposed unified layout

`WorkspaceLayout` currently renders navigation directly. The proposed
`WorkspaceNavigation` groups library and tool links in one shared bar.
React Router renders one matching page at a time in `Outlet`.

```text
App.tsx
└── AppLayout
    ├── Global Navigation
    └── WorkspaceLayout
        ├── WorkspaceNavigation
        │   ├── WorkspaceLinks (libraries)
        │   │   ├── Questions
        │   │   └── Collections
        │   └── WorkspaceLinks (tools)
        │       ├── Component Playground
        │       └── Chat
        └── Outlet
            ├── QuestionLibrary
            ├── CollectionLibrary
            ├── CreateNewQuestion
            ├── QuestionEditorPage
            ├── CollectionView
            ├── Playground
            └── ChatPage
```

For example, a new **Reports** tool would add a link beside **Chat** and a
`ReportsPage` route under `/question_builder/reports`. Opening the link would
change the page in `Outlet` while keeping the navigation in place.

## Where to look

| File | Responsibility |
| --- | --- |
| [WorkspaceLayout.tsx](WorkspaceLayout.tsx) | Chooses the layout and renders the active page through `<Outlet />`. |
| [constants.ts](constants.ts) and [types\.ts](types.ts) | Define the Questions and Collections destinations and section IDs. |
| [WorkspaceLinks.tsx](components/WorkspaceLinks.tsx) | Renders section links and highlights the active section. |
| [WorkspaceSidebar.tsx](components/WorkspaceSidebar.tsx) | Provides collapsible desktop navigation outside the libraries. |
| [LibraryViews.tsx](components/LibraryViews.tsx) | Shows view buttons on desktop and a dropdown on phones. |
| [useLibraryView.ts](useLibraryView.ts) | Keeps the selected view in the URL so refresh and browser history work. |

## How a URL becomes a page

For `/question_builder/collections?view=sharedByMe`, [App.tsx](../../app/App.tsx)
checks workspace access and routes to the Collections library.
`WorkspaceLayout` highlights Collections and renders the page.
`useLibraryView` selects **Shared by me**. A missing or unknown view falls
back to the first option.

Both libraries use horizontal navigation. Other workspace pages use the
desktop sidebar or inline links on smaller screens. The editor starts with
the sidebar collapsed. Both `/question_builder` and `/question_builder/questions`
open Questions.

## How to extend it

- **Add a page.** Create it in its feature folder and register a child route
  under `/question_builder` in `App.tsx`. For a tool like Chat, add its link
  to both the library navigation and `workspaceLocations` in `WorkspaceLayout.tsx`.
- **Add a library view.** Add its ID and label to the feature's
  `library/types.ts` and `library/constants.ts`. For Questions, register the
  component in [the view map](../questions/library/views/QuestionLibrary.tsx).
  For Collections, update [the loader](../collections/hooks/useSearchCollections.ts)
  and [empty state](../collections/library/components/CollectionEmptyState.tsx).

From `frontend/`, run `npm test -- tests/workspaceLibrary.test.tsx tests/questionTables.test.tsx`.
