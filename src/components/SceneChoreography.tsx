import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { craftTransform, ease, keyframeValue } from '../choreography/keyframes';
import type { PatternInterrupt, SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';

/**
 * Editor-level shot choreography.
 *
 * Single consumer of the keyframe plan from scripts/viral_craft.py. It applies
 * entry, camera drift, beat punch, the mid-scene hard cut and grade shift, all
 * retention resets (hook window / middle / final turn) and the exit rise.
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
  mood?: string;
  effects?: string[];
}> = ({
  children,
  sceneIndex,
  sceneStartSec,
  durationInFrames,
  cameraMotion = 'zoom_in',
  beatTimestamps = [],
  craft,
  accentColor = '#00D4FF',
  mood = '',
  effects = [],
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const atSec = sceneStartSec + frame / fps;
  // The closing shot rhymes with the hook: its exit rise is removed, so the
  // final frame is the same framing the viewer started on.
  const loopReturn = Boolean(craft?.loopRhyme);
  const motionCraft = loopReturn && craft
    ? {
      ...craft,
      keyframes: craft.keyframes.filter(
        (item) => item.label !== 'exit' && item.label !== 'loop_return'
      ),
    }
    : craft;
  const motion = craftTransform(motionCraft, atSec);

  // The authored punch beat is also the two-shot boundary: a hard cut in
  // transform, with a small grade shift so the cut is legible on similar media.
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

  const moodText = mood.toLowerCase();
  let grade = 'contrast(1.04) saturate(1.02)';
  if (/premium|quiet|minimal/.test(moodText)) grade = 'contrast(1.02) saturate(0.9)';
  else if (/high.energy|kinetic|energetic/.test(moodText)) grade = 'contrast(1.12) saturate(1.16)';
  else if (/analytical|cool|data/.test(moodText)) grade = 'contrast(1.08) saturate(0.88) hue-rotate(-4deg)';
  else if (/warm|documentary/.test(moodText)) grade = 'sepia(0.08) contrast(1.05)';
  if (effects.some((item) => /grain|film/i.test(item))) grade += ' brightness(0.99)';

  const scale = (1 + (motion.scale - 1) * 0.55) * (afterCut && !loopReturn ? 1.035 : 1);
  const translateX = motion.x * width * 0.28 + (afterCut ? width * 0.012 : 0);
  const translateY = motion.y * height * 0.28;
  const rawRotate = keyframeValue(craft?.keyframes, 'rotate', atSec, 0);

  const events: Array<{ event: PatternInterrupt; progress: number }> = [];
  const allEvents: PatternInterrupt[] = [
    ...(craft?.interrupt ? [craft.interrupt] : []),
    ...(craft?.resets ?? []),
  ];
  for (const event of allEvents) {
    const elapsed = atSec - event.atSec;
    const span = Math.max(0.001, event.durationSec);
    if (elapsed >= 0 && elapsed <= span) {
      events.push({ event, progress: elapsed / span });
    }
  }

  let holdDim = 1;
  const overlays: React.ReactNode[] = [];
  events.forEach(({ event, progress }, index) => {
    const { style, intensity } = event;
    const p = ease('easeInOutCubic', progress);
    if (style === 'flash') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          backgroundColor: '#FFFFFF',
          opacity: (1 - progress) * 0.42 * intensity,
          zIndex: 31,
          pointerEvents: 'none',
        }} />
      );
    } else if (style === 'wipe' || style === 'particle_wipe') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          background: style === 'particle_wipe'
            ? `radial-gradient(circle at 30% 50%, ${accentColor} 0%, transparent 62%)`
            : accentColor,
          opacity: 0.28 * intensity,
          zIndex: 31,
          pointerEvents: 'none',
          clipPath: `inset(0 0 0 ${(1 - p) * 100}%)`,
        }} />
      );
    } else if (style === 'whip_pan') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          zIndex: 31,
          pointerEvents: 'none',
          background: `linear-gradient(90deg, transparent, ${accentColor}, transparent)`,
          opacity: (1 - Math.abs(progress - 0.5) * 2) * 0.32 * intensity,
          transform: `translateX(${(progress - 0.5) * width * 1.6}px)`,
        }} />
      );
    } else if (style === 'masked_reveal') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          backgroundColor: '#05080F',
          opacity: 0.55 * intensity,
          zIndex: 31,
          pointerEvents: 'none',
          clipPath: `inset(0 ${p * 100}% 0 0)`,
        }} />
      );
    } else if (style === 'object_pop') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          zIndex: 31,
          pointerEvents: 'none',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <div style={{
            width: width * 0.16,
            height: width * 0.16,
            borderRadius: width * 0.04,
            border: `${Math.max(2, width * 0.006)}px solid ${accentColor}`,
            transform: `scale(${0.4 + p * 0.9}) rotate(${p * 18}deg)`,
            opacity: (1 - progress) * 0.8 * intensity,
          }} />
        </AbsoluteFill>
      );
    } else if (style === 'hold') {
      holdDim = 1 - 0.12 * intensity;
    } else {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          backgroundColor: accentColor,
          opacity: 0.14 * intensity,
          zIndex: 31,
          pointerEvents: 'none',
        }} />
      );
    }
  });

  return (
    <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: '#000000' }}>
      <AbsoluteFill
        style={{
          transform: `scale(${scale}) translate(${translateX}px, ${translateY}px) rotate(${rawRotate * 0.6}deg)`,
          opacity: motion.opacity * holdDim,
          transformOrigin: '50% 50%',
          filter: afterCut ? `${grade} contrast(1.06)` : grade,
        }}
      >
        {children}
      </AbsoluteFill>
      {overlays}
      {/* Keeps the authored scene identity visible to debugging overlays. */}
      <div style={{ display: 'none' }} data-scene-index={sceneIndex} data-frames={durationInFrames} data-beats={beatTimestamps.length} />
    </AbsoluteFill>
  );
};
