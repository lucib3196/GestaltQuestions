import {
  Combobox,
  ComboboxInput,
  ComboboxOption,
  ComboboxOptions,
} from "@headlessui/react";
import { useDebounce } from "@uidotdev/usehooks";
import { Search } from "lucide-react";
import { useState } from "react";

import { UserAvatar } from "../../../shared/components/User";
import type { UserDetailRead } from "../api";
import { useUserLookup } from "../hooks/useUserLookup";
import { useUserLookupStore } from "../instance/context";
import { SelectedUserKeyList } from "./SelectedUserKeyList";

type UserLookupComboboxProps = { excluded: string[]; disabled: boolean };

export function UserLookupCombobox({
  excluded,
  disabled,
}: UserLookupComboboxProps) {
  const [search, setSearch] = useState("");
  const query = disabled ? "" : search.trim();
  const debounced = useDebounce(query, 250);
  const selected = useUserLookupStore((s) => s.selectedUsersById);
  const add = useUserLookupStore((s) => s.addSelectedUser);
  const remove = useUserLookupStore((s) => s.removeSelectedUser);
  const { users, loading, error } = useUserLookup(
    query === debounced ? query : "",
    excluded,
  );
  const available = users.filter(
    (person) => !Object.hasOwn(selected, person.id),
  );
  const pending = loading || query !== debounced;

  function select(person: UserDetailRead | null) {
    if (person && !disabled && !pending) {
      add(person);
      setSearch("");
    }
  }

  return (
    <div className="min-w-0 space-y-2">
      <Combobox
        value={null}
        onChange={select}
        onClose={() => setSearch("")}
        disabled={disabled}
      >
        <div className="flex h-10 items-center gap-2 rounded-md border border-text-soft/60 bg-surface-secondary px-3 focus-within:ring-2 focus-within:ring-accent">
          <Search
            aria-hidden="true"
            className="size-4 shrink-0 text-text-muted"
          />
          <ComboboxInput
            type="text"
            placeholder="Search developers"
            aria-label="Search developers"
            autoComplete="off"
            className="min-w-0 flex-1 bg-transparent text-sm outline-none placeholder:text-text-muted"
            onChange={(event) => setSearch(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Backspace" && !search && !event.repeat) {
                const last = Object.values(selected).at(-1);
                if (last) remove(last.id);
              }
            }}
          />
        </div>
        {query && (
          <ComboboxOptions
            portal
            modal={false}
            anchor={{ to: "bottom start", gap: 6, padding: 12 }}
            className="z-[60] max-h-72 w-(--input-width) min-w-72 max-w-[calc(100vw-1.5rem)] overflow-y-auto overscroll-contain rounded-md border border-border-strong bg-bg p-1 text-sm text-text shadow-soft"
          >
            {pending ? (
              <div role="status" className="p-3">
                Searching…
              </div>
            ) : error ? (
              <div role="alert" className="p-3">
                {error}
              </div>
            ) : available.length === 0 ? (
              <div role="status" className="p-3">
                No matching developers.
              </div>
            ) : (
              available.map((person) => (
                <ComboboxOption
                  key={person.id}
                  value={person}
                  className="flex cursor-pointer items-center gap-2 rounded-md p-2 data-focus:bg-accent/15"
                >
                  <UserAvatar user={person} />
                </ComboboxOption>
              ))
            )}
          </ComboboxOptions>
        )}
      </Combobox>
      {Object.keys(selected).length > 0 && (
        <div className="flex flex-wrap gap-2">
          <SelectedUserKeyList
            selectedUsersById={selected}
            onRemove={(person) => remove(person.id)}
          />
        </div>
      )}
    </div>
  );
}
