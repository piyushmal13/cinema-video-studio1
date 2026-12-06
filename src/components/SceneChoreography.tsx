import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { CameraMotion } from '../types';

/**
 * Editor-level shot choreography.
 *
 * A single still or clip held for five seconds reads as a slide, even when the
 * pixels move slightly. This wrapper cuts each authored scene into two physical
 * shots at the nearest music beat, gives each shot its own punch-in/pan and
 * grade, and adds a short scale pulse on beats. The boundary is a true cut: the
 * transform jumps, with no dissolve padding.
 */
export const SceneChoreography: React.FC<{
  children: React.ReactNode;
  sceneIndex: number;
  sceneStartSec: number;
  durationInFrames: number;
  cameraMotion?: CameraMotion;
  beatTimestamps?: number[];
}> = ({
  children,
  sceneIndex,
  sceneStartSec,
  durationInFrames,
  cameraMotion = 'zoom_in',
  beatTimestamps = [],
}) => {
  // Frames are authored per scene now; the old mid-scene punch-in jumped the
  // whole composition on a beat and read as a shake. Keep one stable plate.
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
