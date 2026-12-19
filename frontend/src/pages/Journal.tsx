import { Link, useParams } from "react-router";
import { FadeUp, Lines } from "../components/Reveal";
import { coverUrl } from "../data/demo";
import { POSTS, postBySlug, type Post } from "../data/journal";

const day = (iso: string) =>
  new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });

export function PostCard({ p, delay = 0 }: { p: Post; delay?: number }) {
  return (
    <FadeUp delay={delay}>
      <Link to={`/journal/${p.slug}`} className="group block">
        <div className="aspect-[4/3] overflow-hidden bg-bg-2">
          <img
            src={coverUrl(p.cover)}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover grayscale transition-[transform,filter] duration-[1200ms] ease-out-expo group-hover:scale-105 group-hover:grayscale-0"
          />
        </div>
        <p className="eyebrow mt-6">{p.kind}</p>
        <p className="mt-3 text-xl leading-snug font-light tracking-[-0.01em]">{p.title}</p>
      </Link>
    </FadeUp>
  );
}

function List() {
  return (
    <main className="mx-auto max-w-[1680px] px-6 pt-36 pb-40 md:px-10">
      <p className="eyebrow mb-4">Journal</p>
      <h1 className="display text-[clamp(48px,7vw,120px)]">
        <Lines lines={["The Groove"]} />
      </h1>
      <p className="mt-6 max-w-md text-fg-2">
        Interviews, guides and the way we work, written by the people who pack your records
      </p>
      <div className="mt-20 grid gap-10 md:grid-cols-3">
        {POSTS.map((p, i) => (
          <PostCard key={p.slug} p={p} delay={i * 0.1} />
        ))}
      </div>
    </main>
  );
}

function Article({ p }: { p: Post }) {
  const others = POSTS.filter((x) => x.slug !== p.slug);
  return (
    <main className="mx-auto max-w-[1680px] px-6 pt-32 pb-40 md:px-10">
      <nav className="mb-10 font-mono text-[11px] text-fg-2">
        <Link to="/journal" className="hover:text-fg">
          THE GROOVE
        </Link>{" "}
        / {p.kind.toUpperCase()}
      </nav>
      <article className="mx-auto max-w-[760px]">
        <p className="eyebrow">
          {p.kind} · {day(p.date)}
        </p>
        <h1 className="display mt-5 text-[clamp(36px,4.6vw,72px)]">{p.title}</h1>
        <p className="mt-6 text-lg leading-relaxed text-fg-2">{p.lead}</p>
        <div className="mt-12 aspect-[16/10] overflow-hidden bg-bg-2">
          <img src={coverUrl(p.cover, 1200)} alt="" className="h-full w-full object-cover" />
        </div>
        <div className="mt-12 space-y-6 text-[17px] leading-[1.75]">
          {p.body.map((t) =>
            t.startsWith('"') ? (
              <blockquote key={t} className="border-l border-brass pl-6 text-[20px] leading-relaxed font-light">
                {t}
              </blockquote>
            ) : (
              <p key={t}>{t}</p>
            ),
          )}
        </div>
        {p.record && (
          <Link to={`/p/${p.record}`} className="btn mt-14">
            See the record in the shop <span aria-hidden>→</span>
          </Link>
        )}
      </article>

      <section className="mt-32 border-t border-line pt-12">
        <p className="eyebrow mb-10">More from The Groove</p>
        <div className="grid gap-10 md:grid-cols-3">
          {others.map((x, i) => (
            <PostCard key={x.slug} p={x} delay={i * 0.1} />
          ))}
        </div>
      </section>
    </main>
  );
}

export default function Journal() {
  const { slug } = useParams();
  if (!slug) return <List />;
  const p = postBySlug(slug);
  if (!p)
    return (
      <main className="mx-auto max-w-[1680px] px-6 pt-40 pb-40 md:px-10">
        <p className="text-fg-2">This story is not here.</p>
        <Link to="/journal" className="link mt-6 inline-block">
          All stories →
        </Link>
      </main>
    );
  return <Article key={p.slug} p={p} />;
}
