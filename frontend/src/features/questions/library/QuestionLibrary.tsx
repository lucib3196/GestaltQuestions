import { QuestionBookmarksProvider } from "../bookmarks/QuestionBookmarks";
import LibraryViews from "./views/QuestionLibrary";

export default function QuestionLibrary() {
  return (
    <QuestionBookmarksProvider>
      <div className="flex min-h-0 flex-1 flex-col gap-5">
        <LibraryViews />
      </div>
    </QuestionBookmarksProvider>
  );
}
