// Prints every mesh node of a glTF with its material and world bounds.
// Used to find which parts of a downloaded model are the body, pickups, bridge
// usage: node scripts/inspect-model.mjs path/to/scene.gltf
import { NodeIO } from "@gltf-transform/core";
import { getBounds } from "@gltf-transform/functions";

const doc = await new NodeIO().read(process.argv[2]);
const scene = doc.getRoot().getDefaultScene() ?? doc.getRoot().listScenes()[0];
const total = getBounds(scene);
const span = total.max.map((v, i) => v - total.min[i]);
const f = (a) => a.map((v) => v.toFixed(3).padStart(7)).join(" ");
console.log("scene size", f(span));

const rows = [];
scene.traverse((node) => {
  const mesh = node.getMesh();
  if (!mesh) return;
  const b = getBounds(node);
  const size = b.max.map((v, i) => v - b.min[i]);
  // position inside the whole model, 0..1 on every axis
  const rel = b.min.map((v, i) => ((v + size[i] / 2 - total.min[i]) / (span[i] || 1)));
  const mats = [...new Set(mesh.listPrimitives().map((p) => p.getMaterial()?.getName() ?? "-"))].join(",");
  const tris = mesh.listPrimitives().reduce((n, p) => n + (p.getIndices()?.getCount() ?? 0) / 3, 0);
  rows.push({ name: node.getName(), mats, size, rel, tris });
});
rows.sort((a, b) => b.size.reduce((x, y) => x * Math.max(y, 1e-3), 1) - a.size.reduce((x, y) => x * Math.max(y, 1e-3), 1));
for (const r of rows) {
  console.log(`${r.name.slice(0, 22).padEnd(22)} ${r.mats.slice(0, 18).padEnd(18)} size ${f(r.size)}  at ${f(r.rel)}  tris ${r.tris}`);
}
