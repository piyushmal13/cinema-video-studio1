import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ease } from '../choreography/keyframes';
import type { SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';

/**
 * Editorial motion for the type layer.
 *
 * This wrapper gives copy a brief entrance and then holds it still while the
 * media camera and scene accents move independently.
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
  // Copy settles independently from camera punches, so small interface labels
  // keep one stable raster position during their reading hold.
  const entrance = ease('easeOutCubic', Math.min(1, Math.max(0, frame / (fps * 0.24))));
  const hookReveal = craft?.role === 'hook' ? 0.6 + entrance * 0.4 : 1;
  const scale = 1;
  const translateX = 0;
  const translateY = (1 - entrance) * Math.min(14, width * 0.013);

  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 25,
        transform: `scale(${scale}) translate(${translateX}px, ${translateY}px)`,
        opacity: hookReveal,
        transformOrigin: '50% 45%',
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
