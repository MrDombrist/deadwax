import { AnimatePresence, motion } from "motion/react";
import { lazy, Suspense, useEffect } from "react";
import { BrowserRouter, Route, Routes, useLocation } from "react-router";
import { Header } from "./components/Header";
import { EASE } from "./components/Reveal";
import { lenis, SmoothScroll } from "./lib/smooth-scroll";
import Home from "./pages/Home";

const Builder = lazy(() => import("./pages/Builder"));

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
        <Route
          path="/builder/:kind"
          element={
            <Page>
              <Suspense fallback={null}>
                <Builder />
              </Suspense>
            </Page>
          }
        />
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
  return (
    <BrowserRouter>
      <SmoothScroll>
        <div className="grain" aria-hidden />
        <Header />
        <Pages />
      </SmoothScroll>
    </BrowserRouter>
  );
}
