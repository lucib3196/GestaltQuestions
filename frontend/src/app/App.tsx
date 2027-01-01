import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { RequireAuth, RequireWorkspace } from "../features/auth";
import { WorkspaceLayout } from "../features/workspace/WorkspaceLayout";
import AppLayout from "./layouts/AppLayout";
import { AccountPage, Home, LoginPage } from "./pages";

const Published = lazy(
  () => import("../features/questions/published/Published"),
);
const PublishedQuestionPage = lazy(
  () => import("../features/questions/published/PublishedQuestionPage"),
);
const PublishedCollectionPage = lazy(
  () => import("../features/collections/published/PublishedCollectionPage"),
);
const PublishedCollectionsPage = lazy(
  () => import("../features/collections/published/PublishedCollectionsPage"),
);
const QuestionLibrary = lazy(
  () => import("../features/questions/library/QuestionLibrary"),
);
const CollectionLibrary = lazy(
  () => import("../features/collections/library/pages/CollectionLibraryPage"),
);
const CollectionView = lazy(
  () => import("../features/collections/detail/pages/CollectionDetailPage"),
);
const QuestionEditorPage = lazy(
  () => import("../features/questions/editor/QuestionEditorPage"),
);
const CreateNewQuestion = lazy(
  () => import("../features/questions/create/CreateNewQuestion"),
);
// const Playground = lazy(() => import("../features/playground/Playground"));
const ChatPage = lazy(() => import("../features/chat/ChatPage"));

function App() {
  return (
    <Suspense fallback={<p role="status">Loading...</p>}>
      <BrowserRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<Home />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/account" element={<AccountPage />} />

            <Route path="/questions" element={<Published />} />
            <Route path="/questions/:qid" element={<PublishedQuestionPage />} />
            <Route path="/collections" element={<PublishedCollectionsPage />} />
            <Route
              path="/collections/:collectionId"
              element={<PublishedCollectionPage />}
            />

            <Route element={<RequireAuth />}>
              <Route element={<RequireWorkspace />}>
                <Route path="/question_builder" element={<WorkspaceLayout />}>
                  <Route path="questions" element={<QuestionLibrary />} />
                  <Route index element={<QuestionLibrary />} />
                  <Route path="collections" element={<CollectionLibrary />} />
                  <Route
                    path="collections/:collectionId"
                    element={<CollectionView />}
                  />
                  <Route path="questions/new" element={<CreateNewQuestion />} />
                  <Route
                    path="questions/:qid/edit"
                    element={<QuestionEditorPage />}
                  />
                  {/* <Route path="playground" element={<Playground />} /> */}
                  <Route path="chat" element={<ChatPage />} />
                </Route>
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </Suspense>
  );
}
export default App;
