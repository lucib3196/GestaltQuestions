import type { NavigationItem } from "./NavBar";
const navigationItems: NavigationItem[] = [
  { label: "Home", to: "/", type: "route" },
  {
    label: "Workspace",
    to: "/question_builder",
    type: "route",
    requiresWorkspace: true,
  },
  { label: "Questions", to: "/questions", type: "route" },
  { label: "Collections", to: "/collections", type: "route" },
  // { label: "Test", to: "/test", type: "route" },
];

export default navigationItems;
