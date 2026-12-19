import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

/** GET with loading and error state. Refetches when the path or query changes */
export function useApi<T>(path: string | null, query?: Record<string, string | number | boolean | undefined | null>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(path !== null);
  const [tick, setTick] = useState(0);
  const key = path + JSON.stringify(query ?? {});

  useEffect(() => {
    if (path === null) return;
    let alive = true;
    setLoading(true);
    setError(null);
    api<T>(path, { query })
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [key, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, loading, reload, setData };
}

/** a stable paper label colour for a record, so the same album always looks the same */
export function labelColor(seed: string) {
  const palette = ["#c9272d", "#e6c34a", "#ececec", "#d9a441", "#2a4f9a", "#f3a3c0", "#c23a2b", "#e07b28", "#1a1a1a", "#4f8a6b"];
  let h = 0;
  for (const ch of seed) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return palette[h % palette.length];
}
