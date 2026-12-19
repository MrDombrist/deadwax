import { AnimatePresence, motion } from "motion/react";
import { lazy, Suspense, useEffect } from "react";
import { BrowserRouter, Route, Routes, useLocation } from "react-router";
import { Header } from "./components/Header";
import { Panels } from "./components/Panels";
import { EASE } from "./components/Reveal";
import { lenis, SmoothScroll } from "./lib/smooth-scroll";
import { startSession } from "./lib/store";
import Home from "./pages/Home";

const Builder = lazy(() => import("./pages/Builder"));
const Records = lazy(() => import("./pages/Records"));
const Product = lazy(() => import("./pages/Product"));
const Checkout = lazy(() => import("./pages/Checkout"));
const Account = lazy(() => import("./pages/Account"));
const Journal = lazy(() => import("./pages/Journal"));

const ROUTES = [
  ["/builder/:kind", Builder],
  ["/records", Records],
  ["/p/:slug", Product],
  ["/checkout", Checkout],
  ["/account", Account],
  ["/journal", Journal],
  ["/journal/:slug", Journal],
] as const;

/** new page comes in from under a curtain that lifts away */
function Page({ children }: { children: React.ReactNode }) {
  return (
    <motion.div initial={{ opacity: 1 }} exit={{ opacity: 0, transition: { duration: 0.35 } }}>
      <motion.div
        aria-hidden
        className="pointer-events-none fixed inset-0 z-[70] origin-top bg-inverse-bg"
        initial={{ scaleY: 1 }}
        animate={{ scaleY: 0 }}
        transition={{ duration: 0.9, ease: EASE, delay: 0.05 }}
      />
      {children}
    </motion.div>
  );
}

function Pages() {
  const location = useLocation();
  useEffect(() => {
    if (lenis) lenis.scrollTo(0, { immediate: true });
    else window.scrollTo(0, 0);
  }, [location.pathname]);

  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname.split("/")[1]}>
        <Route
          path="/"
          element={
            <Page>
              <Home />
            </Page>
          }
        />
        {ROUTES.map(([path, C]) => (
          <Route
            key={path}
            path={path}
            element={
              <Page>
                <Suspense fallback={null}>
                  <C />
                </Suspense>
              </Page>
            }
          />
        ))}
        <Route
          path="*"
          element={
            <Page>
              <Home />
            </Page>
          }
        />
      </Routes>
    </AnimatePresence>
  );
}

export default function App() {
  useEffect(startSession, []);
  return (
    <BrowserRouter>
      <SmoothScroll>
        <div className="grain" aria-hidden />
        <Header />
        <Pages />
        <Panels />
      </SmoothScroll>
    </BrowserRouter>
  );
}
