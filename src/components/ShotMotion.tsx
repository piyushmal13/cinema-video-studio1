import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';
import type { CameraMotion } from '../types';

/**
 * Continuous editorial camera move for the type layer.
 *
 * Background media already gets a slow push/pan from CinemaBackdrop. Type-only
 * scenes previously finished their word reveal and then sat completely still
 * for the rest of the shot. This wrapper keeps the whole composition alive
 * without changing the authored layout, and it is intentionally too subtle to
 * disturb OCR or safe margins.
 */
export const ShotMotion: React.FC<{
  children: React.ReactNode;
  sceneIndex: number;
  durationInFrames: number;
  cameraMotion?: CameraMotion;
  accent?: boolean;
}> = ({ children, sceneIndex, durationInFrames, cameraMotion = 'zoom_in', accent = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const duration = Math.max(1, durationInFrames);
  const progress = Math.max(0, Math.min(1, frame / duration));
  const travel = cameraMotion === 'pan_left' || cameraMotion === 'pan_right' ? 1.9 : 1;
  const baseScale = accent ? 1.006 : 1.003;
  const endScale = accent ? 1.036 : 1.022;
  const scale = cameraMotion === 'zoom_out'
    ? interpolate(progress, [0, 1], [endScale, baseScale])
    : interpolate(progress, [0, 1], [baseScale, endScale]);
  const x = noise2D(`shot-x-${sceneIndex}`, frame / (fps * 2.6), 0) * 3.4 * travel;
  const y = noise2D(`shot-y-${sceneIndex}`, sceneIndex + 11, frame / (fps * 2.6)) * 3.4;
  const rotate = noise2D(`shot-r-${sceneIndex}`, frame / (fps * 3.2), 5) * 0.12;

  return (
    <AbsoluteFill
      style={{
        transform: `translate(${x}px, ${y}px) scale(${scale}) rotate(${rotate}deg)`,
        transformOrigin: '50% 42%',
        pointerEvents: 'none',
        zIndex: 25,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
