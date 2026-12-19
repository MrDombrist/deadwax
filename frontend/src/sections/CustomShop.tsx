import { useScroll } from "motion/react";
import { lazy, Suspense, useRef } from "react";
import { Link } from "react-router";
import { FadeUp, Lines } from "../components/Reveal";
import { Strobe } from "../components/Strobe";

const GuitarScene = lazy(() => import("../three/GuitarScene"));
const MODEL = "/models/electric-singlecut.glb";

// option codes are the real ones from the builder catalog, every chip opens the builder with it picked
const STEPS = [
  { n: "01", g: "body", t: "Body shape", d: "Single-cut for sustain, offset for comfort, double-cut for the top frets", o: [["singlecut", "Single-cut"], ["offset", "Offset"], ["doublecut", "Double-cut"]] },
  { n: "02", g: "wood", t: "Wood", d: "Solid wood under a thin satin finish, or laminate under gloss paint when budget matters", o: [["solid", "Solid wood"], ["laminate", "Laminate"]] },
  { n: "03", g: "pickups", t: "Pickups", d: "Humbuckers for warm and thick, single coils for glassy and bright. The builder knows which routes fit", o: [["hh", "Humbuckers"], ["p90", "P-90"], ["sss", "Single coils"]] },
  { n: "04", g: "bridge", t: "Bridge", d: "Fixed bridge keeps tuning stable, a tremolo bends the notes", o: [["fixed", "Fixed"], ["tremolo", "Tremolo"]] },
];

export function CustomShop() {
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end end"] });

  return (
    <section id="custom" ref={ref} className="relative bg-bg-2">
      <div className="mx-auto grid max-w-[1680px] md:grid-cols-2">
        <div className="relative h-[80vh] md:sticky md:top-0 md:h-screen">
          <Strobe seed={3} count={12} className="[mask-image:linear-gradient(to_right,#000_60%,transparent)]" />
          <div className="absolute inset-0">
            <Suspense fallback={null}>
              <GuitarScene url={MODEL} progress={scrollYProgress} />
            </Suspense>
          </div>
          <p className="pointer-events-none absolute bottom-8 left-1/2 -translate-x-1/2 font-mono text-[11px] tracking-[0.2em] text-fg-2">
            DRAG TO TURN
          </p>
        </div>

        <div className="px-6 md:px-14">
          <div className="flex min-h-screen flex-col justify-center">
            <p className="eyebrow mb-6">Custom Shop</p>
            <h2 className="display text-[clamp(44px,5.6vw,96px)]">
              <Lines lines={["Build the guitar", "you already hear"]} />
            </h2>
            <FadeUp delay={0.2}>
              <p className="mt-8 max-w-md leading-relaxed text-fg-2">
                Choose the body, wood, pickups and bridge. The model changes as you go, the price is counted on our
                server, and the build is saved under a link you can share
              </p>
              <Link to="/builder/electric" className="btn mt-10">
                Open the builder <span aria-hidden>→</span>
              </Link>
            </FadeUp>
          </div>

          {STEPS.map((s) => (
            <div key={s.n} className="flex min-h-[75vh] flex-col justify-center border-t border-line py-16">
              <FadeUp>
                <p className="font-mono text-[11px] text-brass">{s.n}</p>
                <h3 className="mt-4 text-[clamp(28px,3vw,44px)] font-light tracking-[-0.02em]">{s.t}</h3>
                <p className="mt-4 max-w-md leading-relaxed text-fg-2">{s.d}</p>
                <div className="mt-8 flex flex-wrap gap-2">
                  {s.o.map(([code, label], i) => (
                    <Link
                      key={code}
                      to={`/builder/electric?${s.g}=${code}`}
                      className={`border px-4 py-2 text-[13px] transition-colors hover:border-fg hover:text-fg ${
                        i === 0 ? "border-fg" : "border-line text-fg-2"
                      }`}
                    >
                      {label}
                    </Link>
                  ))}
                </div>
              </FadeUp>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
