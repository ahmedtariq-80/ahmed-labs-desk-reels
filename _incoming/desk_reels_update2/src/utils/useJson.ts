import { useEffect, useState } from "react";
import { staticFile, useDelayRender } from "remotion";

/** Loads a JSON file from /public and holds the render until it arrives (or fails). */
export const useJson = <T>(path: string): T | null => {
  const { delayRender, continueRender } = useDelayRender();
  const [handle] = useState(() => delayRender(`Loading ${path}`));
  const [data, setData] = useState<T | null>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const res = await fetch(staticFile(path));
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = (await res.json()) as T;
        if (!cancelled) setData(json);
      } catch {
        if (!cancelled) setData(null);
      } finally {
        continueRender(handle);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [path, handle, continueRender]);

  return data;
};
