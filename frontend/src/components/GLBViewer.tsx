'use client';

import { Suspense, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, useGLTF, Environment, Center } from '@react-three/drei';
import * as THREE from 'three';

interface ModelProps {
    url: string;
    autoRotate?: boolean;
}

function Model({ url, autoRotate = true }: ModelProps) {
    const { scene } = useGLTF(url);
    const ref = useRef<THREE.Group>(null);

    useFrame((state, delta) => {
        if (ref.current && autoRotate) {
            ref.current.rotation.y += delta * 0.3;
        }
    });

    return (
        <Center>
            <group ref={ref}>
                <primitive object={scene} />
            </group>
        </Center>
    );
}

function LoadingFallback() {
    return (
        <mesh>
            <boxGeometry args={[0.5, 0.3, 0.1]} />
            <meshStandardMaterial color="#3b82f6" wireframe />
        </mesh>
    );
}

interface GLBViewerProps {
    modelUrl: string | null;
    className?: string;
}

export function GLBViewer({ modelUrl, className = '' }: GLBViewerProps) {
    return (
        <div className={`w-full h-full min-h-[400px] rounded-xl overflow-hidden glass ${className}`}>
            <Canvas
                camera={{ position: [0.6, 0.4, 0.8], fov: 45 }}
                gl={{ antialias: true, alpha: true }}
            >
                <ambientLight intensity={0.4} />
                <directionalLight position={[5, 5, 5]} intensity={1} />
                <directionalLight position={[-5, 3, -5]} intensity={0.5} />

                <Suspense fallback={<LoadingFallback />}>
                    {modelUrl ? (
                        <Model url={modelUrl} />
                    ) : (
                        <PlaceholderDevice />
                    )}
                    <Environment preset="studio" />
                </Suspense>

                <OrbitControls
                    enablePan={false}
                    minDistance={0.3}
                    maxDistance={2}
                    minPolarAngle={Math.PI / 6}
                    maxPolarAngle={Math.PI / 2}
                />
            </Canvas>
        </div>
    );
}

function PlaceholderDevice() {
    const ref = useRef<THREE.Mesh>(null);

    useFrame((state, delta) => {
        if (ref.current) {
            ref.current.rotation.y += delta * 0.3;
        }
    });

    return (
        <mesh ref={ref}>
            <boxGeometry args={[0.42, 0.28, 0.04]} />
            <meshStandardMaterial
                color="#1c1c1f"
                metalness={0.7}
                roughness={0.35}
            />
        </mesh>
    );
}
