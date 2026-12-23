import { useEffect, useState } from "react";

import { questionAPIURL } from "../../../../config/apiConfig";

type Figure = { url: string; image?: string; error?: string };

async function loadFigure(
  url: string,
  signal: globalThis.AbortSignal,
): Promise<string> {
  const response = await globalThis.fetch(url, { signal });
  if (!response.ok)
    throw new Error("Image request failed (" + response.status + ").");
  const data = (await response.json()) as { src?: string };
  if (!data.src) throw new Error("Image data is missing.");
  return data.src;
}

// Share concurrent reads only. A saved file may change at the same path.
const pending = new Map<
  string,
  {
    controller: globalThis.AbortController;
    promise: Promise<string>;
    consumers: number;
  }
>();

function acquire(url: string) {
  let request = pending.get(url);
  if (!request) {
    const controller = new globalThis.AbortController();
    const promise = loadFigure(url, controller.signal).finally(() => {
      if (pending.get(url)?.controller === controller) pending.delete(url);
    });
    request = { controller, promise, consumers: 0 };
    pending.set(url, request);
  }
  request.consumers++;
  return request;
}

export function useQuestionFigure(
  src: string,
  baseStorage?: string,
): Partial<Figure> {
  const [result, setResult] = useState<Figure | null>(null);
  const base = baseStorage?.replace(/\/+$/, "");
  const file = src.replace(/^\/+|\/+$/g, "");
  const url =
    base && file
      ? questionAPIURL +
        "/images/firebase-data-url?path=" +
        encodeURIComponent(base + "/" + file)
      : null;

  useEffect(() => {
    if (!url) return;
    let active = true;
    const request = acquire(url);
    request.promise.then(
      (image) => {
        if (active) setResult({ url, image });
      },
      (error) => {
        if (active)
          setResult({
            url,
            error: error instanceof Error ? error.message : String(error),
          });
      },
    );
    return () => {
      active = false;
      request.consumers--;
      if (!request.consumers && pending.get(url) === request) {
        pending.delete(url);
        request.controller.abort();
      }
    };
  }, [url]);

  if (!url) return { error: "No image storage path is available." };
  return result?.url === url ? result : {};
}
