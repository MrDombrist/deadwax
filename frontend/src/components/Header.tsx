import { motion, useMotionValueEvent, useScroll } from "motion/react";
import { useState } from "react";
import { Link } from "react-router";
import { openPanel, useStore } from "../lib/store";
import { useTheme } from "../lib/theme";
import { EASE } from "./Reveal";

const NAV = [
  { t: "Records", to: "/records" },
  { t: "Turntables", to: "/builder/turntable" },
  { t: "Guitars", to: "/builder/electric" },
  { t: "Custom Shop", to: "/builder/electric" },
  { t: "Journal", to: "/journal" },
];

export function Header() {
  const { scrollY } = useScroll();
  const [hidden, setHidden] = useState(false);
  const [solid, setSolid] = useState(false);
  const { theme, toggle } = useTheme();
  const user = useStore((s) => s.user);
  const count = useStore((s) => s.cart?.count ?? 0);

  // hide while reading down, come back on the first move up
  useMotionValueEvent(scrollY, "change", (y) => {
    const prev = scrollY.getPrevious() ?? 0;
    setHidden(y > prev && y > 200);
    setSolid(y > 40);
  });

  return (
    <motion.header
      initial={{ y: "-100%" }}
      animate={{ y: hidden ? "-100%" : "0%" }}
      transition={{ duration: 0.7, ease: EASE }}
      className={`fixed inset-x-0 top-0 z-50 transition-[background-color,border-color] duration-500 ${
        solid ? "border-b border-line bg-bg/70 backdrop-blur-xl" : "border-b border-transparent"
      }`}
    >
      <div className="mx-auto flex h-16 max-w-[1680px] items-center justify-between px-6 md:px-10">
        <Link to="/" className="text-[17px] font-medium tracking-[-0.03em]">
          deadwax
        </Link>
        <nav className="hidden gap-9 text-[13px] text-fg-2 lg:flex">
          {NAV.map((n) => (
            <Link key={n.t} to={n.to} className="group relative transition-colors hover:text-fg">
              {n.t}
              <span className="absolute -bottom-1 left-0 h-px w-full origin-right scale-x-0 bg-fg transition-transform duration-500 ease-out-expo group-hover:origin-left group-hover:scale-x-100" />
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-4 text-[13px] md:gap-6">
          <button onClick={() => openPanel("search")} className="text-fg-2 transition-colors hover:text-fg">
            Search
          </button>
          <button
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
            onClick={(e) => toggle({ x: e.clientX, y: e.clientY })}
            className="grid size-8 place-items-center rounded-full border border-line transition-colors hover:border-fg"
          >
            <span className="size-3 rounded-full bg-[linear-gradient(90deg,var(--fg)_50%,transparent_50%)] ring-1 ring-fg" />
          </button>
          {user ? (
            <Link to="/account" className="max-w-[10ch] truncate">
              {user.display_name}
            </Link>
          ) : (
            <button onClick={() => openPanel("auth")}>
              Sign in
            </button>
          )}
          <button onClick={() => openPanel("cart")}>
            Crate <span className="font-mono text-fg-2">({count})</span>
          </button>
        </div>
      </div>
    </motion.header>
  );
}
