import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { craftTransform, ease } from '../choreography/keyframes';
import type { SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';

/**
 * Editorial motion for the type layer.
 *
 * The scene-wide choreography lives in SceneChoreography. This wrapper applies
 * only a tiny echo of that motion to copy so words stay inside safe margins and
 * OCR remains stable, while a hook still arrives with visible energy on frame
 * one instead of popping in as a static card.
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
  const atSec = sceneStartSec + frame / fps;
  const motion = craftTransform(craft, atSec);
  const hookReveal = craft?.role === 'hook'
    ? ease('easeOutBack', Math.min(1, Math.max(0, (atSec - sceneStartSec) / 0.3)))
    : 1;

  const scale = 1 + (motion.scale - 1) * 0.22;
  const translateX = motion.x * width * 0.07;
  const translateY = motion.y * width * 0.07;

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
