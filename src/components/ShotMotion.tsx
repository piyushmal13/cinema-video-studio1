import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame } from 'remotion';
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
  // The type layer is pinned. Any per-frame translate/scale here was felt as
  // the whole video shaking, and even a slow drift made small copy crawl.
  return (
    <AbsoluteFill
      style={{
        pointerEvents: 'none',
        zIndex: 25,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
