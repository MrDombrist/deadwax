import { motion, useScroll, useTransform } from "motion/react";
import { lazy, Suspense, useRef } from "react";
import { Link } from "react-router";
import { EASE, Lines } from "../components/Reveal";
import { Strobe } from "../components/Strobe";
import { fresh } from "../data/demo";

const RecordScene = lazy(() => import("../three/RecordScene"));
const hero = fresh[0];

/**
 * Pinned for 280vh. First part: the disc slides out of the sleeve.
 * Second part: the next section rides over the hero, which sinks back into the dark
 */
export function Hero() {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });
  const textY = useTransform(scrollYProgress, [0, 0.35], ["0%", "-30%"]);
  const textOpacity = useTransform(scrollYProgress, [0.05, 0.3], [1, 0]);
  const sink = useTransform(scrollYProgress, [0.45, 1], [1, 0.9]);
  const dim = useTransform(scrollYProgress, [0.45, 1], [0, 0.7]);

  return (
    <section ref={ref} className="relative h-[280vh]">
      <motion.div style={{ scale: sink }} className="sticky top-0 h-screen overflow-hidden">
        <Strobe seed={11} />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_60%_50%_at_60%_45%,transparent,var(--bg)_85%)]" />

        <div className="absolute inset-0">
          <Suspense fallback={null}>
            <RecordScene record={hero} progress={scrollYProgress} />
          </Suspense>
        </div>

        <motion.div
          style={{ y: textY, opacity: textOpacity }}
          className="pointer-events-none relative mx-auto flex h-full max-w-[1680px] flex-col justify-end px-6 pb-14 md:px-10"
        >
          <p className="eyebrow mb-6">
            <Lines lines={["Records · Turntables · Custom guitars"]} delay={0.4} />
          </p>
          <h1 className="display text-[clamp(56px,9vw,152px)]">
            <Lines lines={["Music,", "made physical"]} delay={0.5} />
          </h1>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 1.2, ease: EASE, delay: 1.1 }}
            className="pointer-events-auto mt-10 flex flex-wrap items-center gap-4"
          >
            <a href="#crate" className="btn">
              Shop records <span aria-hidden>→</span>
            </a>
            <Link to="/builder/electric" className="btn-ghost">
              Build a guitar
            </Link>
            <span className="ml-auto hidden font-mono text-[11px] text-fg-2 md:block">
              Now spinning · {hero.artist} — {hero.title} ({hero.year})
            </span>
          </motion.div>
        </motion.div>

        <motion.div style={{ opacity: dim }} className="pointer-events-none absolute inset-0 bg-black" />
        <motion.p
          style={{ opacity: textOpacity }}
          className="absolute right-6 bottom-1/2 hidden translate-y-1/2 rotate-90 font-mono text-[11px] tracking-[0.2em] text-fg-2 md:right-10 md:block"
        >
          DRAG THE RECORD · SCROLL
        </motion.p>
      </motion.div>
    </section>
  );
}
