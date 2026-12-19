import { ContactShadows, Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import type { Viewer } from "../lib/builder";
import { applyFinish, makeFinishUniforms, type FinishUniforms, type PaintMode } from "./finish";
import { fitModel } from "./fit";

export const modelUrl = (slot: string) => `/models/${slot}.glb`;

// parts that the builder swaps, found by node name in the original model
const HUMBUCKERS: Record<string, string[]> = {
  "electric-singlecut": ["Plane.055", "Plane.006"],
};

// models with a separate body material: paint exactly that material and nothing else.
// the rest find their lacquered wood by colour, see finish.ts
const BODY_MATERIALS: Record<string, string[]> = {
  "electric-offset": ["BodyMaterial"],
};

// turn so the face of the instrument looks at the camera when it lands
const YAW: Record<string, number> = {
  "acoustic-dreadnought": -Math.PI / 2,
};

// factory colours we do not want: the hero deck comes in a gold chassis, ours is silver
const RECOLOR: Record<string, Record<string, string>> = {
  "turntable-hero": { "chrome.CHINCHE": "#a9abae" },
};

function paintMode(slot: string, material: THREE.Material): PaintMode {
  const body = BODY_MATERIALS[slot];
  if (!body) return "key";
  return body.includes(material.name) ? "all" : "none";
}

/**
 * A P-90 "soapbar" built on the spot of a humbucker: same place, same orientation,
 * narrower along the strings, cream cover and one row of six pole screws
 */
function soapbarFor(node: THREE.Object3D, mesh: THREE.Mesh, uniforms: FinishUniforms) {
  const geo = mesh.geometry;
  geo.computeBoundingBox();
  const bb = geo.boundingBox!;
  const size = bb.getSize(new THREE.Vector3());
  const center = bb.getCenter(new THREE.Vector3());
  // biggest side runs across the strings, smallest is the height
  const [across, along, up] = [0, 1, 2].sort((a, b) => size.getComponent(b) - size.getComponent(a));
  const s = (i: number) => size.getComponent(i);

  const dims = new THREE.Vector3();
  dims.setComponent(across, s(across) * 0.97);
  dims.setComponent(along, s(along) * 0.74);
  const h = s(up) * 0.5;
  dims.setComponent(up, h);

  // the soapbar lives next to the humbucker node (that node gets hidden), in the same frame as the mesh
  node.parent!.updateMatrixWorld(true);
  const local = new THREE.Matrix4().copy(node.parent!.matrixWorld).invert().multiply(mesh.matrixWorld);
  const group = new THREE.Group();
  local.decompose(group.position, group.quaternion, group.scale);

  const cover = new THREE.Mesh(
    new RoundedBoxGeometry(dims.x, dims.y, dims.z, 4, Math.min(dims.x, dims.y, dims.z) * 0.35),
    new THREE.MeshStandardMaterial({ color: "#ebe2c9", roughness: 0.5 }),
  );
  cover.position.copy(center);
  cover.position.setComponent(up, bb.max.getComponent(up) - h / 2);
  cover.castShadow = true;
  group.add(cover);

  const metal = new THREE.MeshStandardMaterial({ color: "#d2d2d2", metalness: 1, roughness: 0.28 });
  applyFinish(metal, uniforms);
  const poleR = s(along) * 0.06;
  for (let i = 0; i < 6; i++) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(poleR, poleR, h * 0.12, 20), metal);
    pole.position.copy(cover.position);
    pole.position.setComponent(across, center.getComponent(across) + (i - 2.5) * s(across) * 0.135);
    pole.position.setComponent(up, bb.max.getComponent(up) + h * 0.02);
    if (up === 0) pole.rotation.z = Math.PI / 2;
    if (up === 2) pole.rotation.x = Math.PI / 2;
    group.add(pole);
  }
  group.visible = false;
  node.parent!.add(group);
  return group;
}

function Product({ slot, viewer }: { slot: string; viewer: Viewer }) {
  const { scene } = useGLTF(modelUrl(slot));
  const flat = slot.startsWith("turntable");
  const uniforms = useMemo(makeFinishUniforms, []);

  const built = useMemo(() => {
    const f = fitModel(scene, flat ? "flat" : "stand", flat ? 4.6 : 4.1);
    // own copies of the materials, the home page shows the same file in factory look
    f.root.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = true;
      const own = (m: THREE.Material) => {
        const c = m.clone();
        const tint = RECOLOR[slot]?.[m.name];
        if (tint) (c as THREE.MeshStandardMaterial).color.set(tint);
        applyFinish(c, uniforms, paintMode(slot, m));
        return c;
      };
      mesh.material = Array.isArray(mesh.material) ? mesh.material.map(own) : own(mesh.material);
    });
    const swaps = (HUMBUCKERS[slot] ?? []).flatMap((name) => {
      // GLTFLoader strips dots and slashes from node names: "Plane.055" becomes "Plane055"
      const node = f.model.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name));
      let mesh: THREE.Mesh | undefined;
      node?.traverse((o) => {
        if (!mesh && (o as THREE.Mesh).isMesh) mesh = o as THREE.Mesh;
      });
      return node && mesh ? [{ node, soap: soapbarFor(node, mesh, uniforms) }] : [];
    });
    return { ...f, swaps };
  }, [scene, slot, flat, uniforms]);

  // finish changes blend in, they do not jump
  const target = useRef({ color: new THREE.Color("#ffffff"), metal: new THREE.Color("#ffffff") });
  useEffect(() => {
    if (viewer.color) target.current.color.set(viewer.color);
    if (viewer.metal) target.current.metal.set(viewer.metal);
    const p90 = viewer.pickups === "p90";
    for (const s of built.swaps) {
      s.node.visible = !p90;
      s.soap.visible = p90;
    }
  }, [viewer, built]);

  const spin = useRef<THREE.Group>(null!);
  useFrame((_, dt) => {
    const u = uniforms;
    const k = 1 - Math.exp(-dt * 6);
    u.uFinish.value.lerp(target.current.color, k);
    u.uFinishOn.value += ((viewer.color ? 1 : 0) - u.uFinishOn.value) * k;
    u.uGrain.value += ((viewer.grain === false ? 0 : 1) - u.uGrain.value) * k;
    u.uRough.value += ((viewer.roughness ?? 0.4) - u.uRough.value) * k;
    u.uRoughOn.value = viewer.roughness === undefined ? 0 : 1;
    u.uMetal.value.lerp(target.current.metal, k);
    u.uMetalOn.value += ((viewer.metal ? 1 : 0) - u.uMetalOn.value) * k;
    // a new body turns in from the side
    spin.current.rotation.y = THREE.MathUtils.damp(spin.current.rotation.y, 0, 3.5, dt);
    const sc = THREE.MathUtils.damp(spin.current.scale.x, 1, 4, dt);
    spin.current.scale.setScalar(sc);
  });

  return (
    <group ref={spin} rotation-y={-1.4} scale={0.86}>
      <group rotation-y={YAW[slot] ?? 0}>
        <primitive object={built.root} />
      </group>
      <ContactShadows position={[0, -built.height / 2 - 0.02, 0]} opacity={0.5} scale={flat ? 9 : 5} blur={2.4} far={2} />
    </group>
  );
}

function CameraRig({ flat }: { flat: boolean }) {
  const camera = useThree((s) => s.camera);
  useEffect(() => {
    if (flat) camera.position.set(0, 4.4, 8.2);
    else camera.position.set(0, 0.3, 9.4);
    camera.lookAt(0, 0, 0);
  }, [flat, camera]);
  return null;
}

export default function BuilderScene({ slot, viewer }: { slot: string; viewer: Viewer }) {
  const flat = slot.startsWith("turntable");
  return (
    <Canvas
      dpr={[1, 1.75]}
      camera={{ position: [0, 0.3, 9.4], fov: 30 }}
      gl={{ antialias: true, alpha: true, toneMapping: THREE.ACESFilmicToneMapping }}
      className="cursor-grab active:cursor-grabbing"
    >
      <CameraRig flat={flat} />
      <ambientLight intensity={0.3} />
      <directionalLight position={[2, 5, 5]} intensity={1.5} />
      <Suspense fallback={null}>
        <Product key={slot} slot={slot} viewer={viewer} />
        <Environment resolution={256} frames={1}>
          <Lightformer form="rect" intensity={3} position={[0, 6, 2]} scale={[8, 1.5, 1]} />
          <Lightformer form="rect" intensity={2.2} position={[-5, 0, 3]} scale={[1.5, 9, 1]} />
          <Lightformer form="rect" intensity={1.4} color="#e9c995" position={[5, 0, 2]} scale={[1.5, 9, 1]} />
          <Lightformer form="rect" intensity={0.8} position={[0, 0, -6]} scale={[8, 8, 1]} />
        </Environment>
      </Suspense>
      <OrbitControls
        enablePan={false}
        enableZoom
        minDistance={4.5}
        maxDistance={13}
        autoRotate
        autoRotateSpeed={0.35}
        minPolarAngle={Math.PI * 0.15}
        maxPolarAngle={Math.PI * 0.62}
        enableDamping
      />
    </Canvas>
  );
}
