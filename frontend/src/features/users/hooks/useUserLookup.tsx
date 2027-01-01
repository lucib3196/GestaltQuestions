import { isAxiosError } from "axios";
import { useEffect, useState } from "react";

import { useAuth } from "../../auth";
import { type UserDetailRead, UserLookupApi } from "../api";

type LookupResult = {
  query: string;
  excluded?: string[];
  users: UserDetailRead[];
  error?: string;
};

export function useUserLookup(query: string, excluded?: string[]) {
  const { user } = useAuth();
  const [result, setResult] = useState<LookupResult | null>(null);
  useEffect(() => {
    let active = true;
    setResult(null);
    if (!query || !user) return;
    const search = async () => {
      try {
        const users = await UserLookupApi.lookupDevelopers(
          await user.getIdToken(),
          { query, excluded },
        );
        if (active) setResult({ query, excluded, users });
      } catch (error) {
        if (active)
          setResult({
            query,
            excluded,
            users: [],
            error:
              isAxiosError(error) &&
              [401, 403].includes(error.response?.status ?? 0)
                ? "Check your permissions to search developers."
                : "Search failed. Check your connection and try again.",
          });
      }
    };
    void search();
    return () => {
      active = false;
    };
  }, [query, excluded, user]);
  const current =
    result?.query === query && result.excluded === excluded ? result : null;
  return {
    users: current?.users ?? [],
    loading: Boolean(query && user && !current),
    error: user ? current?.error : "Sign in to search developers.",
  };
}
