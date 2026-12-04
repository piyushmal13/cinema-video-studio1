import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { noise2D } from '@remotion/noise';

/**
 * Subtle per-production motion signature.
 *
 * This is a deliberately AMBIENT layer that sits behind all scene content
 * and type layers. It provides gentle, consistent motion dressing that
 * identifies the production without competing with per-scene camera motions,
 * type reveals, or OCR-safe margins. Opacities are kept very low (0.08-0.25)
 * so the edit remains technically still when needed, and the OCR collision
 * gate is never triggered by this layer.
 *
 * The ``motif`` prop should be set to the primary camera motion of the
 * current production (e.g. "ticker_tape", "chart_animation") so this layer
 * can gently echo that theme without duplicating or fighting the scene-level
 * motion. If no motif is provided, a conservative default is used.
 */
export const ProductionSignature: React.FC<{
  /** Primary motif from the production (e.g. "ticker_tape", "chart_animation") */
  primaryMotif?: string;
  accentColor: string;
}> = ({ primaryMotif, accentColor }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const cycle = (frame % Math.round(fps * 6)) / Math.max(1, fps * 6);

  // Very subtle base drift that exists on every production
  const baseDrift = {
    x: Math.round(noise2D('sig-base-x', frame / (fps * 3.2), 0) * 4),
    y: Math.round(noise2D('sig-base-y', 7, frame / (fps * 3.2)) * 4),
  };

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 15, overflow: 'hidden' }}>
      {/* 1. Ultra-subtle grid perspective - almost imperceptible */}
      {primaryMotif !== 'chart_animation' && (
        <div
          style={{
            position: 'absolute',
            left: '-20%',
            right: '-20%',
            bottom: '-8%',
            height: '38%',
            backgroundImage: `linear-gradient(${accentColor}12 1px, transparent 1px), linear-gradient(90deg, ${accentColor}12 1px, transparent 1px)`,
            backgroundSize: '50px 30px',
            transform: 'perspective(400px) rotateX(3deg)',
            transformOrigin: '50% 100%',
            backgroundPosition: `${baseDrift.x}px ${baseDrift.y}px`,
            opacity: 0.12,
            maskImage: 'linear-gradient(0deg, black 5%, transparent 95%)',
          }}
        />
      )}

      {/* 2. Single corner hint - never both corners simultaneously */}
      {primaryMotif !== 'trading_desk' && primaryMotif !== 'execution_flow' && (
        <div
          style={{
            position: 'absolute',
            width: 18,
            height: 18,
            top: '3.5%',
            left: '4%',
            border: `1px solid ${accentColor}88`,
            borderRadius: 4,
            opacity: 0.18,
            transition: 'opacity 0.3s ease',
          }}
        />
      )}

      {/* 3. Single light sweep - slow, across the full width once per 10+ seconds */}
      {primaryMotif !== 'sentiment_visualization' && (
        <div
          style={{
            position: 'absolute',
            top: '-20%',
            bottom: '-20%',
            width: '30%',
            left: 0,
            transform: `translateX(${interpolate(cycle, [0, 1], [-width * 0.5, width * 1.1])}px) rotate(2deg)`,
            background: `linear-gradient(90deg, transparent, ${accentColor}0a 30%, ${accentColor}14 50%, ${accentColor}0a 70%, transparent)`,
            mixBlendMode: 'screen',
            opacity: 0.22,
          }}
        />
      )}

      {/* 4. Single horizontal scanline - one line moving slowly */}
      {primaryMotif !== 'financial_ticker' && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            height: 1,
            top: `${(frame * 0.85) % height}px`,
            background: `${accentColor}44`,
            opacity: 0.16,
          }}
        />
      )}

      {/* 5. Single subtle particle - one drifting point */}
      {primaryMotif !== 'order_flow' && (
        <span
          style={{
            position: 'absolute',
            left: `${6 + (frame * 0.08) % 84}%`,
            top: `${55 + (frame * 0.03) % 30}%`,
            width: 1,
            height: 1,
            borderRadius: '50%',
            background: accentColor,
            opacity: 0.08,
            transition: 'left 20s linear, top 20s linear',
          }}
        />
      )}

      {/* 6. Film gate lines — one pair, very subtle, always present */}
      <div
        style={{
          position: 'absolute',
          top: '4.5%',
          bottom: '4.5%',
          left: '2%',
          right: '2%',
          borderTop: `1px solid ${accentColor}55`,
          borderBottom: `1px solid ${accentColor}55`,
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};
