import React from 'react';
import { ThreeCanvas } from '@remotion/three';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import * as THREE from 'three';

/**
 * A real 3D world with a drawn 2D character inside it.
 *
 * No model download, no API key, no external footage. The character is drawn
 * onto a canvas texture and placed on a billboard mesh in a lit 3D set, which
 * is the "flat character inside a 3D world" format seen across 2026 animated
 * shorts. Everything is driven by the Remotion frame, so every worker renders
 * identical pixels.
 */

const drawCharacter = (
  pose: number,
  accent: string,
  seed: number,
): THREE.CanvasTexture => {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 640;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const skin = ['#F2C6A0', '#C98D63', '#8D5524', '#E8B98F'][seed % 4];
    const shirt = accent;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // legs
    ctx.strokeStyle = '#111827';
    ctx.lineWidth = 26;
    ctx.beginPath();
    ctx.moveTo(232, 430);
    ctx.lineTo(pose ? 210 : 224, 590);
    ctx.moveTo(280, 430);
    ctx.lineTo(pose ? 306 : 296, 590);
    ctx.stroke();

    // body + arms
    ctx.fillStyle = shirt;
    ctx.beginPath();
    ctx.roundRect(180, 250, 152, 200, 44);
    ctx.fill();
    ctx.strokeStyle = skin;
    ctx.lineWidth = 24;
    ctx.beginPath();
    ctx.moveTo(190, 285);
    ctx.lineTo(pose ? 138 : 126, 330);
    ctx.moveTo(322, 285);
    ctx.lineTo(pose ? 306 : 392, 356);
    ctx.stroke();
    // hands
    ctx.fillStyle = skin;
    ctx.beginPath();
    ctx.arc(pose ? 138 : 126, 330, 15, 0, Math.PI * 2);
    ctx.arc(pose ? 306 : 392, 356, 15, 0, Math.PI * 2);
    ctx.fill();
    // collar detail
    ctx.strokeStyle = '#0B132B';
    ctx.lineWidth = 9;
    ctx.beginPath();
    ctx.moveTo(212, 258);
    ctx.lineTo(256, 306);
    ctx.lineTo(300, 258);
    ctx.stroke();

    // head
    ctx.fillStyle = skin;
    ctx.beginPath();
    ctx.arc(256, 168, 92, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#111827';
    ctx.beginPath();
    ctx.arc(256, 92, 88, Math.PI, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#0F172A';
    ctx.beginPath();
    ctx.arc(224, 166, 9, 0, Math.PI * 2);
    ctx.arc(288, 166, 9, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#0F172A';
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.moveTo(232, 212);
    ctx.lineTo(280, 212);
    ctx.stroke();
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
};

const CharacterBillboard: React.FC<{
  pose: number;
  accent: string;
  phase: number;
  seed: number;
}> = ({ pose, accent, phase, seed }) => {
  const texture = React.useMemo(
    () => drawCharacter(pose, accent, seed),
    [pose, accent, seed],
  );
  React.useEffect(() => () => texture.dispose(), [texture]);
  return (
    <group position={[0, -1.0 + Math.sin(phase * 2.1) * 0.06, 0]} rotation={[0, Math.sin(phase) * 0.12, 0]}>
      <mesh>
        <planeGeometry args={[1.8, 2.24]} />
        <meshBasicMaterial map={texture} transparent depthWrite={false} />
      </mesh>
      <mesh position={[0, -1.72, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[1.12, 48]} />
        <meshBasicMaterial color="#000000" transparent opacity={0.32} />
      </mesh>
    </group>
  );
};

export const ThreeDCharacterWorld: React.FC<{
  accentColor: string;
  seed?: string;
  intensity?: number;
}> = ({ accentColor, seed = '', intensity = 1 }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const canvasHeight = height;
  const phase = frame / fps;
  const pose = Math.floor(phase / 1.4) % 2;
  let hash = 2166136261;
  for (let index = 0; index < seed.length; index += 1) {
    hash ^= seed.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  const numericSeed = Math.abs(hash);
  const cameraZ = 6.2 - Math.min(1.1, phase * 0.06);

  return (
    <div style={{
      position: 'absolute',
      left: 0,
      right: 0,
      top: 0,
      height: canvasHeight,
      opacity: intensity,
      pointerEvents: 'none',
    }}>
      <ThreeCanvas
        width={width}
        height={canvasHeight}
        camera={{ fov: 44, position: [0, 0.65, cameraZ] }}
        gl={{ alpha: true, antialias: true }}
      >
        <fog attach="fog" args={['#05080F', 7, 15]} />
        <ambientLight intensity={0.85} />
        <pointLight position={[3, 4, 4]} intensity={2.8} color={accentColor} />
        <pointLight position={[-4, -2, 3]} intensity={1.4} color="#38BDF8" />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.78, 0]}>
          <planeGeometry args={[24, 24]} />
          <meshStandardMaterial color="#08111C" roughness={0.82} metalness={0.18} />
        </mesh>
        <gridHelper args={[24, 24, accentColor, '#16304A']} position={[0, -1.77, 0]} />
        <mesh position={[0, 0.4, -4]}>
          <torusGeometry args={[3.1, 0.018, 8, 96]} />
          <meshBasicMaterial color={accentColor} transparent opacity={0.6} />
        </mesh>
        <mesh position={[0, 0.4, -4.4]} rotation={[0.4, 0, phase * 0.12]}>
          <torusGeometry args={[2.35, 0.012, 8, 96]} />
          <meshBasicMaterial color="#38BDF8" transparent opacity={0.45} />
        </mesh>
        {Array.from({ length: 9 }).map((_, index) => (
          <mesh
            key={index}
            position={[
              Math.sin(index * 2.4 + numericSeed) * 3.4,
              Math.cos(index * 1.7) * 1.8 + 0.4,
              -3.6 - (index % 3),
            ]}
          >
            <sphereGeometry args={[0.045 + (index % 3) * 0.012, 10, 10]} />
            <meshBasicMaterial color={index % 2 ? accentColor : '#E2E8F0'} />
          </mesh>
        ))}
        <CharacterBillboard pose={pose} accent={accentColor} phase={phase} seed={numericSeed} />
      </ThreeCanvas>
    </div>
  );
};
