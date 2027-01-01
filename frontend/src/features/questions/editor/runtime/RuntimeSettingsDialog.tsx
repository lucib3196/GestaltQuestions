import {
  Dialog,
  DialogBackdrop,
  DialogPanel,
  DialogTitle,
  Tab,
  TabGroup,
  TabList,
  TabPanel,
  TabPanels,
} from "@headlessui/react";
import { X } from "lucide-react";
import { useState } from "react";

import { useQuestionFileData } from "../../hooks/useQuestionFileData";
import {
  type QuestionRuntimeLanguage as Language,
  runtimeMeta,
} from "../../runtime";
import { RuntimeConfigurationForm } from "./RuntimeConfigurationForm";
import { type SettingsOptions, useRuntimeSettings } from "./useRuntimeSettings";

const languages: Language[] = ["python", "javascript"];
export type DialogOptions = SettingsOptions & {
  activeLanguage: Language | null;
};

/** Save the question default separately from each generator definition. */
export function RuntimeSettingsDialog({
  activeLanguage,
  onClose,
  ...options
}: DialogOptions & { onClose: () => void }) {
  const { runtimes, saving, error, clearError, setDefault, configure, reset } =
    useRuntimeSettings(options);
  const {
    fileData,
    loading,
    error: fileError,
  } = useQuestionFileData(options.qid);
  const [index, setIndex] = useState(
    languages.indexOf(activeLanguage ?? "javascript"),
  );
  const [dirty, setDirty] = useState(false);
  const [pending, setPending] = useState<Language | null>(null);
  const [message, setMessage] = useState("");
  const enabled = runtimes?.filter((row) => row.enabled) ?? [];
  const saved = enabled.find((row) => row.is_default)?.language;
  const changed = pending !== null && pending !== saved;
  function discard() {
    return !dirty || globalThis.confirm("Discard unsaved generator changes?");
  }
  function close() {
    if (
      !saving &&
      (!(dirty || changed) ||
        globalThis.confirm("Discard unsaved runtime changes?"))
    )
      onClose();
  }
  async function save(request: () => Promise<boolean>, success: string) {
    setMessage("");
    if (!(await request())) return false;
    setPending(null);
    setMessage(success);
    return true;
  }
  return (
    <Dialog open onClose={close} className="relative z-50">
      <DialogBackdrop className="fixed inset-0 bg-bg/70" />
      <div className="fixed inset-0 overflow-y-auto p-4">
        <div className="flex min-h-full items-center justify-center">
          <DialogPanel className="w-full max-w-xl space-y-5 rounded-lg border border-border bg-bg p-5 text-sm text-text shadow-soft">
            <header className="flex items-center justify-between">
              <DialogTitle className="text-lg font-semibold">
                Runtime settings
              </DialogTitle>
              <button
                type="button"
                aria-label="Close runtime settings"
                disabled={saving}
                onClick={close}
                className="rounded-md p-2 hover:bg-surface-muted"
              >
                <X className="size-4" />
              </button>
            </header>
            {!runtimes && !error && <p role="status">Loading runtimes…</p>}
            {runtimes && (
              <>
                <div className="flex items-end gap-3">
                  <label className="flex-1 font-semibold">
                    Question default
                    <select
                      className="mt-2 block w-full rounded-md border border-border-strong bg-surface px-3 py-2 font-normal"
                      disabled={saving || !enabled.length || dirty}
                      value={pending ?? saved ?? ""}
                      onChange={(e) => {
                        setPending(e.target.value as Language);
                        setMessage("");
                      }}
                    >
                      {!saved && (
                        <option value="" disabled>
                          {enabled.length
                            ? "Choose a default"
                            : "No enabled runtimes"}
                        </option>
                      )}
                      {enabled.map((row) => (
                        <option key={row.language} value={row.language}>
                          {runtimeMeta[row.language].label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <button
                    type="button"
                    className="rounded-md border border-border-strong px-4 py-2 disabled:opacity-50"
                    disabled={!changed || saving || dirty}
                    onClick={() =>
                      pending &&
                      void save(() => setDefault(pending), "Default updated.")
                    }
                  >
                    Apply
                  </button>
                </div>
                <p className="text-text-muted">
                  Used when anyone opens this question.
                </p>
                <div className="border-t border-border pt-4">
                  <h3 className="mb-3 font-semibold">Execution settings</h3>
                  <TabGroup
                    selectedIndex={index}
                    onChange={(next) => {
                      if (next === index || saving || !discard()) return;
                      setDirty(false);
                      setMessage("");
                      clearError();
                      setIndex(next);
                    }}
                  >
                    <TabList
                      aria-label="Execution settings"
                      className="inline-flex rounded-lg bg-surface-secondary p-1"
                    >
                      {languages.map((language) => (
                        <Tab
                          key={language}
                          className="rounded-md px-4 py-1.5 font-semibold text-text-muted data-[selected]:bg-surface data-[selected]:text-accent"
                        >
                          {runtimeMeta[language].label}
                        </Tab>
                      ))}
                    </TabList>
                    <TabPanels className="mt-4">
                      {languages.map((language) => {
                        const runtime = runtimes.find(
                          (row) => row.language === language,
                        );
                        return (
                          <TabPanel key={language}>
                            {loading ? (
                              <p>Loading files…</p>
                            ) : fileError ? (
                              <p role="alert">{fileError}</p>
                            ) : (
                              <RuntimeConfigurationForm
                                key={JSON.stringify(runtime)}
                                language={language}
                                runtime={runtime}
                                filenames={fileData.map(
                                  (file) => file.filename,
                                )}
                                saving={saving || changed}
                                onDirty={(value) => {
                                  setDirty(value);
                                  setMessage("");
                                }}
                                onSave={(settings) =>
                                  save(
                                    () => configure(language, settings),
                                    "Settings saved.",
                                  )
                                }
                                onReset={() =>
                                  save(
                                    () => reset(language),
                                    "Automatic settings restored.",
                                  )
                                }
                              />
                            )}
                          </TabPanel>
                        );
                      })}
                    </TabPanels>
                  </TabGroup>
                </div>
                {changed && (
                  <p className="text-text-muted">
                    Apply the default or reselect the saved language to edit
                    generators.
                  </p>
                )}
              </>
            )}
            {error ? (
              <p role="alert">{error}</p>
            ) : (
              <p role="status">{saving ? "Saving…" : message}</p>
            )}
          </DialogPanel>
        </div>
      </div>
    </Dialog>
  );
}
