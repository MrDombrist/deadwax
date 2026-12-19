// Thin client for the FastAPI backend.
// The access token lives only in memory, the refresh token is an HttpOnly cookie the page
// can not read. After a reload one silent /auth/refresh brings the session back
import type { SessionOut } from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public retryAfter?: number,
    public details?: { loc: (string | number)[]; msg: string }[],
  ) {
    super(message);
  }
}

let accessToken: string | null = null;
let refreshing: Promise<SessionOut | null> | null = null;
let onSession: (s: SessionOut | null) => void = () => {};

export function setSessionListener(fn: (s: SessionOut | null) => void) {
  onSession = fn;
}

export function applySession(s: SessionOut | null) {
  accessToken = s?.access_token ?? null;
  onSession(s);
}

async function parse(res: Response): Promise<never> {
  let body: { error?: { code: string; message: string; details?: ApiError["details"] } } = {};
  try {
    body = await res.json();
  } catch {
    /* empty or not json */
  }
  const e = body.error;
  const retry = Number(res.headers.get("retry-after")) || undefined;
  // validation errors: show the first reason, it is the useful one
  // no json error from the api itself: the dev proxy or the host could not reach it
  if (!e && res.status >= 500) throw new ApiError(res.status, "unreachable", "The server is not answering, try again in a moment");
  const msg = e?.details?.[0]?.msg?.replace(/^Value error, /, "") ?? e?.message ?? `Request failed (${res.status})`;
  throw new ApiError(res.status, e?.code ?? "http_error", msg, retry, e?.details);
}

/** one refresh at a time, parallel 401s wait for the same promise */
export function refreshSession(): Promise<SessionOut | null> {
  refreshing ??= fetch("/api/v1/auth/refresh", { method: "POST", credentials: "same-origin" })
    .then(async (r) => (r.ok ? ((await r.json()) as SessionOut) : null))
    .catch(() => null)
    .then((s) => {
      applySession(s);
      return s;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

type Opts = { method?: string; body?: unknown; query?: Record<string, string | number | boolean | undefined | null> };

export async function api<T>(path: string, opts: Opts = {}, retried = false): Promise<T> {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(opts.query ?? {})) if (v !== undefined && v !== null && v !== "") q.set(k, String(v));
  const url = `/api/v1${path}${q.size ? `?${q}` : ""}`;

  const headers: Record<string, string> = {};
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const res = await fetch(url, {
    method: opts.method ?? "GET",
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    credentials: "same-origin",
  });

  // access token is short lived: renew it once and repeat the call
  if (res.status === 401 && accessToken && !retried && !path.startsWith("/auth/")) {
    const s = await refreshSession();
    if (s) return api<T>(path, opts, true);
  }
  if (!res.ok) return parse(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const euro = (cents: number) =>
  "€" + (cents % 100 ? (cents / 100).toFixed(2) : Math.round(cents / 100).toLocaleString("en-US").replace(/,/g, " "));
