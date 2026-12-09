import React from 'react';
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';
import { Hybrid3DStage } from './Hybrid3DStage';
import { ThreeDCharacterWorld } from './ThreeDCharacterWorld';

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

const hashString = (value: string) => {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return Math.abs(hash);
};

const Headline: React.FC<{
  text: string;
  themeColor: string;
  frame: number;
  size: number;
  delay?: number;
  delays?: number[];
  accent?: number;
  stagger?: boolean;
  resolve?: boolean;
}> = ({ text, themeColor, frame, size, delay = 2, delays, accent, stagger = false, resolve = false }) => {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return null;
  const longest = accent === undefined ? accentWordIndex(words) : Math.min(accent, words.length - 1);
  return (
    <div style={{
      display: 'flex',
      flexWrap: 'wrap',
      // Without this the column flexbox shrinks the headline to one row height
      // and the remaining rows paint over the subline below.
      flexShrink: 0,
      justifyContent: 'center',
      alignItems: 'baseline',
      columnGap: size * 0.24,
      // A wrapped headline needs real leading. At 0.98 the second row's caps
      // grew past the box and collided with the subline underneath it.
      rowGap: size * 0.12,
      width: '100%',
      fontFamily: '"Montserrat", "Arial Black", system-ui, sans-serif',
      fontWeight: 900,
      fontSize: size,
      lineHeight: 1.08,
      letterSpacing: '-0.035em',
      textAlign: 'center',
      textTransform: 'uppercase',
      color: '#FFFFFF',
    }}>
      {words.map((word, index) => {
        const baseHit = delays && delays.length ? delays[0] : delay;
        const hit = resolve
          ? baseHit + index * 0.8
          : delays && index < delays.length
            ? delays[index]
            : delay + index * 2.2;
        const p = enter(frame, hit, stagger ? 9 : resolve ? 18 : 14);
        const marked = index === longest || accentWords.has(word.toLowerCase().replace(/[^a-z]/g, ''));
        // A payoff line resolves as a block: words converge from a spread with
        // a short blur, which reads as a designed lock-up, not a title card.
        const spread = resolve ? (1 - p) * (index - (words.length - 1) / 2) * size * 0.24 : 0;
        const settle = resolve ? 0.9 + p * 0.1 : 1;
        return (
          <span key={`${word}-${index}`} style={{
            position: 'relative',
            display: 'inline-block',
            opacity: p,
            transform: `translate(${spread}px, ${(1 - p) * size * (resolve ? 0.2 : 0.32)}px) scale(${settle})`,
            filter: resolve && p < 0.99 ? `blur(${(1 - p) * 5}px)` : undefined,
          }}>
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
  // Never invent figures. A scene without supplied values gets a value-free
  // block rhythm: it still moves, but it makes no factual claim on screen.
  const hasData = supplied.length >= 2;
  const values = hasData
    ? supplied.slice(0, 5)
    : [
        { label: '', value: 38 },
        { label: '', value: 58 },
        { label: '', value: 76 },
        { label: '', value: 100 },
      ];
  const max = Math.max(1, ...values.map((bar) => bar.value));
  return (
    <div style={{
      display: 'flex',
      alignItems: 'flex-end',
      justifyContent: 'center',
      gap: 20,
      width: '100%',
      height: 560,
      marginTop: 26,
    }}>
      {values.map((bar, index) => {
        const p = enter(frame, 10 + index * 5, 20);
        const height = Math.max(8, (bar.value / max) * 100);
        return (
          <div key={`${bar.label}-${index}`} style={{ flex: 1, maxWidth: 150, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
            {hasData && (
              <div style={{
                fontFamily: '"Montserrat", sans-serif',
                fontWeight: 900,
                fontSize: 32,
                color: index === values.length - 1 ? themeColor : '#E2E8F0',
                opacity: p,
              }}>{Math.round(bar.value)}</div>
            )}
            <div style={{
              width: '100%',
              height: `${height * p}%`,
              borderRadius: '10px 10px 4px 4px',
              background: index === values.length - 1
                ? `linear-gradient(180deg, ${themeColor}, ${themeColor}55)`
                : 'linear-gradient(180deg, #E2E8F0, #64748B)',
              boxShadow: index === values.length - 1 ? `0 0 42px ${themeColor}66` : 'none',
            }} />
            {bar.label ? (
              <div style={{
                fontFamily: '"JetBrains Mono", monospace',
                fontSize: 18,
                letterSpacing: '0.06em',
                textTransform: 'uppercase',
                color: '#94A3B8',
                whiteSpace: 'nowrap',
              }}>{bar.label}</div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
};

const Steps: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const items = (scene.bullets || []).filter(Boolean).slice(0, 3);
  // Authored copy only. Invented step copy used to read as advice on topics
  // that had nothing to do with it, so an unsupplied scene shows the numbered
  // rhythm alone.
  const labels = items.length >= 2 ? items : ['', '', ''];
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 22, width: '100%', marginTop: 34 }}>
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
            {label ? (
              <div style={{
                fontFamily: '"Montserrat", sans-serif',
                fontSize: 32,
                fontWeight: 800,
                color: '#F8FAFC',
                lineHeight: 1.15,
              }}>{label}</div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
};

const Compare: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  // A compare card must never invent a financial example. Use the scene's own
  // copy, and fall back to neutral editorial framing only when it is absent.
  const left = scene.leftLabel || 'THE CLAIM';
  const right = scene.rightLabel || 'THE EVIDENCE';
  const leftBody = scene.subline || scene.kicker || 'What is being claimed';
  const rightBody = scene.bullets?.[0] || scene.headline || 'What the evidence shows';
  const supplied = (scene.barValues || []).filter((bar) => Number.isFinite(bar.value) && bar.value >= 0);
  // Unsupplied bars are a value-free shape rhythm, never a data claim.
  const hasData = supplied.length >= 2;
  const bars = hasData
    ? supplied.slice(0, 2)
    : [{ label: '', value: 34 }, { label: '', value: 100 }];
  const max = Math.max(1, ...bars.map((bar) => bar.value));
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
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 40, width: '86%', height: 280, marginTop: 14 }}>
        {bars.map((bar, index) => {
          const p = index === 0 ? pA : pB;
          const color = index === 0 ? '#F87171' : themeColor;
          return (
            <div key={`${bar.label}-${index}`} style={{ flex: 1, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
              <div style={{
                width: '100%',
                height: `${Math.max(8, (bar.value / max) * 100) * p}%`,
                borderRadius: '10px 10px 4px 4px',
                background: `linear-gradient(180deg, ${color}, ${color}44)`,
                opacity: p,
              }} />
              {hasData && bar.label ? (
                <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 18, letterSpacing: '0.12em', color: '#94A3B8', opacity: p, textAlign: 'center' }}>
                  {bar.label}
                </div>
              ) : null}
            </div>
          );
        })}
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

const Backdrop: React.FC<{ themeColor: string; seed: number; hasMedia: boolean }> = ({ themeColor, seed, hasMedia }) => {
  const originX = [28, 50, 72][seed % 3];
  const originY = [24, 36, 52][Math.floor(seed / 3) % 3];
  const ringLeft = seed % 2 === 0;
  const editorialPalettes = [
    "linear-gradient(145deg, #164E63 0%, #0F766E 46%, #172554 100%)",
    "linear-gradient(145deg, #7C2D12 0%, #9A3412 48%, #3F1D2E 100%)",
    "linear-gradient(145deg, #1E3A8A 0%, #2563EB 48%, #312E81 100%)",
    "linear-gradient(145deg, #365314 0%, #4D7C0F 48%, #164E63 100%)",
    "linear-gradient(145deg, #713F12 0%, #A16207 48%, #7C2D12 100%)",
    "linear-gradient(145deg, #334155 0%, #475569 48%, #155E75 100%)",
  ];
  return (
    <AbsoluteFill style={{ background: hasMedia ? "transparent" : editorialPalettes[seed % editorialPalettes.length] }}>
      <AbsoluteFill style={{ background: `radial-gradient(ellipse at ${originX}% ${originY}%, ${themeColor}2b 0%, transparent 62%)` }} />
      <AbsoluteFill style={{
        backgroundImage: 'radial-gradient(rgba(148,163,184,0.22) 1px, transparent 1px)',
        backgroundSize: '36px 36px',
        opacity: 0.35,
        maskImage: 'radial-gradient(ellipse at 50% 42%, black 24%, transparent 76%)',
        WebkitMaskImage: 'radial-gradient(ellipse at 50% 42%, black 24%, transparent 76%)',
      }} />
      <div style={{
        position: 'absolute',
        top: originY > 34 ? 'auto' : '8%',
        bottom: originY > 34 ? '6%' : 'auto',
        [ringLeft ? 'left' : 'right']: -230,
        width: 560,
        height: 560,
        borderRadius: '50%',
        border: `1px solid ${themeColor}33`,
        boxShadow: `inset 0 0 120px ${themeColor}14`,
      }} />
      <div style={{
        position: 'absolute',
        top: '17%',
        [ringLeft ? 'right' : 'left']: '9%',
        width: 74,
        height: 74,
        border: `2px solid ${themeColor}2e`,
        transform: 'rotate(45deg)',
      }} />
    </AbsoluteFill>
  );
};

const Timeline: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const items = (scene.bullets || []).filter(Boolean).slice(0, 3);
  const labels = items.length >= 2 ? items : ['', '', ''];
  const draw = enter(frame, 6, 26);
  return (
    <div style={{ position: 'relative', width: '100%', marginTop: 34, paddingLeft: 72 }}>
      <div style={{ position: 'absolute', left: 26, top: 8, bottom: 8, width: 4, borderRadius: 2, background: 'rgba(148,163,184,0.22)' }} />
      <div style={{ position: 'absolute', left: 26, top: 8, width: 4, height: `${draw * 88}%`, borderRadius: 2, background: `linear-gradient(180deg, ${themeColor}, ${themeColor}55)` }} />
      <div style={{ display: 'flex', flexDirection: 'column', gap: 46 }}>
        {labels.map((label, index) => {
          const p = enter(frame, 10 + index * 8, 16);
          return (
            <div key={`${label}-${index}`} style={{ position: 'relative', opacity: p, transform: `translateX(${(1 - p) * 22}px)` }}>
              <div style={{
                position: 'absolute',
                left: -54,
                top: 2,
                width: 22,
                height: 22,
                borderRadius: '50%',
                background: index === labels.length - 1 ? themeColor : '#0B1120',
                border: `2px solid ${themeColor}`,
                boxShadow: index === labels.length - 1 ? `0 0 28px ${themeColor}88` : 'none',
                transform: `scale(${p})`,
              }} />
              <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 17, letterSpacing: '0.16em', color: themeColor, marginBottom: 6 }}>
                STAGE {String(index + 1).padStart(2, '0')}
              </div>
              {label ? (
                <div style={{ fontFamily: '"Montserrat", sans-serif', fontSize: 32, fontWeight: 800, color: '#F8FAFC', lineHeight: 1.18 }}>
                  {label}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

const IsoBars: React.FC<{ scene: SceneItem; themeColor: string; frame: number }> = ({ scene, themeColor, frame }) => {
  const supplied = (scene.barValues || []).filter((bar) => Number.isFinite(bar.value) && bar.value >= 0);
  // Same rule as Bars: an unsupplied chart renders a shape rhythm, not a
  // fabricated series with invented labels and values.
  const hasData = supplied.length >= 2;
  const values = hasData
    ? supplied.slice(0, 4)
    : [
        { label: '', value: 34 },
        { label: '', value: 56 },
        { label: '', value: 78 },
        { label: '', value: 100 },
      ];
  const max = Math.max(1, ...values.map((bar) => bar.value));
  return (
    <div style={{
      display: 'flex',
      alignItems: 'flex-end',
      justifyContent: 'center',
      gap: 44,
      width: '100%',
      height: 570,
      marginTop: 24,
      paddingTop: 52,
      perspective: 1100,
    }}>
      {values.map((bar, index) => {
        const p = enter(frame, 10 + index * 6, 18);
        const capHeight = 386;
        const h = Math.max(26, (bar.value / max) * capHeight) * p;
        return (
          <div key={`${bar.label}-${index}`} style={{ width: 140, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end', height: '100%' }}>
            {hasData && (
              <div style={{ fontFamily: '"Montserrat", sans-serif', fontWeight: 900, fontSize: 34, color: index === values.length - 1 ? themeColor : '#E2E8F0', marginBottom: 12, opacity: p }}>
                {Math.round(bar.value)}
              </div>
            )}
            <div style={{ position: 'relative', width: 104, height: h, transformStyle: 'preserve-3d' }}>
              <div style={{ position: 'absolute', inset: 0, background: `linear-gradient(180deg, ${index === values.length - 1 ? themeColor : '#CBD5E1'}, ${index === values.length - 1 ? themeColor : '#64748B'}55)`, borderRadius: '3px 3px 0 0', boxShadow: index === values.length - 1 ? `0 0 46px ${themeColor}55` : 'none' }} />
              <div style={{ position: 'absolute', left: 0, right: 0, top: -20, height: 20, background: index === values.length - 1 ? themeColor : '#E2E8F0', opacity: 0.85, transform: 'skewX(-46deg)', transformOrigin: 'bottom left' }} />
              <div style={{ position: 'absolute', top: 0, bottom: 0, right: -18, width: 18, background: index === values.length - 1 ? themeColor : '#94A3B8', opacity: 0.5, transform: 'skewY(-46deg)', transformOrigin: 'top left' }} />
            </div>
            {bar.label ? (
              <div style={{ fontFamily: '"JetBrains Mono", monospace', fontSize: 17, letterSpacing: '0.06em', textTransform: 'uppercase', color: '#94A3B8', marginTop: 12, whiteSpace: 'nowrap' }}>
                {bar.label}
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
};

const Graphic: React.FC<{ scene: SceneItem; themeColor: string; frame: number; seed: number; role?: string }> = ({ scene, themeColor, frame, seed, role }) => {
  const type = String(scene.type);
  // The editorial role, when supplied by the keyframe plan, gives the graphic
  // family a visible progression instead of hash noise.
  const flip = role
    ? role === 'hook' || role === 'proof' || role === 'payoff'
    : seed % 2 === 0;
  if (type === 'data_viz' || type === 'three_d_bars' || type === 'candlestick_chart') {
    return flip ? <IsoBars scene={scene} themeColor={themeColor} frame={frame} /> : <Bars scene={scene} themeColor={themeColor} frame={frame} />;
  }
  if (type === 'process_diagram' || type === 'step_list') {
    return flip ? <Timeline scene={scene} themeColor={themeColor} frame={frame} /> : <Steps scene={scene} themeColor={themeColor} frame={frame} />;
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
  const fallback = role === 'hook' ? 2 : role === 'setup' ? 0 : role === 'turn' ? 1 : seed % 3;
  if (fallback === 0) return <IsoBars scene={scene} themeColor={themeColor} frame={frame} />;
  if (fallback === 1) return <Timeline scene={scene} themeColor={themeColor} frame={frame} />;
  return <Orbit scene={scene} themeColor={themeColor} frame={frame} />;
};

export const ViralScene: React.FC<{
  scene: SceneItem;
  themeColor: string;
  index: number;
  count: number;
  character?: boolean;
  seed?: string;
  craft?: import('../choreography/keyframes').SceneCraft;
}> = ({ scene, themeColor, index, count, character = false, seed = '', craft }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const wordDelays = (craft?.typography?.wordHits ?? []).map((hit) =>
    Math.max(0, Math.round((hit - scene.startSec) * fps))
  );
  const portrait = height > width;
  const headline = String(scene.headline || '').trim();
  const length = headline.length;
  const size = portrait
    ? character
      ? length > 52 ? 58 : length > 34 ? 66 : 74
      : length > 70 ? 66 : length > 48 ? 76 : length > 30 ? 88 : 100
    : 62;
  const portraitSize = portrait && craft?.role === 'hook' && !character
    ? Math.round(size * 0.76)
    : size;
  const subline = String(scene.subline || '').trim();
  const artSeed = hashString(`${seed}|${scene.type}|${headline}`);
  const progress = Math.min(1, (index + 1) / Math.max(1, count));

  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', padding: portrait ? '0 6%' : '0 10%' }}>
      {/* A real photograph, when the production has one, sits under the type
          behind a scrim. The full-frame layout used to drop every downloaded
          frame and render only gradients, which read as a slide deck. */}
      {scene.mediaKind === 'image' && scene.mediaFile ? (
        <>
          <Img
            src={staticFile(scene.mediaFile)}
            style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', opacity: 0.68 }}
          />
          <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(3,7,13,0.78) 0%, rgba(3,7,13,0.44) 40%, rgba(3,7,13,0.88) 100%)' }} />
        </>
      ) : null}
      {/* Static depth field: no transforms, so the type can never shake. */}
      <Backdrop themeColor={themeColor} seed={artSeed} hasMedia={scene.mediaKind === "image" || scene.mediaKind === "video"} />
      {/* The 3D figure is a fallback presence, not the default hero. A hook
          scene that actually has a photograph shows the photograph. */}
      {!character && craft?.role === 'hook' && scene.mediaKind === 'none' && (
        <ThreeDCharacterWorld
          seed={`${seed}:${scene.type}:${index}`}
          accentColor={themeColor}
          intensity={0.9}
        />
      )}
      {!character && craft?.role && ['turn', 'proof'].includes(craft.role) && (
        <Hybrid3DStage seed={`${seed}:${scene.type}:${index}`} accentColor={themeColor} intensity={0.42} />
      )}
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

        <Headline
          text={headline}
          themeColor={themeColor}
          frame={frame}
          size={portraitSize}
          delays={wordDelays}
          accent={craft?.typography?.accentWord}
          stagger={craft?.typography?.mode === 'stagger_burst'}
          resolve={craft?.typography?.mode === 'resolve'}
        />
        {subline && (
          <div style={{
            flexShrink: 0,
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

        {!character && <Graphic scene={scene} themeColor={themeColor} frame={frame} seed={artSeed} role={craft?.role} />}
      </div>

      {/* One thin progress rail, no corner clutter. */}
      <div style={{ position: 'absolute', left: '8%', right: '8%', bottom: '6.2%', height: 3, borderRadius: 2, background: 'rgba(148,163,184,0.18)' }}>
        <div style={{ width: `${progress * 100}%`, height: '100%', borderRadius: 2, background: themeColor, opacity: 0.8 }} />
      </div>
    </AbsoluteFill>
  );
};
