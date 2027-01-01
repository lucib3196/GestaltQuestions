import { FaPython } from "react-icons/fa";
import { IoLogoJavascript } from "react-icons/io5";

import type { QuestionRuntimeLanguage } from "./types";

export const runtimeMeta = {
  javascript: {
    label: "JavaScript",
    icon: IoLogoJavascript,
    extension: ".js",
    conventionalEntry: "server.js",
  },
  python: {
    label: "Python",
    icon: FaPython,
    extension: ".py",
    conventionalEntry: "server.py",
  },
} satisfies Record<QuestionRuntimeLanguage, unknown>;
