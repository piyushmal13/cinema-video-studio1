import React from 'react';
import {
  AbsoluteFill,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {
  Check,
  LayoutDashboard,
  LineChart,
  MoreHorizontal,
  MousePointer2,
  Puzzle,
  Users,
  Wallet,
} from 'lucide-react';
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

type Props = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const pop = (frame: number, fps: number, delay: number) => spring({
  frame: frame - delay,
  fps,
  config: { damping: 16, stiffness: 150, mass: 0.65 },
});

const cardsFrom = (scene: SceneItem): string[] => {
  const supplied = (scene.bullets || []).map((item) => String(item).trim()).filter(Boolean);
  return supplied.slice(0, 6);
};

/** Palette + type tokens shared by the product-demo overlay family. */
const useDemoSkin = () => {
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const ink = ad.palette.ink;
  const muted = withAlpha(ad.palette.muted, 0.96);
  const accent = ad.palette.accent;
  const accent2 = ad.palette.accent2 || accent;
  const highlight = ad.palette.highlight || accent2;
  const panelStyle: React.CSSProperties = {
    ...panelSurface(ad, accent),
    padding: '14px 18px',
    color: ink,
  };
  const labelStyle: React.CSSProperties = {
    fontFamily: ad.typography.labelFamily,
    fontWeight: ad.typography.labelWeight,
    fontSize: 13,
    letterSpacing: ad.typography.labelTracking,
    textTransform: ad.typography.labelTransform as React.CSSProperties['textTransform'],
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
  const accentOnBg = (color: string) => (
    contrastRatio(color, ad.palette.background) >= 2.2
      ? color
      : mixColors(color, ink, 0.3)
  );
  const wash = light
    ? `linear-gradient(160deg, ${withAlpha(ad.palette.background, 0.86)}, ${withAlpha(ad.palette.backgroundAlt, 0.55)})`
    : `linear-gradient(160deg, ${withAlpha(mixColors(ad.palette.background, '#000000', 0.3), 0.9)}, ${withAlpha(ad.palette.backgroundAlt, 0.55)})`;
  const darkPanelBg = light ? ad.palette.surfaceStrong : mixColors(ad.palette.surfaceStrong, '#000000', 0.25);
  return {
    ad, light, ink, muted, accent, accent2, highlight, panelStyle, labelStyle, titleStyle, bodyStyle,
    accentOnBg, wash, darkPanelBg,
  };
};

/** Tilted product panels drifting over a dark tech field, with a clicking cursor. */
export const FloatingPanels: React.FC<Props> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const skin = useDemoSkin();
  const { ad, ink, accent2, highlight, labelStyle, titleStyle, wash } = skin;
  const panels = cardsFrom(scene).slice(0, 4);
  const clickCycle = Math.floor(frame / Math.max(12, fps * 0.9)) % Math.max(1, panels.length);
  const cursorX = 22 + clickCycle * 17;
  const cursorY = 34 + (clickCycle % 2) * 18;
  const accent = themeColor || skin.accent;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: wash }} />
      {panels.map((item, index) => {
        const p = pop(frame, fps, index * 7);
        const drift = Math.sin(frame / (fps * 1.6) + index) * 5;
        const tilt = Math.sin(frame / (fps * 2.2) + index * 1.4) * 7;
        const tileColor = index % 2 ? accent2 : highlight;
        return (
          <div key={`${index}-${item}`} style={{
            ...skin.panelStyle,
            position: 'absolute',
            left: `${8 + (index % 2) * 42}%`,
            top: `${16 + Math.floor(index / 2) * 33}%`,
            width: isLandscape ? '34%' : '46%',
            opacity: p,
            transform: `perspective(900px) rotateY(${tilt}deg) rotateX(${tilt / 2}deg) translateY(${drift}px) scale(${0.94 + p * 0.06})`,
            borderColor: withAlpha(tileColor, 0.4),
          }}>
            <div style={{ ...labelStyle, color: tileColor }}>
              {String(index + 1).padStart(2, '0')}
            </div>
            <div style={{ ...skin.bodyStyle, marginTop: 8, fontWeight: 700, fontSize: 16 }}>{item}</div>
          </div>
        );
      })}
      {panels.length > 0 && <MousePointer2
        size={26}
        color={ink}
        style={{
          position: 'absolute',
          left: `${cursorX}%`,
          top: `${cursorY}%`,
          opacity: 0.9,
          transform: `scale(${1 + Math.sin((frame % 12) / 12 * Math.PI) * 0.18})`,
          filter: `drop-shadow(0 4px 10px ${withAlpha('#000000', 0.8)})`,
        }}
      />}
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '8%',
        ...titleStyle, fontSize: 26, fontWeight: 800,
        textShadow: textShadowFor(ad),
      }}>{scene.headline}</div>
      <div style={{
        position: 'absolute', left: '7%', bottom: '7%',
        width: 60, height: 3, background: accent,
      }} />
    </AbsoluteFill>
  );
};

/** Feature checklist: browser-like cards stack in one at a time with a tick. */
export const FeatureStack: React.FC<Props> = ({ scene, themeColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const skin = useDemoSkin();
  const { ad, ink, accent2, highlight, panelStyle, labelStyle, titleStyle, bodyStyle, darkPanelBg, wash } = skin;
  const items = cardsFrom(scene).slice(0, 5);
  const accent = themeColor || skin.accent;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: wash }} />
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '7%',
        ...labelStyle,
        letterSpacing: '0.2em', color: highlight,
      }}>{scene.kicker}</div>
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '11%',
        ...titleStyle, fontSize: 28, fontWeight: 800,
        textShadow: textShadowFor(ad),
      }}>{scene.headline}</div>
      {items.map((item, index) => {
        const p = pop(frame, fps, 12 + index * 8);
        const color = index % 2 ? accent2 : (index === 0 ? accent : highlight);
        return (
          <div key={`${index}-${item}`} style={{
            ...panelStyle,
            position: 'absolute',
            left: `${7 + index * 1.2}%`,
            right: `${7 - index * 0.6}%`,
            top: `${25 + index * 12}%`,
            height: '9.5%',
            display: 'flex', alignItems: 'center', gap: 12,
            padding: '0 16px',
            background: darkPanelBg,
            borderColor: withAlpha(ink, 0.12),
            borderLeft: `4px solid ${color}`,
            borderRadius: Math.min(14, Math.max(2, ad.layout.cardRadius)),
            opacity: p,
            transform: `translateX(${(1 - p) * -60}px)`,
          }}>
            <Check size={17} color={color} />
            <span style={{ ...bodyStyle, fontWeight: 700, fontSize: 14 }}>{item}</span>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const TILE_ICONS = [LayoutDashboard, LineChart, Users, Wallet, Puzzle, MoreHorizontal];

/** Phone dashboard with spring-revealed app tiles and a focus pulse. */
export const DashboardGrid: React.FC<Props> = ({ scene, themeColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const skin = useDemoSkin();
  const { ad, light, ink, muted, accent2, highlight, labelStyle, titleStyle, bodyStyle } = skin;
  const accent = themeColor || skin.accent;
  const items = cardsFrom(scene);
  const focusIndex = Math.floor(frame / Math.max(14, fps * 0.85)) % Math.max(1, items.length);
  const deviceBg = withAlpha(skin.darkPanelBg, 0.94);
  const tileBg = light
    ? (tile: string) => `linear-gradient(140deg, ${withAlpha(tile, 0.2)}, ${ad.palette.surfaceStrong})`
    : (tile: string) => `linear-gradient(140deg, ${withAlpha(tile, 0.2)}, ${withAlpha(ad.palette.surface, 0.92)})`;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: withAlpha(light ? ad.palette.background : mixColors(ad.palette.background, '#000000', 0.3), 0.5) }} />
      <div style={{
        position: 'absolute', left: '50%', top: '52%',
        width: '72%', height: '70%',
        transform: 'translate(-50%,-50%)',
        background: deviceBg,
        border: `1px solid ${withAlpha(ink, 0.16)}`,
        borderRadius: Math.max(18, Math.min(38, ad.layout.cardRadius * 2.4)),
        padding: '5% 5% 4%',
        boxShadow: `0 40px 90px ${withAlpha('#000000', light ? 0.28 : 0.6)}`,
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ ...titleStyle, fontSize: 14, fontWeight: 800, letterSpacing: '0.04em' }}>
            {scene.kicker}
          </span>
        </div>
        <div style={{
          display: 'grid', gridTemplateColumns: '1fr 1fr',
          gap: 10, marginTop: '7%',
        }}>
          {items.map((item, index) => {
            const Icon = TILE_ICONS[index % TILE_ICONS.length];
            const p = pop(frame, fps, 8 + index * 5);
            const focused = index === focusIndex;
            const tileColor = index % 3 === 0 ? accent : index % 3 === 1 ? highlight : accent2;
            return (
              <div key={`${index}-${item}`} style={{
                minHeight: 86,
                padding: 12,
                borderRadius: Math.min(18, Math.max(4, ad.layout.cardRadius + 8)),
                background: tileBg(tileColor),
                border: `1px solid ${withAlpha(tileColor, 0.42)}`,
                opacity: p,
                transform: `scale(${0.82 + p * 0.18 + (focused ? 0.04 : 0)})`,
                boxShadow: focused ? `0 0 30px ${withAlpha(tileColor, 0.42)}` : undefined,
              }}>
                <Icon size={20} color={tileColor} />
                <div style={{
                  ...bodyStyle, marginTop: 10, fontWeight: 700, fontSize: 11, lineHeight: 1.2,
                }}>{item}</div>
              </div>
            );
          })}
        </div>
      </div>
      <div style={{
        position: 'absolute', left: '6%', top: '8%',
        ...titleStyle, fontSize: 24, fontWeight: 800,
        textShadow: textShadowFor(ad),
      }}>{scene.headline}</div>
    </AbsoluteFill>
  );
};

/** Closing product CTA: brand, benefit line, button, floating evidence cards. */
export const DemoCTA: React.FC<Props> = ({ scene, themeColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const skin = useDemoSkin();
  const { ad, ink, accent2, highlight, labelStyle, titleStyle, bodyStyle } = skin;
  const accent = themeColor || skin.accent;
  const p = pop(frame, fps, 4);
  const glow = withAlpha(accent, 0.22);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      {/* CinemaBackdrop already grades and darkens the plate for readable type.
          A second near-opaque black wash made every closing card fail exposure
          QA and hid its authored colour. Keep the CTA premium while letting the
          plate carry the image: add a controlled brand glow and a light contrast
          wash instead of crushing the whole final shot. */}
      <AbsoluteFill style={{
        background: `radial-gradient(ellipse at 50% 42%, ${glow} 0%, transparent 62%), ${skin.wash}`,
      }} />
      {cardsFrom(scene).slice(0, 4).map((item, index) => (
        <div key={`${index}-${item}`} style={{
          ...skin.panelStyle,
          position: 'absolute',
          left: `${6 + (index % 2) * 52}%`,
          top: `${18 + Math.floor(index / 2) * 48}%`,
          width: '38%',
          opacity: p * 0.72,
          transform: `perspective(800px) rotateY(${Math.sin(frame / (fps * 2) + index) * 8}deg)`,
        }}>
          <div style={{ ...labelStyle, color: index % 2 ? accent2 : highlight }}>{item}</div>
        </div>
      ))}
      <div style={{
        position: 'absolute', left: '8%', right: '8%', top: '34%',
        textAlign: 'center', opacity: p,
      }}>
        <div style={{
          ...titleStyle,
          fontSize: 34, fontWeight: 800,
          color: ink, lineHeight: 1.08,
          textShadow: textShadowFor(ad),
        }}>{scene.headline}</div>
        {scene.subline && <div style={{
          display: 'inline-block', marginTop: 22, padding: '12px 34px',
          borderRadius: ad.layout.accentShape === 'frame' ? Math.max(4, ad.layout.cardRadius) : 99,
          background: accent,
          ...labelStyle, fontWeight: 800,
          letterSpacing: '0.14em', color: ad.palette.onAccent,
        }}>{scene.subline}</div>}
      </div>
    </AbsoluteFill>
  );
};
