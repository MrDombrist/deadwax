import { Link } from "react-router";
import { Lines, Unfold } from "../components/Reveal";
import { renders } from "../data/demo";
import { POSTS } from "../data/journal";
import { PostCard } from "../pages/Journal";

const TILES = [
  { t: "Turntables", d: "Belt and direct drive, built to order", img: renders.turntable, to: "/builder/turntable" },
  { t: "Acoustic guitars", d: "Dreadnought and concert bodies, solid tops", img: renders.acoustic, to: "/builder/acoustic" },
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
          <Link to="/journal" className="link">
            All stories →
          </Link>
        </div>
        <div className="grid gap-10 md:grid-cols-3">
          {POSTS.map((p, i) => (
            <PostCard key={p.slug} p={p} delay={i * 0.1} />
          ))}
        </div>
      </div>
    </section>
  );
}
