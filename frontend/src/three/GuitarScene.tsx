import { ContactShadows, Environment, Lightformer, OrbitControls, useGLTF } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import type { MotionValue } from "motion/react";
import { Component, Suspense, useMemo, useRef, type ReactNode } from "react";
import * as THREE from "three";
import { fitModel } from "./fit";

const HEIGHT = 3.9; // guitar height in scene units

function Guitar({ url, progress }: { url: string; progress?: MotionValue<number> }) {
  const { scene } = useGLTF(url);
  const model = useMemo(() => fitModel(scene, "stand", HEIGHT).root, [scene]);
  const spin = useRef<THREE.Group>(null!);

  useFrame((_, dt) => {
    const p = progress?.get() ?? 0;
    // scrolling through the custom shop turns the guitar to show the back and the sides
    spin.current.rotation.y = THREE.MathUtils.damp(spin.current.rotation.y, -0.5 + p * Math.PI * 1.6, 3, dt);
  });

  return (
    <group ref={spin}>
      <primitive object={model} />
    </group>
  );
}

class ModelBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

export default function GuitarScene({ url, progress }: { url: string; progress?: MotionValue<number> }) {
  const missing = (
    <div className="flex h-full items-center justify-center">
      <div className="border border-line px-6 py-4 text-center">
        <p className="eyebrow">3D model</p>
        <p className="mt-2 text-sm text-fg-2">{url} is not here yet</p>
      </div>
    </div>
  );

  return (
    <ModelBoundary fallback={missing}>
      <Canvas
        dpr={[1, 1.75]}
        camera={{ position: [0, 0.2, 9.5], fov: 30 }}
        gl={{ antialias: true, alpha: true, toneMapping: THREE.ACESFilmicToneMapping }}
        className="cursor-grab active:cursor-grabbing"
      >
        <ambientLight intensity={0.3} />
        <directionalLight position={[2, 5, 5]} intensity={1.6} />
        <Suspense fallback={null}>
          <Guitar url={url} progress={progress} />
          <ContactShadows position={[0, -HEIGHT / 2 - 0.05, 0]} opacity={0.45} scale={6} blur={2.6} far={3} />
          <Environment resolution={256} frames={1}>
            <Lightformer form="rect" intensity={3} position={[0, 6, 2]} scale={[8, 1.5, 1]} />
            <Lightformer form="rect" intensity={2.2} position={[-5, 0, 3]} scale={[1.5, 9, 1]} />
            <Lightformer form="rect" intensity={1.4} color="#e9c995" position={[5, 0, 2]} scale={[1.5, 9, 1]} />
            <Lightformer form="rect" intensity={0.8} position={[0, 0, -6]} scale={[8, 8, 1]} />
          </Environment>
        </Suspense>
        <OrbitControls
          enableZoom={false}
          enablePan={false}
          autoRotate
          autoRotateSpeed={0.5}
          minPolarAngle={Math.PI * 0.3}
          maxPolarAngle={Math.PI * 0.62}
          enableDamping
        />
      </Canvas>
    </ModelBoundary>
  );
}
