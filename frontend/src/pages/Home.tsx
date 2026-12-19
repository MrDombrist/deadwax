import { Footer } from "../components/Footer";
import { Crate } from "../sections/Crate";
import { CustomShop } from "../sections/CustomShop";
import { Departments } from "../sections/Departments";
import { Hero } from "../sections/Hero";

export default function Home() {
  return (
    <>
      <main className="relative z-10 bg-bg">
        <Hero />
        <Crate />
        <CustomShop />
        <Departments />
      </main>
      <Footer />
    </>
  );
}
