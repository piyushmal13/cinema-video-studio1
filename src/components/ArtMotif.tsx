import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  isLightPalette,
  mixColors,
  sceneMotifFor,
  useArtDirection,
  withAlpha,
} from '../artDirection';
import type { SceneItem } from '../types';

const clamp01 = (value: number) => Math.max(0, Math.min(1, value));

/**
 * Procedural art-direction motifs.
 *
 * These are intentionally independent of the old fixed overlays: the production's
 * art direction chooses the motif, its intensity, its palette and which motif
 * each scene carries. Nothing here loads external art, so every render stays
 * deterministic and fast.
 */
export const ArtMotif: React.FC<{
  motif?: string;
  accent?: string;
  accent2?: string;
  intensity?: number;
  seed?: number;
  style?: React.CSSProperties;
}> = ({ motif, accent, accent2, intensity, seed = 0, style }) => {
  const ad = useArtDirection();
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const seconds = frame / Math.max(1, fps);
  const chosen = String(motif || ad.graphics.motif || 'none');
  const primary = accent || ad.palette.accent;
  const secondary = accent2 || ad.palette.accent2;
  const highlight = ad.palette.highlight;
  const ink = ad.palette.ink;
  const strength = clamp01(intensity ?? ad.graphics.intensity ?? 0.5);
  const alpha = (value: number) => clamp01(value * (0.45 + strength * 0.9));
  const short = Math.max(width, height);
  const phase = (Math.abs(seed) % 97) / 97;

  if (!chosen || chosen === 'none') return null;

  const wrap: React.CSSProperties = {
    position: 'absolute',
    inset: 0,
    overflow: 'hidden',
    pointerEvents: 'none',
    ...style,
  };

  switch (chosen) {
    case 'diagonal': {
      const angle = ad.background.angle || 135;
      const shift = (frame * 0.55) % 48;
      return (
        <div style={{ ...wrap, opacity: alpha(0.42) }}>
          <AbsoluteFill style={{
            backgroundImage: `repeating-linear-gradient(${angle}deg, ${withAlpha(primary, 0.55)} 0px, ${withAlpha(primary, 0.55)} 2px, transparent 2px, transparent 46px)`,
            backgroundPosition: `${shift}px 0px`,
            maskImage: 'linear-gradient(140deg, black 0%, transparent 42%, black 100%)',
          }} />
          <div style={{
            position: 'absolute', width: '42%', height: '140%', top: '-20%',
            left: `${-30 + ((seconds * 7 + phase * 60) % 160)}%`,
            transform: `rotate(${angle - 90}deg)`,
            background: `linear-gradient(90deg, transparent, ${withAlpha(secondary, 0.3)}, transparent)`,
          }} />
        </div>
      );
    }
    case 'orbit': {
      const cx = width * (phase > 0.5 ? 0.72 : 0.28);
      const cy = height * (phase > 0.25 ? 0.66 : 0.32);
      const size = short * 0.72;
      return (
        <div style={{ ...wrap, opacity: alpha(0.55) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', inset: 0 }}>
            <defs>
              <radialGradient id={`orbit-glow-${chosen}-${seed}`}>
                <stop offset="0%" stopColor={primary} stopOpacity="0.32" />
                <stop offset="100%" stopColor={primary} stopOpacity="0" />
              </radialGradient>
            </defs>
            <circle cx={cx} cy={cy} r={size * 0.52} fill={`url(#orbit-glow-${chosen}-${seed})`} />
            {[0.28, 0.42, 0.58, 0.74, 0.92].map((scale, index) => {
              const rx = size * scale;
              const ry = rx * (0.44 + (index % 2) * 0.14);
              const dash = index % 2 ? '4 14' : undefined;
              return (
                <ellipse
                  key={index}
                  cx={cx}
                  cy={cy}
                  rx={rx}
                  ry={ry}
                  fill="none"
                  stroke={index % 3 === 0 ? secondary : primary}
                  strokeOpacity={0.2 + index * 0.06}
                  strokeWidth={index === 0 ? 2 : 1}
                  strokeDasharray={dash}
                  transform={`rotate(${(index % 2 ? -1 : 1) * (seconds * 3 + index * 12) + phase * 180} ${cx} ${cy})`}
                />
              );
            })}
            {[0, 1, 2, 3, 4, 5].map((index) => {
              const angle = seconds * (0.5 + index * 0.09) + index * 1.1 + phase * 6;
              const radius = size * (0.3 + (index % 3) * 0.18);
              const x = cx + Math.cos(angle) * radius;
              const y = cy + Math.sin(angle) * radius * 0.52;
              return (
                <g key={index}>
                  <circle cx={x} cy={y} r={5 + (index % 3) * 2} fill={index % 2 ? secondary : highlight} opacity={0.55} />
                  <circle cx={x} cy={y} r={15 + (index % 2) * 8} fill="none" stroke={primary} strokeOpacity={0.26} />
                </g>
              );
            })}
          </svg>
        </div>
      );
    }
    case 'halftone': {
      const size = 18 + Math.round((strength * 10) + (phase * 8));
      const drift = (frame * 0.22) % size;
      const light = isLightPalette(ad);
      return (
        <div style={{ ...wrap, opacity: alpha(0.38) }}>
          <AbsoluteFill style={{
            backgroundImage: `radial-gradient(circle, ${withAlpha(primary, 0.7)} 0 ${light ? 1.8 : 2.4}px, transparent 2.6px)`,
            backgroundSize: `${size}px ${size}px`,
            backgroundPosition: `${drift}px ${drift * 0.6}px`,
            maskImage: `radial-gradient(ellipse at ${phase > 0.5 ? '75%' : '25%'} 42%, black 0%, transparent 72%)`,
          }} />
          <AbsoluteFill style={{
            backgroundImage: `radial-gradient(circle, ${withAlpha(secondary, 0.55)} 0 1.4px, transparent 2px)`,
            backgroundSize: `${size * 1.35}px ${size * 1.35}px`,
            backgroundPosition: `${-drift * 0.8}px ${drift}px`,
            maskImage: 'linear-gradient(160deg, transparent 20%, black 65%, transparent 100%)',
            transform: `rotate(${phase * 30 - 15}deg) scale(1.15)`,
          }} />
        </div>
      );
    }
    case 'contour': {
      const lines = Array.from({ length: 9 }, (_, line) => {
        const points: string[] = [];
        const baseY = height * (0.14 + line * 0.09);
        for (let step = 0; step <= 24; step += 1) {
          const x = (step / 24) * width;
          const y = baseY
            + Math.sin(step * 0.55 + line * 0.9 + seconds * 0.36 + phase * 6) * (24 + line * 5)
            + Math.cos(step * 0.21 + line * 0.4 - seconds * 0.22) * 18;
          points.push(`${step === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`);
        }
        return points.join(' ');
      });
      return (
        <div style={{ ...wrap, opacity: alpha(0.5) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
            {lines.map((d, index) => (
              <path
                key={index}
                d={d}
                fill="none"
                stroke={index % 3 === 0 ? secondary : index % 3 === 1 ? primary : ink}
                strokeOpacity={index % 3 === 2 ? 0.14 : 0.34}
                strokeWidth={index === 0 ? 2 : 1.2}
                strokeDasharray={index % 4 === 3 ? '6 10' : undefined}
              />
            ))}
          </svg>
        </div>
      );
    }
    case 'ribbon': {
      const drift = Math.sin(seconds * 0.5 + phase * 6) * width * 0.05;
      return (
        <div style={{ ...wrap, opacity: alpha(0.55) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
            <defs>
              <linearGradient id={`ribbon-a-${seed}`} x1="0" y1="0" x2="1" y2="0.2">
                <stop offset="0%" stopColor={primary} stopOpacity="0.05" />
                <stop offset="50%" stopColor={primary} stopOpacity="0.62" />
                <stop offset="100%" stopColor={secondary} stopOpacity="0.14" />
              </linearGradient>
              <linearGradient id={`ribbon-b-${seed}`} x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor={secondary} stopOpacity="0.1" />
                <stop offset="55%" stopColor={highlight} stopOpacity="0.42" />
                <stop offset="100%" stopColor={secondary} stopOpacity="0.04" />
              </linearGradient>
            </defs>
            {[0, 1, 2].map((band) => {
              const y = height * (0.24 + band * 0.24) + Math.sin(seconds * 0.6 + band) * 28;
              const d = `M${-120 + drift} ${y}
                C ${width * 0.24} ${y - 150}, ${width * 0.42} ${y + 120}, ${width * 0.62} ${y - 40}
                S ${width * 0.9} ${y - 130}, ${width + 140} ${y + 30}
                L ${width + 140} ${y + 130}
                C ${width * 0.82} ${y + 20}, ${width * 0.62} ${y + 140}, ${width * 0.42} ${y + 70}
                S ${width * 0.14} ${y + 40}, ${-120 + drift} ${y + 110} Z`;
              return <path key={band} d={d} fill={band % 2 ? `url(#ribbon-b-${seed})` : `url(#ribbon-a-${seed})`} />;
            })}
          </svg>
        </div>
      );
    }
    case 'blueprint': {
      const cell = 42;
      const shiftX = (frame * 0.18) % cell;
      const shiftY = (frame * 0.11) % cell;
      const bx = width * (0.2 + phase * 0.5);
      const by = height * (0.28 + ((seed % 7) / 7) * 0.34);
      return (
        <div style={{ ...wrap, opacity: alpha(0.6) }}>
          <AbsoluteFill style={{
            backgroundImage: `linear-gradient(${withAlpha(primary, 0.42)} 1px, transparent 1px), linear-gradient(90deg, ${withAlpha(primary, 0.42)} 1px, transparent 1px), linear-gradient(${withAlpha(primary, 0.18)} 1px, transparent 1px), linear-gradient(90deg, ${withAlpha(primary, 0.18)} 1px, transparent 1px)`,
            backgroundSize: `${cell * 4}px ${cell * 4}px, ${cell * 4}px ${cell * 4}px, ${cell}px ${cell}px, ${cell}px ${cell}px`,
            backgroundPosition: `${shiftX}px ${shiftY}px, ${shiftX}px ${shiftY}px, ${shiftX}px ${shiftY}px, ${shiftX}px ${shiftY}px`,
            maskImage: 'linear-gradient(145deg, black 0%, black 46%, transparent 94%)',
          }} />
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', inset: 0 }}>
            <g transform={`translate(${bx} ${by})`}>
              <circle r={110} fill="none" stroke={secondary} strokeOpacity={0.5} strokeWidth={1.5} strokeDasharray="10 8" transform={`rotate(${seconds * 8})`} />
              <circle r={140} fill="none" stroke={primary} strokeOpacity={0.3} strokeWidth={1} />
              <path d="M-190 0H190 M0 -190V190" stroke={primary} strokeOpacity={0.45} strokeWidth={1} />
              <path d="M-190 0l14 -6v12zM190 0l-14 -6v12zM0 -190l-6 14h12zM0 190l-6 -14h12z" fill={secondary} fillOpacity={0.75} />
            </g>
            {Array.from({ length: 9 }, (_, tick) => (
              <line
                key={tick}
                x1={width * 0.06}
                x2={width * 0.06 + (tick % 4 === 0 ? 34 : 16)}
                y1={height * 0.12 + tick * 26}
                y2={height * 0.12 + tick * 26}
                stroke={primary}
                strokeOpacity={0.45}
                strokeWidth={1.4}
              />
            ))}
          </svg>
        </div>
      );
    }
    case 'rays': {
      const cx = width * (phase > 0.5 ? 78 : 22);
      const cy = height * (phase > 0.3 ? 18 : 78);
      return (
        <div style={{ ...wrap, opacity: alpha(0.48) }}>
          <AbsoluteFill style={{
            background: `repeating-conic-gradient(from ${seconds * 3 + phase * 360}deg at ${cx}px ${cy}px, ${withAlpha(primary, 0.42)} 0deg 5deg, transparent 5deg 16deg)`,
            maskImage: `radial-gradient(circle at ${cx}px ${cy}px, black 0%, rgba(0,0,0,0.5) 34%, transparent 74%)`,
          }} />
          <div style={{
            position: 'absolute', left: cx, top: cy, width: short * 0.5, height: short * 0.5,
            transform: 'translate(-50%, -50%)',
            borderRadius: '50%',
            background: `radial-gradient(circle, ${withAlpha(secondary, 0.34)} 0%, transparent 68%)`,
          }} />
        </div>
      );
    }
    case 'constellation': {
      const count = 18;
      const points = Array.from({ length: count }, (_, index) => {
        const nx = ((index * 37 + (seed % 41) * 13) % 100) / 100;
        const ny = ((index * 61 + (seed % 17) * 7) % 100) / 100;
        const twinkle = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(seconds * (0.8 + (index % 5) * 0.14) + index));
        return { x: nx * width, y: ny * height, twinkle, r: 2 + (index % 4) * 1.3 };
      });
      return (
        <div style={{ ...wrap, opacity: alpha(0.6) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`}>
            {points.map((point, index) => {
              const next = points[(index + 3) % count];
              const far = Math.hypot(point.x - next.x, point.y - next.y) < short * 0.42;
              return far ? (
                <line
                  key={`line-${index}`}
                  x1={point.x} y1={point.y} x2={next.x} y2={next.y}
                  stroke={index % 3 === 0 ? secondary : primary}
                  strokeOpacity={0.2 + point.twinkle * 0.22}
                  strokeWidth={1}
                />
              ) : null;
            })}
            {points.map((point, index) => (
              <g key={`dot-${index}`}>
                <circle cx={point.x} cy={point.y} r={point.r * 3.2} fill={index % 3 === 0 ? secondary : primary} opacity={0.08 * point.twinkle} />
                <circle cx={point.x} cy={point.y} r={point.r} fill={index % 4 === 0 ? highlight : index % 2 ? primary : ink} opacity={0.46 + point.twinkle * 0.35} />
              </g>
            ))}
          </svg>
        </div>
      );
    }
    case 'pulse': {
      const cx = width * (0.28 + phase * 0.44);
      const cy = height * 0.52;
      const beat = (seconds * 0.7) % 1;
      return (
        <div style={{ ...wrap, opacity: alpha(0.55) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`}>
            {[0, 1, 2, 3].map((ring) => {
              const local = (beat + ring * 0.25) % 1;
              return (
                <circle
                  key={ring}
                  cx={cx}
                  cy={cy}
                  r={short * (0.08 + local * 0.34)}
                  fill="none"
                  stroke={ring % 2 ? secondary : primary}
                  strokeWidth={3 - local * 2}
                  strokeOpacity={(1 - local) * 0.5}
                />
              );
            })}
            {Array.from({ length: 16 }, (_, bar) => {
              const amplitude = 0.18 + 0.3 * Math.abs(Math.sin(seconds * 2.2 + bar * 0.7 + phase * 6));
              const barHeight = height * 0.08 * amplitude;
              return (
                <rect
                  key={bar}
                  x={width * 0.1 + bar * width * 0.05}
                  y={height * 0.9 - barHeight}
                  width={width * 0.022}
                  height={barHeight}
                  rx={4}
                  fill={bar % 4 === 0 ? secondary : primary}
                  fillOpacity={0.42}
                />
              );
            })}
          </svg>
        </div>
      );
    }
    case 'papercut': {
      const drift = Math.sin(seconds * 0.45 + phase * 5) * width * 0.02;
      return (
        <div style={{ ...wrap, opacity: alpha(0.62) }}>
          <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
            {[
              { y: 0.82, amp: 34, color: mixColors(ad.palette.background, primary, 0.2), op: 0.55 },
              { y: 0.88, amp: 46, color: mixColors(ad.palette.background, secondary, 0.28), op: 0.55 },
              { y: 0.94, amp: 38, color: mixColors(ad.palette.background, primary, 0.42), op: 0.5 },
            ].map((layer, index) => {
              const base = height * layer.y;
              const pts: string[] = [];
              for (let step = 0; step <= 12; step += 1) {
                const x = (step / 12) * width;
                const y = base + Math.sin(step * 0.9 + index * 1.7 + seconds * 0.5 + phase * 4) * layer.amp;
                pts.push(`${step === 0 ? 'M' : 'L'}${x.toFixed(0)} ${y.toFixed(0)}`);
              }
              return (
                <path
                  key={index}
                  d={`${pts.join(' ')} L${width} ${height} L0 ${height} Z`}
                  fill={layer.color}
                  opacity={layer.op}
                  transform={`translate(${drift * (index + 1) * 0.3} 0)`}
                />
              );
            })}
            <path
              d={`M0 ${height * 0.16} C ${width * 0.22} ${height * 0.08}, ${width * 0.36} ${height * 0.24}, ${width * 0.58} ${height * 0.14} S ${width * 0.92} ${height * 0.08}, ${width} ${height * 0.18}`}
              fill="none"
              stroke={highlight}
              strokeOpacity={0.32}
              strokeWidth={2}
              strokeDasharray="14 12"
            />
          </svg>
        </div>
      );
    }
    case 'brackets': {
      const inset = short * 0.06 + Math.sin(seconds * 1.1) * 8;
      const len = short * 0.08;
      const corner = (style: React.CSSProperties, key: string) => (
        <div key={key} style={{ position: 'absolute', width: len, height: len, ...style }} />
      );
      const pulse = 0.55 + 0.45 * Math.sin(seconds * 2);
      return (
        <div style={{ ...wrap, opacity: alpha(0.7) }}>
          {corner({ left: inset, top: inset, borderLeft: `2px solid ${primary}`, borderTop: `2px solid ${primary}` }, 'tl')}
          {corner({ right: inset, top: inset, borderRight: `2px solid ${primary}`, borderTop: `2px solid ${primary}` }, 'tr')}
          {corner({ left: inset, bottom: inset, borderLeft: `2px solid ${secondary}`, borderBottom: `2px solid ${secondary}` }, 'bl')}
          {corner({ right: inset, bottom: inset, borderRight: `2px solid ${secondary}`, borderBottom: `2px solid ${secondary}` }, 'br')}
          <div style={{
            position: 'absolute', left: inset + 10, top: '50%', width: 2, height: short * 0.12,
            transform: `translateY(-50%) scaleY(${pulse})`,
            background: `linear-gradient(180deg, transparent, ${primary}, transparent)`,
            opacity: 0.7,
          }} />
          <div style={{
            position: 'absolute', right: inset + 8, top: inset + 12,
            fontFamily: ad.typography.labelFamily, fontSize: Math.max(9, short * 0.012),
            letterSpacing: ad.typography.labelTracking, color: withAlpha(primary, 0.6),
            textTransform: 'uppercase',
          }}>{`${Math.round(seconds * 24)}f · ${ad.familyLabel}`}</div>
        </div>
      );
    }
    case 'scan': {
      const sweep = (seconds * 0.32 + phase) % 1;
      return (
        <div style={{ ...wrap, opacity: alpha(0.55) }}>
          <AbsoluteFill style={{
            backgroundImage: `repeating-linear-gradient(0deg, ${withAlpha(primary, 0.2)} 0px, ${withAlpha(primary, 0.2)} 1px, transparent 1px, transparent 5px)`,
            backgroundPosition: `0 ${(frame * 0.4) % 5}px`,
          }} />
          <div style={{
            position: 'absolute', left: 0, right: 0, top: `${-14 + sweep * 128}%`, height: '12%',
            background: `linear-gradient(180deg, transparent, ${withAlpha(primary, 0.32)} 44%, ${withAlpha(highlight, 0.46)} 50%, ${withAlpha(primary, 0.32)} 56%, transparent)`,
            mixBlendMode: isLightPalette(ad) ? 'multiply' : 'screen',
          }} />
          <div style={{
            position: 'absolute', left: `${(phase * 100 + 8) % 86}%`, top: 0, bottom: 0, width: 1,
            background: withAlpha(secondary, 0.34),
          }} />
        </div>
      );
    }
    case 'grid':
    default: {
      const cell = 54 + Math.round(phase * 22);
      const driftX = (frame * (0.22 + phase * 0.2)) % cell;
      const driftY = (frame * 0.14) % cell;
      return (
        <div style={{ ...wrap, opacity: alpha(0.55) }}>
          <AbsoluteFill style={{
            backgroundImage: `linear-gradient(${withAlpha(primary, 0.4)} 1px, transparent 1px), linear-gradient(90deg, ${withAlpha(primary, 0.4)} 1px, transparent 1px)`,
            backgroundSize: `${cell}px ${cell}px`,
            backgroundPosition: `${driftX}px ${driftY}px`,
            maskImage: 'linear-gradient(155deg, black 0%, black 44%, transparent 92%)',
          }} />
          <div style={{
            position: 'absolute', width: cell * 4, height: cell * 4, borderRadius: '50%',
            left: `${10 + phase * 60}%`, top: `${20 + ((seed % 5) / 5) * 40}%`,
            border: `1px solid ${withAlpha(secondary, 0.34)}`,
            boxShadow: `inset 0 0 60px ${withAlpha(secondary, 0.12)}`,
            transform: `translate(-50%, -50%) scale(${1 + Math.sin(seconds * 0.9 + phase * 4) * 0.08})`,
          }} />
        </div>
      );
    }
  }
};

/** Per-scene motif layer using the scene's authored design cue. */
export const SceneMotifLayer: React.FC<{
  scene: SceneItem;
  sceneIndex: number;
  accent?: string;
  style?: React.CSSProperties;
}> = ({ scene, sceneIndex, accent, style }) => {
  const ad = useArtDirection();
  const motif = sceneMotifFor(ad, scene, sceneIndex);
  return (
    <ArtMotif
      motif={motif}
      accent={accent}
      accent2={ad.palette.accent2}
      intensity={(ad.graphics.intensity || 0.5) * 0.72}
      seed={(sceneIndex + 1) * 37 + ad.signature.length}
      style={style}
    />
  );
};

/** Frame chrome (crop marks, film gate, inset border) chosen by the art direction. */
export const ArtFrame: React.FC<{ accent?: string; isLandscape?: boolean }> = ({
  accent,
  isLandscape = false,
}) => {
  const ad = useArtDirection();
  const frame = ad.graphics.frame || 'none';
  const color = accent || ad.palette.accent;
  const ink = ad.palette.ink;
  if (frame === 'none') return null;

  if (frame === 'film_gate') {
    return (
      <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 38 }}>
        <div style={{
          position: 'absolute', left: 0, right: 0, top: 0, height: isLandscape ? 30 : 38,
          background: '#050505', display: 'flex', alignItems: 'center', gap: 18,
          padding: '0 5%', overflow: 'hidden',
        }}>
          {Array.from({ length: 16 }, (_, index) => (
            <span key={index} style={{
              width: 16, height: 10, borderRadius: 3, flexShrink: 0,
              background: withAlpha(ink, 0.18),
            }} />
          ))}
        </div>
        <div style={{
          position: 'absolute', left: 0, right: 0, bottom: 0, height: isLandscape ? 30 : 38,
          background: '#050505', display: 'flex', alignItems: 'center', gap: 18,
          padding: '0 5%', overflow: 'hidden',
        }}>
          {Array.from({ length: 16 }, (_, index) => (
            <span key={index} style={{
              width: 16, height: 10, borderRadius: 3, flexShrink: 0,
              background: withAlpha(ink, 0.18),
            }} />
          ))}
        </div>
      </AbsoluteFill>
    );
  }

  if (frame === 'crop_marks') {
    const len = isLandscape ? 46 : 54;
    const inset = isLandscape ? 25 : 30;
    const stroke = withAlpha(ink, 0.55);
    const mark = (style: React.CSSProperties, key: string) => (
      <div key={key} style={{ position: 'absolute', width: len, height: len, ...style }} />
    );
    return (
      <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 38 }}>
        {mark({ left: inset, top: inset, borderLeft: `1.5px solid ${stroke}`, borderTop: `1.5px solid ${stroke}` }, 'tl')}
        {mark({ right: inset, top: inset, borderRight: `1.5px solid ${stroke}`, borderTop: `1.5px solid ${stroke}` }, 'tr')}
        {mark({ left: inset, bottom: inset, borderLeft: `1.5px solid ${stroke}`, borderBottom: `1.5px solid ${stroke}` }, 'bl')}
        {mark({ right: inset, bottom: inset, borderRight: `1.5px solid ${stroke}`, borderBottom: `1.5px solid ${stroke}` }, 'br')}
        <div style={{
          position: 'absolute', left: inset + len + 12, top: inset - 1,
          fontFamily: ad.typography.labelFamily, fontSize: 10, fontWeight: ad.typography.labelWeight,
          letterSpacing: '0.22em', color: withAlpha(ink, 0.42), textTransform: 'uppercase',
        }}>{ad.signature.slice(0, 10)}</div>
        <div style={{
          position: 'absolute', right: inset, bottom: inset + 10, width: 22, height: 3,
          background: color, opacity: 0.7,
        }} />
      </AbsoluteFill>
    );
  }

  // inset frame
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 38 }}>
      <div style={{
        position: 'absolute', inset: isLandscape ? '3%' : '2.6%',
        border: `1px solid ${withAlpha(ink, 0.18)}`,
        borderRadius: ad.layout.cardRadius > 0 ? Math.min(28, ad.layout.cardRadius) : 0,
      }} />
      <div style={{
        position: 'absolute', left: isLandscape ? '3%' : '2.6%', top: isLandscape ? '3%' : '2.6%',
        width: 34, height: 4, background: color, opacity: 0.85,
      }} />
    </AbsoluteFill>
  );
};

/** Brand mark whose placement and style come from the art direction. */
export const ArtBrandTag: React.FC<{
  brandText?: string;
  accent?: string;
  isLandscape?: boolean;
}> = ({ brandText, accent, isLandscape = false }) => {
  const ad = useArtDirection();
  if (ad.brand.show === false) return null;
  const text = String(brandText || ad.brand.text || '').trim();
  if (!text) return null;
  const color = accent || ad.palette.accent2 || ad.palette.accent;
  const ink = ad.palette.ink;
  const labelFont = ad.typography.labelFamily;
  const placement = ad.brand.placement || 'top_left';
  const styleName = ad.brand.style || 'tracked';
  const position: React.CSSProperties = {
    position: 'absolute',
    zIndex: 40,
    top: placement.startsWith('top') ? (isLandscape ? '5.2%' : '5.6%') : undefined,
    bottom: placement.startsWith('bottom') ? (isLandscape ? '6%' : '8%') : undefined,
    left: placement === 'top_center' ? '50%' : placement.endsWith('left') ? '7%' : undefined,
    right: placement.endsWith('right') ? '7%' : undefined,
    transform: placement === 'top_center' ? 'translateX(-50%)' : undefined,
  };
  const base: React.CSSProperties = {
    ...position,
    fontFamily: labelFont,
    fontWeight: ad.typography.labelWeight,
    fontSize: isLandscape ? 13 : 15,
    letterSpacing: ad.typography.labelTracking,
    textTransform: ad.typography.labelTransform as React.CSSProperties['textTransform'],
    display: 'inline-flex',
    alignItems: 'center',
    gap: 8,
    pointerEvents: 'none',
  };
  if (styleName === 'pill') {
    return (
      <div style={{ ...base, color: ad.palette.onAccent, background: color, padding: '8px 15px', borderRadius: 999 }}>
        {text}
      </div>
    );
  }
  if (styleName === 'badge') {
    return (
      <div style={{ ...base, color, background: withAlpha(ad.palette.surface, 0.86), padding: '8px 13px', borderRadius: Math.min(10, Math.max(2, ad.layout.cardRadius)), border: `1px solid ${withAlpha(color, 0.62)}` }}>
        <span style={{ width: 7, height: 7, borderRadius: 2, background: color, display: 'inline-block' }} />
        {text}
      </div>
    );
  }
  if (styleName === 'rule') {
    return (
      <div style={{ ...base, color, paddingBottom: 9, borderBottom: `2px solid ${color}` }}>
        {text}
      </div>
    );
  }
  if (styleName === 'plain') {
    return (
      <div style={{ ...base, color, letterSpacing: '0.06em', textTransform: 'none', fontFamily: ad.typography.bodyFamily }}>
        {text}
      </div>
    );
  }
  return (
    <div style={{ ...base, color, textShadow: isLightPalette(ad) ? undefined : `0 2px 12px ${withAlpha('#000000', 0.55)}` }}>
      <span style={{ width: 18, height: 2, background: color, display: 'inline-block' }} />
      {text}
    </div>
  );
};
