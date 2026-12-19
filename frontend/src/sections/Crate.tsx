import { motion, useMotionValue, useScroll, useSpring } from "motion/react";
import { useEffect, useRef, type CSSProperties, type MouseEvent, type PointerEvent, type RefObject } from "react";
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

/**
 * The page scrolls as usual. Only while the cursor is over the shelf the wheel moves
 * the records sideways, and when the shelf hits its end the wheel goes back to the page
 */
function useShelfScroll(track: RefObject<HTMLDivElement | null>) {
  const moved = useRef(false);

  useEffect(() => {
    const el = track.current;
    if (!el) return;
    let target = el.scrollLeft;
    let raf = 0;

    const animate = () => {
      const d = target - el.scrollLeft;
      if (Math.abs(d) < 0.5) {
        el.scrollLeft = target;
        raf = 0;
        return;
      }
      el.scrollLeft += d * 0.14;
      raf = requestAnimationFrame(animate);
    };
    const go = (x: number) => {
      target = Math.min(Math.max(x, 0), el.scrollWidth - el.clientWidth);
      if (!raf) raf = requestAnimationFrame(animate);
    };

    const onWheel = (e: WheelEvent) => {
      // trackpad swipe left and right is handled by the browser itself
      if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) {
        target = el.scrollLeft;
        return;
      }
      const max = el.scrollWidth - el.clientWidth;
      if (!raf) target = el.scrollLeft;
      const atEnd = (e.deltaY > 0 && target >= max - 1) || (e.deltaY < 0 && target <= 1);
      if (atEnd) return; // let the page (and lenis) take this wheel event
      e.preventDefault();
      e.stopPropagation();
      go(target + e.deltaY * 1.2);
    };

    // drag with the mouse, like flipping through a real crate
    let startX = 0;
    let startScroll = 0;
    let dragging = false;
    const onDown = (e: globalThis.PointerEvent) => {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      dragging = true;
      moved.current = false;
      startX = e.clientX;
      startScroll = el.scrollLeft;
    };
    const onMove = (e: globalThis.PointerEvent) => {
      if (!dragging) return;
      const dx = e.clientX - startX;
      if (Math.abs(dx) > 5) moved.current = true;
      if (moved.current) go(startScroll - dx);
    };
    const onUp = () => {
      dragging = false;
    };

    el.addEventListener("wheel", onWheel, { passive: false });
    el.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    return () => {
      cancelAnimationFrame(raf);
      el.removeEventListener("wheel", onWheel);
      el.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
  }, [track]);

  // after a drag the mouse up must not open the record under the cursor
  const onClickCapture = (e: MouseEvent) => {
    if (moved.current) {
      e.preventDefault();
      e.stopPropagation();
      moved.current = false;
    }
  };
  const step = (dir: 1 | -1) => {
    const el = track.current;
    if (el) el.scrollBy({ left: dir * el.clientWidth * 0.7, behavior: "smooth" });
  };
  return { onClickCapture, step };
}

export function Crate() {
  const track = useRef<HTMLDivElement>(null);
  const { onClickCapture, step } = useShelfScroll(track);
  const { scrollXProgress } = useScroll({ container: track });

  return (
    <section
      id="crate"
      className="relative z-10 -mt-[100vh] flex min-h-screen flex-col justify-center bg-bg py-24 shadow-[0_-40px_80px_var(--shadow)]"
    >
      <div className="mx-auto mb-12 flex w-full max-w-[1680px] items-end justify-between px-6 md:px-10">
        <div>
          <p className="eyebrow mb-4">New arrivals · graded by hand</p>
          <h2 className="display text-[clamp(40px,5.5vw,88px)]">
            <Lines lines={["Fresh in the crate"]} />
          </h2>
        </div>
        <div className="hidden items-center gap-6 md:flex">
          <div className="w-48">
            <div className="h-px bg-line">
              <motion.div style={{ scaleX: scrollXProgress }} className="h-px origin-left bg-fg" />
            </div>
            <p className="mt-3 font-mono text-[11px] text-fg-2">SCROLL OVER THE SHELF</p>
          </div>
          {([-1, 1] as const).map((d) => (
            <button
              key={d}
              aria-label={d < 0 ? "Previous records" : "Next records"}
              onClick={() => step(d)}
              className="grid size-11 place-items-center rounded-full border border-line transition-colors hover:border-fg"
            >
              {d < 0 ? "←" : "→"}
            </button>
          ))}
        </div>
      </div>
      <div
        ref={track}
        onClickCapture={onClickCapture}
        className="no-scrollbar flex cursor-grab gap-10 overflow-x-auto px-6 pt-[8vh] pb-4 select-none active:cursor-grabbing md:gap-14 md:px-10"
      >
        {fresh.map((r) => (
          <RecordCard key={r.mbid} r={r} />
        ))}
        <a href="#" className="flex w-[300px] shrink-0 items-center justify-center border border-line text-sm transition-colors hover:border-fg">
          All 2 400 records →
        </a>
      </div>
    </section>
  );
}
