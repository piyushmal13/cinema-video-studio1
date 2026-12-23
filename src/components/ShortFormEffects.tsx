import React from 'react';
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';
import {
  contrastRatio,
  isLightPalette,
  mixColors,
  panelSurface,
  textShadowFor,
  useArtDirection,
  withAlpha,
} from '../artDirection';

type EffectProps = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const enter = (frame: number, fps: number, delay: number) => spring({
  frame: frame - delay,
  fps,
  config: { damping: 18, stiffness: 130, mass: 0.6 },
});

/** Shared tokens for the short-form effect family, derived from the art direction. */
const useEffectSkin = () => {
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const ink = ad.palette.ink;
  const muted = withAlpha(ad.palette.muted, 0.96);
  const accentOnBg = contrastRatio(ad.palette.accent, ad.palette.background) >= 2.2
    ? ad.palette.accent
    : mixColors(ad.palette.accent, ink, 0.3);
  const glass: React.CSSProperties = {
    ...panelSurface(ad, ad.palette.accent),
    backdropFilter: ad.layout.cardStyle === 'glass' ? 'blur(14px)' : undefined,
    padding: '12px 16px',
    color: ink,
  };
  const labelStyle: React.CSSProperties = {
    fontFamily: ad.typography.labelFamily,
    fontWeight: ad.typography.labelWeight,
    fontSize: 11,
    letterSpacing: ad.typography.labelTracking,
    textTransform: ad.typography.labelTransform as React.CSSProperties['textTransform'],
    color: muted,
  };
  const titleStyle: React.CSSProperties = {
    fontFamily: ad.typography.displayFamily,
    fontWeight: ad.typography.displayWeight,
    letterSpacing: ad.typography.displayTracking,
    lineHeight: ad.typography.displayLineHeight,
    color: ink,
  };
  const bodyStyle: React.CSSProperties = {
    fontFamily: ad.typography.bodyFamily,
    fontWeight: ad.typography.bodyWeight,
    lineHeight: ad.typography.bodyLineHeight,
    color: ink,
  };
  const scrim = (angle: number, from: number, to: number) =>
    `linear-gradient(${angle}deg, ${withAlpha(light ? ad.palette.background : mixColors(ad.palette.background, '#000000', 0.35), from)}, ${withAlpha(ad.palette.background, to)})`;
  return { ad, light, ink, muted, accentOnBg, glass, labelStyle, titleStyle, bodyStyle, scrim };
};

/** Reel 1: one enormous quiet word on near-black footage. */
export const MinimalKinetic: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { ad, ink, muted, accentOnBg, titleStyle, bodyStyle, scrim } = useEffectSkin();
  const words = (scene.headline || 'STORY').trim().split(/\s+/).filter(Boolean);
  const cycleFrames = Math.max(12, Math.round(fps * 0.62));
  const index = Math.floor(frame / cycleFrames) % words.length;
  const local = frame - index * cycleFrames;
  const p = enter(local, fps, 0);
  const size = isLandscape ? 104 : 118;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: scrim(90, 0.82, 0.18) }} />
      <div style={{
        position: 'absolute',
        left: isLandscape ? '8%' : '7%',
        top: '44%',
        transform: `translateY(${(1 - p) * 20}px)`,
        opacity: p,
      }}>
        <div style={{
          ...titleStyle,
          fontWeight: Math.min(ad.typography.displayWeight, 500),
          fontSize: size,
          lineHeight: 1,
          color: ink,
          textShadow: textShadowFor(ad),
        }}>{words[index]}</div>
      </div>
      {scene.subline ? (
        <div style={{
          ...bodyStyle,
          position: 'absolute',
          left: '7%', right: '7%', bottom: '12%',
          fontSize: 14,
          fontWeight: 500,
          color: muted,
        }}>{scene.subline}</div>
      ) : null}
      <div style={{
        position: 'absolute', right: '6%', bottom: '6%',
        width: 46, height: 2, background: withAlpha(accentOnBg || themeColor, 0.8),
      }} />
    </AbsoluteFill>
  );
};

/** Reel 2: translucent data widgets floating over a single strong subject. */
export const GlassWidgets: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { ad, ink, muted, glass, labelStyle, titleStyle, bodyStyle } = useEffectSkin();
  const float = Math.sin(frame / (fps * 1.4)) * 4;
  const stat = scene.statValue || (scene.headline.match(/\d+(?:[.,]\d+)?%?/) || ['01'])[0];
  const bars = scene.barValues?.length
    ? scene.barValues.slice(0, 5).map((item) => Math.max(8, Math.min(100, item.value)))
    : [38, 62, 44, 78, 55];
  const progress = interpolate(frame % Math.round(fps * 4), [0, fps * 4], [0.18, 0.92], {
    extrapolateRight: 'clamp',
  });
  const accent = themeColor || ad.palette.accent;
  const onAccent = ad.palette.onAccent;
  const barTrack = withAlpha(ad.palette.ink, 0.14);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <div style={{
        ...glass,
        position: 'absolute', left: '6%', top: '6%',
        minWidth: isLandscape ? 190 : 160,
        opacity: enter(frame, fps, 4),
        transform: `translateY(${float}px)`,
      }}>
        <div style={labelStyle}>{scene.kicker || 'SIGNAL'}</div>
        <div style={{ ...titleStyle, fontSize: 36, fontWeight: 800, color: accent, lineHeight: 1.1 }}>{stat}</div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', right: '6%', top: '7%',
        minWidth: 176,
        opacity: enter(frame, fps, 8),
        transform: `translateY(${-float}px)`,
      }}>
        <div style={labelStyle}>RENDERING</div>
        <div style={{ marginTop: 8, height: 8, borderRadius: 99, background: barTrack, overflow: 'hidden' }}>
          <div style={{
            width: `${Math.round(progress * 100)}%`, height: '100%',
            background: accent, borderRadius: 99,
          }} />
        </div>
        <div style={{ ...labelStyle, marginTop: 6, fontSize: 10 }}>
          {Math.round(progress * 100)}% · STUDIO
        </div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', left: '6%', bottom: '24%',
        opacity: enter(frame, fps, 12),
      }}>
        <div style={{ ...labelStyle, marginBottom: 8 }}>
          TOP SIGNALS
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6, height: 52 }}>
          {bars.map((value, index) => (
            <div key={index} style={{
              width: 12, height: `${value}%`, borderRadius: ad.layout.cardRadius > 10 ? 4 : 1,
              background: index === bars.length - 1 ? accent : withAlpha(ink, 0.36),
            }} />
          ))}
        </div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', right: '6%', bottom: '24%',
        opacity: enter(frame, fps, 16),
        ...labelStyle,
        fontWeight: 800,
        letterSpacing: '0.12em',
        color: onAccent,
        background: accent,
        borderColor: accent,
      }}>EDITED BY STUDIO</div>
      <div style={{
        position: 'absolute', left: '8%', right: '8%', bottom: '16%',
        textAlign: 'center',
        opacity: enter(frame, fps, 2),
      }}>
        <span style={{
          ...titleStyle,
          fontSize: 30,
          fontWeight: 800,
          color: ink,
          textShadow: textShadowFor(ad),
        }}>{scene.headline}</span>
      </div>
    </AbsoluteFill>
  );
};

/** Reel 2's meta layer: the clip appears inside a chat/editor console. */
export const StudioConsole: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { ad, light, ink, muted, accentOnBg, labelStyle, titleStyle, bodyStyle } = useEffectSkin();
  const p = enter(frame, fps, 2);
  const command = `/effects ${String(scene.kicker || 'studio').toLowerCase().replace(/[^a-z0-9 ]/g, '').split(' ').slice(0, 2).join('-')}`;
  const topHeight = isLandscape ? '11%' : '13%';
  const bottomHeight = isLandscape ? '9%' : '11%';
  const barSurface = withAlpha(light ? ad.palette.surfaceStrong : mixColors(ad.palette.surfaceStrong, '#000000', 0.4), 0.96);
  const chipBg = withAlpha(ad.palette.ink, light ? 0.08 : 0.1);
  const bar: React.CSSProperties = {
    position: 'absolute', left: 0, right: 0,
    background: barSurface,
    borderColor: withAlpha(ad.palette.ink, 0.12),
    zIndex: 26, opacity: p,
  };
  const chip: React.CSSProperties = {
    padding: '8px 18px', borderRadius: 99, fontFamily: ad.typography.labelFamily, fontSize: 13, fontWeight: 700,
    letterSpacing: ad.typography.labelTracking,
  };
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ ...bar, top: 0, height: topHeight, borderBottomWidth: 1, borderBottomStyle: 'solid' }}>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 8, paddingTop: '3%' }}>
          <span style={{ ...chip, color: muted, background: chipBg }}>CHAT</span>
          <span style={{ ...chip, color: ad.palette.onAccent, background: ad.palette.highlight }}>STUDIO</span>
        </div>
        <div style={{
          position: 'absolute', right: '6%', top: '18%',
          padding: '9px 13px', borderRadius: Math.max(4, ad.layout.cardRadius),
          background: withAlpha(themeColor || ad.palette.accent, 0.14),
          border: `1px solid ${withAlpha(themeColor || ad.palette.accent, 0.4)}`,
          ...labelStyle, fontSize: 12, color: ink,
        }}>{command}</div>
      </div>
      <div style={{
        position: 'absolute', left: '6%', top: '15.5%',
        ...bodyStyle, fontWeight: 600, fontSize: 12, color: accentOnBg, zIndex: 26, opacity: p,
      }}>✳ Editing with {String(scene.kicker || 'studio').toLowerCase()}…</div>
      <div style={{
        position: 'absolute', right: '6%', top: '15.5%',
        ...labelStyle, fontSize: 10, letterSpacing: '0.14em',
        color: muted, zIndex: 26, opacity: p,
      }}>SPED UP</div>
      <div style={{ ...bar, bottom: 0, height: bottomHeight, borderTopWidth: 1, borderTopStyle: 'solid' }}>
        <div style={{
          margin: '2.5% 6%', padding: '10px 16px', borderRadius: 99,
          border: `1px solid ${withAlpha(ad.palette.ink, 0.16)}`,
          ...bodyStyle, fontWeight: 600, fontSize: 13, color: muted,
        }}>Reply to director…</div>
      </div>
      <div style={{
        position: 'absolute', left: '8%', right: '8%', bottom: '15%',
        textAlign: 'center', zIndex: 27, opacity: p,
      }}>
        <span style={{ ...titleStyle, fontSize: 32, fontWeight: 800, color: ink, textShadow: textShadowFor(ad) }}>
          {scene.headline}
        </span>
      </div>
    </AbsoluteFill>
  );
};
