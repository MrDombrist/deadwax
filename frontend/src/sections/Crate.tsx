import { motion, useMotionValue, useScroll, useSpring, useTransform } from "motion/react";
import { useLayoutEffect, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { Lines } from "../components/Reveal";
import { coverUrl, fresh, type DemoRecord } from "../data/demo";

function RecordCard({ r }: { r: DemoRecord }) {
  const rx = useMotionValue(0);
  const ry = useMotionValue(0);
  const sx = useSpring(rx, { stiffness: 160, damping: 18 });
  const sy = useSpring(ry, { stiffness: 160, damping: 18 });

  const onMove = (e: PointerEvent<HTMLAnchorElement>) => {
    const b = e.currentTarget.getBoundingClientRect();
    ry.set(((e.clientX - b.left) / b.width - 0.5) * 14);
    rx.set(-((e.clientY - b.top) / b.height - 0.5) * 10);
  };

  return (
    <motion.a
      href="#"
      onPointerMove={onMove}
      onPointerLeave={() => {
        rx.set(0);
        ry.set(0);
      }}
      style={{ rotateX: sx, rotateY: sy, transformPerspective: 1000 }}
      className="group block w-[72vw] shrink-0 sm:w-[340px] md:w-[380px]"
    >
      <div className="relative aspect-square">
        {/* the disc lives inside the sleeve and comes up on hover */}
        <div
          className="vinyl-css absolute inset-[3%] rounded-full transition-transform duration-[900ms] ease-out-expo group-hover:-translate-y-[30%] group-hover:rotate-[160deg]"
          style={{ "--lbl": r.label } as CSSProperties}
        />
        <div className="sleeve relative z-10 h-full w-full">
          <img src={coverUrl(r.mbid)} alt={`${r.artist} — ${r.title}`} className="h-full w-full object-cover" loading="lazy" draggable={false} />
        </div>
      </div>
      <div className="mt-6 flex items-start justify-between gap-4">
        <div>
          <p className="text-[15px] leading-snug">{r.title}</p>
          <p className="text-[13px] text-fg-2">
            {r.artist} · {r.year}
          </p>
        </div>
        <p className="text-[15px]">€{r.price}</p>
      </div>
      <p className="mt-3 font-mono text-[11px] text-fg-2">
        {r.format} · MEDIA {r.grade}
      </p>
    </motion.a>
  );
}

/** vertical scroll moves the shelf sideways while the section is pinned */
export function Crate() {
  const section = useRef<HTMLElement>(null);
  const track = useRef<HTMLDivElement>(null);
  const [dist, setDist] = useState(0);

  useLayoutEffect(() => {
    const measure = () => setDist(Math.max(0, (track.current?.scrollWidth ?? 0) - window.innerWidth));
    measure();
    const ro = new ResizeObserver(measure);
    if (track.current) ro.observe(track.current);
    window.addEventListener("resize", measure);
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, []);

  const { scrollYProgress } = useScroll({ target: section, offset: ["start start", "end end"] });
  const x = useTransform(scrollYProgress, (p) => -p * dist);

  return (
    <section
      id="crate"
      ref={section}
      style={{ height: `calc(100vh + ${dist}px)` }}
      className="relative z-10 -mt-[100vh] bg-bg shadow-[0_-40px_80px_var(--shadow)]"
    >
      <div className="sticky top-0 flex h-screen flex-col justify-center overflow-hidden">
        <div className="mx-auto mb-16 flex w-full max-w-[1680px] items-end justify-between px-6 md:px-10">
          <div>
            <p className="eyebrow mb-4">New arrivals · graded by hand</p>
            <h2 className="display text-[clamp(40px,5.5vw,88px)]">
              <Lines lines={["Fresh in the crate"]} />
            </h2>
          </div>
          <div className="hidden w-56 md:block">
            <div className="mb-3 flex justify-between font-mono text-[11px] text-fg-2">
              <span>01</span>
              <span>{String(fresh.length).padStart(2, "0")}</span>
            </div>
            <div className="h-px bg-line">
              <motion.div style={{ scaleX: scrollYProgress }} className="h-px origin-left bg-fg" />
            </div>
          </div>
        </div>
        <motion.div ref={track} style={{ x }} className="flex w-max gap-10 px-6 pt-[8vh] md:gap-14 md:px-10">
          {fresh.map((r) => (
            <RecordCard key={r.mbid} r={r} />
          ))}
          <a href="#" className="flex w-[300px] shrink-0 items-center justify-center border border-line text-sm transition-colors hover:border-fg">
            All 2 400 records →
          </a>
        </motion.div>
      </div>
    </section>
  );
}
