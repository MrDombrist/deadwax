import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { Cover, Notice, errorText } from "../components/Panels";
import { api, euro } from "../lib/api";
import { loadCart, openPanel, useStore } from "../lib/store";
import type { Build, Order } from "../lib/types";

const COUNTRIES = [
  ["GB", "United Kingdom"],
  ["DE", "Germany"],
  ["FR", "France"],
  ["NL", "Netherlands"],
  ["IT", "Italy"],
  ["ES", "Spain"],
  ["PL", "Poland"],
  ["US", "United States"],
  ["JP", "Japan"],
] as const;

/** checkout: what is in the crate plus a reserved custom build, if one came from the builder */
export default function Checkout() {
  const user = useStore((s) => s.user);
  const ready = useStore((s) => s.ready);
  const cart = useStore((s) => s.cart);
  const [params] = useSearchParams();
  const code = params.get("build");
  const [build, setBuild] = useState<Build | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (ready && !user) openPanel("auth");
  }, [ready, user]);

  useEffect(() => {
    if (!code) return;
    api<Build>(`/configurator/builds/${code}`)
      .then(setBuild)
      .catch((e) => setError(errorText(e)));
  }, [code]);

  const lines = cart?.items ?? [];
  const total = (cart?.subtotal_cents ?? 0) + (build?.current_price_cents ?? 0);
  const empty = lines.length === 0 && !build;

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    setBusy(true);
    setError(null);
    try {
      const order = await api<Order>("/orders", {
        method: "POST",
        body: {
          shipping: {
            name: f.name,
            line1: f.line1,
            line2: f.line2 || null,
            city: f.city,
            zip: f.zip,
            country: f.country,
            phone: f.phone || null,
          },
          note: f.note || null,
          use_cart: lines.length > 0,
          builds: build ? [build.share_code] : [],
        },
      });
      await loadCart();
      navigate(`/account?order=${order.id}`);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  if (!user)
    return (
      <main className="mx-auto max-w-[900px] px-6 pt-40 pb-40">
        <h1 className="display text-[56px]">Sign in to check out</h1>
        <button onClick={() => openPanel("auth")} className="btn mt-10">
          Sign in
        </button>
      </main>
    );

  return (
    <main className="mx-auto grid max-w-[1400px] gap-16 px-6 pt-32 pb-40 md:grid-cols-[1.3fr_1fr] md:px-10">
      <div>
        <p className="eyebrow">Checkout</p>
        <h1 className="display mt-3 text-[clamp(44px,5vw,80px)]">Where does it go?</h1>
        {empty ? (
          <p className="mt-10 text-fg-2">
            Nothing to check out yet.{" "}
            <Link to="/records" className="text-fg underline underline-offset-4">
              Browse the records
            </Link>
          </p>
        ) : (
          <form onSubmit={submit} className="mt-12 grid gap-5 sm:grid-cols-2">
            <input name="name" required minLength={2} maxLength={80} placeholder="Full name" autoComplete="name" defaultValue={user.display_name} className="field sm:col-span-2" />
            <input name="line1" required minLength={3} maxLength={120} placeholder="Street and number" autoComplete="address-line1" className="field sm:col-span-2" />
            <input name="line2" maxLength={120} placeholder="Flat, floor (optional)" autoComplete="address-line2" className="field sm:col-span-2" />
            <input name="city" required minLength={2} maxLength={60} placeholder="City" autoComplete="address-level2" className="field" />
            <input name="zip" required minLength={2} maxLength={12} pattern="[A-Za-z0-9 \-]+" placeholder="Postcode" autoComplete="postal-code" className="field" />
            <select name="country" required defaultValue="GB" className="field">
              {COUNTRIES.map(([c, n]) => (
                <option key={c} value={c} className="bg-bg">
                  {n}
                </option>
              ))}
            </select>
            <input name="phone" maxLength={20} pattern="\+?[0-9 ()\-]{6,20}" placeholder="Phone (optional)" autoComplete="tel" className="field" />
            <textarea name="note" maxLength={500} rows={2} placeholder="Note for the shop (optional)" className="field resize-none sm:col-span-2" />
            {error && (
              <div className="sm:col-span-2">
                <Notice>{error}</Notice>
              </div>
            )}
            <div className="sm:col-span-2">
              <button disabled={busy} className="btn mt-4">
                {busy ? "Placing order…" : `Place order · ${euro(total)}`}
              </button>
              <p className="mt-4 max-w-md text-[12px] leading-relaxed text-fg-2">
                Demo shop: the order is real in the database, payment is a button on the next page and no money moves.
              </p>
            </div>
          </form>
        )}
      </div>

      <aside className="self-start bg-bg-2 p-8 md:sticky md:top-24">
        <p className="eyebrow">Summary</p>
        <ul className="mt-6 grid gap-5">
          {build && (
            <li className="flex gap-4">
              <div className="grid size-16 shrink-0 place-items-center bg-inverse-bg font-mono text-[10px] text-inverse-fg">BUILD</div>
              <div className="min-w-0 flex-1">
                <p className="text-[14px]">{build.model_name}</p>
                <p className="font-mono text-[11px] text-fg-2">
                  {build.share_code} · {build.lead_days} DAYS TO BUILD
                </p>
                {!build.still_buildable && <p className="mt-1 text-[12px] text-[#c9272d]">Some options are no longer offered</p>}
              </div>
              <p className="text-[14px]">{euro(build.current_price_cents)}</p>
            </li>
          )}
          {lines.map((l) => (
            <li key={l.product.id} className="flex gap-4">
              <Cover src={l.product.image_url} alt={l.product.title} className="size-16 shrink-0" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-[14px]">{l.product.title}</p>
                <p className="text-[12px] text-fg-2">× {l.quantity}</p>
              </div>
              <p className="text-[14px]">{euro(l.line_cents)}</p>
            </li>
          ))}
        </ul>
        <div className="mt-8 flex items-baseline justify-between border-t border-line pt-6">
          <span className="text-sm text-fg-2">Total, free shipping</span>
          <span className="text-[30px] font-light">{euro(total)}</span>
        </div>
      </aside>
    </main>
  );
}
