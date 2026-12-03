import React from 'react';
import { AbsoluteFill, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';

/**
 * A restrained, frame-driven film-finish layer.
 *
 * The old render could be technically moving yet read as a static slide deck:
 * dark cards, one type reveal, then a hold. Grain drift, scanlines, a light
 * sweep and a vignette give every shot a continuous photographic pulse without
 * competing with the headline or karaoke captions.
 */
export const EditorialAtmosphere: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const sweepCycle = (frame % Math.round(fps * 5.5)) / Math.max(1, fps * 5.5);
  const sweepX = interpolate(sweepCycle, [0, 1], [-width * 0.9, width * 0.95]);
  const grainX = Math.round(noise2D('grain-x', frame / (fps * 0.75), 0) * 26);
  const grainY = Math.round(noise2D('grain-y', frame / (fps * 0.75), 5) * 26);
  const flicker = 0.018 + Math.abs(noise2D('grain-flicker', frame / fps, 2)) * 0.012;

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 20, overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          backgroundImage: 'repeating-linear-gradient(0deg, rgba(255,255,255,0.09) 0px, rgba(255,255,255,0.09) 1px, transparent 1px, transparent 4px)',
          backgroundPosition: `0 ${(frame * 0.35) % 4}px`,
          opacity: 0.16,
          mixBlendMode: 'soft-light',
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: `url(${staticFile('textures/grain.png')})`,
          backgroundRepeat: 'repeat',
          backgroundSize: '180px 180px',
          opacity: flicker,
          transform: `translate(${grainX}px, ${grainY}px)`,
          mixBlendMode: 'overlay',
        }}
      />
      <div
        style={{
          position: 'absolute',
          top: '-20%',
          bottom: '-20%',
          width: '42%',
          left: 0,
          transform: `translateX(${sweepX}px) rotate(8deg)`,
          background: 'linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.028) 34%, rgba(255,255,255,0.085) 50%, rgba(255,255,255,0.028) 66%, transparent 100%)',
          opacity: 0.7,
          mixBlendMode: 'screen',
        }}
      />
      <AbsoluteFill
        style={{
          background: 'radial-gradient(ellipse at 50% 43%, transparent 38%, rgba(3,6,10,0.20) 68%, rgba(2,4,8,0.62) 100%)',
          opacity: 0.9,
        }}
      />
    </AbsoluteFill>
  );
};
