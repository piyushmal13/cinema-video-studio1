import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { ProductMotion, SceneItem } from '../types';
import {
  contrastRatio,
  isHexColor,
  isLightPalette,
  mixColors,
  textShadowFor,
  useArtDirection,
  withAlpha,
} from '../artDirection';
import { SceneMotifLayer } from './ArtMotif';

const curve = Easing.bezier(.19, .82, .24, 1);
const ramp = (t: number, a: number, b: number) => interpolate(t, [a, b], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: curve,
});

// Each path is an illustration. No market values or performance claims.
const level = (lane: number, i: number) => 290 - i * 1.6 + 38 * Math.sin(i * .14 + lane) + 13 * Math.cos(i * .47 + lane)
  + 6 * Math.sin(i * 1.7 + lane) + lane * 14;
const trace = (lane: number) => Array.from({ length: 121 }, (_, i) => {
  const y = level(lane, i);
  return (i ? 'L' : 'M') + i * 6 + ' ' + y;
}).join(' ');

const Scope: React.FC<{ paths: number; accent: string; progress: number; pulse: number }> =
({ paths, accent, progress, pulse }) => {
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const grid = withAlpha(ad.palette.ink, light ? 0.14 : 0.1);
  const down = ad.palette.accent2 || '#FF7798';
  const secondary = ad.palette.accent2 || ad.palette.muted;
  return (
    <svg viewBox="0 0 720 440" style={{ width: '100%', overflow: 'visible' }}>
      {Array.from({ length: 13 }, (_, i) => <path key={i} d={`M${i * 60} 0v420 M0 ${i * 35}h720`} stroke={grid} />)}
      {paths === 1 && Array.from({ length: 40 }, (_, i) => {
        const open = level(0, i * 3), close = level(0, i * 3 + 3);
        const color = open > close ? accent : down;
        return <g key={i} transform={`translate(${18 * i + 9} 0)`} opacity={ramp(progress, i / 40, (i + 1) / 40)}>
          <path d={`M0 ${Math.min(open, close) - 10} V${Math.max(open, close) + 10}`} stroke={color} strokeWidth={2} />
          <rect x={-5} y={Math.min(open, close)} width={10} height={Math.max(3, Math.abs(open - close))} fill={color} />
        </g>;
      })}
      {paths > 1 && Array.from({ length: paths }, (_, i) => <path key={i} d={trace(i)} stroke={i ? secondary : ad.palette.ink}
        opacity={i ? .35 : 1} strokeWidth={i ? 1.6 : 4} fill="none" pathLength={1}
        strokeDasharray="1 1" strokeDashoffset={1 - Math.max(0, progress - i * .024)} />)}
      <g transform={`translate(${720 * progress} 0)`}>
        <rect width={40 + pulse * 85} x={-20 - pulse * 42.5} height="420" fill={accent} opacity=".12" />
        <path d="M0 0v420" stroke={accent} strokeWidth="3" />
        <circle cy="420" r={6 + pulse * 9} fill={accent} />
      </g>
    </svg>
  );
};

export const PrecisionStage: React.FC<{
  motion: ProductMotion; headline: string; duration: number; themeColor: string; brand?: string;
  scene?: SceneItem; sceneIndex?: number;
}> = ({ motion, headline, duration, themeColor, brand, scene, sceneIndex = 0 }) => {
  const { width, height } = useVideoConfig();
  const ad = useArtDirection();
  const t = useCurrentFrame() / Math.max(1, duration - 1);
  const { phase, items, focus, look } = motion;
  const { palette, typography: typo, background: bgAd, layout } = ad;
  const light = isLightPalette(ad);
  const tall = height > width;
  const mobile = look === 'mobile';
  const end = phase === 'end';
  const hook = phase === 'hook';
  const detail = phase === 'detail';
  const flip = detail && !tall;
  const accent = isHexColor(themeColor) ? themeColor : palette.accent;
  const accentOnBg = contrastRatio(accent, palette.background) >= 2.4
    ? accent
    : mixColors(accent, palette.ink, 0.34);
  const surface = palette.surfaceStrong;
  const ink = palette.ink;
  const muted = withAlpha(palette.ink, 0.64);
  const panelAccent = contrastRatio(accent, surface) >= 2.2 ? accent : mixColors(accent, palette.ink, 0.3);
  const mono = typo.labelFamily;
  const cardRadius = Math.max(10, Math.min(38, (layout.cardRadius || 8) * 2 + 14));
  const deviceBg = `linear-gradient(135deg, ${mixColors(surface, palette.ink, 0.06)}, ${mixColors(surface, palette.background, 0.4)} 70%)`;
  const bezel = mixColors(surface, palette.ink, 0.42);
  const shadowColor = light ? mixColors(palette.background, '#000000', 0.3) : '#000000';
  const hit = motion.impactFraction ?? .44;
  const pulse = ramp(t, hit - .045, hit) * (1 - ramp(t, hit, hit + .24));
  const arrive = ramp(t, 0, .36);
  const leave = end ? 0 : ramp(t, .9, 1);
  const progress = .08 + .89 * ramp(t, 0, .94);
  const w = tall ? 1080 : 1920, h = tall ? 1920 : 1080;
  const title = (end && brand) || headline || items[focus];
  const size = Math.min(tall ? 102 : 110, Math.floor(580 / Math.sqrt(Math.max(1, title.length))),
    1220 / Math.max(...title.split(/\s+/).map(word => word.length)));
  return <AbsoluteFill style={{ overflow: 'hidden', background: palette.background }}>
    <div style={{
      position: 'absolute', width: w, height: h, transformOrigin: '0 0', transform: `scale(${width / w},${height / h})`,
      background: `radial-gradient(ellipse at ${flip ? 25 : 76}% ${tall ? 62 : 50}%,${withAlpha(accent, light ? 0.2 : 0.26)},transparent 56%), linear-gradient(${bgAd.angle}deg, ${palette.background}, ${mixColors(palette.background, palette.backgroundAlt, 0.85)})`,
      color: ink, fontFamily: typo.bodyFamily, perspective: 1900,
    }}>
      {scene && <SceneMotifLayer scene={scene} sceneIndex={sceneIndex} accent={accentOnBg} />}
      <div style={{
        position: 'absolute', left: end ? '50%' : tall ? '48%' : flip ? '72%' : '27%', top: end ? '47%' : tall ? '21%' : '49%',
        width: end ? w * .8 : 800, textAlign: tall || end ? 'center' : 'left', transform: 'translate(-50%,-50%)',
        zIndex: 2,
      }}>
        <div style={{
          fontFamily: mono, fontWeight: typo.labelWeight, fontSize: 25,
          letterSpacing: typo.labelTracking, textTransform: typo.labelTransform as React.CSSProperties['textTransform'],
          color: accentOnBg, marginBottom: 30,
        }}>
          {end ? (brand ? headline : items[focus]) : items[focus]}
        </div>
        <div style={{
          fontFamily: typo.displayFamily, fontSize: size, fontWeight: typo.displayWeight,
          lineHeight: typo.displayLineHeight, letterSpacing: typo.displayTracking,
          textTransform: typo.displayUppercase ? 'uppercase' : 'none',
          textWrap: 'balance', color: ink, textShadow: textShadowFor(ad),
        }}>
          {title.split(/\s+/).map((word, i, words) => {
            const a = .14 * i / words.length;
            const enter = ramp(t, a, a + .23);
            return <React.Fragment key={i}><span style={{
              display: 'inline-block', opacity: enter,
              transform: `translateY(${(1 - enter) * 52}px)`, filter: `blur(${(1 - enter) * 10}px)`,
            }}>{word}</span>{' '}</React.Fragment>;
          })}
        </div>
      </div>
      {!end && <div style={{
        position: 'absolute', left: tall ? '48%' : flip ? '27%' : '72%', top: tall ? '58%' : '50%',
        width: mobile ? 440 : 800, height: mobile ? 860 : 620, boxSizing: 'border-box', overflow: 'hidden',
        padding: mobile ? '84px 29px' : '48px 42px', borderRadius: mobile ? Math.max(36, cardRadius * 2) : cardRadius,
        background: deviceBg, border: mobile ? `8px solid ${bezel}` : `1px solid ${withAlpha(palette.ink, light ? 0.16 : 0.24)}`,
        boxShadow: `inset 0 0 0 4px ${withAlpha(palette.background, 0.85)}, 0 60px 110px ${withAlpha(shadowColor, 0.56)}`,
        zIndex: 2,
        transform: `translate(-50%,-50%) rotateY(${(1 - arrive) * (flip ? 26 : -26) + leave * 12}deg) rotateX(${(1 - arrive) * 12}deg) scale(${1 + (hook ? .48 : -.1) * (1 - arrive) + .035 * pulse + .08 * leave})`,
      }}>
        {mobile && <div style={{ position: 'absolute', top: 18, left: '35%', width: '30%', height: 36, borderRadius: 22, background: mixColors(palette.background, '#000000', 0.4) }} />}
        <div style={{ fontSize: 24, fontFamily: mono, display: 'flex', justifyContent: 'space-between', marginBottom: 24, color: ink }}>
          <span>{brand}</span><span style={{ color: panelAccent }}>DEMO</span>
        </div>
        <div style={{ overflow: 'hidden' }}><div style={{ transformOrigin: '70% 50%', transform: `scale(${detail ? 1 + .32 * arrive : 1})` }}>
          <Scope paths={look === 'loop' ? 9 : 1} accent={panelAccent} progress={progress} pulse={pulse} />
        </div></div>
        {mobile ? items.map((item, i) => <div key={i} style={{
          padding: '23px 10px', fontSize: 24,
          borderBottom: `1px solid ${withAlpha(palette.ink, 0.15)}`, color: i === focus ? panelAccent : muted,
          transform: `translateX(${(1 - ramp(t, i * .035, i * .035 + .23)) * 70}px)`,
          background: i === focus ? withAlpha(accent, 0.14) : 'transparent',
        }}>{item}</div>) :
          <div style={{ fontSize: 29, color: panelAccent, marginTop: 10 }}>{items[focus]}</div>}
        <div style={{
          position: 'absolute', inset: 0,
          background: `linear-gradient(110deg,transparent 34%,${withAlpha(light ? palette.ink : '#FFFFFF', 0.1)},transparent 64%)`,
          transform: `translateX(${200 * ramp(t, 0, .59) - 100}%)`,
        }} />
      </div>}
    </div>
  </AbsoluteFill>;
};
