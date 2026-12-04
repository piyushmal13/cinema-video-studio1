import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';

/**
 * Per-production motion signature.
 *
 * The creative director selects a three-motif family for each film and stores
 * it in video_data.json. Reusing the same grain-and-sweep finish on every reel
 * made different stories feel like the same template; these motifs change the
 * film's ambient motion language while staying behind the type layer and clear
 * of the caption band. Everything is drawn from shapes, never rendered text, so
 * the OCR collision gate is unaffected.
 */
export const ProductionSignature: React.FC<{
  motifs?: string[];
  accentColor: string;
}> = ({ motifs = [], accentColor }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const active = new Set(motifs);
  const cycle = (frame % Math.round(fps * 7)) / Math.max(1, fps * 7);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 19, overflow: 'hidden' }}>
      {active.has('grid_perspective') && (
        <div
          style={{
            position: 'absolute',
            left: '-25%',
            right: '-25%',
            bottom: '-12%',
            height: '46%',
            backgroundImage: `linear-gradient(${accentColor}26 1px, transparent 1px), linear-gradient(90deg, ${accentColor}26 1px, transparent 1px)`,
            backgroundSize: '64px 42px',
            transform: 'perspective(520px) rotateX(58deg)',
            transformOrigin: '50% 100%',
            backgroundPosition: `0 ${(frame * 0.55) % 42}px`,
            opacity: 0.36,
            maskImage: 'linear-gradient(0deg, black 8%, transparent 82%)',
          }}
        />
      )}

      {active.has('corner_hud') && (
        <>
          {([
            { top: '3.2%', left: '4.5%', borderTop: `1px solid ${accentColor}`, borderLeft: `1px solid ${accentColor}` },
            { top: '3.2%', right: '4.5%', borderTop: `1px solid ${accentColor}`, borderRight: `1px solid ${accentColor}` },
            { bottom: '14.5%', left: '4.5%', borderBottom: `1px solid ${accentColor}`, borderLeft: `1px solid ${accentColor}` },
            { bottom: '14.5%', right: '4.5%', borderBottom: `1px solid ${accentColor}`, borderRight: `1px solid ${accentColor}` },
          ] as React.CSSProperties[]).map((corner, index) => (
            <div
              key={index}
              style={{
                position: 'absolute',
                width: 26,
                height: 26,
                opacity: 0.24 + Math.abs(noise2D(`hud-${index}`, frame / (fps * 1.8), 0)) * 0.18,
                ...corner,
              }}
            />
          ))}
        </>
      )}

      {active.has('light_sweep') && (
        <div
          style={{
            position: 'absolute',
            top: '-25%',
            bottom: '-25%',
            width: '34%',
            left: 0,
            transform: `translateX(${interpolate(cycle, [0, 1], [-width * 0.7, width * 1.05])}px) rotate(9deg)`,
            background: `linear-gradient(90deg, transparent, ${accentColor}0d 34%, ${accentColor}24 50%, ${accentColor}0d 66%, transparent)`,
            mixBlendMode: 'screen',
            opacity: 0.75,
          }}
        />
      )}

      {active.has('scanline') && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            height: 2,
            top: `${(frame * 1.15) % height}px`,
            background: `linear-gradient(90deg, transparent, ${accentColor}55, transparent)`,
            boxShadow: `0 0 18px ${accentColor}44`,
            opacity: 0.24,
          }}
        />
      )}

      {active.has('ticker_tape') && (
        <div
          style={{
            position: 'absolute',
            top: '11.5%',
            left: 0,
            right: 0,
            height: 10,
            opacity: 0.19,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              display: 'flex',
              gap: 7,
              width: width * 2.4,
              transform: `translateX(-${(frame * 0.85) % (width * 1.2)}px)`,
            }}
          >
            {Array.from({ length: 72 }).map((_, index) => (
              <span
                key={index}
                style={{
                  display: 'block',
                  width: index % 5 === 0 ? 34 : index % 3 === 0 ? 14 : 22,
                  height: 4,
                  marginTop: index % 4 === 0 ? 0 : 3,
                  background: accentColor,
                  borderRadius: 1,
                  opacity: 0.5 + (index % 4) * 0.12,
                }}
              />
            ))}
          </div>
        </div>
      )}

      {active.has('orbital_rings') && (
        <div
          style={{
            position: 'absolute',
            top: '-14%',
            right: '-28%',
            width: '74%',
            aspectRatio: '1',
            border: `1px solid ${accentColor}2e`,
            borderRadius: '50%',
            transform: `rotate(${frame * 0.18}deg)`,
            opacity: 0.7,
          }}
        >
          <div
            style={{
              position: 'absolute',
              inset: '14%',
              border: `1px solid ${accentColor}22`,
              borderRadius: '50%',
            }}
          />
          <div
            style={{
              position: 'absolute',
              top: '49.6%',
              left: '-4%',
              width: '8%',
              aspectRatio: '1',
              borderRadius: '50%',
              background: accentColor,
              opacity: 0.55,
              boxShadow: `0 0 22px ${accentColor}66`,
            }}
          />
        </div>
      )}

      {active.has('pulse_rings') && (
        <div style={{ position: 'absolute', top: '38%', left: '-18%', width: '52%', aspectRatio: '1' }}>
          {[0, 1, 2].map((ring) => {
            const phase = ((frame / (fps * 3.6)) + ring / 3) % 1;
            return (
              <div
                key={ring}
                style={{
                  position: 'absolute',
                  inset: `${phase * 26}%`,
                  border: `1px solid ${accentColor}`,
                  borderRadius: '50%',
                  opacity: (1 - phase) * 0.22,
                }}
              />
            );
          })}
        </div>
      )}

      {active.has('particle_field') && (
        <AbsoluteFill>
          {Array.from({ length: 18 }).map((_, index) => {
            const driftX = noise2D(`particle-x-${index}`, frame / (fps * 4.2), index) * 30;
            const driftY = noise2D(`particle-y-${index}`, frame / (fps * 5.1), index + 9) * 42;
            return (
              <span
                key={index}
                style={{
                  position: 'absolute',
                  left: `${6 + ((index * 37) % 88)}%`,
                  top: `${10 + ((index * 53) % 74)}%`,
                  width: index % 4 === 0 ? 3 : 2,
                  height: index % 4 === 0 ? 3 : 2,
                  borderRadius: '50%',
                  background: accentColor,
                  opacity: 0.12 + (index % 5) * 0.035,
                  transform: `translate(${driftX}px, ${driftY}px)`,
                }}
              />
            );
          })}
        </AbsoluteFill>
      )}

      {active.has('film_gate') && (
        <>
          {[0, 1].map((side) => (
            <div
              key={side}
              style={{
                position: 'absolute',
                top: '4.5%',
                bottom: '4.5%',
                [side === 0 ? 'left' : 'right']: '2.2%',
                width: 3,
                backgroundImage: `repeating-linear-gradient(180deg, ${accentColor}66 0 8px, transparent 8px 26px)`,
                opacity: 0.2,
              }}
            />
          ))}
        </>
      )}
    </AbsoluteFill>
  );
};
