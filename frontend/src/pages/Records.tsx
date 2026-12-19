import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Cover, Notice, errorText } from "../components/Panels";
import { Lines } from "../components/Reveal";
import { euro } from "../lib/api";
import type { Grade, Page, ProductCard } from "../lib/types";
import { useApi } from "../lib/useApi";

const SORTS = [
  ["newest", "Newest"],
  ["price_asc", "Price, low first"],
  ["price_desc", "Price, high first"],
  ["year", "Release year"],
  ["title", "Title"],
] as const;
const GRADES: Grade[] = ["M", "NM", "VG+", "VG"];
const KINDS = [
  ["record", "Records"],
  ["turntable", "Turntables"],
  ["guitar", "Guitars"],
  ["", "Everything"],
] as const;

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={`border px-3.5 py-1.5 text-[12px] transition-colors ${on ? "border-fg bg-fg text-bg" : "border-line hover:border-fg"}`}
    >
      {children}
    </button>
  );
}

export function ProductTile({ p }: { p: ProductCard }) {
  return (
    <Link to={`/p/${p.slug}`} className="group block">
      <div className="relative overflow-hidden">
        <Cover src={p.image_url} alt={p.title} className="aspect-square w-full transition-transform duration-700 ease-out-expo group-hover:scale-[1.04]" />
        {!p.in_stock && <span className="absolute top-3 left-3 bg-bg px-2 py-1 font-mono text-[10px]">SOLD OUT</span>}
      </div>
      <div className="mt-4 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-[15px]">{p.title}</p>
          <p className="truncate text-[13px] text-fg-2">
            {p.artist ?? p.subtitle}
            {p.year ? ` · ${p.year}` : ""}
          </p>
        </div>
        <p className="text-[15px]">{euro(p.price_cents)}</p>
      </div>
      {p.grade && <p className="mt-2 font-mono text-[11px] text-fg-2">MEDIA {p.grade}</p>}
    </Link>
  );
}

export default function Records() {
  const [params, setParams] = useSearchParams();
  const kind = params.get("kind") ?? "record";
  const genre = params.get("genre") ?? "";
  const artist = params.get("artist") ?? "";
  const sort = params.get("sort") ?? "newest";
  const grade = params.get("min_grade") ?? "";
  const inStock = params.get("in_stock") === "true";
  const [size, setSize] = useState(24);

  const set = (k: string, v: string) => {
    const next = new URLSearchParams(params);
    if (v) next.set(k, v);
    else next.delete(k);
    setParams(next, { replace: true });
    setSize(24);
  };

  const genres = useApi<{ slug: string; name: string; products: number }[]>("/genres");
  const list = useApi<Page<ProductCard>>("/products", {
    kind: kind === "all" ? undefined : kind,
    genre,
    artist,
    sort,
    min_grade: grade,
    in_stock: inStock || undefined,
    size,
  });

  return (
    <main className="mx-auto max-w-[1680px] px-6 pt-32 pb-40 md:px-10">
      <p className="eyebrow mb-4">The shop floor</p>
      <h1 className="display text-[clamp(48px,8vw,140px)]">
        <Lines lines={[kind === "record" ? "Every record" : "Every piece", "we have in the crates"]} />
      </h1>

      <div className="mt-14 grid gap-5 border-y border-line py-6">
        <div className="flex flex-wrap gap-2">
          {KINDS.map(([k, t]) => (
            <Chip key={t} on={kind === (k || "all")} onClick={() => set("kind", k || "all")}>
              {t}
            </Chip>
          ))}
        </div>
        {(kind === "record" || kind === "all") && (
          <div className="flex flex-wrap gap-2">
            <Chip on={!genre} onClick={() => set("genre", "")}>
              All genres
            </Chip>
            {genres.data
              ?.filter((g) => g.products > 0)
              .map((g) => (
                <Chip key={g.slug} on={genre === g.slug} onClick={() => set("genre", g.slug)}>
                  {g.name} <span className="font-mono opacity-50">{g.products}</span>
                </Chip>
              ))}
          </div>
        )}
        <div className="flex flex-wrap items-center gap-x-8 gap-y-3 text-[13px]">
          <label className="flex items-center gap-2">
            <span className="text-fg-2">Sort</span>
            <select value={sort} onChange={(e) => set("sort", e.target.value)} className="bg-transparent outline-none">
              {SORTS.map(([v, t]) => (
                <option key={v} value={v} className="bg-bg">
                  {t}
                </option>
              ))}
            </select>
          </label>
          {kind === "record" && (
            <label className="flex items-center gap-2">
              <span className="text-fg-2">Media grade</span>
              <select value={grade} onChange={(e) => set("min_grade", e.target.value)} className="bg-transparent outline-none">
                <option value="" className="bg-bg">
                  Any
                </option>
                {GRADES.map((g) => (
                  <option key={g} value={g} className="bg-bg">
                    {g} or better
                  </option>
                ))}
              </select>
            </label>
          )}
          <label className="flex cursor-pointer items-center gap-2">
            <input type="checkbox" checked={inStock} onChange={(e) => set("in_stock", e.target.checked ? "true" : "")} className="accent-current" />
            In stock only
          </label>
          {artist && (
            <button onClick={() => set("artist", "")} className="text-brass">
              Artist: {artist} ✕
            </button>
          )}
          {list.data && <span className="ml-auto font-mono text-[11px] text-fg-2">{list.data.total} ITEMS</span>}
        </div>
      </div>

      {list.error ? (
        <div className="mt-12 max-w-lg">
          <Notice>{errorText(list.error)}</Notice>
        </div>
      ) : null}

      <div className="mt-12 grid grid-cols-2 gap-x-6 gap-y-14 md:grid-cols-3 xl:grid-cols-4">
        {list.data?.items.map((p) => <ProductTile key={p.id} p={p} />)}
        {!list.data &&
          !list.error &&
          Array.from({ length: 8 }, (_, i) => <div key={i} className="aspect-square animate-pulse bg-bg-2" />)}
      </div>
      {list.data && list.data.items.length === 0 && <p className="mt-6 text-fg-2">Nothing here with these filters.</p>}
      {list.data && list.data.total > list.data.items.length && (
        <div className="mt-16 text-center">
          <button disabled={list.loading} onClick={() => setSize((s) => Math.min(s + 24, 100))} className="btn-ghost">
            {list.loading ? "Loading…" : "Show more"}
          </button>
        </div>
      )}
    </main>
  );
}
