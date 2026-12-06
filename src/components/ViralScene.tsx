import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';

/**
 * Full-frame vertical explainer composition.
 *
 * The old scene director placed a small lower-third card over an empty
 * backdrop: readable on a desktop monitor, invisible on a phone. This layout
 * is built for a 9:16 feed instead - one huge centred headline, one large
 * animated graphic, nothing decorative in the corners - and every movement is
 * driven by frame progress, never by camera noise.
 */

const clamp = { extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const };

const ease = Easing.bezier(0.16, 1, 0.3, 1);

const enter = (frame: number, delay: number, duration: number) =>
  interpolate(frame, [delay, delay + duration], [0, 1], { ...clamp, easing: ease });

const accentWordIndex = (words: string[]) =>
  words.reduce((best, word, index) => (word.length > words[best].length ? index : best), 0);

const accentWords = new Set(['wealth', 'time', 'growth', 'interest', 'compound', 'money', 'save', 'saving', 'savings', 'deposit', 'deposits', 'consistency', 'years', 'multiplies', 'doubles']);

const Headline: React.FC<{
  text: string;
  themeColor: string;
  frame: number;
  size: number;
  delay?: number;
}> = ({ text, themeColor, frame, size, delay = 2 }) => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return null;
  const longest = accentWordIndex(words);
  return (
    <div style={{
      display: 'flex',
      flexWrap: 'wrap',
      justifyContent: 'center',
      alignItems: 'baseline',
      columnGap: size * 0.24,
      rowGap: size * 0.02,
      width: '100%',
      fontFamily: '"Montserrat", "Arial Black", system-ui, sans-serif',
      fontWeight: 900,
      fontSize: size,
      lineHeight: 0.98,
      letterSpacing: '-0.035em',
      textAlign: 'center',
      textTransform: 'uppercase',
      color: '#FFFFFF',
    }}>
      {words.map((word, index) => {
        const p = enter(frame, delay + index * 2.2, 14);
        const marked = index === longest || accentWords.has(word.toLowerCase().replace(/[^a-z]/g, ''));
        return (
          <span key={`${word}-${index}`} style={{ position: 'relative', display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * size * 0.32}px)` }}>
            {marked && (
              <span style={{
                position: 'absolute',
                left: '-0.07em',
                right: '-0.07em',
                top: '0.1em',
                bottom: '0.03em',
                borderRadius: size * 0.05,
                background: themeColor,
                transform: `skewX(-8deg) scaleX(${p})`,
                transformOrigin: 'left center',
              }} />
            )}
            <span style={{ position: 'relative', color: marked ? '#061019' : '#FFFFFF' }}>
              {word}
            </span>
          </span>
        );
      })}
    </div>
  );
};

const Kicker: React.FC<{ text: string; themeColor: string; frame: number }> = ({ text, themeColor, frame }) => {
  const p = enter(frame, 0, 10);
  if (!text) return null;
  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: 12,
      opacity: p,
      transform: `translateY(${(1 - p) * 10}px)`,
      fontFamily: '"JetBrains Mono", monospace',
      fontSize: 26,
      fontWeight: 700,
      letterSpacing: '0.2em',
      textTransform: 'uppercase',
      color: themeColor,
    }}>
      <span style={{ width: 26, height: 2, background: themeColor }} />
      {text}
      <span style={{ width: 26, height: 2, background: themeColor }} />
    </div>
  );
};

const Bars: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const supplied = (scene.barValues || []).filter((bar) => Number.isFinite(bar.value) && bar.value >= 0);
  const values = supplied.length
    ? supplied.slice(0, 5)
    : [
        { label: 'Start', value: 12 },
        { label: 'Habit', value: 30 },
        { label: 'Time', value: 62 },
        { label: 'Result', value: 100 },
      ];
  const max = Math.max(1, ...values.map((bar) => bar.value));
  return (
    <div style={{
      display: 'flex',
      alignItems: 'flex-end',
      justifyContent: 'center',
      gap: 20,
      width: '100%',
      height: 430,
      marginTop: 26,
    }}>
      {values.map((bar, index) => {
        const p = enter(frame, 10 + index * 5, 20);
        const height = Math.max(8, (bar.value / max) * 100);
        return (
          <div key={`${bar.label}-${index}`} style={{ flex: 1, maxWidth: 150, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
            <div style={{
              fontFamily: '"Montserrat", sans-serif',
              fontWeight: 900,
              fontSize: 28,
              color: index === values.length - 1 ? themeColor : '#E2E8F0',
              opacity: p,
            }}>{Math.round(bar.value)}</div>
            <div style={{
              width: '100%',
              height: `${height * p}%`,
              borderRadius: '10px 10px 4px 4px',
              background: index === values.length - 1
                ? `linear-gradient(180deg, ${themeColor}, ${themeColor}55)`
                : 'linear-gradient(180deg, #E2E8F0, #64748B)',
              boxShadow: index === values.length - 1 ? `0 0 42px ${themeColor}66` : 'none',
            }} />
            <div style={{
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: 18,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              color: '#94A3B8',
              whiteSpace: 'nowrap',
            }}>{bar.label}</div>
          </div>
        );
      })}
    </div>
  );
};

const Steps: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const items = (scene.bullets || []).filter(Boolean).slice(0, 3);
  const labels = items.length >= 2
    ? items
    : ['Start small', 'Stay consistent', 'Let time work'];
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, width: '100%', marginTop: 30 }}>
      {labels.map((label, index) => {
        const p = enter(frame, 8 + index * 7, 18);
        return (
          <div key={`${label}-${index}`} style={{
            display: 'flex',
            alignItems: 'center',
            gap: 22,
            padding: '18px 24px',
            borderRadius: 16,
            border: `1px solid ${index === 0 ? themeColor : 'rgba(148,163,184,0.28)'}`,
            background: index === 0 ? `${themeColor}1a` : 'rgba(15,23,42,0.6)',
            opacity: p,
            transform: `translateX(${(1 - p) * -26}px)`,
          }}>
            <div style={{
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: 40,
              fontWeight: 700,
              color: index === 0 ? themeColor : '#64748B',
              minWidth: 62,
            }}>{String(index + 1).padStart(2, '0')}</div>
            <div style={{
              fontFamily: '"Montserrat", sans-serif',
              fontSize: 32,
              fontWeight: 800,
              color: '#F8FAFC',
              lineHeight: 1.15,
            }}>{label}</div>
          </div>
        );
      })}
    </div>
  );
};

const Compare: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const left = scene.leftLabel || 'Without time';
  const right = scene.rightLabel || 'With time';
  const leftBody = scene.subline || 'Money sits still';
  const rightBody = scene.bullets?.[0] || 'Money keeps compounding';
  const pA = enter(frame, 6, 16);
  const pB = enter(frame, 14, 16);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, width: '100%', marginTop: 28 }}>
      <div style={{ padding: '22px 26px', borderRadius: 16, border: '1px solid rgba(248,113,113,0.5)', background: 'rgba(127,29,29,0.28)', opacity: pA }}>
        <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 18, letterSpacing: '0.14em', color: '#FCA5A5', marginBottom: 8 }}>{left.toUpperCase()}</div>
        <div style={{ fontFamily: '"Montserrat", sans-serif', fontSize: 30, fontWeight: 800, color: '#FEE2E2' }}>{leftBody}</div>
      </div>
      <div style={{ padding: '22px 26px', borderRadius: 16, border: `1px solid ${themeColor}`, background: `${themeColor}1f`, opacity: pB }}>
        <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 18, letterSpacing: '0.14em', color: themeColor, marginBottom: 8 }}>{right.toUpperCase()}</div>
        <div style={{ fontFamily: '"Montserrat", sans-serif', fontSize: 30, fontWeight: 800, color: '#FFFFFF' }}>{rightBody}</div>
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 40, width: '86%', height: 210, marginTop: 14 }}>
        {[{ p: pA, h: 34, color: '#F87171' }, { p: pB, h: 100, color: themeColor }].map((bar, index) => (
          <div key={index} style={{ flex: 1, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: '100%',
              height: `${bar.h * bar.p}%`,
              borderRadius: '10px 10px 4px 4px',
              background: `linear-gradient(180deg, ${bar.color}, ${bar.color}44)`,
              opacity: bar.p,
            }} />
            <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 18, letterSpacing: '0.12em', color: '#94A3B8', opacity: bar.p }}>
              {index === 0 ? 'FLAT' : 'COMPOUNDED'}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const Orbit: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const p = enter(frame, 4, 22);
  const value = (scene.statValue || scene.headline.match(/\d[\d,.]*%?/)?.[0] || '∞').slice(0, 8);
  const rotate = frame * 0.35;
  return (
    <div style={{ position: 'relative', width: 460, height: 460, marginTop: 16, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      {[0, 1, 2].map((ring) => (
        <div key={ring} style={{
          position: 'absolute',
          inset: ring * 54,
          borderRadius: '50%',
          border: `${ring === 0 ? 3 : 1.5}px solid ${ring === 0 ? themeColor : 'rgba(148,163,184,0.35)'}`,
          opacity: p * (1 - ring * 0.25),
          transform: `rotate(${rotate * (ring % 2 ? -1 : 1)}deg)`,
          borderTopColor: 'transparent',
        }} />
      ))}
      <div style={{
        fontFamily: '"Montserrat", sans-serif',
        fontSize: value.length > 5 ? 96 : 124,
        fontWeight: 900,
        color: themeColor,
        letterSpacing: '-0.04em',
        opacity: p,
        textShadow: `0 0 60px ${themeColor}55`,
      }}>{value}</div>
    </div>
  );
};

const Graphic: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const type = String(scene.type);
  if (type === 'data_viz' || type === 'three_d_bars' || type === 'candlestick_chart') {
    return <Bars scene={scene} themeColor={themeColor} frame={frame} />;
  }
  if (type === 'process_diagram' || type === 'step_list') {
    return <Steps scene={scene} themeColor={themeColor} frame={frame} />;
  }
  if (type === 'split_compare') {
    return <Compare scene={scene} themeColor={themeColor} frame={frame} />;
  }
  if (type === 'cinema_outro') {
    const p = enter(frame, 18, 18);
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 22, marginTop: 34 }}>
        <div style={{ width: `${p * 70}%`, height: 8, borderRadius: 4, background: `linear-gradient(90deg, ${themeColor}, transparent)` }} />
        <div style={{
          padding: '16px 34px',
          borderRadius: 999,
          border: `2px solid ${themeColor}`,
          color: themeColor,
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 26,
          letterSpacing: '0.18em',
          fontWeight: 700,
          opacity: p,
        }}>SAVE THIS</div>
      </div>
    );
  }
  return <Orbit scene={scene} themeColor={themeColor} frame={frame} />;
};

export const ViralScene: React.FC<{
  scene: SceneItem;
  themeColor: string;
  index: number;
  count: number;
  character?: boolean;
}> = ({ scene, themeColor, index, count, character = false }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const portrait = height > width;
  const headline = String(scene.headline || '').trim();
  const length = headline.length;
  const size = portrait
    ? character
      ? length > 52 ? 58 : length > 34 ? 66 : 74
      : length > 70 ? 66 : length > 48 ? 76 : length > 30 ? 88 : 100
    : 62;
  const subline = String(scene.subline || '').trim();
  const progress = Math.min(1, (index + 1) / Math.max(1, count));

  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', padding: portrait ? '0 6%' : '0 10%' }}>
      {/* Static depth field: no transforms, so the type can never shake. */}
      <AbsoluteFill style={{
        background: `radial-gradient(ellipse at 50% 38%, ${themeColor}1f 0%, transparent 58%)`,
        opacity: 0.9,
      }} />
      <div style={{
        width: '100%',
        maxWidth: 900,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: portrait ? 22 : 16,
        marginTop: character ? -height * 0.225 : -height * 0.02,
      }}>
        <Kicker text={String(scene.kicker || '')} themeColor={themeColor} frame={frame} />

        <Headline text={headline} themeColor={themeColor} frame={frame} size={size} />
        {subline && (
          <div style={{
            maxWidth: 820,
            textAlign: 'center',
            fontFamily: '"Inter", system-ui, sans-serif',
            fontSize: 30,
            fontWeight: 500,
            lineHeight: 1.28,
            color: 'rgba(226,232,240,0.92)',
            opacity: enter(frame, 12, 14),
          }}>{subline}</div>
        )}

        {!character && <Graphic scene={scene} themeColor={themeColor} frame={frame} />}
      </div>

      {/* One thin progress rail, no corner clutter. */}
      <div style={{ position: 'absolute', left: '8%', right: '8%', bottom: '6.2%', height: 3, borderRadius: 2, background: 'rgba(148,163,184,0.18)' }}>
        <div style={{ width: `${progress * 100}%`, height: '100%', borderRadius: 2, background: themeColor, opacity: 0.8 }} />
      </div>
    </AbsoluteFill>
  );
};
