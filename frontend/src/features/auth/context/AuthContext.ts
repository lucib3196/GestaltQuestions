import type { User } from "firebase/auth";
import { createContext, useContext } from "react";

import type { UserRead } from "../types";

type AuthContextType = {
  user: User | null;
  userData: UserRead | null;
  loading: boolean;
  canAuthor: boolean;
  profileError: boolean;
  logout: () => Promise<void>;
};

export const AuthContext = createContext<AuthContextType | undefined>(
  undefined,
);

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
