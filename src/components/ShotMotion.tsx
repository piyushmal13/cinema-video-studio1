import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { easingFor, sceneRevealFor, useArtDirection } from '../artDirection';
import type { SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';

/**
 * Editorial motion for the type layer.
 *
 * This wrapper gives copy a brief entrance and then holds it still while the
 * media camera and scene accents move independently. The entrance shape and
 * easing follow the production's art direction (rise / mask / wipe / blur /
 * scale / tracking).
 */
export const ShotMotion: React.FC<{
  children: React.ReactNode;
  sceneIndex: number;
  sceneStartSec: number;
  durationInFrames: number;
  cameraMotion?: CameraMotion;
  accent?: boolean;
  craft?: SceneCraft;
}> = ({
  children,
  sceneIndex,
  sceneStartSec,
  durationInFrames,
  cameraMotion = 'zoom_in',
  accent = false,
  craft,
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const ad = useArtDirection();
  const reveal = sceneRevealFor(ad, undefined, sceneIndex);
  // Copy settles independently from camera punches, so small interface labels
  // keep one stable raster position during their reading hold.
  const raw = Math.min(1, Math.max(0, frame / (fps * 0.24)));
  const entrance = interpolate(raw, [0, 1], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: easingFor(ad.motion.easing),
  });
  const hookReveal = craft?.role === 'hook' ? 0.6 + entrance * 0.4 : 1;
  const scale = reveal === 'scale' ? 0.94 + entrance * 0.06 : 1;
  const translateX = reveal === 'wipe' ? (1 - entrance) * -width * 0.04 : 0;
  const translateY = reveal === 'rise' || reveal === 'mask'
    ? (1 - entrance) * Math.min(14, width * 0.013)
    : 0;
  const blur = reveal === 'blur' ? `blur(${(1 - entrance) * 8}px)` : undefined;

  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 25,
        transform: `scale(${scale}) translate(${translateX}px, ${translateY}px)`,
        opacity: hookReveal,
        transformOrigin: '50% 45%',
        filter: blur,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
