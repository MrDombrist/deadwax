import { useState, type CSSProperties, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { Cover, Notice, errorText } from "../components/Panels";
import { api, euro } from "../lib/api";
import { openPanel, requireUser, setCart, useStore } from "../lib/store";
import type { Cart, Page, ProductCard, ProductDetail, Review } from "../lib/types";
import { labelColor, useApi } from "../lib/useApi";
import { ProductTile } from "./Records";

const GRADE_TEXT: Record<string, string> = {
  M: "Mint, never played",
  NM: "Near mint, no marks you can see or hear",
  "VG+": "Very good plus, light marks, plays clean",
  VG: "Very good, some surface noise in quiet parts",
  "G+": "Good plus, noise all the way, still a fine listen",
  G: "Good, for the collection more than for the hi-fi",
};

const mmss = (s: number | null) => (s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "");

function Stars({ n, size = 14 }: { n: number; size?: number }) {
  return (
    <span aria-label={`${n} of 5`} style={{ fontSize: size }} className="tracking-[0.15em]">
      {"●".repeat(Math.round(n))}
      <span className="opacity-25">{"●".repeat(5 - Math.round(n))}</span>
    </span>
  );
}

function Reviews({ slug, count }: { slug: string; count: number }) {
  const user = useStore((s) => s.user);
  const list = useApi<Page<Review>>(`/products/${slug}/reviews`, { size: 20 });
  const [rating, setRating] = useState(5);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const body = String(new FormData(form).get("body") ?? "");
    setBusy(true);
    setError(null);
    try {
      await api(`/products/${slug}/reviews`, { method: "POST", body: { rating, body } });
      form.reset();
      list.reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mt-32 grid gap-12 border-t border-line pt-12 md:grid-cols-[1fr_1.6fr]">
      <div>
        <p className="eyebrow">Listeners say</p>
        <h2 className="display mt-3 text-[48px]">{(() => {
            const n = list.data?.total ?? count;
            return n ? `${n} review${n > 1 ? "s" : ""}` : "No reviews yet";
          })()}</h2>
        {user ? (
          <form onSubmit={submit} className="mt-8 grid gap-4">
            <div className="flex gap-2" role="radiogroup" aria-label="Rating">
              {[1, 2, 3, 4, 5].map((i) => (
                <button
                  type="button"
                  key={i}
                  role="radio"
                  aria-checked={rating === i}
                  onClick={() => setRating(i)}
                  className={`size-9 rounded-full border text-[12px] transition-colors ${i <= rating ? "border-fg bg-fg text-bg" : "border-line"}`}
                >
                  {i}
                </button>
              ))}
            </div>
            <textarea name="body" required minLength={10} maxLength={2000} rows={4} placeholder="How does it sound?" className="field resize-none" />
            {error && <Notice>{error}</Notice>}
            <button disabled={busy} className="btn-ghost justify-self-start">
              {busy ? "Posting…" : "Post review"}
            </button>
          </form>
        ) : (
          <button onClick={() => openPanel("auth")} className="link mt-8">
            Sign in to write one →
          </button>
        )}
      </div>
      <ul className="grid gap-8">
        {list.data?.items.map((r) => (
          <li key={r.id} className="border-b border-line pb-8">
            <div className="flex items-center justify-between text-[13px]">
              <span>
                {r.author}
                {r.verified && <span className="ml-3 font-mono text-[10px] text-brass">VERIFIED BUYER</span>}
              </span>
              <Stars n={r.rating} size={10} />
            </div>
            <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-fg-2">{r.body}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Product() {
  const { slug = "" } = useParams();
  const { data: p, error } = useApi<ProductDetail>(`/products/${slug}`);
  const related = useApi<ProductCard[]>(`/products/${slug}/related`);
  const [qty, setQty] = useState(1);
  const [state, setState] = useState<{ busy: boolean; msg: string | null; ok: boolean }>({ busy: false, msg: null, ok: false });

  const addToCart = () =>
    requireUser(async () => {
      if (!p) return;
      setState({ busy: true, msg: null, ok: false });
      try {
        const current = await api<Cart>("/me/cart");
        const have = current.items.find((l) => l.product.id === p.id)?.quantity ?? 0;
        setCart(await api<Cart>(`/me/cart/${p.id}`, { method: "PUT", body: { quantity: Math.min(have + qty, 10) } }));
        setState({ busy: false, msg: "In your crate", ok: true });
      } catch (e) {
        setState({ busy: false, msg: errorText(e), ok: false });
      }
    });

  const save = () =>
    requireUser(async () => {
      if (!p) return;
      try {
        await api(`/me/wishlist/${p.id}`, { method: "PUT" });
        setState({ busy: false, msg: "Saved for later, see your account", ok: true });
      } catch (e) {
        setState({ busy: false, msg: errorText(e), ok: false });
      }
    });

  if (error)
    return (
      <main className="mx-auto max-w-[1680px] px-6 pt-40 pb-40 md:px-10">
        <p className="eyebrow">404</p>
        <h1 className="display mt-4 text-[64px]">This one left the crate</h1>
        <Link to="/records" className="btn-ghost mt-10">
          Back to all records
        </Link>
      </main>
    );

  if (!p)
    return (
      <main className="mx-auto grid max-w-[1680px] gap-16 px-6 pt-32 md:grid-cols-2 md:px-10">
        <div className="aspect-square animate-pulse bg-bg-2" />
        <div className="h-64 animate-pulse bg-bg-2" />
      </main>
    );

  const rec = p.record;
  const max = Math.min(p.stock, 10);

  return (
    <main className="mx-auto max-w-[1680px] overflow-x-clip px-6 pt-28 pb-40 md:px-10">
      <nav className="mb-10 font-mono text-[11px] text-fg-2">
        <Link to="/records" className="hover:text-fg">
          SHOP
        </Link>{" "}
        / {p.kind.toUpperCase()} / {p.sku}
      </nav>

      <div className="grid gap-16 md:grid-cols-[1.1fr_1fr]">
        {/* sleeve with the disc half out, the label colour is the same as on the shelf */}
        {/* the box is wider than tall, so the disc stays inside the column and never runs into the text,
            and on a short screen the whole thing still fits under the header */}
        <div
          className={`group relative w-full md:sticky md:top-24 md:self-start ${
            rec
              ? "aspect-[25/18] md:w-[min(100%,calc((100vh-8rem)*25/18))]"
              : "aspect-square md:w-[min(100%,calc(100vh-8rem))]"
          }`}
        >
          {rec && (
            <div
              className="vinyl-css absolute top-[2%] left-[2%] aspect-square w-[68%] translate-x-[34%] rounded-full transition-transform duration-[1200ms] ease-out-expo group-hover:translate-x-[42%] group-hover:rotate-[200deg]"
              style={{ "--lbl": labelColor(p.slug) } as CSSProperties}
            />
          )}
          <div className={`relative z-10 aspect-square ${rec ? "w-[72%]" : "w-full"}`}>
            <Cover src={p.image_url} alt={p.title} className={`h-full w-full ${rec ? "sleeve" : ""}`} />
          </div>
        </div>

        <div>
          {rec && (
            <Link to={`/records?artist=${rec.artist.slug}`} className="eyebrow hover:text-fg">
              {rec.artist.name}
            </Link>
          )}
          <h1 className="display mt-3 text-[clamp(44px,5vw,88px)]">{p.title}</h1>
          {p.subtitle && !rec && <p className="mt-3 text-fg-2">{p.subtitle}</p>}
          {p.rating && (
            <p className="mt-5 flex items-center gap-3 text-[13px] text-fg-2">
              <Stars n={p.rating} /> {p.rating.toFixed(1)} · {p.reviews} reviews
            </p>
          )}

          <p className="mt-10 text-[44px] font-light">{euro(p.price_cents)}</p>
          <p className="mt-1 font-mono text-[11px] text-fg-2">
            {p.stock > 0 ? (p.stock < 3 ? `ONLY ${p.stock} LEFT` : "IN STOCK, SHIPS IN 2 DAYS") : "SOLD OUT"}
          </p>

          {p.stock > 0 && (
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <div className="flex items-center border border-line font-mono text-[13px]">
                <button aria-label="One less" onClick={() => setQty((q) => Math.max(1, q - 1))} className="px-4 py-3.5">
                  −
                </button>
                <span className="w-6 text-center">{qty}</span>
                <button aria-label="One more" onClick={() => setQty((q) => Math.min(max, q + 1))} className="px-4 py-3.5">
                  +
                </button>
              </div>
              <button disabled={state.busy} onClick={addToCart} className="btn">
                {state.busy ? "Adding…" : "Add to crate"}
              </button>
              <button onClick={save} className="btn-ghost">
                Save
              </button>
            </div>
          )}
          {state.msg && (
            <div className="mt-5">
              <Notice tone={state.ok ? "ok" : "error"}>
                {state.msg}
                {state.ok && state.msg === "In your crate" && (
                  <button onClick={() => openPanel("cart")} className="ml-3 underline underline-offset-4">
                    Open
                  </button>
                )}
              </Notice>
            </div>
          )}

          {p.description && <p className="mt-12 max-w-xl text-[15px] leading-relaxed text-fg-2">{p.description}</p>}

          {rec && (
            <dl className="mt-12 grid grid-cols-2 gap-x-8 gap-y-5 border-t border-line pt-8 text-[13px]">
              {[
                ["Media", `${rec.media_grade} · ${GRADE_TEXT[rec.media_grade]}`],
                ["Sleeve", rec.sleeve_grade],
                ["Format", `${rec.format}, ${rec.rpm} rpm${rec.weight_g ? `, ${rec.weight_g} g` : ""}`],
                ["Label", rec.label ?? "—"],
                ["Released", rec.year ?? "—"],
                ["Genres", p.genres.map((g) => g.name).join(", ") || "—"],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt className="eyebrow">{k}</dt>
                  <dd className="mt-1.5">{v}</dd>
                </div>
              ))}
            </dl>
          )}

          {!rec && Object.keys(p.specs).length > 0 && (
            <dl className="mt-12 grid grid-cols-2 gap-x-8 gap-y-5 border-t border-line pt-8 text-[13px]">
              {Object.entries(p.specs)
                .filter(([, v]) => typeof v !== "object")
                .map(([k, v]) => (
                  <div key={k}>
                    <dt className="eyebrow">{k.replace(/_/g, " ")}</dt>
                    <dd className="mt-1.5">{String(v)}</dd>
                  </div>
                ))}
            </dl>
          )}

          {rec && rec.tracks.length > 0 && (
            <ol className="mt-12 border-t border-line pt-6 text-[14px]">
              {rec.tracks.map((t) => (
                <li key={t.position} className="flex gap-5 border-b border-line/60 py-2.5">
                  <span className="w-8 font-mono text-[11px] text-fg-2">{t.position}</span>
                  <span className="flex-1">{t.title}</span>
                  <span className="font-mono text-[11px] text-fg-2">{mmss(t.duration_s)}</span>
                </li>
              ))}
            </ol>
          )}
        </div>
      </div>

      <Reviews slug={slug} count={p.reviews} />

      {related.data && related.data.length > 0 && (
        <section className="mt-32">
          <p className="eyebrow mb-8">Also in the crate</p>
          <div className="grid grid-cols-2 gap-6 md:grid-cols-4">
            {related.data.slice(0, 4).map((r) => (
              <ProductTile key={r.id} p={r} />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
