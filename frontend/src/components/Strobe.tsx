import { useMemo, type CSSProperties } from "react";

type Kind = "bar" | "disc" | "ring" | "beam";

// seeded random, so shapes stay in the same places between renders
function rng(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Light shapes that flash and fade behind the hardware, like a stage strobe through haze.
 * Pure css animation, the gpu does all the work, and it stops for "reduce motion" users
 */
export function Strobe({ seed = 7, count = 16, className = "" }: { seed?: number; count?: number; className?: string }) {
  const shapes = useMemo(() => {
    const r = rng(seed);
    const kinds: Kind[] = ["bar", "disc", "ring", "beam", "bar", "disc"];
    return Array.from({ length: count }, () => ({
      kind: kinds[Math.floor(r() * kinds.length)],
      left: r() * 100,
      top: r() * 100,
      size: 8 + r() * 26,
      rot: Math.round(r() * 8) * 22.5,
      dur: 5 + r() * 7,
      delay: -r() * 12,
      warm: r() > 0.55,
    }));
  }, [seed, count]);

  return (
    <div aria-hidden className={`strobe pointer-events-none absolute inset-0 overflow-hidden ${className}`}>
      {shapes.map((s, i) => (
        <span
          key={i}
          className={`strobe-shape strobe-${s.kind} ${s.warm ? "strobe-warm" : ""}`}
          style={
            {
              left: `${s.left}%`,
              top: `${s.top}%`,
              "--s": `${s.size}vmax`,
              "--t": `translate(-50%, -50%) rotate(${s.rot}deg)`,
              animationDuration: `${s.dur}s`,
              animationDelay: `${s.delay}s`,
            } as CSSProperties
          }
        />
      ))}
    </div>
  );
}
