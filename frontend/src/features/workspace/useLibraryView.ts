import { useSearchParams } from "react-router-dom";

export type LibraryOption<T extends string> = { id: T; label: string };

export function useLibraryView<T extends string>(
  options: readonly LibraryOption<T>[],
) {
  const [params, setParams] = useSearchParams();
  const active =
    options.find((option) => option.id === params.get("view")) ?? options[0];

  function changeView(id: T) {
    if (active.id === id) return;
    const next = new URLSearchParams(params);
    if (id === options[0].id) next.delete("view");
    else next.set("view", id);
    setParams(next);
  }
  return [active.id, changeView] as const;
}
