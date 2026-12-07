import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';

/**
 * Lightweight 3D motion stage for vertical reels.
 *
 * Public 2026 animation trends repeatedly show 2D characters/elements inside
 * a 3D environment and oddly satisfying rotating objects. A full WebGL scene
 * is unnecessary for a background beat, so this uses CSS perspective with
 * deterministic frame-driven rotation: no external assets, no GPU checkpoint,
 * and it renders identically on every Remotion worker.
 */
export const Hybrid3DStage: React.FC<{
  seed?: string;
  accentColor: string;
  intensity?: number;
}> = ({ seed = '', accentColor, intensity = 0.55 }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  let hash = 2166136261;
  for (let index = 0; index < seed.length; index += 1) {
    hash ^= seed.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  const value = Math.abs(hash);
  const rings = 3 + (value % 3);
  const tilt = (value % 2 === 0 ? 1 : -1) * (14 + (value % 10));
  const spin = frame * (0.28 + (value % 5) * 0.04);
  const bob = Math.sin(frame / 34) * height * 0.012;
  const cubeSize = Math.min(width, height) * 0.34;

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', opacity: intensity, overflow: 'hidden' }}>
      <div style={{
        position: 'absolute',
        left: '50%',
        top: '44%',
        width: 0,
        height: 0,
        perspective: 900,
        transform: `translate(-50%, -50%) translateY(${bob}px)`,
      }}>
        <div style={{
          position: 'absolute',
          width: cubeSize,
          height: cubeSize,
          transformStyle: 'preserve-3d',
          transform: `rotateX(${tilt}deg) rotateY(${spin}deg) rotateZ(${spin * 0.18}deg)`,
        }}>
          {[0, 1, 2, 3, 4, 5].map((face) => (
            <div key={face} style={{
              position: 'absolute',
              inset: 0,
              border: `${Math.max(1, width * 0.0025)}px solid ${face % 2 ? accentColor : '#E2E8F0'}`,
              background: face % 2 ? `${accentColor}12` : 'transparent',
              transform: [
                `rotateY(0deg) translateZ(${cubeSize / 2}px)`,
                `rotateY(180deg) translateZ(${cubeSize / 2}px)`,
                `rotateY(90deg) translateZ(${cubeSize / 2}px)`,
                `rotateY(-90deg) translateZ(${cubeSize / 2}px)`,
                `rotateX(90deg) translateZ(${cubeSize / 2}px)`,
                `rotateX(-90deg) translateZ(${cubeSize / 2}px)`,
              ][face],
            }} />
          ))}
        </div>
        {Array.from({ length: rings }).map((_, index) => (
          <div key={`ring-${index}`} style={{
            position: 'absolute',
            width: cubeSize * (1.5 + index * 0.32),
            height: cubeSize * (1.5 + index * 0.32),
            border: `${Math.max(1, width * 0.0018)}px solid ${accentColor}`,
            borderRadius: '50%',
            opacity: 0.22 - index * 0.04,
            transform: `translate(-50%, -50%) rotateX(${tilt + index * 8}deg) rotateY(${spin * (index % 2 ? -0.6 : 0.7)}deg)`,
          }} />
        ))}
      </div>
    </AbsoluteFill>
  );
};
