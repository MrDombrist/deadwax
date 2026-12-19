import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { Cover, Notice, errorText } from "../components/Panels";
import { api, euro } from "../lib/api";
import { openPanel, signOut, useStore } from "../lib/store";
import type { Build, Order, OrderCard, OrderStatus, Page, ProductCard } from "../lib/types";
import { useApi } from "../lib/useApi";

const STATUS: Record<OrderStatus, string> = {
  pending: "Waiting for payment",
  paid: "Paid",
  in_production: "In the workshop",
  shipped: "On the way",
  delivered: "Delivered",
  cancelled: "Cancelled",
};
const date = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

function OrderView({ id, onChange }: { id: string; onChange: () => void }) {
  const { data: o, error, setData } = useApi<Order>(`/orders/${id}`);
  const [msg, setMsg] = useState<string | null>(null);

  const act = async (what: "pay" | "cancel") => {
    setMsg(null);
    try {
      setData(await api<Order>(`/orders/${id}/${what}`, { method: "POST" }));
      onChange();
    } catch (e) {
      setMsg(errorText(e));
    }
  };

  if (error) return <Notice>{errorText(error)}</Notice>;
  if (!o) return <div className="h-48 animate-pulse bg-bg-2" />;
  return (
    <div className="bg-bg-2 p-8">
      <div className="flex flex-wrap items-baseline justify-between gap-4">
        <p className="font-mono text-[13px]">{o.number}</p>
        <p className="eyebrow">{STATUS[o.status]}</p>
      </div>
      <ul className="mt-6 grid gap-3 text-[14px]">
        {o.items.map((i, n) => (
          <li key={n} className="flex justify-between gap-4">
            <span>
              {i.title}
              {i.quantity > 1 && <span className="text-fg-2"> × {i.quantity}</span>}
              {i.build_code && <span className="ml-2 font-mono text-[10px] text-brass">CUSTOM {i.build_code}</span>}
            </span>
            <span>{euro(i.unit_price_cents * i.quantity)}</span>
          </li>
        ))}
      </ul>
      <div className="mt-6 flex items-baseline justify-between border-t border-line pt-5">
        <span className="text-[13px] text-fg-2">
          To {String(o.shipping.city)}, {String(o.shipping.country)}
        </span>
        <span className="text-[26px] font-light">{euro(o.total_cents)}</span>
      </div>
      {msg && (
        <div className="mt-4">
          <Notice>{msg}</Notice>
        </div>
      )}
      {(o.status === "pending" || o.status === "paid") && (
        <div className="mt-6 flex flex-wrap gap-3">
          {o.status === "pending" && (
            <button onClick={() => act("pay")} className="btn">
              Pay (demo)
            </button>
          )}
          <button onClick={() => act("cancel")} className="btn-ghost">
            Cancel order
          </button>
        </div>
      )}
    </div>
  );
}

function PasswordForm() {
  const [msg, setMsg] = useState<{ text: string; ok: boolean } | null>(null);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    try {
      await api("/me/password", {
        method: "POST",
        body: { current_password: f.get("current"), new_password: f.get("next") },
      });
      form.reset();
      setMsg({ text: "Password changed. Every other device is signed out", ok: true });
    } catch (err) {
      setMsg({ text: errorText(err), ok: false });
    }
  };
  return (
    <form onSubmit={submit} className="grid max-w-sm gap-4">
      <input name="current" type="password" required autoComplete="current-password" placeholder="Current password" className="field" />
      <input name="next" type="password" required minLength={10} maxLength={128} autoComplete="new-password" placeholder="New password, 10+ characters" className="field" />
      {msg && <Notice tone={msg.ok ? "ok" : "error"}>{msg.text}</Notice>}
      <button className="btn-ghost justify-self-start">Change password</button>
    </form>
  );
}

export default function Account() {
  const user = useStore((s) => s.user);
  const ready = useStore((s) => s.ready);
  const [params, setParams] = useSearchParams();
  const selected = params.get("order");
  const navigate = useNavigate();
  const signed = user !== null;

  const orders = useApi<Page<OrderCard>>(signed ? "/orders" : null, { size: 50 });
  const builds = useApi<Build[]>(signed ? "/configurator/me/builds" : null);
  const wishes = useApi<ProductCard[]>(signed ? "/me/wishlist" : null);

  useEffect(() => {
    if (ready && !user) openPanel("auth");
  }, [ready, user]);

  if (!user)
    return (
      <main className="mx-auto max-w-[900px] px-6 pt-40 pb-40">
        <h1 className="display text-[56px]">Your account</h1>
        <button onClick={() => openPanel("auth")} className="btn mt-10">
          Sign in
        </button>
      </main>
    );

  const forget = async (id: string) => {
    await api(`/me/wishlist/${id}`, { method: "DELETE" }).catch(() => {});
    wishes.reload();
  };
  const dropBuild = async (code: string) => {
    try {
      await api(`/configurator/builds/${code}`, { method: "DELETE" });
      builds.reload();
    } catch (e) {
      alert(errorText(e));
    }
  };

  return (
    <main className="mx-auto max-w-[1400px] px-6 pt-32 pb-40 md:px-10">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <p className="eyebrow">{user.email}</p>
          <h1 className="display mt-3 text-[clamp(48px,6vw,96px)]">Hi, {user.display_name}</h1>
        </div>
        <button
          onClick={async () => {
            await signOut();
            navigate("/");
          }}
          className="btn-ghost"
        >
          Sign out
        </button>
      </div>

      <section className="mt-20 grid gap-10 md:grid-cols-[1fr_1.3fr]">
        <div>
          <p className="eyebrow mb-6">Orders</p>
          {orders.data?.items.length === 0 && <p className="text-fg-2">No orders yet.</p>}
          <ul className="grid">
            {orders.data?.items.map((o) => (
              <li key={o.id}>
                <button
                  onClick={() => setParams({ order: o.id }, { replace: true })}
                  className={`flex w-full items-baseline justify-between gap-4 border-b border-line py-4 text-left transition-colors hover:text-fg ${
                    selected === o.id ? "text-fg" : "text-fg-2"
                  }`}
                >
                  <span className="font-mono text-[13px]">{o.number}</span>
                  <span className="text-[12px]">{STATUS[o.status]}</span>
                  <span className="text-[12px]">{date(o.created_at)}</span>
                  <span className="text-[14px] text-fg">{euro(o.total_cents)}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
        <div>{selected && <OrderView key={selected} id={selected} onChange={orders.reload} />}</div>
      </section>

      <section className="mt-24">
        <p className="eyebrow mb-6">Saved custom builds</p>
        {builds.data?.length === 0 && (
          <p className="text-fg-2">
            None yet.{" "}
            <Link to="/builder/electric" className="text-fg underline underline-offset-4">
              Open the Custom Shop
            </Link>
          </p>
        )}
        <div className="grid gap-4 md:grid-cols-3">
          {builds.data?.map((b) => (
            <div key={b.share_code} className="border border-line p-6">
              <p className="font-mono text-[11px] text-fg-2">{b.share_code}</p>
              <p className="mt-2 text-[18px]">{b.title ?? b.model_name}</p>
              <p className="mt-1 text-[13px] text-fg-2">
                {euro(b.current_price_cents)} · {b.lead_days} days
                {b.current_price_cents !== b.price_cents && <span className="text-brass"> · was {euro(b.price_cents)}</span>}
              </p>
              <div className="mt-5 flex gap-4 text-[13px]">
                <Link to={`/builder/${b.model}?${new URLSearchParams(b.selections)}`} className="underline underline-offset-4">
                  Open
                </Link>
                {b.still_buildable && (
                  <Link to={`/checkout?build=${b.share_code}`} className="underline underline-offset-4">
                    Order
                  </Link>
                )}
                <button onClick={() => dropBuild(b.share_code)} className="text-fg-2 hover:text-fg">
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-24">
        <p className="eyebrow mb-6">Saved for later</p>
        {wishes.data?.length === 0 && <p className="text-fg-2">Nothing saved.</p>}
        <div className="grid grid-cols-2 gap-6 md:grid-cols-6">
          {wishes.data?.map((p) => (
            <div key={p.id}>
              <Link to={`/p/${p.slug}`}>
                <Cover src={p.image_url} alt={p.title} className="aspect-square w-full" />
                <p className="mt-3 truncate text-[13px]">{p.title}</p>
              </Link>
              <button onClick={() => forget(p.id)} className="mt-1 text-[12px] text-fg-2 hover:text-fg">
                Remove
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-24">
        <p className="eyebrow mb-6">Security</p>
        <PasswordForm />
      </section>
    </main>
  );
}
