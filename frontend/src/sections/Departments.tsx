import { Link } from "react-router";
import { FadeUp, Lines, Unfold } from "../components/Reveal";
import { coverUrl, fresh, renders } from "../data/demo";

const TILES = [
  { t: "Turntables", d: "Belt and direct drive, built to order", img: renders.turntable, to: "/builder/turntable" },
  { t: "Acoustic guitars", d: "Dreadnought and concert bodies, solid tops", img: renders.acoustic, to: "/builder/acoustic" },
];

const POSTS = [
  { k: "Interview", t: "Donuts at 20: why 31 tracks still feel unfinished on purpose", r: fresh[3] },
  { k: "Guide", t: "Belt or direct drive: what actually changes in your room", r: fresh[9] },
  { k: "Grading", t: "NM, VG+, VG: how we grade every record, step by step", r: fresh[8] },
];

export function Departments() {
  return (
    <section className="relative z-10 bg-bg py-[18vh]">
      <div className="mx-auto max-w-[1680px] px-6 md:px-10">
        <div className="grid gap-6 md:grid-cols-2">
          {TILES.map((x) => (
            <Link key={x.t} to={x.to} className="group block">
              <Unfold src={x.img} alt={x.t} className="aspect-[4/5] bg-bg-2">
                <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-transparent" />
                <div className="absolute inset-x-0 bottom-0 p-8 text-[#f2f0ec]">
                  <p className="text-[clamp(28px,3vw,44px)] font-light tracking-[-0.02em]">{x.t}</p>
                  <p className="mt-2 text-sm opacity-70">{x.d}</p>
                  <p className="link mt-6 !text-[#e2c48f]">
                    Explore <span className="inline-block transition-transform duration-500 group-hover:translate-x-1">→</span>
                  </p>
                </div>
              </Unfold>
            </Link>
          ))}
        </div>

        <div className="mt-[18vh] mb-14 flex items-end justify-between">
          <div>
            <p className="eyebrow mb-4">Journal</p>
            <h2 className="display text-[clamp(40px,5.5vw,88px)]">
              <Lines lines={["The Groove"]} />
            </h2>
          </div>
          <a href="#" className="link">
            All stories →
          </a>
        </div>
        <div className="grid gap-10 md:grid-cols-3">
          {POSTS.map((p, i) => (
            <FadeUp key={p.t} delay={i * 0.1}>
              <a href="#" className="group block">
                <div className="aspect-[4/3] overflow-hidden bg-bg-2">
                  <img
                    src={coverUrl(p.r.mbid)}
                    alt=""
                    loading="lazy"
                    className="h-full w-full object-cover grayscale transition-[transform,filter] duration-[1200ms] ease-out-expo group-hover:scale-105 group-hover:grayscale-0"
                  />
                </div>
                <p className="eyebrow mt-6">{p.k}</p>
                <p className="mt-3 text-xl leading-snug font-light tracking-[-0.01em]">{p.t}</p>
              </a>
            </FadeUp>
          ))}
        </div>
      </div>
    </section>
  );
}
