import React from 'react';
import {
  AbsoluteFill,
  interpolate,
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
import { readableTextColor } from '../utils/color';

type Props = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const ACCENT_SECONDARY = '#F59E0B';
const ACCENT_GREEN = '#34D399';

const pop = (frame: number, fps: number, delay: number) => spring({
  frame: frame - delay,
  fps,
  config: { damping: 16, stiffness: 150, mass: 0.65 },
});

const cardsFrom = (scene: SceneItem): string[] => {
  const supplied = (scene.bullets || []).map((item) => String(item).trim()).filter(Boolean);
  return supplied.length ? supplied.slice(0, 6) : [
    'Brokerage CRM', 'Trading Terminal', 'Liquidity',
    'Back Office', 'Advanced Plugins', 'More',
  ];
};

const panelStyle: React.CSSProperties = {
  background: 'rgba(10,18,24,0.74)',
  border: '1px solid rgba(52,211,153,0.28)',
  borderRadius: 14,
  backdropFilter: 'blur(16px)',
  boxShadow: '0 26px 70px rgba(0,0,0,0.62)',
  padding: '14px 18px',
  color: '#E2E8F0',
};

const label: React.CSSProperties = {
  font: '700 13px "JetBrains Mono", monospace',
  letterSpacing: '0.08em',
};

/** Tilted product panels drifting over a dark tech field, with a clicking cursor. */
export const FloatingPanels: React.FC<Props> = ({ scene, themeColor, isLandscape }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const panels = cardsFrom(scene).slice(0, 4);
  const clickCycle = Math.floor(frame / Math.max(12, fps * 0.9)) % panels.length;
  const cursorX = 22 + clickCycle * 17;
  const cursorY = 34 + (clickCycle % 2) * 18;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: 'linear-gradient(160deg,rgba(2,6,9,0.86),rgba(2,10,8,0.52))' }} />
      {panels.map((item, index) => {
        const p = pop(frame, fps, index * 7);
        const drift = Math.sin(frame / (fps * 1.6) + index) * 5;
        const tilt = Math.sin(frame / (fps * 2.2) + index * 1.4) * 7;
        return (
          <div key={item} style={{
            ...panelStyle,
            position: 'absolute',
            left: `${8 + (index % 2) * 42}%`,
            top: `${16 + Math.floor(index / 2) * 33}%`,
            width: isLandscape ? '34%' : '46%',
            opacity: p,
            transform: `perspective(900px) rotateY(${tilt}deg) rotateX(${tilt / 2}deg) translateY(${drift}px) scale(${0.94 + p * 0.06})`,
            borderColor: index % 2 ? `${ACCENT_SECONDARY}55` : `${ACCENT_GREEN}55`,
          }}>
            <div style={{ ...label, color: index % 2 ? ACCENT_SECONDARY : ACCENT_GREEN }}>
              {String(index + 1).padStart(2, '0')}
            </div>
            <div style={{ marginTop: 8, font: '700 16px "Inter", sans-serif' }}>{item}</div>
          </div>
        );
      })}
      <MousePointer2
        size={26}
        color="#FFFFFF"
        style={{
          position: 'absolute',
          left: `${cursorX}%`,
          top: `${cursorY}%`,
          opacity: 0.9,
          transform: `scale(${1 + Math.sin((frame % 12) / 12 * Math.PI) * 0.18})`,
          filter: 'drop-shadow(0 4px 10px rgba(0,0,0,0.9))',
        }}
      />
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '8%',
        font: '800 26px "Montserrat", sans-serif', color: '#F8FAFC',
        textShadow: '0 8px 30px rgba(0,0,0,0.9)',
      }}>{scene.headline}</div>
      <div style={{
        position: 'absolute', left: '7%', bottom: '7%',
        width: 60, height: 3, background: themeColor,
      }} />
    </AbsoluteFill>
  );
};

/** Feature checklist: browser-like cards stack in one at a time with a tick. */
export const FeatureStack: React.FC<Props> = ({ scene, themeColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const items = cardsFrom(scene).slice(0, 5);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: 'linear-gradient(180deg,rgba(2,6,9,0.9),rgba(2,8,10,0.55))' }} />
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '7%',
        font: '700 12px "JetBrains Mono", monospace',
        letterSpacing: '0.2em', color: ACCENT_GREEN,
      }}>{scene.kicker || 'WORK TOGETHER'}</div>
      <div style={{
        position: 'absolute', left: '7%', right: '7%', top: '11%',
        font: '800 28px "Montserrat", sans-serif', color: '#F8FAFC',
      }}>{scene.headline}</div>
      {items.map((item, index) => {
        const p = pop(frame, fps, 12 + index * 8);
        const color = index % 2 ? ACCENT_SECONDARY : (index === 0 ? themeColor : ACCENT_GREEN);
        return (
          <div key={item} style={{
            position: 'absolute',
            left: `${7 + index * 1.2}%`,
            right: `${7 - index * 0.6}%`,
            top: `${25 + index * 12}%`,
            height: '9.5%',
            display: 'flex', alignItems: 'center', gap: 12,
            padding: '0 16px',
            background: 'rgba(8,14,20,0.86)',
            border: '1px solid rgba(255,255,255,0.12)',
            borderLeft: `4px solid ${color}`,
            borderRadius: 10,
            opacity: p,
            transform: `translateX(${(1 - p) * -60}px)`,
            ...(index === items.length - 1 ? {} : {}),
          }}>
            <Check size={17} color={color} />
            <span style={{ font: '700 14px "Inter", sans-serif', color: '#E2E8F0' }}>{item}</span>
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
  const items = cardsFrom(scene);
  const focusIndex = Math.floor(frame / Math.max(14, fps * 0.85)) % items.length;
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      <AbsoluteFill style={{ background: 'rgba(2,5,8,0.5)' }} />
      <div style={{
        position: 'absolute', left: '50%', top: '52%',
        width: '72%', height: '70%',
        transform: 'translate(-50%,-50%)',
        background: 'rgba(7,12,18,0.94)',
        border: '1px solid rgba(255,255,255,0.16)',
        borderRadius: 34,
        padding: '5% 5% 4%',
        boxShadow: '0 40px 90px rgba(0,0,0,0.75)',
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ font: '800 14px "Inter", sans-serif', color: '#F8FAFC' }}>
            {scene.kicker || 'STUDIO'}
          </span>
          <span style={{
            font: '700 8px "JetBrains Mono", monospace',
            letterSpacing: '0.12em', color: ACCENT_GREEN,
          }}>ONLINE</span>
        </div>
        <div style={{
          display: 'grid', gridTemplateColumns: '1fr 1fr',
          gap: 10, marginTop: '7%',
        }}>
          {items.map((item, index) => {
            const Icon = TILE_ICONS[index % TILE_ICONS.length];
            const p = pop(frame, fps, 8 + index * 5);
            const focused = index === focusIndex;
            const tileColor = index % 3 === 0 ? themeColor : index % 3 === 1 ? ACCENT_GREEN : ACCENT_SECONDARY;
            return (
              <div key={item} style={{
                minHeight: 86,
                padding: 12,
                borderRadius: 16,
                background: `linear-gradient(140deg, ${tileColor}32, rgba(18,24,32,0.92))`,
                border: `1px solid ${tileColor}55`,
                opacity: p,
                transform: `scale(${0.82 + p * 0.18 + (focused ? 0.04 : 0)})`,
                boxShadow: focused ? `0 0 30px ${tileColor}66` : undefined,
              }}>
                <Icon size={20} color={tileColor} />
                <div style={{
                  marginTop: 10, font: '700 11px "Inter", sans-serif',
                  color: '#F1F5F9', lineHeight: 1.2,
                }}>{item}</div>
              </div>
            );
          })}
        </div>
        <div style={{
          marginTop: '6%', textAlign: 'center',
          font: '800 12px "JetBrains Mono", monospace',
          letterSpacing: '0.13em', color: readableTextColor(themeColor),
          background: themeColor, borderRadius: 99, padding: '9px 0',
        }}>BOOK FREE DEMO</div>
      </div>
      <div style={{
        position: 'absolute', left: '6%', top: '8%',
        font: '800 24px "Montserrat", sans-serif', color: '#F8FAFC',
        textShadow: '0 8px 30px rgba(0,0,0,0.9)',
      }}>{scene.headline}</div>
    </AbsoluteFill>
  );
};

/** Closing product CTA: brand, benefit line, button, floating evidence cards. */
export const DemoCTA: React.FC<Props> = ({ scene, themeColor }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = pop(frame, fps, 4);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', zIndex: 26 }}>
      {/* CinemaBackdrop already grades and darkens the plate for readable type.
          A second near-opaque black wash made every closing card fail exposure
          QA and hid its authored colour. Keep the CTA premium while letting the
          plate carry the image: add a controlled brand glow and a light contrast
          wash instead of crushing the whole final shot. */}
      <AbsoluteFill style={{
        background: `radial-gradient(ellipse at 50% 42%, ${themeColor}38 0%, transparent 62%), linear-gradient(160deg,rgba(2,6,9,0.38),rgba(5,14,12,0.22))`,
      }} />
      {cardsFrom(scene).slice(0, 4).map((item, index) => (
        <div key={item} style={{
          ...panelStyle,
          position: 'absolute',
          left: `${6 + (index % 2) * 52}%`,
          top: `${18 + Math.floor(index / 2) * 48}%`,
          width: '38%',
          opacity: p * 0.72,
          transform: `perspective(800px) rotateY(${Math.sin(frame / (fps * 2) + index) * 8}deg)`,
        }}>
          <div style={{ ...label, color: index % 2 ? ACCENT_SECONDARY : ACCENT_GREEN }}>{item}</div>
        </div>
      ))}
      <div style={{
        position: 'absolute', left: '8%', right: '8%', top: '34%',
        textAlign: 'center', opacity: p,
      }}>
        <div style={{
          font: '800 34px "Montserrat", sans-serif',
          color: '#FFFFFF', lineHeight: 1.08,
          textShadow: '0 12px 40px rgba(0,0,0,0.95)',
        }}>{scene.headline}</div>
        <div style={{
          display: 'inline-block', marginTop: 22, padding: '12px 34px',
          borderRadius: 99, background: themeColor,
          font: '800 13px "JetBrains Mono", monospace',
          letterSpacing: '0.14em', color: readableTextColor(themeColor),
        }}>{scene.subline || 'BOOK FREE DEMO'}</div>
      </div>
    </AbsoluteFill>
  );
};
