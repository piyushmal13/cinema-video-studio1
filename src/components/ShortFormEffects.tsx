import React from 'react';
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';
import { readableTextColor } from '../utils/color';

type EffectProps = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const glass: React.CSSProperties = {
  background: 'rgba(18,24,34,0.42)',
  border: '1px solid rgba(255,255,255,0.18)',
  borderRadius: 18,
  backdropFilter: 'blur(14px)',
  boxShadow: '0 18px 44px rgba(0,0,0,0.34)',
  padding: '12px 16px',
  color: '#F8FAFC',
};

const enter = (frame: number, fps: number, delay: number) => spring({
  frame: frame - delay,
  fps,
  config: { damping: 18, stiffness: 130, mass: 0.6 },
});

/** Reel 1: one enormous quiet word on near-black footage. */
export const MinimalKinetic: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = (scene.headline || 'STORY').trim().split(/\s+/).filter(Boolean);
  const cycleFrames = Math.max(12, Math.round(fps * 0.62));
  const index = Math.floor(frame / cycleFrames) % words.length;
  const local = frame - index * cycleFrames;
  const p = enter(local, fps, 0);
  const size = isLandscape ? 104 : 118;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: 'linear-gradient(90deg,rgba(2,5,9,0.82),rgba(2,5,9,0.18))' }} />
      <div style={{
        position: 'absolute',
        left: isLandscape ? '8%' : '7%',
        top: '44%',
        transform: `translateY(${(1 - p) * 20}px)`,
        opacity: p,
      }}>
        <div style={{
          font: `400 ${size}px "Montserrat", system-ui, sans-serif`,
          letterSpacing: '-0.045em',
          lineHeight: 1,
          color: '#FFFFFF',
          textShadow: '0 14px 50px rgba(0,0,0,0.7)',
        }}>{words[index]}</div>
      </div>
      {scene.subline ? (
        <div style={{
          position: 'absolute',
          left: '7%', right: '7%', bottom: '12%',
          font: '500 13px "Inter", system-ui, sans-serif',
          color: 'rgba(226,232,240,0.64)',
          letterSpacing: '0.02em',
        }}>{scene.subline}</div>
      ) : null}
      <div style={{
        position: 'absolute', right: '6%', bottom: '6%',
        width: 46, height: 2, background: `${themeColor}aa`,
      }} />
    </AbsoluteFill>
  );
};

/** Reel 2: translucent data widgets floating over a single strong subject. */
export const GlassWidgets: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const float = Math.sin(frame / (fps * 1.4)) * 4;
  const stat = scene.statValue || (scene.headline.match(/\d+(?:[.,]\d+)?%?/) || ['01'])[0];
  const bars = scene.barValues?.length
    ? scene.barValues.slice(0, 5).map((item) => Math.max(8, Math.min(100, item.value)))
    : [38, 62, 44, 78, 55];
  const progress = interpolate(frame % Math.round(fps * 4), [0, fps * 4], [0.18, 0.92], {
    extrapolateRight: 'clamp',
  });
  const accentText = readableTextColor(themeColor);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <div style={{
        ...glass,
        position: 'absolute', left: '6%', top: '6%',
        minWidth: isLandscape ? 190 : 160,
        opacity: enter(frame, fps, 4),
        transform: `translateY(${float}px)`,
      }}>
        <div style={{ font: '700 10px "JetBrains Mono", monospace', letterSpacing: '0.16em', color: '#CBD5E1' }}>
          {scene.kicker || 'SIGNAL'}
        </div>
        <div style={{ font: '800 36px "Montserrat", sans-serif', color: accentText, lineHeight: 1.1 }}>{stat}</div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', right: '6%', top: '7%',
        minWidth: 176,
        opacity: enter(frame, fps, 8),
        transform: `translateY(${-float}px)`,
      }}>
        <div style={{ font: '700 10px "JetBrains Mono", monospace', color: '#CBD5E1' }}>RENDERING</div>
        <div style={{ marginTop: 8, height: 8, borderRadius: 99, background: 'rgba(255,255,255,0.14)', overflow: 'hidden' }}>
          <div style={{
            width: `${Math.round(progress * 100)}%`, height: '100%',
            background: themeColor, borderRadius: 99,
          }} />
        </div>
        <div style={{ marginTop: 6, font: '700 10px "JetBrains Mono", monospace', color: '#94A3B8' }}>
          {Math.round(progress * 100)}% · STUDIO
        </div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', left: '6%', bottom: '24%',
        opacity: enter(frame, fps, 12),
      }}>
        <div style={{ font: '700 10px "JetBrains Mono", monospace', color: '#CBD5E1', marginBottom: 8 }}>
          TOP SIGNALS
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6, height: 52 }}>
          {bars.map((value, index) => (
            <div key={index} style={{
              width: 12, height: `${value}%`, borderRadius: 4,
              background: index === bars.length - 1 ? themeColor : 'rgba(255,255,255,0.36)',
            }} />
          ))}
        </div>
      </div>
      <div style={{
        ...glass,
        position: 'absolute', right: '6%', bottom: '24%',
        opacity: enter(frame, fps, 16),
        font: '800 11px "JetBrains Mono", monospace',
        letterSpacing: '0.12em',
        color: accentText,
        background: themeColor,
      }}>EDITED BY STUDIO</div>
      <div style={{
        position: 'absolute', left: '8%', right: '8%', bottom: '16%',
        textAlign: 'center',
        opacity: enter(frame, fps, 2),
      }}>
        <span style={{
          font: '800 30px "Montserrat", sans-serif',
          color: '#FFFFFF',
          textShadow: '0 6px 30px rgba(0,0,0,0.9)',
        }}>{scene.headline}</span>
      </div>
    </AbsoluteFill>
  );
};

/** Reel 2's meta layer: the clip appears inside a chat/editor console. */
export const StudioConsole: React.FC<EffectProps> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = enter(frame, fps, 2);
  const command = `/effects ${String(scene.kicker || 'studio').toLowerCase().replace(/[^a-z0-9 ]/g, '').split(' ').slice(0, 2).join('-')}`;
  const topHeight = isLandscape ? '11%' : '13%';
  const bottomHeight = isLandscape ? '9%' : '11%';
  const bar: React.CSSProperties = {
    position: 'absolute', left: 0, right: 0,
    background: 'rgba(14,17,20,0.96)',
    zIndex: 26, opacity: p,
  };
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ ...bar, top: 0, height: topHeight, borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 8, paddingTop: '3%' }}>
          <span style={{ padding: '8px 18px', borderRadius: 99, font: '700 13px "Inter", sans-serif', color: '#94A3B8', background: 'rgba(255,255,255,0.06)' }}>CHAT</span>
          <span style={{ padding: '8px 18px', borderRadius: 99, font: '700 13px "Inter", sans-serif', color: '#0B0F14', background: '#E2E8F0' }}>STUDIO</span>
        </div>
        <div style={{
          position: 'absolute', right: '6%', top: '18%',
          padding: '9px 13px', borderRadius: 12,
          background: `${themeColor}24`, border: `1px solid ${themeColor}66`,
          font: '700 12px "JetBrains Mono", monospace', color: '#F8FAFC',
        }}>{command}</div>
      </div>
      <div style={{
        position: 'absolute', left: '6%', top: '15.5%',
        font: '600 12px "Inter", sans-serif', color: '#A7F3D0', zIndex: 26, opacity: p,
      }}>✳ Editing with {String(scene.kicker || 'studio').toLowerCase()}…</div>
      <div style={{
        position: 'absolute', right: '6%', top: '15.5%',
        font: '700 10px "JetBrains Mono", monospace', letterSpacing: '0.14em',
        color: '#94A3B8', zIndex: 26, opacity: p,
      }}>SPED UP</div>
      <div style={{ ...bar, bottom: 0, height: bottomHeight, borderTop: '1px solid rgba(255,255,255,0.08)' }}>
        <div style={{
          margin: '2.5% 6%', padding: '10px 16px', borderRadius: 99,
          border: '1px solid rgba(255,255,255,0.16)',
          font: '600 13px "Inter", sans-serif', color: '#94A3B8',
        }}>Reply to director…</div>
      </div>
      <div style={{
        position: 'absolute', left: '8%', right: '8%', bottom: '15%',
        textAlign: 'center', zIndex: 27, opacity: p,
      }}>
        <span style={{ font: '800 32px "Montserrat", sans-serif', color: '#FFFFFF', textShadow: '0 8px 34px rgba(0,0,0,0.95)' }}>
          {scene.headline}
        </span>
      </div>
    </AbsoluteFill>
  );
};
