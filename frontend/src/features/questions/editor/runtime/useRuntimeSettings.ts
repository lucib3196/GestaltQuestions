import { useEffect, useState } from "react";

import { useAuth } from "../../../auth";
import {
  QuestionRuntimeApi,
  type QuestionRuntimeLanguage as Language,
  type QuestionRuntimeResponse as Runtime,
  type QuestionRuntimeSettings,
} from "../../runtime";

export type SettingsOptions = {
  qid: string;
  onUpdated: (records: Runtime[], refreshExecution: boolean) => void;
};

/** Load all definitions only while settings are open, including disabled ones. */
export function useRuntimeSettings({ qid, onUpdated }: SettingsOptions) {
  const { user } = useAuth();
  const [runtimes, setRuntimes] = useState<Runtime[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new globalThis.AbortController();
    const { signal } = controller;
    async function load() {
      try {
        if (!user) throw new Error("Sign in to configure runtimes.");
        const token = await user.getIdToken();
        if (signal.aborted) return;
        const rows = await QuestionRuntimeApi.listRuntimes(
          token,
          qid,
          true,
          signal,
        );
        if (!signal.aborted) setRuntimes(rows);
      } catch (err) {
        if (!signal.aborted)
          setError(
            err instanceof Error ? err.message : "Unable to load runtimes.",
          );
      }
    }
    void load();
    return () => controller.abort();
  }, [qid, user]);

  async function mutate(
    request: (token: string) => Promise<Runtime[]>,
    refreshExecution: boolean,
  ) {
    if (!user || saving) return false;
    setSaving(true);
    setError(null);
    try {
      const updated = await request(await user.getIdToken());
      setRuntimes(updated);
      onUpdated(updated, refreshExecution);
      return true;
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update runtime settings.",
      );
      return false;
    } finally {
      setSaving(false);
    }
  }

  return {
    runtimes,
    saving,
    error,
    clearError: () => setError(null),
    setDefault: (language: Language) =>
      mutate(
        (token) => QuestionRuntimeApi.setDefaultRuntime(token, qid, language),
        false,
      ),
    configure: (language: Language, settings: QuestionRuntimeSettings) =>
      mutate(
        (token) =>
          QuestionRuntimeApi.configureRuntime(token, qid, language, settings),
        true,
      ),
    reset: (language: Language) =>
      mutate(
        (token) => QuestionRuntimeApi.resetRuntime(token, qid, language),
        true,
      ),
  };
}
