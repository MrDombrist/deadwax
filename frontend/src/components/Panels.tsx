// Overlays that live above every page: sign in, search, the crate (cart)
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { ApiError, api, euro } from "../lib/api";
import { loadCart, openPanel, setCart, signedIn, useStore } from "../lib/store";
import type { Cart, SearchHit, SessionOut, Suggestion } from "../lib/types";
import { EASE } from "./Reveal";

function useEscape(open: boolean) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && openPanel(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
}

function Backdrop() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={() => openPanel(null)}
      className="fixed inset-0 z-[80] bg-black/50 backdrop-blur-sm"
    />
  );
}

export function Cover({ src, alt, className = "" }: { src: string | null; alt: string; className?: string }) {
  const [failed, setFailed] = useState(false);
  if (!src || failed)
    return (
      <div className={`grid place-items-center bg-bg-2 font-mono text-[10px] text-fg-2 ${className}`}>
        <span className="vinyl-css block size-3/5 rounded-full" />
      </div>
    );
  return <img src={src} alt={alt} loading="lazy" draggable={false} onError={() => setFailed(true)} className={`object-cover ${className}`} />;
}

export function Notice({ children, tone = "error" }: { children: ReactNode; tone?: "error" | "ok" }) {
  return (
    <p className={`border-l-2 px-3 py-2 text-[13px] ${tone === "error" ? "border-[#c9272d] bg-[#c9272d]/8" : "border-brass bg-bg-2"}`}>
      {children}
    </p>
  );
}

export function errorText(e: unknown) {
  if (e instanceof ApiError) {
    if (e.status === 429 && e.retryAfter)
      return `${e.message}. Try again in ${e.retryAfter > 90 ? `${Math.ceil(e.retryAfter / 60)} min` : `${e.retryAfter} s`}`;
    return e.message;
  }
  return "Can not reach the server, check that the API is running";
}

// sign in

function AuthDialog() {
  const [mode, setMode] = useState<"in" | "up">("in");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const body =
        mode === "in"
          ? { email: f.get("email"), password: f.get("password") }
          : { email: f.get("email"), password: f.get("password"), display_name: f.get("name") };
      signedIn(await api<SessionOut>(mode === "in" ? "/auth/login" : "/auth/register", { method: "POST", body }));
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="pointer-events-none fixed inset-0 z-[81] grid place-items-center">
    <motion.div
      role="dialog"
      aria-modal
      aria-label={mode === "in" ? "Sign in" : "Create account"}
      initial={{ opacity: 0, y: 24, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 16 }}
      transition={{ duration: 0.5, ease: EASE }}
      className="pointer-events-auto relative w-[min(440px,92vw)] bg-bg p-8 shadow-2xl md:p-10"
    >
      <button onClick={() => openPanel(null)} aria-label="Close" className="absolute top-5 right-5 text-fg-2 hover:text-fg">
        ✕
      </button>
      <p className="eyebrow">{mode === "in" ? "Welcome back" : "New here"}</p>
      <h2 className="display mt-2 text-[40px]">{mode === "in" ? "Sign in" : "Create account"}</h2>

      <form onSubmit={submit} className="mt-8 grid gap-4">
        {mode === "up" && <input name="name" required minLength={2} maxLength={60} placeholder="Your name" autoComplete="nickname" className="field" />}
        <input name="email" type="email" required placeholder="Email" autoComplete="email" className="field" />
        <input
          name="password"
          type="password"
          required
          minLength={mode === "up" ? 10 : 1}
          maxLength={128}
          placeholder={mode === "up" ? "Password, 10+ characters" : "Password"}
          autoComplete={mode === "in" ? "current-password" : "new-password"}
          className="field"
        />
        {error && <Notice>{error}</Notice>}
        <button disabled={busy} className="btn mt-4 justify-center">
          {busy ? "One moment…" : mode === "in" ? "Sign in" : "Create account"}
        </button>
      </form>

      <p className="mt-6 text-[13px] text-fg-2">
        {mode === "in" ? "No account yet? " : "Already have one? "}
        <button onClick={() => (setMode(mode === "in" ? "up" : "in"), setError(null))} className="text-fg underline underline-offset-4">
          {mode === "in" ? "Create one" : "Sign in"}
        </button>
      </p>
    </motion.div>
    </div>
  );
}

// search

function SearchPanel() {
  const [q, setQ] = useState("");
  const [suggest, setSuggest] = useState<Suggestion[]>([]);
  const [hits, setHits] = useState<SearchHit[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => input.current?.focus(), []);

  // typeahead, waits for a short pause in typing
  useEffect(() => {
    setHits(null);
    if (q.trim().length < 2) return setSuggest([]);
    const t = setTimeout(() => {
      api<Suggestion[]>("/search/suggest", { query: { q } })
        .then(setSuggest)
        .catch(() => setSuggest([]));
    }, 140);
    return () => clearTimeout(t);
  }, [q]);

  const run = async (e: FormEvent) => {
    e.preventDefault();
    if (q.trim().length < 2) return;
    setError(null);
    try {
      setHits(await api<SearchHit[]>("/search", { query: { q, limit: 24 } }));
    } catch (err) {
      setError(errorText(err));
    }
  };

  return (
    <motion.div
      initial={{ y: "-100%" }}
      animate={{ y: 0 }}
      exit={{ y: "-100%" }}
      transition={{ duration: 0.7, ease: EASE }}
      className="fixed inset-x-0 top-0 z-[81] max-h-[86svh] overflow-y-auto bg-bg"
      data-lenis-prevent
    >
      <div className="mx-auto max-w-[1680px] px-6 pt-8 pb-12 md:px-10">
        <div className="flex items-center justify-between">
          <p className="eyebrow">Search records, artists, hardware</p>
          <button onClick={() => openPanel(null)} className="text-[13px] text-fg-2 hover:text-fg">
            Close · Esc
          </button>
        </div>
        <form onSubmit={run}>
          <input
            ref={input}
            value={q}
            onChange={(e) => setQ(e.target.value)}
            maxLength={120}
            placeholder="Kendrick, kind of blue, direct drive…"
            className="display mt-6 w-full border-b border-line bg-transparent pb-4 text-[clamp(32px,5vw,72px)] outline-none placeholder:text-fg-2/40 focus:border-fg"
          />
        </form>

        {error && <div className="mt-6"><Notice>{error}</Notice></div>}

        {hits === null && suggest.length > 0 && (
          <ul className="mt-6 grid gap-1">
            {suggest.map((s) => (
              <li key={s.type + s.slug}>
                <Link
                  to={s.type === "artist" ? `/records?artist=${s.slug}` : `/p/${s.slug}`}
                  onClick={() => openPanel(null)}
                  className="flex items-baseline gap-4 py-2 text-[20px] transition-colors hover:text-brass"
                >
                  <span className="w-16 font-mono text-[10px] tracking-[0.2em] text-fg-2 uppercase">{s.type}</span>
                  {s.label}
                </Link>
              </li>
            ))}
            <li className="mt-2 font-mono text-[11px] text-fg-2">ENTER FOR ALL RESULTS</li>
          </ul>
        )}

        {hits && (
          <div className="mt-8">
            <p className="font-mono text-[11px] text-fg-2">{hits.length ? `${hits.length} FOUND` : "NOTHING FOUND, TRY FEWER WORDS"}</p>
            <div className="mt-4 grid grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-6">
              {hits.map((h) => (
                <Link key={h.id} to={`/p/${h.slug}`} onClick={() => openPanel(null)} className="group">
                  <Cover src={h.image_url} alt={h.title} className="aspect-square w-full transition-transform duration-500 group-hover:-translate-y-1" />
                  <p className="mt-3 text-[14px] leading-snug">{h.title}</p>
                  <p className="text-[12px] text-fg-2">
                    {h.artist ?? h.subtitle} · {euro(h.price_cents)}
                  </p>
                </Link>
              ))}
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );
}

// the crate

function CartDrawer() {
  const cart = useStore((s) => s.cart);
  const user = useStore((s) => s.user);
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void loadCart();
  }, []);

  const change = async (id: string, quantity: number) => {
    setError(null);
    try {
      setCart(
        quantity > 0
          ? await api<Cart>(`/me/cart/${id}`, { method: "PUT", body: { quantity } })
          : await api<Cart>(`/me/cart/${id}`, { method: "DELETE" }),
      );
    } catch (e) {
      setError(errorText(e));
    }
  };

  return (
    <motion.aside
      initial={{ x: "100%" }}
      animate={{ x: 0 }}
      exit={{ x: "100%" }}
      transition={{ duration: 0.6, ease: EASE }}
      className="fixed inset-y-0 right-0 z-[81] flex w-[min(460px,100vw)] flex-col bg-bg"
    >
      <div className="flex items-center justify-between border-b border-line px-8 py-6">
        <p className="eyebrow">Your crate</p>
        <button onClick={() => openPanel(null)} className="text-[13px] text-fg-2 hover:text-fg">
          Close
        </button>
      </div>
      <div data-lenis-prevent className="min-h-0 flex-1 overflow-y-auto px-8">
        {!user && <p className="py-10 text-sm text-fg-2">Sign in to keep records in your crate.</p>}
        {user && cart?.items.length === 0 && <p className="py-10 text-sm text-fg-2">Empty. The shelf is full of good stuff though.</p>}
        {error && <div className="pt-6"><Notice>{error}</Notice></div>}
        {cart?.items.map((l) => (
          <div key={l.product.id} className="flex gap-4 border-b border-line py-6">
            <Link to={`/p/${l.product.slug}`} onClick={() => openPanel(null)} className="shrink-0">
              <Cover src={l.product.image_url} alt={l.product.title} className="size-20" />
            </Link>
            <div className="min-w-0 flex-1">
              <p className="truncate text-[14px]">{l.product.title}</p>
              <p className="text-[12px] text-fg-2">{l.product.artist ?? l.product.subtitle}</p>
              {!l.available && <p className="mt-1 text-[12px] text-[#c9272d]">Not enough in stock anymore</p>}
              <div className="mt-3 flex items-center gap-3 font-mono text-[12px]">
                <button aria-label="One less" onClick={() => change(l.product.id, l.quantity - 1)} className="size-6 border border-line hover:border-fg">
                  −
                </button>
                {l.quantity}
                <button aria-label="One more" onClick={() => change(l.product.id, l.quantity + 1)} className="size-6 border border-line hover:border-fg">
                  +
                </button>
              </div>
            </div>
            <p className="text-[14px]">{euro(l.line_cents)}</p>
          </div>
        ))}
      </div>
      {cart && cart.items.length > 0 && (
        <div className="border-t border-line px-8 py-6">
          <div className="flex items-baseline justify-between">
            <p className="text-sm text-fg-2">Subtotal</p>
            <p className="text-[26px] font-light">{euro(cart.subtotal_cents)}</p>
          </div>
          <button
            onClick={() => {
              openPanel(null);
              navigate("/checkout");
            }}
            className="btn mt-5 w-full justify-center"
          >
            Checkout →
          </button>
        </div>
      )}
    </motion.aside>
  );
}

export function Panels() {
  const panel = useStore((s) => s.panel);
  useEscape(panel !== null);
  return (
    <AnimatePresence>
      {panel && <Backdrop key="backdrop" />}
      {panel === "auth" && <AuthDialog key="auth" />}
      {panel === "search" && <SearchPanel key="search" />}
      {panel === "cart" && <CartDrawer key="cart" />}
    </AnimatePresence>
  );
}
