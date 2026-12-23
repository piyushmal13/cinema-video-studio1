import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';
import { isLightPalette, useArtDirection, withAlpha } from '../artDirection';
import { ArtMotif } from './ArtMotif';

/**
 * Ambient production signature.
 *
 * The old version drew the same perspective grid, corner box, scanline and
 * film-gate rails on every reel. This version echoes the art direction's own
 * motif and palette, so the signature belongs to this film's visual world and
 * disappears entirely when the art direction does not call for one.
 */
export const ProductionSignature: React.FC<{
  primaryMotif?: string;
  accentColor?: string;
  sceneIndex?: number;
}> = ({ primaryMotif, accentColor, sceneIndex = 0 }) => {
  const ad = useArtDirection();
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  if (!ad.graphics.signature && !ad.atmosphere.signatureLayer) return null;

  const accent = accentColor || ad.palette.accent;
  const light = isLightPalette(ad);
  const seconds = frame / Math.max(1, fps);
  const cycle = (seconds % 7) / 7;
  const driftX = Math.round(noise2D('sig-base-x', frame / (fps * 3.2), 0) * 10);
  const driftY = Math.round(noise2D('sig-base-y', 7, frame / (fps * 3.2)) * 8);
  const motif = primaryMotif || ad.graphics.motif || 'grid';

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 15, overflow: 'hidden' }}>
      <ArtMotif
        motif={motif}
        accent={accent}
        accent2={ad.palette.accent2}
        intensity={(ad.graphics.intensity || 0.5) * 0.52}
        seed={(ad.signature.length * 13) + (sceneIndex + 1) * 29 + motif.length * 7}
        style={{
          transform: `translate(${driftX}px, ${driftY}px) scale(1.04)`,
        }}
      />

      {ad.atmosphere.signatureLayer && (
        <>
          <div
            style={{
              position: 'absolute',
              top: '-20%',
              bottom: '-20%',
              width: '32%',
              left: 0,
              transform: `translateX(${interpolate(cycle, [0, 1], [-width * 0.5, width * 1.15])}px) rotate(3deg)`,
              background: `linear-gradient(90deg, transparent, ${withAlpha(ad.palette.highlight, 0.05)} 35%, ${withAlpha(accent, 0.09)} 50%, transparent)`,
              mixBlendMode: light ? 'soft-light' : 'screen',
              opacity: Math.max(0.25, ad.atmosphere.sweep),
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: 0,
              right: 0,
              height: 1,
              top: `${(frame * (0.55 + ad.graphics.intensity * 0.8)) % 100}%`,
              background: `linear-gradient(90deg, transparent, ${withAlpha(accent, 0.3)} 30%, ${withAlpha(accent, 0.55)} 50%, transparent)`,
              opacity: 0.35,
            }}
          />
          <div
            style={{
              position: 'absolute',
              right: '5%',
              bottom: '5.2%',
              fontFamily: ad.typography.labelFamily,
              fontSize: 9,
              letterSpacing: '0.16em',
              color: withAlpha(ad.palette.ink, 0.36),
              textTransform: 'uppercase',
              opacity: 0.75,
            }}
          >
            {ad.familyLabel} · {ad.signature.replace(/^ad2_/, '').slice(0, 7)}
          </div>
        </>
      )}
    </AbsoluteFill>
  );
};
