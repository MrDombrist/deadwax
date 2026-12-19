import * as THREE from "three";

/**
 * Sketchfab models come in any orientation and scale.
 * "stand": guitars. Longest side goes to Y, the wide end (body) goes down
 * "flat": turntables. Keep orientation, scale by the widest side
 * Result is centred at the origin with the given size
 */
export function fitModel(source: THREE.Object3D, mode: "stand" | "flat", size: number) {
  const model = source.clone(true);
  const inner = new THREE.Group();
  inner.add(model);

  if (mode === "stand") {
    const s = new THREE.Box3().setFromObject(inner).getSize(new THREE.Vector3());
    if (s.x >= s.y && s.x >= s.z) inner.rotation.z = Math.PI / 2;
    else if (s.z >= s.y && s.z >= s.x) inner.rotation.x = Math.PI / 2;
  }
  inner.updateMatrixWorld(true);

  const outer = new THREE.Group();
  outer.add(inner);
  if (mode === "stand" && bodyIsUp(inner)) outer.rotation.z = Math.PI;
  outer.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(outer);
  const dims = box.getSize(new THREE.Vector3());
  const k = mode === "stand" ? size / dims.y : size / Math.max(dims.x, dims.z);
  outer.position.copy(box.getCenter(new THREE.Vector3())).multiplyScalar(-1);
  const wrap = new THREE.Group();
  wrap.add(outer);
  wrap.scale.setScalar(k);
  return { root: wrap, model, height: dims.y * k };
}

// compares how wide the model is above and below the middle: the body is the wide end
function bodyIsUp(obj: THREE.Object3D) {
  const box = new THREE.Box3().setFromObject(obj);
  const mid = (box.min.y + box.max.y) / 2;
  const cx = (box.min.x + box.max.x) / 2;
  let top = 0;
  let bottom = 0;
  const v = new THREE.Vector3();
  obj.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const pos = mesh.geometry.attributes.position;
    const step = Math.max(1, Math.floor(pos.count / 2000));
    for (let i = 0; i < pos.count; i += step) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      const w = Math.abs(v.x - cx);
      if (v.y > mid) top = Math.max(top, w);
      else bottom = Math.max(bottom, w);
    }
  });
  return top > bottom;
}
