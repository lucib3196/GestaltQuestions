import type { User } from "firebase/auth";
import { onAuthStateChanged } from "firebase/auth";
import { useEffect, useState } from "react";
import { createContext, useContext } from "react";

import { auth } from "../../../config/firebaseClient";
import { UserAPI } from "../api";
import { type UserRead } from "../types";

function useStateAuth() {
  const [user, setUser] = useState<User | null>(null);
  const [userData, setUserData] = useState<UserRead | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const [canAuthor, setCanAuthor] = useState(false);
  const [profileError, setProfileError] = useState(false);

  useEffect(() => {
    let revision = 0;
    const unsubscribe = onAuthStateChanged(auth, async (fbUser) => {
      const current = ++revision;
      setUser(fbUser);
      setUserData(null);
      setCanAuthor(false);
      setProfileError(false);
      setLoading(Boolean(fbUser));
      if (!fbUser) return;

      try {
        const data = await UserAPI.getUser(fbUser);
        if (current !== revision) return;
        setUserData(data);
        try {
          const allowed = await UserAPI.canAuthor(fbUser, data);
          if (current === revision) setCanAuthor(allowed);
        } catch {
          if (current === revision) setProfileError(true);
        }
      } catch (error) {
        if (current !== revision) return;
        console.error("Error fetching user data:", error);
        setUser(null);
      } finally {
        if (current === revision) setLoading(false);
      }
    });
    return () => {
      revision++;
      unsubscribe();
    };
  }, []);

  return { user, userData, loading, canAuthor, profileError };
}

type AuthContextType = {
  user: User | null;
  userData: UserRead | null;
  loading: boolean;
  canAuthor: boolean;
  profileError: boolean;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const session = useStateAuth();

  const logout = async () => {
    await auth.signOut();
    window.location.reload();
  };
  return (
    <AuthContext.Provider value={{ ...session, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
