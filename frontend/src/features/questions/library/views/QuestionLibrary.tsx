import { LibraryViews } from "../../../workspace/components/LibraryViews";
import { useLibraryView } from "../../../workspace/useLibraryView";
import { QUESTION_LIBRARY_TABLE_OPTIONS } from "../constants";
import { QuestionLibraryTableLayout } from "../layout/QuestionLibraryTableLayout";
import { BookmarkedQuestionsView } from "./BookmarkedQuestionsView";
import { MyQuestionsView } from "./MyQuestionView";
import { SharedByMeView } from "./SharedByMeView";
import { SharedWithMeView } from "./SharedWithMeView";

const views = {
  myQuestions: MyQuestionsView,
  sharedByMe: SharedByMeView,
  sharedWithMe: SharedWithMeView,
  bookmarks: BookmarkedQuestionsView,
};

export default function QuestionLibrary() {
  const [view, changeView] = useLibraryView(QUESTION_LIBRARY_TABLE_OPTIONS);
  const View = views[view];
  return (
    <QuestionLibraryTableLayout>
      <LibraryViews
        options={QUESTION_LIBRARY_TABLE_OPTIONS}
        label="Question views"
        value={view}
        onChange={changeView}
      />
      <View />
    </QuestionLibraryTableLayout>
  );
}
