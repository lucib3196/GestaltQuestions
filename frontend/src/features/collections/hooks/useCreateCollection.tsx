import { useState } from "react";

import { useAuth } from "../../auth";
import CollectionsApi from "../api/collectionsApi";

export default function useCreateCollection() {
  const { user } = useAuth();
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<null | string>(null);

  const createCollection = async (title: string) => {
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setError("Enter a collection title.");
      return false;
    }

    if (!user) {
      setError("Sign in to create");
      return false;
    }
    setLoading(true);
    setError(null);

    try {
      const token = await user.getIdToken();
      await CollectionsApi.createCollection(token, {
        title: trimmedTitle,
      });
      return true;
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to create collection.",
      );
      return false;
    } finally {
      setLoading(false);
    }
  };
  return { loading, error, createCollection };
}
