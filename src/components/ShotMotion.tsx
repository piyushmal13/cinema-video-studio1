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
  const frame = useCurrentFrame();
  const duration = Math.max(1, durationInFrames);
  const progress = Math.max(0, Math.min(1, frame / duration));
  const travel = cameraMotion === 'pan_left' || cameraMotion === 'pan_right' ? 1.9 : 1;
  const baseScale = accent ? 1.006 : 1.003;
  const endScale = accent ? 1.036 : 1.022;
  const scale = cameraMotion === 'zoom_out'
    ? interpolate(progress, [0, 1], [endScale, baseScale])
    : interpolate(progress, [0, 1], [baseScale, endScale]);
  // Only a slow, monotonic push. Per-frame noise here moved the type layer by
  // several pixels every frame and made the entire film read as camera shake.
  const drift = interpolate(progress, [0, 1], [0, travel * 1.2]);

  return (
    <AbsoluteFill
      style={{
        transform: `translateX(${drift}px) scale(${scale})`,
        transformOrigin: '50% 42%',
        pointerEvents: 'none',
        zIndex: 25,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};
