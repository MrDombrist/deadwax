import { Link } from "react-router";

const COLS = [
  { t: "Shop", l: [["Records", "/records?kind=record"], ["Turntables", "/records?kind=turntable"], ["Guitars", "/records?kind=guitar"]] },
  { t: "Custom Shop", l: [["Turntable builder", "/builder/turntable"], ["Guitar builder", "/builder/electric"], ["Saved builds", "/account"]] },
  { t: "The Groove", l: [["Grading guide", "/journal/how-we-grade"], ["Belt or direct", "/journal/belt-or-direct-drive"], ["All stories", "/journal"]] },
];

/** the page slides up and uncovers the footer that was waiting underneath */
export function Footer() {
  return (
    <div className="relative h-[100svh] md:h-[86vh]" style={{ clipPath: "polygon(0 0, 100% 0, 100% 100%, 0 100%)" }}>
      <footer className="fixed bottom-0 flex h-[100svh] w-full flex-col justify-between bg-inverse-bg px-6 pt-24 pb-6 text-inverse-fg md:h-[86vh] md:px-10">
        <div className="mx-auto grid w-full max-w-[1680px] gap-12 md:grid-cols-[1.4fr_repeat(3,1fr)_1.6fr]">
          <p className="max-w-xs text-sm leading-relaxed opacity-60">
            Records, turntables and guitars for people who still own their music
          </p>
          {COLS.map((c) => (
            <div key={c.t}>
              <p className="mb-4 text-[11px] tracking-[0.18em] uppercase opacity-50">{c.t}</p>
              <ul className="space-y-2 text-sm">
                {c.l.map(([x, to]) => (
                  <li key={x}>
                    <Link to={to} className="opacity-80 transition-opacity hover:opacity-100">
                      {x}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <form className="md:justify-self-end" onSubmit={(e) => e.preventDefault()}>
            <p className="mb-4 text-[11px] tracking-[0.18em] uppercase opacity-50">The Groove, monthly</p>
            <div className="flex border-b border-current/30">
              <input
                type="email"
                placeholder="Email address"
                className="w-full bg-transparent py-3 text-sm outline-none placeholder:text-current/40"
              />
              <button className="text-sm">Subscribe →</button>
            </div>
          </form>
        </div>
        <div>
          <p className="text-[25vw] leading-[0.78] font-light tracking-[-0.06em] select-none">deadwax</p>
          <div className="mt-6 flex justify-between font-mono text-[11px] opacity-50">
            <span>© 2026 Deadwax</span>
            <span>Covers via Cover Art Archive · Models CC-BY on Sketchfab</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
