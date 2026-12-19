import { useGLTF, useProgress } from "@react-three/drei";
import { AnimatePresence, motion } from "motion/react";
import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { Notice, errorText } from "../components/Panels";
import { api } from "../lib/api";
import { requireUser } from "../lib/store";
import type { Build } from "../lib/types";
import { EASE } from "../components/Reveal";
import { Strobe } from "../components/Strobe";
import {
  MODELS,
  blockedBy,
  choose,
  euro,
  getModel,
  pick,
  quote,
  readUrl,
  viewerState,
  writeUrl,
  type Group,
  type Selections,
} from "../lib/builder";
import { modelUrl } from "../three/BuilderScene";

const BuilderScene = lazy(() => import("../three/BuilderScene"));

function Loading() {
  const { active, progress } = useProgress();
  return (
    <AnimatePresence>
      {active && (
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="pointer-events-none absolute inset-x-0 top-1/2 text-center font-mono text-[11px] tracking-[0.2em] text-fg-2"
        >
          LOADING MODEL {Math.round(progress)}%
        </motion.p>
      )}
    </AnimatePresence>
  );
}

function GroupPicker({
  group,
  sel,
  onPick,
  blocked,
}: {
  group: Group;
  sel: Selections;
  onPick: (option: string) => void;
  blocked: (option: string) => string | null;
}) {
  const current = group.options.find((o) => o.code === sel[group.code]);
  const swatches = group.options.every((o) => "color" in o.viewer || "metal" in o.viewer);

  return (
    <div className="border-t border-line py-7">
      <div className="mb-4 flex items-baseline justify-between">
        <p className="eyebrow">{group.name}</p>
        <p className="text-[13px]">{current?.name}</p>
      </div>

      {swatches ? (
        <div className="flex flex-wrap gap-3">
          {group.options.map((o) => {
            const why = blocked(o.code);
            const color = o.viewer.color ?? o.viewer.metal;
            const active = o.code === sel[group.code];
            return (
              <button
                key={o.code}
                title={why ?? `${o.name}${o.price_delta_cents ? ` · +${euro(o.price_delta_cents)}` : ""}`}
                aria-label={o.name}
                aria-pressed={active}
                disabled={!!why}
                onClick={() => onPick(o.code)}
                className={`relative size-10 rounded-full ring-offset-2 ring-offset-bg transition-all duration-300 ${
                  active ? "ring-1 ring-fg" : "hover:scale-110"
                } ${why ? "cursor-not-allowed opacity-25" : ""}`}
                style={{
                  background:
                    color ??
                    "conic-gradient(from 200deg, #2a0d06, #8f2a10, #d58a2a, #f0c86a, #d58a2a, #8f2a10, #2a0d06)",
                }}
              />
            );
          })}
        </div>
      ) : (
        <div className="grid gap-2">
          {group.options.map((o) => {
            const why = blocked(o.code);
            const active = o.code === sel[group.code];
            return (
              <button
                key={o.code}
                disabled={!!why}
                onClick={() => onPick(o.code)}
                className={`group flex items-start justify-between gap-4 border px-4 py-3.5 text-left transition-colors duration-300 ${
                  active ? "border-fg" : "border-line hover:border-fg-2"
                } ${why ? "cursor-not-allowed opacity-40" : ""}`}
              >
                <span>
                  <span className="block text-[14px]">{o.name}</span>
                  <span className="mt-0.5 block text-[12px] leading-snug text-fg-2">{why ?? o.description}</span>
                </span>
                <span className="shrink-0 font-mono text-[11px] text-fg-2">
                  {o.price_delta_cents > 0 ? `+${euro(o.price_delta_cents)}` : o.price_delta_cents < 0 ? `−${euro(-o.price_delta_cents)}` : "incl."}
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function Builder() {
  const { kind } = useParams();
  const model = getModel(kind);
  const [sel, setSel] = useState<Selections>(() => readUrl(model));
  const [notes, setNotes] = useState<string[]>([]);
  const [copied, setCopied] = useState(false);
  const [reserving, setReserving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  // another tab of the builder, start from its own defaults or its link
  useEffect(() => {
    setSel(readUrl(model));
    setNotes([]);
  }, [model]);
  useEffect(() => writeUrl(sel), [sel]);

  // load the other bodies of this instrument in the background, switching is instant then
  useEffect(() => {
    const slots = model.groups.flatMap((g) => g.options.map((o) => o.viewer.model)).filter(Boolean) as string[];
    slots.forEach((s) => useGLTF.preload(modelUrl(s)));
  }, [model]);

  const viewer = useMemo(() => viewerState(model, sel), [model, sel]);
  const { cents, days } = quote(model, sel);
  const summary = pick(model, sel);

  const onPick = (group: string, option: string) => {
    const r = choose(model, sel, group, option);
    setSel(r.sel);
    setNotes(r.notes);
  };

  // the server prices the build again from option codes and keeps it under a share code
  const reserve = () =>
    requireUser(async () => {
      setReserving(true);
      setError(null);
      try {
        const b = await api<Build>("/configurator/builds", { method: "POST", body: { model: model.code, selections: sel } });
        navigate(`/checkout?build=${b.share_code}`);
      } catch (e) {
        setError(errorText(e));
        setReserving(false);
      }
    });

  const copy = async () => {
    await navigator.clipboard.writeText(window.location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="grid h-[100svh] pt-16 lg:grid-cols-[1fr_460px]">
      {/* viewer */}
      <section className="relative h-[55svh] overflow-hidden bg-bg-2 lg:h-auto">
        <Strobe seed={5} count={10} />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_55%_60%_at_50%_50%,transparent,var(--bg-2)_90%)]" />
        <div className="absolute inset-0">
          <Suspense fallback={null}>
            <BuilderScene slot={viewer.model ?? "electric-singlecut"} viewer={viewer} />
          </Suspense>
        </div>
        <Loading />

        <nav className="absolute top-6 left-6 flex gap-1 md:left-10">
          {MODELS.map((m) => (
            <Link
              key={m.code}
              to={`/builder/${m.code}`}
              className={`px-3 py-1.5 text-[13px] transition-colors ${
                m.code === model.code ? "bg-inverse-bg text-inverse-fg" : "text-fg-2 hover:text-fg"
              }`}
            >
              {m.name}
            </Link>
          ))}
        </nav>

        <div className="pointer-events-none absolute bottom-6 left-6 md:left-10">
          <p className="eyebrow">Custom Shop · {model.name}</p>
          <AnimatePresence mode="wait">
            <motion.p
              key={summary[0].option.code}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              transition={{ duration: 0.6, ease: EASE }}
              className="display mt-2 text-[clamp(32px,4vw,64px)]"
            >
              {summary[0].option.name}
            </motion.p>
          </AnimatePresence>
          <p className="mt-2 font-mono text-[11px] tracking-[0.2em] text-fg-2">DRAG TO TURN · SCROLL TO ZOOM</p>
        </div>
      </section>

      {/* options */}
      <aside className="flex min-h-0 flex-col border-l border-line bg-bg">
        <div data-lenis-prevent className="min-h-0 flex-1 overflow-y-auto px-6 pt-8 md:px-8">
          <h1 className="display text-[40px]">{model.name}</h1>
          <p className="mt-2 text-sm text-fg-2">{model.description}</p>

          <AnimatePresence>
            {notes.length > 0 && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="overflow-hidden"
              >
                <div className="mt-6 border-l-2 border-brass bg-bg-2 px-4 py-3 text-[13px] leading-relaxed">
                  {notes.map((n) => (
                    <p key={n}>{n}</p>
                  ))}
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div className="mt-6">
            {model.groups.map((g) => (
              <GroupPicker
                key={g.code}
                group={g}
                sel={sel}
                onPick={(o) => onPick(g.code, o)}
                blocked={(o) => blockedBy(model, sel, g.code, o)?.message ?? null}
              />
            ))}
          </div>
        </div>

        <div className="border-t border-line px-6 py-5 md:px-8">
          <div className="flex items-end justify-between">
            <div>
              <p className="eyebrow">Your build</p>
              <motion.p key={cents} initial={{ opacity: 0.3 }} animate={{ opacity: 1 }} className="mt-1 text-[32px] font-light tracking-[-0.02em]">
                {euro(cents)}
              </motion.p>
            </div>
            <p className="pb-2 text-right text-[13px] text-fg-2">
              Ready in {Math.ceil(days / 7)} weeks
              <br />
              <span className="font-mono text-[11px]">checked again by the server</span>
            </p>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-2">
            <button onClick={copy} className="btn-ghost justify-center">
              {copied ? "Link copied" : "Copy build link"}
            </button>
            <button disabled={reserving} onClick={reserve} className="btn justify-center">
              {reserving ? "Saving…" : "Reserve build →"}
            </button>
          </div>
          {error && (
            <div className="mt-3">
              <Notice>{error}</Notice>
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
