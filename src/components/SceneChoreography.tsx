import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { craftTransform, ease, keyframeValue } from '../choreography/keyframes';
import type { SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';

/**
 * Editor-level shot choreography.
 *
 * This is the single consumer of the keyframe plan produced by
 * scripts/viral_craft.py. It applies the authored entry, camera drift, beat
 * punch, pattern interrupt and exit rise to the whole shot, so the edit is the
 * same data the producer wrote into video_data.json rather than a set of
 * unrelated per-component guesses.
 */
export const SceneChoreography: React.FC<{
  children: React.ReactNode;
  sceneIndex: number;
  sceneStartSec: number;
  durationInFrames: number;
  cameraMotion?: CameraMotion;
  beatTimestamps?: number[];
  craft?: SceneCraft;
  accentColor?: string;
}> = ({
  children,
  sceneIndex,
  sceneStartSec,
  durationInFrames,
  cameraMotion = 'zoom_in',
  beatTimestamps = [],
  craft,
  accentColor = '#00D4FF',
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const atSec = sceneStartSec + frame / fps;
  const motion = craftTransform(craft, atSec);

  // CinemaBackdrop already carries a subtle camera grammar. Apply the authored
  // keyframes at a reduced amplitude here so the two layers compose instead of
  // multiplying into a shake.
  // A true mid-scene cut: the authored punch beat is also the two-shot
  // boundary. The transform jumps once (no dissolve padding), giving the
  // viewer the rhythm of a second camera without a second media asset.
  const punch = craft?.keyframes.find((item) => item.label === 'punch_in');
  const cutAtSec = punch
    ? punch.atSec + 0.10
    : (() => {
      const middle = beatTimestamps.filter((beat) =>
        beat > sceneStartSec + 0.6 && beat < sceneStartSec + (durationInFrames / fps) - 0.6
      );
      return middle.length ? middle[Math.floor(middle.length / 2)] : Number.POSITIVE_INFINITY;
    })();
  const afterCut = atSec >= cutAtSec;
  const cutScale = afterCut ? 1.035 : 1;
  const cutShift = afterCut ? width * 0.012 : 0;

  const scale = (1 + (motion.scale - 1) * 0.55) * cutScale;
  const translateX = motion.x * width * 0.28 + cutShift;
  const translateY = motion.y * height * 0.28;
  const rawRotate = keyframeValue(craft?.keyframes, 'rotate', atSec, 0);

  const interrupt = craft?.interrupt;
  let interruptOpacity = 0;
  let interruptBackground = accentColor;
  if (interrupt) {
    const elapsed = atSec - interrupt.atSec;
    const span = Math.max(0.001, interrupt.durationSec);
    if (elapsed >= 0 && elapsed <= span) {
      const progress = elapsed / span;
      if (interrupt.style === 'flash') {
        interruptOpacity = (1 - progress) * 0.42 * interrupt.intensity;
        interruptBackground = '#FFFFFF';
      } else if (interrupt.style === 'wipe') {
        interruptOpacity = 0.22 * interrupt.intensity;
        interruptBackground = accentColor;
      } else if (interrupt.style === 'hold') {
        interruptOpacity = 0.08 * interrupt.intensity;
        interruptBackground = '#05080F';
      } else {
        interruptOpacity = 0.16 * interrupt.intensity;
        interruptBackground = accentColor;
      }
    }
  }

  const wipeProgress = interrupt?.style === 'wipe'
    ? ease('easeInOutCubic', Math.min(1, Math.max(0, (atSec - interrupt.atSec) / Math.max(0.001, interrupt.durationSec))))
    : 0;

  return (
    <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: '#000000' }}>
      <AbsoluteFill
        style={{
          transform: `scale(${scale}) translate(${translateX}px, ${translateY}px) rotate(${rawRotate * 0.6}deg)`,
          opacity: motion.opacity,
          transformOrigin: '50% 50%',
          filter: afterCut ? 'contrast(1.06) saturate(1.04)' : undefined,
        }}
      >
        {children}
      </AbsoluteFill>
      {interruptOpacity > 0 ? (
        <AbsoluteFill
          style={{
            backgroundColor: interruptBackground,
            opacity: interruptOpacity,
            zIndex: 30,
            pointerEvents: 'none',
            clipPath: interrupt?.style === 'wipe'
              ? `inset(0 0 0 ${(1 - wipeProgress) * 100}%)`
              : undefined,
          }}
        />
      ) : null}
      {/* Keeps the authored scene identity visible to debugging overlays. */}
      <div style={{ display: 'none' }} data-scene-index={sceneIndex} data-frames={durationInFrames} data-beats={beatTimestamps.length} />
    </AbsoluteFill>
  );
};
