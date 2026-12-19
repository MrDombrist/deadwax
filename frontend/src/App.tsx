import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { SmoothScroll } from "./lib/smooth-scroll";
import { Crate } from "./sections/Crate";
import { CustomShop } from "./sections/CustomShop";
import { Departments } from "./sections/Departments";
import { Hero } from "./sections/Hero";

export default function App() {
  return (
    <SmoothScroll>
      <div className="grain" aria-hidden />
      <Header />
      <main className="relative z-10 bg-bg">
        <Hero />
        <Crate />
        <CustomShop />
        <Departments />
      </main>
      <Footer />
    </SmoothScroll>
  );
}
