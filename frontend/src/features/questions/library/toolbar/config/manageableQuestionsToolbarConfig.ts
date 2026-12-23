import { buildQuestionLibraryToolbarActions } from "../constants";

export const manageableQuestionsToolbarActions =
  buildQuestionLibraryToolbarActions(
    [
      "bookmark",
      "download",
      "shareQuestion",
      "collections",
      "delete",
      "tableFilters",
      "clearFilters",
    ] as const,
    {
      bookmark: {
        placement: "primary",
      },
      download: {
        placement: "overflow",
      },

      shareQuestion: { placement: "primary" },
      collections: { placement: "primary" },
      tableFilters: {
        placement: "primary",
      },
      clearFilters: {
        placement: "primary",
      },
      delete: {
        label: "Delete Questions",
        placement: "overflow",
      },
    },
  );

export type ManageableQuestionsActionId =
  (typeof manageableQuestionsToolbarActions)[number]["id"];
