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
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const duration = Math.max(2, durationInFrames);
  const currentSec = sceneStartSec + frame / fps;
  const sceneDurationSec = duration / fps;
  const midpoint = sceneStartSec + sceneDurationSec * 0.5;

  const candidates = beatTimestamps.filter(
    (time) =>
      time > sceneStartSec + sceneDurationSec * 0.28 &&
      time < sceneStartSec + sceneDurationSec * 0.74,
  );
  const beatBoundary = candidates.length
    ? candidates.reduce((best, time) =>
        Math.abs(time - midpoint) < Math.abs(best - midpoint) ? time : best)
    : midpoint;
  const boundaryFrame = Math.max(
    6,
    Math.min(duration - 6, Math.round((beatBoundary - sceneStartSec) * fps)),
  );

  const secondShot = frame >= boundaryFrame;
  const localFrame = secondShot ? frame - boundaryFrame : frame;
  const shotFrames = Math.max(1, secondShot ? duration - boundaryFrame : boundaryFrame);
  const progress = Math.max(0, Math.min(1, localFrame / shotFrames));

  const zoomOut = cameraMotion === 'zoom_out';
  const shotStartScale = secondShot ? (zoomOut ? 1.02 : 1.075) : (zoomOut ? 1.075 : 1.0);
  const shotEndScale = secondShot ? (zoomOut ? 1.075 : 1.02) : (zoomOut ? 1.0 : 1.055);
  const scale = interpolate(progress, [0, 1], [shotStartScale, shotEndScale]);

  const panTravel = cameraMotion === 'pan_left' || cameraMotion === 'pan_right' ? 3.2 : 1.4;
  const direction = secondShot ? -1 : 1;
  const panX = direction * panTravel * progress;
  const panY = (secondShot ? -1 : 1) * 0.7 * progress;

  let beatPulse = 0;
  if (beatTimestamps.length) {
    let nearest = Number.POSITIVE_INFINITY;
    for (const time of beatTimestamps) {
      if (time <= currentSec + 0.4 && Math.abs(time - currentSec) < Math.abs(nearest - currentSec)) {
        nearest = time;
      }
    }
    beatPulse = Math.max(0, 1 - Math.abs(nearest - currentSec) / 0.11) * 0.014;
  }

  const grade = secondShot
    ? 'contrast(1.03) saturate(0.97) brightness(0.99)'
    : `contrast(1.05) saturate(1.04) brightness(1.01)`;

  // The seed keeps neighbouring scenes from sharing an identical sub-shot split.
  const originX = 48 + ((sceneIndex * 7) % 9);
  const originY = 46 + ((sceneIndex * 5) % 7);

  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          transform: `translate(${panX}%, ${panY}%) scale(${scale + beatPulse})`,
          transformOrigin: `${originX}% ${originY}%`,
          filter: grade,
          backfaceVisibility: 'hidden',
        }}
      >
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
