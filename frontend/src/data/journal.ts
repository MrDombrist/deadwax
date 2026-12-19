// The Groove, our small journal. Texts live here, there is no CMS behind them
export type Post = {
  slug: string;
  kind: string;
  title: string;
  lead: string;
  date: string;
  cover: string; // musicbrainz release group of the cover on top
  record?: string; // slug of the record in the shop, if the story is about one
  body: string[];
};

export const POSTS: Post[] = [
  {
    slug: "donuts-at-20",
    kind: "Interview",
    title: "Donuts at 20: why 31 tracks still feel unfinished on purpose",
    lead: "A beatmaker who learned to chop on this record tells us why it never sounds finished, and why that is the point",
    date: "2026-11-28",
    cover: "6b78c33a-64c4-3472-99e9-be45a392acb4",
    record: "j-dilla-donuts",
    body: [
      "Donuts came out three days before J Dilla died, and for a long time people listened to it as a goodbye. Our guest heard it first at sixteen, on a burned CD with the track names written by hand, and did not know any of that. For them it was just the strangest beat tape they ever owned.",
      "Most tracks are around a minute long. Loops stop before you get used to them, a vocal comes in and leaves in the middle of a word, a siren cuts across a soul sample. On the first listen it feels like somebody keeps skipping the record. By the fifth you start waiting for the cuts.",
      '"He leaves the drums a little late and a little drunk, and you can not unhear it after that. I spent a year trying to copy that swing on a quantized grid and it never worked, because the point is that it is not on the grid."',
      "The vinyl matters here more than usual. Donuts is mastered loud and dense, and a worn copy turns the low end into mud fast. The pressing we sell is graded NM, which for this record means quiet run in grooves and a clean low end on Workinonit and Stop.",
      "The album ends where it starts, the last track runs straight into the first. Put it on repeat and you will not notice the moment it loops. Twenty years later that still feels like the most honest way to end a record about time running out.",
    ],
  },
  {
    slug: "belt-or-direct-drive",
    kind: "Guide",
    title: "Belt or direct drive: what actually changes in your room",
    lead: "Two ways to spin a platter, and why the choice is less about sound than about what you do with the record",
    date: "2026-12-05",
    cover: "aa997ea0-2936-40bd-884d-3af8a0e064dc",
    body: [
      "Every turntable has to spin a heavy platter at exactly 33 and a third turns a minute. There are two common ways to do it, and both of them are in our Custom Shop.",
      "A belt drive puts the motor off to the side and connects it to the platter with a rubber belt. The belt soaks up the small shakes of the motor, so less of them reach the needle. That is why many quiet home decks are belt driven. The price is a slower start, a belt you replace every few years, and speed that can drift a little as the belt ages.",
      "A direct drive puts the platter right on top of the motor. It gets to speed in under a second, holds it with a quartz lock, and does not care if you stop the record with your hand. That is why DJs use them. Good modern direct drives are as quiet as belt decks, the old idea that they always hum comes from cheap motors, not from the design.",
      "In a normal living room, at a normal volume, most people can not tell the two apart in a blind test. What you will notice is how you use it. If you cue tracks, scratch or switch speeds a lot, take direct drive. If you put on a side and sit down, a belt drive is simpler and usually cheaper for the same build quality.",
      "Whatever you choose, two things change the sound more than the drive: a level surface away from the speakers, and a cartridge that is set up right. Our builds ship with the tracking force and anti skate already set, so the first record you play sounds the way it should.",
    ],
  },
  {
    slug: "how-we-grade",
    kind: "Grading",
    title: "NM, VG+, VG: how we grade every record, step by step",
    lead: "What the letters on our used records mean, and the four checks every copy goes through before it gets one",
    date: "2026-12-12",
    cover: "77cf47ba-58cd-3f3d-a5f9-79bf89860421",
    record: "john-coltrane-a-love-supreme",
    body: [
      "Every used record in the shop has two grades: one for the disc and one for the sleeve. We use the Goldmine scale that most of the record world uses, and we grade a little strict on purpose. If a record arrives better than you expected, that is a good day for both of us.",
      "M, mint, is a sealed or truly unplayed copy. NM, near mint, looks and plays like new, maybe with a mark you only see under a lamp. VG+, very good plus, shows light marks from careful use, but plays clean with no noise you would notice between tracks. VG, very good, has visible wear and some surface noise in quiet parts, but no skips and no damage you hear over the music.",
      "Step one is a look under a bright light at an angle, both sides, edge to label. Step two is a clean on a vacuum machine, because dust hides marks and also makes noise that is not really there. Step three is a play test: the start, the middle and the run out of each side, plus any spot that looked suspicious in step one.",
      "Step four is the sleeve: ring wear, seam splits, writing, stickers, smell. The sleeve grade is separate, a VG+ disc can sit in a VG sleeve, and the product page always shows both.",
      "If a record you got from us does not match its grade, write to us and send it back, we pay the shipping. Grading is a promise, and that is the only way it means anything.",
    ],
  },
];

export const postBySlug = (slug: string | undefined) => POSTS.find((p) => p.slug === slug);
