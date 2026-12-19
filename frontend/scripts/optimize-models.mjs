// Turns raw Sketchfab downloads into small .glb files for the site
// usage: unzip archives into public/models/_raw/x/<name>/, then `npm run models`
import { execFileSync } from "node:child_process";
import { existsSync, statSync } from "node:fs";
import { join } from "node:path";

const RAW = "public/models/_raw/x";
const OUT = "public/models";

// slot on the site <- folder from the archive
const SLOTS = {
  "turntable-hero": "pioneer_plx-1000_turntable_ltd._remastered",
  "turntable-belt": "yamaha_tt-300_record_player",
  "turntable-direct": "mk2_1210_turntable_-_old",
  "electric-singlecut": "gibson_les_paul_standard_guitar",
  "electric-offset": "fender_stratocaster_guitar",
  "electric-doublecut": "gibson_sg_guitar",
  "acoustic-dreadnought": "western_acoustic_guitar",
  "acoustic-concert": "dd_acoustic_guitar",
};

const only = process.argv[2];

for (const [slot, folder] of Object.entries(SLOTS)) {
  if (only && only !== slot) continue;
  const src = join(RAW, folder, "scene.gltf");
  if (!existsSync(src)) {
    console.log(`skip ${slot}: ${src} not found`);
    continue;
  }
  const dst = join(OUT, `${slot}.glb`);
  // meshopt keeps geometry small, webp at 2k is enough for a viewer, weld + simplify drop hidden detail.
  // join, flatten, instance and palette stay off: they merge parts and materials, and the builder
  // needs named parts (pickups, body) and separate materials to switch and recolor them
  const keepParts = ["--join", "false", "--flatten", "false", "--instance", "false", "--palette", "false"];
  execFileSync(
    "npx",
    ["gltf-transform", "optimize", src, dst, "--compress", "meshopt", "--texture-compress", "webp", "--texture-size", "2048", ...keepParts],
    { stdio: "inherit", shell: true },
  );
  console.log(`${slot}: ${(statSync(dst).size / 1e6).toFixed(1)} MB`);
}
