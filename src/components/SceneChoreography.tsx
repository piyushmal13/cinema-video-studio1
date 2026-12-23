import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ease } from '../choreography/keyframes';
import type { PatternInterrupt, SceneCraft } from '../choreography/keyframes';
import type { CameraMotion } from '../types';
import { isLightPalette, mixColors, useArtDirection } from '../artDirection';

/** Apply timed graphic accents while the media and title layers animate independently. */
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
  beatTimestamps = [],
  craft,
  accentColor = '#00D4FF',
  mood = '',
  effects = [],
}) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const flashColor = ad.palette.highlight || '#FFFFFF';
  const darkColor = light ? ad.palette.ink : mixColors(ad.palette.background, '#000000', 0.3);
  const atSec = sceneStartSec + frame / fps;
  const moodText = mood.toLowerCase();
  let grade = 'contrast(1.04) saturate(1.02)';
  if (/premium|quiet|minimal/.test(moodText)) grade = 'contrast(1.02) saturate(0.9)';
  else if (/high.energy|kinetic|energetic/.test(moodText)) grade = 'contrast(1.12) saturate(1.16)';
  else if (/analytical|cool|data/.test(moodText)) grade = 'contrast(1.08) saturate(0.88) hue-rotate(-4deg)';
  else if (/warm|documentary/.test(moodText)) grade = 'sepia(0.08) contrast(1.05)';
  if (effects.some((item) => /grain|film/i.test(item))) grade += ' brightness(0.99)';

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

  const overlays: React.ReactNode[] = [];
  events.forEach(({ event, progress }, index) => {
    const { style, intensity } = event;
    const p = ease('easeInOutCubic', progress);
    if (style === 'flash') {
      overlays.push(
        <AbsoluteFill key={`fx-${index}`} style={{
          backgroundColor: flashColor,
          opacity: (1 - progress) * (light ? 0.22 : 0.42) * intensity,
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
          backgroundColor: darkColor,
          opacity: 0.55 * intensity,
          zIndex: 31,
          pointerEvents: 'none',
          clipPath: `inset(0 ${p * 100}% 0 0)`,
        }} />
      );
    } else if (style !== 'hold' && style !== 'object_pop') {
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
    <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: ad.palette.background }}>
      <AbsoluteFill
        style={{
          filter: grade,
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
