import { Environment, Float, Lightformer, PresentationControls, useTexture } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import type { MotionValue } from "motion/react";
import { Suspense, useMemo, useRef } from "react";
import * as THREE from "three";
import { coverUrl, type DemoRecord } from "../data/demo";
import { makeGrooveTextures, makeLabelTexture } from "./vinyl-textures";

const SLEEVE = 3.14; // 12" sleeve is 31.4 cm, disc is 30 cm
const DISC_R = 1.5;
const ease = (t: number) => 1 - Math.pow(1 - THREE.MathUtils.clamp(t, 0, 1), 3);

function Record({ record, progress }: { record: DemoRecord; progress?: MotionValue<number> }) {
  const cover = useTexture(coverUrl(record.mbid, 500));
  cover.colorSpace = THREE.SRGBColorSpace;
  cover.anisotropy = 8;

  const root = useRef<THREE.Group>(null!);
  const disc = useRef<THREE.Group>(null!);
  const spin = useRef<THREE.Group>(null!);

  const mats = useMemo(() => {
    const grooves = makeGrooveTextures();
    const face = new THREE.MeshPhysicalMaterial({
      color: "#ffffff",
      map: grooves.map,
      roughness: 1,
      roughnessMap: grooves.roughnessMap,
      metalness: 0,
      clearcoat: 0.5,
      clearcoatRoughness: 0.3,
      anisotropy: 1,
      anisotropyMap: grooves.anisotropyMap,
    });
    const edge = new THREE.MeshStandardMaterial({ color: "#0a0a0a", roughness: 0.35 });
    const labelA = new THREE.MeshStandardMaterial({
      map: makeLabelTexture(record.label, record.title, record.artist, "A"),
      roughness: 0.8,
    });
    const labelB = new THREE.MeshStandardMaterial({
      map: makeLabelTexture(record.label, record.title, record.artist, "B"),
      roughness: 0.8,
    });
    const card = new THREE.MeshStandardMaterial({ color: "#1b1917", roughness: 0.9 });
    // printed cardboard: matte, reflections kept low so the artwork keeps its real colours
    const front = new THREE.MeshStandardMaterial({ map: cover, roughness: 0.75, envMapIntensity: 0.35 });
    return { disc: [edge, face, face], labelA, labelB, sleeve: [card, card, card, card, front, card] };
  }, [cover, record]);

  // on wide screens the record sits right of the headline, on phones it is centred above it
  const base = useThree((st) => (st.size.width > 900 ? 1.35 : 0));

  useFrame((_, dt) => {
    const p = progress?.get() ?? 0;
    const out = ease(p / 0.45); // first part of the hero scroll pulls the disc out
    disc.current.position.x = THREE.MathUtils.damp(disc.current.position.x, 0.95 + out * 1.25, 6, dt);
    disc.current.position.z = THREE.MathUtils.damp(disc.current.position.z, -0.05 + out * 0.02, 6, dt);
    spin.current.rotation.z -= dt * (0.18 + out * 1.6);
    root.current.rotation.y = THREE.MathUtils.damp(root.current.rotation.y, -0.42 + out * 0.5, 4, dt);
    root.current.position.x = THREE.MathUtils.damp(root.current.position.x, base - out * 0.9, 4, dt);
  });

  return (
    <group ref={root} rotation={[0.08, -0.42, 0]}>
      <mesh material={mats.sleeve} castShadow>
        <boxGeometry args={[SLEEVE, SLEEVE, 0.035]} />
      </mesh>
      <group ref={disc} position={[0.95, 0, -0.05]}>
        <group ref={spin}>
          <mesh rotation-x={Math.PI / 2} material={mats.disc}>
            <cylinderGeometry args={[DISC_R, DISC_R, 0.018, 160, 1]} />
          </mesh>
          <mesh position-z={0.0095} material={mats.labelA}>
            <circleGeometry args={[0.5, 96]} />
          </mesh>
          <mesh position-z={-0.0095} rotation-y={Math.PI} material={mats.labelB}>
            <circleGeometry args={[0.5, 96]} />
          </mesh>
        </group>
      </group>
    </group>
  );
}

/** Studio light made of soft boxes, the reflections are what makes vinyl look like vinyl */
function Studio() {
  return (
    <Environment resolution={256} frames={1}>
      <Lightformer form="rect" intensity={2.5} position={[0, 5, 3]} scale={[12, 1.5, 1]} />
      <Lightformer form="rect" intensity={2.5} position={[-6, 1, 3]} scale={[2, 8, 1]} />
      <Lightformer form="rect" intensity={1.6} color="#e9c995" position={[6, -1, 2]} scale={[2, 6, 1]} />
      <Lightformer form="ring" intensity={1.2} position={[0, 0, 8]} scale={3} />
    </Environment>
  );
}

export default function RecordScene({ record, progress }: { record: DemoRecord; progress?: MotionValue<number> }) {
  return (
    <Canvas dpr={[1, 1.75]} camera={{ position: [0, 0.35, 10], fov: 32 }} gl={{ antialias: true, alpha: true }}>
      <ambientLight intensity={0.25} />
      <directionalLight position={[3, 4, 6]} intensity={0.7} />
      <Suspense fallback={null}>
        <PresentationControls global={false} cursor snap speed={1.3} polar={[-0.35, 0.35]} azimuth={[-0.9, 0.9]}>
          <Float speed={1.1} rotationIntensity={0.12} floatIntensity={0.35}>
            <Record record={record} progress={progress} />
          </Float>
        </PresentationControls>
        <Studio />
      </Suspense>
    </Canvas>
  );
}
