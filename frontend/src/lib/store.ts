// App wide state without a library: session, cart and which panel is open
import { useSyncExternalStore } from "react";
import { api, refreshSession, setSessionListener, applySession } from "./api";
import { lenis } from "./smooth-scroll";
import type { Cart, SessionOut, User } from "./types";

type Panel = "auth" | "search" | "cart" | null;

type State = {
  user: User | null;
  ready: boolean; // the first silent refresh has answered
  cart: Cart | null;
  panel: Panel;
  // what to do after a successful sign in, for example go to checkout
  afterAuth: (() => void) | null;
};

let state: State = { user: null, ready: false, cart: null, panel: null, afterAuth: null };
const subs = new Set<() => void>();

function set(patch: Partial<State>) {
  state = { ...state, ...patch };
  subs.forEach((f) => f());
}

export function useStore<T>(pick: (s: State) => T): T {
  return useSyncExternalStore(
    (f) => {
      subs.add(f);
      return () => subs.delete(f);
    },
    () => pick(state),
  );
}

setSessionListener((s: SessionOut | null) => {
  const changed = s?.user.id !== state.user?.id;
  set({ user: s?.user ?? null, ready: true, ...(s ? {} : { cart: null }) });
  if (s && changed) void loadCart();
});

let started = false;
export function startSession() {
  if (started) return;
  started = true;
  void refreshSession();
}

export function signedIn(s: SessionOut) {
  applySession(s);
  const next = state.afterAuth;
  set({ afterAuth: null });
  openPanel(null);
  next?.();
}

export async function signOut() {
  await api("/auth/logout", { method: "POST" }).catch(() => {});
  applySession(null);
}

export async function loadCart() {
  if (!state.user) return;
  try {
    set({ cart: await api<Cart>("/me/cart") });
  } catch {
    /* cart badge is not worth an error on screen */
  }
}

export function setCart(cart: Cart) {
  set({ cart });
}

/** run fn when signed in, otherwise ask to sign in first and run it right after */
export function requireUser(fn: () => void) {
  if (state.user) fn();
  else set({ panel: "auth", afterAuth: fn });
}

export function openPanel(panel: Panel) {
  set({ panel });
  // the page under an overlay must not scroll
  if (panel) lenis?.stop();
  else lenis?.start();
}
