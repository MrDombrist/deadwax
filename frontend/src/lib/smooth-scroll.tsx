import Lenis from "lenis";
import { useEffect, type ReactNode } from "react";

/** the running instance, pages use it to jump to the top on navigation */
export let lenis: Lenis | null = null;

/** Inertial scroll for the whole page. Motion's useScroll reads window scroll, so they work together */
export function SmoothScroll({ children }: { children: ReactNode }) {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const instance = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9 });
    lenis = instance;
    let raf = 0;
    const loop = (t: number) => {
      instance.raf(t);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => {
      cancelAnimationFrame(raf);
      instance.destroy();
      lenis = null;
    };
  }, []);
  return <>{children}</>;
}
