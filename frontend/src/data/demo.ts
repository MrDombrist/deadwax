// Demo data until the catalog endpoints are wired. Ids are MusicBrainz release groups
export const coverUrl = (mbid: string, size: 250 | 500 | 1200 = 500) =>
  `https://coverartarchive.org/release-group/${mbid}/front-${size}`;

export type DemoRecord = {
  mbid: string;
  title: string;
  artist: string;
  year: number;
  format: string;
  grade: string;
  price: number;
  label: string; // colour of the paper label in the centre of the disc
};

export const fresh: DemoRecord[] = [
  { mbid: "d9103c72-3807-4378-9ce7-b6f3e8fdd547", title: "To Pimp a Butterfly", artist: "Kendrick Lamar", year: 2015, format: "2×LP", grade: "NM", price: 42, label: "#c9272d" },
  { mbid: "28298e2c-4d70-3eed-a0f5-a3280c662b3d", title: "Illmatic", artist: "Nas", year: 1994, format: "LP", grade: "VG+", price: 38, label: "#e6c34a" },
  { mbid: "ab570ccb-b06b-3746-8147-4903163ba895", title: "Madvillainy", artist: "Madvillain", year: 2004, format: "2×LP", grade: "M", price: 45, label: "#ececec" },
  { mbid: "6b78c33a-64c4-3472-99e9-be45a392acb4", title: "Donuts", artist: "J Dilla", year: 2006, format: "2×LP", grade: "NM", price: 49, label: "#d9a441" },
  { mbid: "8e8a594f-2175-38c7-a871-abb68ec363e7", title: "Kind of Blue", artist: "Miles Davis", year: 1959, format: "LP", grade: "VG+", price: 120, label: "#2a4f9a" },
  { mbid: "0f1b9e07-b38b-4bba-9794-55e0924d7177", title: "IGOR", artist: "Tyler, the Creator", year: 2019, format: "LP", grade: "M", price: 34, label: "#f3a3c0" },
  { mbid: "0da340a0-6ad7-4fc2-a272-6f94393a7831", title: "Blonde", artist: "Frank Ocean", year: 2016, format: "2×LP", grade: "M", price: 89, label: "#f2f2f2" },
  { mbid: "c3733436-fcba-3c08-b082-d548df5c5139", title: "The Low End Theory", artist: "A Tribe Called Quest", year: 1991, format: "LP", grade: "VG+", price: 39, label: "#c23a2b" },
  { mbid: "77cf47ba-58cd-3f3d-a5f9-79bf89860421", title: "A Love Supreme", artist: "John Coltrane", year: 1965, format: "LP", grade: "VG", price: 64, label: "#e07b28" },
  { mbid: "aa997ea0-2936-40bd-884d-3af8a0e064dc", title: "Random Access Memories", artist: "Daft Punk", year: 2013, format: "2×LP", grade: "NM", price: 52, label: "#1a1a1a" },
];

// studio renders of our own 3d models, made from the same files the builder loads
export const renders = {
  turntable: "/products/tile-turntable.webp",
  acoustic: "/products/tile-acoustic.webp",
};
