import React from 'react';
import { AbsoluteFill, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';
import { isLightPalette, useArtDirection, withAlpha } from '../artDirection';

/**
 * Film-finish layer driven by the production's art direction.
 *
 * Grain, scanlines, halftone, light leak, bloom, sweep and vignette are no
 * longer fixed "cinematic" constants: each production carries its own
 * atmosphere values, so an editorial paper reel and a terminal-lab reel finish
 * completely differently.
 */
export const EditorialAtmosphere: React.FC = () => {
  const ad = useArtDirection();
  const { atmosphere, palette } = ad;
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const destructive = atmosphere.key === 'clean_air' && atmosphere.grain < 0.02
    && atmosphere.sweep < 0.02 && atmosphere.vignette < 0.02 && atmosphere.bloom < 0.02;
  if (destructive) return null;

  const light = isLightPalette(ad);
  const seconds = frame / Math.max(1, fps);
  const sweepCycle = (frame % Math.round(fps * (5.5 - atmosphere.sweep * 2))) / Math.max(1, fps * (5.5 - atmosphere.sweep * 2));
  const sweepX = interpolate(sweepCycle, [0, 1], [-width * 0.9, width * 0.95]);
  const grainX = Math.round(noise2D('grain-x', frame / (fps * 0.75), 0) * 26);
  const grainY = Math.round(noise2D('grain-y', frame / (fps * 0.75), 5) * 26);
  const flicker = Math.max(0.012, atmosphere.grain * 0.55) + Math.abs(noise2D('grain-flicker', frame / fps, 2)) * 0.02;
  const grainOpacity = Math.max(0.015, Math.min(0.42, atmosphere.grain * 0.62 + flicker * 0.5));
  const scanOpacity = Math.max(0, Math.min(0.5, atmosphere.scanlines));
  const sweepOpacity = Math.max(0, Math.min(0.85, 0.22 + atmosphere.sweep));
  const vignetteOpacity = Math.max(0.05, Math.min(0.95, atmosphere.vignette));
  const halftoneOpacity = Math.max(0, Math.min(0.6, atmosphere.halftone));
  const leakOpacity = Math.max(0, Math.min(0.6, atmosphere.lightLeak));
  const bloomOpacity = Math.max(0, Math.min(0.55, atmosphere.bloom));
  const halftoneSize = 5 + Math.round(atmosphere.halftone * 8);
  const lineColor = light ? 'rgba(0,0,0,0.14)' : 'rgba(255,255,255,0.1)';
  const vignetteColor = light
    ? withAlpha(palette.background, 0.92)
    : 'rgba(2,4,8,1)';

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 20, overflow: 'hidden' }}>
      {scanOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            backgroundImage: `repeating-linear-gradient(0deg, ${lineColor} 0px, ${lineColor} 1px, transparent 1px, transparent 4px)`,
            backgroundPosition: `0 ${(frame * 0.35) % 4}px`,
            opacity: scanOpacity * 0.9,
            mixBlendMode: light ? 'multiply' : 'soft-light',
          }}
        />
      )}

      {grainOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            backgroundImage: `url(${staticFile('textures/grain.png')})`,
            backgroundRepeat: 'repeat',
            backgroundSize: '180px 180px',
            opacity: grainOpacity,
            transform: `translate(${grainX}px, ${grainY}px)`,
            mixBlendMode: light ? 'multiply' : 'overlay',
          }}
        />
      )}

      {halftoneOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            backgroundImage: `radial-gradient(circle, ${withAlpha(light ? palette.ink : palette.highlight, 0.55)} 0 1.4px, transparent 1.8px)`,
            backgroundSize: `${halftoneSize}px ${halftoneSize}px`,
            backgroundPosition: `${(frame * 0.12) % halftoneSize}px ${(frame * 0.08) % halftoneSize}px`,
            opacity: halftoneOpacity,
            mixBlendMode: light ? 'multiply' : 'screen',
            maskImage: 'radial-gradient(ellipse at 52% 44%, black 0%, transparent 78%)',
          }}
        />
      )}

      {bloomOpacity > 0.01 && (
        <AbsoluteFill
          style={{
            background: `radial-gradient(ellipse at ${ad.background.angle > 150 ? '68%' : '32%'} ${30 + (ad.background.angle % 20)}%, ${withAlpha(palette.accent, 0.32)} 0%, transparent ${42 + atmosphere.bloom * 28}%)`,
            opacity: bloomOpacity,
            mixBlendMode: light ? 'soft-light' : 'screen',
          }}
        />
      )}

      {leakOpacity > 0.01 && (
        <div
          style={{
            position: 'absolute',
            right: '-18%',
            top: '-16%',
            width: '62%',
            height: '58%',
            borderRadius: '50%',
            background: `radial-gradient(circle, ${withAlpha(palette.accent2, 0.58)} 0%, ${withAlpha(palette.accent2, 0.18)} 38%, transparent 72%)`,
            opacity: leakOpacity * (0.7 + 0.3 * Math.sin(seconds * 0.8)),
            filter: 'blur(22px)',
            mixBlendMode: light ? 'multiply' : 'screen',
            transform: `translate(${Math.sin(seconds * 0.4) * 26}px, ${Math.cos(seconds * 0.35) * 18}px)`,
          }}
        />
      )}

      {atmosphere.sweep > 0.01 && (
        <div
          style={{
            position: 'absolute',
            top: '-20%',
            bottom: '-20%',
            width: '42%',
            left: 0,
            transform: `translateX(${sweepX}px) rotate(8deg)`,
            background: light
              ? 'linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.05) 34%, rgba(255,255,255,0.28) 50%, rgba(255,255,255,0.05) 66%, transparent 100%)'
              : `linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.028) 34%, ${withAlpha(palette.highlight, 0.13)} 50%, rgba(255,255,255,0.028) 66%, transparent 100%)`,
            opacity: sweepOpacity,
            mixBlendMode: light ? 'soft-light' : 'screen',
          }}
        />
      )}

      {atmosphere.vignette > 0.01 && (
        <AbsoluteFill
          style={{
            background: light
              ? `radial-gradient(ellipse at 50% 43%, transparent 42%, ${withAlpha(vignetteColor, 0.16)} 74%, ${withAlpha(vignetteColor, 0.5)} 100%)`
              : `radial-gradient(ellipse at 50% 43%, transparent 38%, ${withAlpha(vignetteColor, 0.22)} 68%, ${withAlpha(vignetteColor, 0.68)} 100%)`,
            opacity: vignetteOpacity,
          }}
        />
      )}

      {atmosphere.signatureLayer && (
        <div
          style={{
            position: 'absolute',
            inset: '2.4%',
            border: `1px solid ${withAlpha(light ? palette.ink : palette.highlight, 0.1)}`,
            pointerEvents: 'none',
            opacity: 0.65,
          }}
        />
      )}
    </AbsoluteFill>
  );
};
