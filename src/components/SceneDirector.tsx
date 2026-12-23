import React, { useContext } from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import type { SceneItem, VisualTreatment } from '../types';
import { readableTextColor } from '../utils/color';
import {
  accentChrome,
  contrastRatio,
  easingFor,
  isLightPalette,
  mixColors,
  panelSurface,
  sceneCueFor,
  textShadowFor,
  useArtDirection,
  withAlpha,
} from '../artDirection';
import { MinimalKinetic } from './ShortFormEffects';
import {
  DashboardGrid,
  DemoCTA,
  FeatureStack,
  FloatingPanels,
} from './ProductDemoEffects';

type Props = {
  scene: SceneItem;
  themeColor: string;
  sceneIndex: number;
  sceneCount?: number;
  isLandscape?: boolean;
  headingFont?: 'serif' | 'sans';
};

/** Authored word timings shared by every headline variant in this scene. */
type HeadlineTiming = {
  delays: number[];
  accent?: number;
  stagger?: boolean;
};

const HeadlineTimingContext = React.createContext<HeadlineTiming>({
  delays: [],
  stagger: false,
});

type Align = 'left' | 'center' | 'right';

const SceneCueContext = React.createContext<{
  reveal: string;
  align: Align;
  index: number;
  light: boolean;
}>({
  reveal: 'rise',
  align: 'left',
  index: 0,
  light: false,
});

const clamp01 = (value: number) => Math.max(0, Math.min(1, value));
const safeAccentOn = (color: string, background: string, ink: string) =>
  contrastRatio(color, background) >= 2.6 ? color : mixColors(color, ink, 0.42);

const reveal = (
  frame: number,
  fps: number,
  delay = 0,
  damping = 18,
  stiffness = 120,
) => spring({
  frame: frame - delay,
  fps,
  config: { damping, stiffness, mass: 0.7 },
});

const treatmentFor = (scene: SceneItem): VisualTreatment => {
  if (scene.visualTreatment) return scene.visualTreatment;
  switch (scene.type) {
    case 'cinema_hero':
      return 'hero_full_bleed';
    case 'cinema_outro':
      return 'cinema_end_frame';
    case 'kinetic_type':
      return 'kinetic_typography';
    case 'split_compare':
      return 'comparative_split';
    case 'step_list':
      return 'vertical_timeline';
    case 'process_diagram':
      return 'process_blueprint';
    case 'character_explain':
      return 'character_stage';
    case 'cartoon_story':
      return 'walk_cycle';
    case 'three_d_product':
      return 'product_stage';
    case 'data_viz':
    case 'candlestick_chart':
    case 'three_d_bars':
      return 'data_stage';
    case 'editorial_montage':
      return 'photo_essay';
    default:
      return 'documentary_lower_third';
  }
};

const formatStampPrice = (value: number, symbol: string): string => {
  if (symbol.endsWith('JPY')) return value.toFixed(3);
  if (value >= 1000) return value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (value >= 10) return value.toFixed(2);
  return value.toFixed(4);
};

/**
 * Small live-market stamp for scenes that carry a verified quote. It never
 * invents a value: the server only sets these fields from the IFX market board.
 */
const MarketStamp: React.FC<{ scene: SceneItem; isLandscape?: boolean }> = ({
  scene,
  isLandscape = false,
}) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  if (!scene.marketSymbol || typeof scene.marketPrice !== 'number') return null;
  const light = isLightPalette(ad);
  const p = ad.typography;
  const reveal = interpolate(frame, [6, 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: easingFor(ad.motion.easing),
  });
  const change = scene.marketChangePct;
  const changeColor = change === undefined
    ? ad.palette.muted
    : change >= 0
      ? (light ? '#15803D' : '#34D399')
      : (light ? '#B91C1C' : '#F87171');
  const changeLabel = change === undefined
    ? ''
    : `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
  const stampTime = scene.marketAsOf
    ? String(scene.marketAsOf).replace('T', ' ').replace('.000Z', 'Z').slice(0, 16)
    : '';
  const source = scene.marketSource || 'IFX Market Desk';
  return (
    <div style={{
      position: 'absolute',
      top: isLandscape ? '10%' : '11%',
      right: isLandscape ? '5%' : '6%',
      zIndex: 32,
      pointerEvents: 'none',
      opacity: reveal,
      transform: `translateY(${(1 - reveal) * -10}px)`,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'flex-end',
      gap: 4,
      maxWidth: isLandscape ? '42%' : '58%',
    }}>
      <div style={{
        ...panelSurface(ad, changeColor),
        display: 'flex',
        alignItems: 'baseline',
        gap: 8,
        padding: '7px 11px',
        borderRadius: Math.min(10, Math.max(2, ad.layout.cardRadius)),
        border: `1px solid ${withAlpha(changeColor, 0.42)}`,
      }}>
        <span style={{
          width: 6,
          height: 6,
          borderRadius: '50%',
          background: changeColor,
          boxShadow: `0 0 8px ${changeColor}`,
          alignSelf: 'center',
        }} />
        <span style={{
          fontFamily: p.labelFamily,
          fontWeight: p.labelWeight,
          fontSize: 12,
          letterSpacing: '0.08em',
          color: ad.palette.muted,
        }}>{scene.marketSymbol}</span>
        <span style={{
          fontFamily: p.labelFamily,
          fontWeight: p.labelWeight,
          fontSize: 14,
          color: ad.palette.ink,
        }}>{formatStampPrice(scene.marketPrice, scene.marketSymbol)}</span>
        {changeLabel && (
          <span style={{
            fontFamily: p.labelFamily,
            fontWeight: p.labelWeight,
            fontSize: 12,
            color: changeColor,
          }}>{changeLabel}</span>
        )}
      </div>
      <div style={{
        fontFamily: p.labelFamily,
        fontWeight: 500,
        fontSize: 9,
        letterSpacing: '0.06em',
        color: withAlpha(ad.palette.ink, 0.62),
        textAlign: 'right',
        lineHeight: 1.4,
      }}>
        {source}{stampTime ? ` · ${stampTime}` : ''}
        {scene.newsSource && scene.newsSource !== source ? ` · ${scene.newsSource}` : ''}
      </div>
    </div>
  );
};

const AnimatedKicker: React.FC<{
  children?: React.ReactNode;
  color: string;
  align?: Align;
  delay?: number;
  marginBottom?: number;
}> = ({ children, color, align = 'left', delay = 0, marginBottom = 12 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = useContext(SceneCueContext);
  if (!children) return null;
  const p = reveal(frame, fps, delay, 20, 130);
  const revealKind = cue.reveal || ad.motion.reveal;
  const typography = ad.typography;
  const styleName = ad.layout.kickerStyle || 'plain';
  const textColor = safeAccentOn(color, ad.palette.background, ad.palette.ink);
  const labelStyle: React.CSSProperties = {
    color: textColor,
    fontFamily: typography.labelFamily,
    fontWeight: typography.labelWeight,
    fontSize: 12,
    letterSpacing: typography.labelTracking,
    textTransform: typography.labelTransform as React.CSSProperties['textTransform'],
    whiteSpace: 'nowrap',
    textShadow: textShadowFor(ad),
    display: 'inline-flex',
    alignItems: 'center',
    gap: 8,
  };
  let content: React.ReactNode = <span style={labelStyle}>{children}</span>;
  if (styleName === 'highlight') {
    content = (
      <span style={{ ...labelStyle, color: readableTextColor(color), background: color, padding: '4px 10px', borderRadius: Math.min(5, Math.max(1, ad.layout.cardRadius)) }}>
        {children}
      </span>
    );
  } else if (styleName === 'pill') {
    content = (
      <span style={{ ...labelStyle, color: textColor, background: withAlpha(color, 0.14), border: `1px solid ${withAlpha(color, 0.5)}`, padding: '4px 11px', borderRadius: 999 }}>
        {children}
      </span>
    );
  } else if (styleName === 'bracket') {
    content = (
      <span style={{ ...labelStyle, gap: 7 }}>
        <span style={{ color, opacity: 0.9 }}>[</span>
        <span>{children}</span>
        <span style={{ color, opacity: 0.9 }}>]</span>
      </span>
    );
  } else if (styleName === 'index') {
    content = (
      <span style={{ ...labelStyle, gap: 0 }}>
        <span style={{ width: 18, height: 18, background: color, color: readableTextColor(color), display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 9, borderRadius: Math.min(4, ad.layout.cardRadius), marginRight: 9 }}>◆</span>
        <span>{children}</span>
        <span style={{ width: 26, height: 1.5, background: withAlpha(color, 0.7), marginLeft: 9, display: 'inline-block' }} />
      </span>
    );
  } else if (styleName === 'tick') {
    content = (
      <span style={{ ...labelStyle, gap: 9 }}>
        <span style={{ width: 3, height: 13, background: color, display: 'inline-block', borderRadius: 1 }} />
        <span>{children}</span>
      </span>
    );
  } else if (styleName === 'mono') {
    content = (
      <span style={labelStyle}>
        <span style={{ color, opacity: 0.7 }}>//</span>
        <span>{children}</span>
      </span>
    );
  }
  const transform = revealKind === 'mask'
    ? `translateY(${(1 - p) * 16}px)`
    : revealKind === 'scale'
      ? `scale(${0.84 + p * 0.16})`
      : revealKind === 'wipe'
        ? `translateX(${(1 - p) * (align === 'right' ? 18 : -18)}px)`
        : `translateY(${(1 - p) * 10}px)`;
  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start',
      gap: 10,
      marginBottom,
      opacity: revealKind === 'wipe' ? 1 : p,
      clipPath: revealKind === 'wipe' ? `inset(0 ${(1 - p) * 100}% 0 0)` : undefined,
      transform,
    }}>
      {content}
    </div>
  );
};

const AnimatedHeadline: React.FC<{
  text: string;
  size: number;
  align?: Align;
  color?: string;
  accentColor: string;
  fontFamily?: string;
  uppercase?: boolean;
  layout?: 'stacked' | 'marker' | 'outline' | 'serif';
  delay?: number;
}> = ({
  text,
  size,
  align = 'left',
  color,
  accentColor,
  fontFamily,
  uppercase = false,
  layout = 'stacked',
  delay = 2,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = useContext(SceneCueContext);
  const timing = useContext(HeadlineTimingContext);
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return null;

  const typo = ad.typography;
  const revealKind = cue.reveal || ad.motion.reveal || 'rise';
  const resolvedColor = color || ad.palette.ink;
  const resolvedFont = typo.displayFamily || fontFamily || '"Montserrat", sans-serif';
  const accentIndex = timing.accent !== undefined
    ? Math.min(timing.accent, words.length - 1)
    : words.reduce((best, word, index) => (
      word.length > words[best].length ? index : best
    ), 0);
  const serif = layout === 'serif';
  // Stack only short display phrases. Five-word explanatory headlines were
  // turning into one oversized word per row, which wasted the portrait canvas
  // and looked like a broken caption card.
  const stacked = layout === 'stacked' && words.length <= 3 && text.trim().length <= 18;
  const finalTracking = Number.parseFloat(typo.displayTracking || '-0.02') || -0.02;
  const trackingProgress = revealKind === 'tracking'
    ? interpolate(frame, [delay, delay + 22], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: easingFor(ad.motion.easing),
    })
    : 1;
  const tracking = finalTracking + (1 - trackingProgress) * 0.17;
  const useUpper = uppercase || typo.displayUppercase;

  return (
    <h1 style={{
      display: 'flex',
      flexWrap: 'wrap',
      flexDirection: stacked ? 'column' : 'row',
      alignItems: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start',
      justifyContent: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start',
      // A real word space. At 0.16em the gaps between words closed up at large
      // display sizes and neighbouring words read as one collided block (the
      // OCR quality gate flagged "Questions"/"Surrounding" and
      // "Inflation"/"and" as overlapping text).
      columnGap: `${Math.max(10, size * 0.3)}px`,
      rowGap: stacked ? 0 : `${Math.max(0, size * 0.015)}px`,
      fontFamily: resolvedFont,
      fontSize: size,
      fontWeight: typo.displayWeight,
      fontStyle: 'normal',
      lineHeight: serif ? Math.max(1.0, typo.displayLineHeight) : typo.displayLineHeight,
      letterSpacing: `${tracking}em`,
      color: resolvedColor,
      textAlign: align,
      textTransform: useUpper ? 'uppercase' : 'none',
      textWrap: 'balance',
      overflowWrap: 'break-word',
      wordBreak: 'normal',
      maxWidth: '100%',
      margin: 0,
      textShadow: textShadowFor(ad),
      zIndex: 2,
    }}>
      {words.map((word, index) => {
        const isAccent = index === accentIndex;
        const marker = isAccent && layout === 'marker';
        const outline = isAccent && layout === 'outline';
        const hit = index < timing.delays.length ? timing.delays[index] : delay + index * 2.4;
        const p = reveal(
          frame,
          fps,
          hit,
          timing.stagger ? 20 : 16,
          timing.stagger ? 175 : 145,
        );
        const markerScale = clamp01(p);
        const innerReveal = revealKind === 'mask' || revealKind === 'wipe';
        const baseTransform = revealKind === 'blur'
          ? `translateY(${(1 - p) * size * 0.16}px)`
          : revealKind === 'scale'
            ? `translateY(${(1 - p) * size * 0.14}px) scale(${0.7 + p * 0.3})`
            : revealKind === 'mask'
              ? `translateY(${(1 - p) * 118}%)`
              : revealKind === 'wipe'
                ? 'none'
                : revealKind === 'tracking'
                  ? `translateY(${(1 - p) * size * 0.16}px)`
                  : `translateY(${(1 - p) * size * 0.42}px) rotate(${(1 - p) * (index % 2 ? 2 : -2)}deg) scale(${0.9 + p * 0.1})`;
        const wordStyle: React.CSSProperties = {
          position: 'relative',
          display: 'inline-block',
          flex: '0 0 auto',
          padding: marker ? '0 0.11em' : 0,
          opacity: innerReveal ? 1 : clamp01(p * (revealKind === 'blur' ? 1.3 : 1.7)),
          transform: innerReveal ? undefined : baseTransform,
          overflow: revealKind === 'mask' ? 'hidden' : undefined,
          transformOrigin: align === 'right' ? 'right bottom' : 'left bottom',
        };
        const innerStyle: React.CSSProperties = {
          position: 'relative',
          zIndex: 1,
          display: 'inline-block',
          color: marker ? readableTextColor(accentColor) : outline ? 'transparent' : isAccent ? accentColor : resolvedColor,
          WebkitTextStroke: outline ? `2px ${accentColor}` : undefined,
          fontStyle: typo.displayItalic && isAccent ? 'italic' : undefined,
          textShadow: outline || marker ? 'none' : undefined,
          transform: innerReveal ? baseTransform : undefined,
          clipPath: revealKind === 'wipe' ? `inset(0 ${(1 - p) * 100}% 0 0)` : undefined,
          filter: revealKind === 'blur' ? `blur(${(1 - p) * 12}px)` : undefined,
          opacity: innerReveal ? (p > 0.01 ? 1 : 0) : 1,
        };
        return (
          <span key={`${index}-${word}`} style={wordStyle}>
            {marker && (
              <span style={{
                position: 'absolute',
                left: '-0.06em',
                right: '-0.06em',
                top: '0.09em',
                bottom: '0.04em',
                borderRadius: Math.min(8, Math.max(0, ad.layout.cardRadius)),
                background: accentColor,
                transform: `skewX(-9deg) scaleX(${markerScale})`,
                transformOrigin: 'left center',
                boxShadow: `0 0 26px ${withAlpha(accentColor, 0.28)}`,
                zIndex: 0,
              }} />
            )}
            <span style={innerStyle}>{word}</span>
          </span>
        );
      })}
    </h1>
  );
};

const AnimatedRule: React.FC<{
  color: string;
  width?: number;
  align?: Align;
  delay?: number;
  height?: number;
}> = ({ color, width = 90, align = 'left', delay = 12, height = 3 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = useContext(SceneCueContext);
  const ruleStyle = ad.layout.ruleStyle || 'gradient';
  const p = reveal(frame, fps, delay, 22, 100);
  if (ruleStyle === 'none') return null;
  const revealKind = cue.reveal || ad.motion.reveal;
  const animatedWidth = interpolate(p, [0, 1], [0, width]);
  const justify = align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start';
  const lineBase: React.CSSProperties = {
    width: animatedWidth,
    height,
    borderRadius: 2,
    background: `linear-gradient(90deg, ${color}, ${withAlpha(color, 0.15)})`,
    boxShadow: `0 0 18px ${withAlpha(color, 0.34)}`,
    clipPath: revealKind === 'wipe' ? `inset(0 ${(1 - p) * 100}% 0 0)` : undefined,
    transform: revealKind === 'scale' ? `scaleX(${clamp01(p)})` : undefined,
    transformOrigin: align === 'right' ? 'right center' : align === 'center' ? 'center' : 'left center',
  };
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: justify, justifyContent: justify, marginTop: 18, marginBottom: 4, gap: ruleStyle === 'double' ? 4 : 0 }}>
      <div style={{
        ...lineBase,
        background: ruleStyle === 'solid' ? color : ruleStyle === 'dashed' ? 'transparent' : lineBase.background,
        borderTop: ruleStyle === 'dashed' ? `${Math.max(2, height)}px dashed ${withAlpha(color, 0.85)}` : undefined,
        borderBottom: ruleStyle === 'double' ? `1px solid ${withAlpha(color, 0.55)}` : undefined,
        boxShadow: ruleStyle === 'solid' ? `0 0 14px ${withAlpha(color, 0.3)}` : ruleStyle === 'dashed' ? 'none' : lineBase.boxShadow,
      }} />
      {ruleStyle === 'double' && (
        <div style={{ width: animatedWidth * 0.82, height: Math.max(1, height * 0.5), background: withAlpha(color, 0.6), borderRadius: 2 }} />
      )}
    </div>
  );
};

const Subline: React.FC<{
  children?: string;
  size: number;
  align?: Align;
  delay?: number;
  color?: string;
  maxWidth?: number;
}> = ({
  children,
  size,
  align = 'left',
  delay = 16,
  color,
  maxWidth = 620,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = useContext(SceneCueContext);
  if (!children) return null;
  const p = reveal(frame, fps, delay, 20, 110);
  const revealKind = cue.reveal || ad.motion.reveal;
  const typography = ad.typography;
  return (
    <p style={{
      color: color || withAlpha(ad.palette.ink, 0.92),
      fontFamily: typography.bodyFamily,
      fontWeight: typography.bodyWeight,
      fontSize: size,
      lineHeight: typography.bodyLineHeight,
      maxWidth,
      margin: '12px 0 0',
      textAlign: align,
      opacity: p,
      transform: revealKind === 'tracking'
        ? `translateY(${(1 - p) * 10}px)`
        : revealKind === 'scale'
          ? `translateY(${(1 - p) * 10}px) scale(${0.96 + p * 0.04})`
          : `translateY(${(1 - p) * 14}px)`,
      textShadow: textShadowFor(ad),
    }}>{children}</p>
  );
};

const BulletList: React.FC<{
  items?: string[];
  color: string;
  horizontal?: boolean;
  align?: Align;
}> = ({ items, color, horizontal = false, align = 'left' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = useContext(SceneCueContext);
  if (!items?.length) return null;
  const typography = ad.typography;
  const bulletStyle = ad.layout.bulletStyle || 'dot';
  const chrome = accentChrome(ad, color, horizontal ? 'top' : 'left');
  const revealKind = cue.reveal || ad.motion.reveal;
  const markerFor = (index: number) => {
    if (bulletStyle === 'number') {
      return (
        <span style={{ color, fontFamily: typography.labelFamily, fontWeight: typography.labelWeight, fontSize: 11, flexShrink: 0, marginTop: 3, letterSpacing: '0.06em' }}>
          {String(index + 1).padStart(2, '0')}
        </span>
      );
    }
    if (bulletStyle === 'box') {
      return <span style={{ width: 9, height: 9, border: `2px solid ${color}`, borderRadius: Math.min(3, ad.layout.cardRadius), flexShrink: 0, marginTop: 5, display: 'inline-block' }} />;
    }
    if (bulletStyle === 'dash') {
      return <span style={{ color, fontFamily: typography.bodyFamily, fontWeight: 700, fontSize: 15, flexShrink: 0, marginTop: 1, lineHeight: 1.2 }}>—</span>;
    }
    if (bulletStyle === 'line') {
      return <span style={{ width: 2, alignSelf: 'stretch', background: withAlpha(color, 0.75), flexShrink: 0, marginRight: 2, borderRadius: 1 }} />;
    }
    return <span style={{ color, fontSize: 11, flexShrink: 0, marginTop: 3, lineHeight: 1 }}>●</span>;
  };
  return (
    <div style={{
      display: 'flex',
      flexDirection: horizontal ? 'row' : 'column',
      gap: horizontal ? 10 : 9,
      width: '100%',
      marginTop: 18,
      alignItems: 'stretch',
      justifyContent: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start',
    }}>
      {items.slice(0, 4).map((item, index) => {
        const p = reveal(frame, fps, 18 + index * 4, 18, 120);
        return (
          <div key={`${index}-${item}`} style={{
            ...panelSurface(ad, color),
            ...chrome,
            flex: horizontal ? 1 : undefined,
            minWidth: 0,
            display: 'flex',
            alignItems: 'flex-start',
            gap: 11,
            padding: horizontal ? '11px 12px' : '10px 13px',
            color: ad.palette.ink,
            fontFamily: typography.bodyFamily,
            fontWeight: typography.bodyWeight,
            fontSize: horizontal ? 15 : 17,
            lineHeight: 1.25,
            opacity: p,
            transform: revealKind === 'wipe'
              ? `translateX(${(1 - p) * (align === 'right' ? 22 : -22)}px)`
              : `translateY(${(1 - p) * 12}px)`,
          }}>
            {markerFor(index)}
            <span style={{ overflowWrap: 'break-word' }}>{item}</span>
          </div>
        );
      })}
    </div>
  );
};

const StatValue: React.FC<{
  value?: string;
  color: string;
  size: number;
  align?: Align;
  delay?: number;
}> = ({ value, color, size, align = 'left', delay = 8 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  if (!value) return null;
  const typography = ad.typography;
  const p = reveal(frame, fps, delay, 18, 90);
  const match = value.match(/^(.*?)(-?[\d,]+(?:\.\d+)?)(.*)$/);
  const animated = match
    ? `${match[1]}${(Number(match[2].replace(/,/g, '')) * p).toLocaleString('en-US', {
      maximumFractionDigits: 2,
    })}${match[3]}`
    : value;
  const light = isLightPalette(ad);
  return (
    <div style={{
      display: 'flex',
      justifyContent: align === 'center' ? 'center' : align === 'right' ? 'flex-end' : 'flex-start',
      marginTop: 12,
    }}>
      <div style={{
        fontFamily: typography.displayFamily,
        fontWeight: typography.displayWeight,
        fontSize: size,
        letterSpacing: typography.displayTracking,
        color,
        lineHeight: 1,
        opacity: clamp01(p * 1.5),
        transform: `translateY(${(1 - p) * 16}px)`,
        textShadow: light
          ? `0 2px 12px ${withAlpha(ad.palette.surface, 0.4)}`
          : `0 0 34px ${withAlpha(color, 0.34)}, 0 6px 24px rgba(0,0,0,0.8)`,
      }}>{animated}</div>
    </div>
  );
};

const ProgressLine: React.FC<{ color: string; width: number }> = ({ color, width }) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const { durationInFrames } = useVideoConfig();
  const p = interpolate(frame, [0, Math.max(1, durationInFrames)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <div style={{
      position: 'absolute',
      left: 0,
      bottom: 0,
      width: `${width}%`,
      height: 2,
      background: withAlpha(ad.palette.ink, 0.1),
      zIndex: 30,
    }}>
      <div style={{
        width: `${p * 100}%`,
        height: '100%',
        background: `linear-gradient(90deg, ${withAlpha(color, 0.25)}, ${color})`,
      }} />
    </div>
  );
};

const SceneDirectorInner: React.FC<Props> = ({
  scene,
  themeColor,
  sceneIndex,
  sceneCount,
  isLandscape = false,
  headingFont = 'sans',
}) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const { height, width, fps } = useVideoConfig();
  const treatment = treatmentFor(scene);
  const cue = sceneCueFor(ad, scene, sceneIndex);
  const titleScale = Math.max(0.82, Math.min(1.34, ad.layout.titleScale || 1));
  const padScale = Math.max(0.82, Math.min(1.16, ad.layout.paddingScale || 1));
  const cueAlign: Align | undefined = cue.align === 'center'
    ? 'center'
    : cue.align === 'right'
      ? 'right'
      : cue.align === 'left'
        ? 'left'
        : undefined;
  const adLayoutAlign: Align = ad.layout.align === 'center'
    ? 'center'
    : ad.layout.align === 'right'
      ? 'right'
      : 'left';
  const align: Align = scene.textSide === 'right'
    ? 'right'
    : scene.textSide === 'left'
      ? 'left'
      : cueAlign || adLayoutAlign;

  const baseTitleSize = Math.max(32, Math.min(
    isLandscape ? 84 : 78,
    height * (isLandscape ? 0.064 : 0.048) * titleScale,
  ));
  const smallSize = Math.max(19, Math.min(29, height * 0.0165));
  const maxWidth = Math.min(Math.min(width * (isLandscape ? 0.74 : 0.9), 1160) * padScale, 1220);
  const title = scene.headline || '';
  const kicker = scene.kicker || '';
  const subline = scene.subline;
  const titleLength = title.trim().length;
  const fittedTitleSize = Math.max(
    isLandscape ? 30 : 28,
    Math.round(baseTitleSize * Math.min(1, Math.pow(36 / Math.max(1, titleLength), 0.38))),
  );
  const textFont = ad.typography.displayFamily;
  const panel = panelSurface(ad, themeColor);
  const scrimBase = light ? ad.palette.surface : mixColors(ad.palette.surface, '#05080F', 0.5);
  const sideScrim = (right: boolean, strong = 0.86, mid = 0.3, stop = '78%') =>
    right
      ? `linear-gradient(270deg, ${withAlpha(scrimBase, strong)} 0%, ${withAlpha(scrimBase, mid)} ${stop}, transparent 100%)`
      : `linear-gradient(90deg, ${withAlpha(scrimBase, strong)} 0%, ${withAlpha(scrimBase, mid)} ${stop}, transparent 100%)`;
  const cardRadius = Math.max(0, ad.layout.cardRadius);

  const shell: React.CSSProperties = {
    position: 'absolute',
    left: 0,
    right: 0,
    boxSizing: 'border-box',
    width: '100%',
    zIndex: 25,
    pointerEvents: 'none',
  };


  if (['minimal_kinetic','glass_widgets','studio_console'].includes(treatment)) {
    return <MinimalKinetic scene={scene} themeColor={themeColor} isLandscape={isLandscape} />;
  }

  if (treatment === 'floating_panels') {
    return <FloatingPanels scene={scene} themeColor={themeColor} isLandscape={isLandscape} />;
  }
  if (treatment === 'feature_stack') {
    return <FeatureStack scene={scene} themeColor={themeColor} />;
  }
  if (treatment === 'dashboard_grid') {
    return <DashboardGrid scene={scene} themeColor={themeColor} />;
  }
  if (treatment === 'demo_cta') {
    return <DemoCTA scene={scene} themeColor={themeColor} />;
  }

  // 0a. Character stage: the animated cast owns the lower two thirds of the
  // frame, so the copy is a compact upper-third card instead of a full-frame
  // headline that would cover the actors.
  if (treatment === 'character_stage' || treatment === 'walk_cycle') {
    return (
      <div style={{
        ...shell,
        top: isLandscape ? '9%' : '6.8%',
        padding: isLandscape ? '0 6%' : '0 6.5%',
      }}>
        <div style={{ maxWidth: isLandscape ? width * 0.46 : maxWidth * 0.98 }}>
          <AnimatedKicker color={themeColor} align="left">{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(34, Math.round(fittedTitleSize * 0.9))}
            align="left"
            accentColor={themeColor}
            fontFamily={textFont}
            layout={sceneIndex % 2 ? 'marker' : 'outline'}
          />
          <AnimatedRule color={themeColor} width={70} align="left" />
          <Subline size={smallSize} align="left" maxWidth={maxWidth * 0.92}>{subline}</Subline>
        </div>
        <ProgressLine color={themeColor} width={100} />
      </div>
    );
  }

  // 0b. Product stage: the rendered hero sits centre frame, so the copy is a
  // lower third that clears both the object and the subtitle band.
  if (treatment === 'product_stage') {
    return (
      <div style={{
        ...shell,
        bottom: isLandscape ? '13%' : '18%',
        padding: isLandscape ? '0 8%' : '0 7%',
      }}>
        <div style={{ maxWidth: isLandscape ? width * 0.6 : maxWidth * 0.94 }}>
          <AnimatedKicker color={themeColor} align="left">{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(32, Math.round(fittedTitleSize * 0.84))}
            align="left"
            accentColor={themeColor}
            fontFamily={textFont}
            layout="marker"
          />
          <Subline size={smallSize} align="left" maxWidth={maxWidth * 0.9}>{subline}</Subline>
        </div>
        <ProgressLine color={themeColor} width={100} />
      </div>
    );
  }

  // 1. Kinetic typography: a designed type-only beat, not another headline card.
  if (treatment === 'kinetic_typography') {
    const layout = sceneIndex % 3 === 0 ? 'outline' : sceneIndex % 3 === 1 ? 'marker' : 'stacked';
    return (
      <AbsoluteFill style={{
        display: 'flex',
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: align === 'right' ? 'flex-end' : 'flex-start',
        padding: isLandscape ? '0 9%' : '0 7%',
        boxSizing: 'border-box',
        zIndex: 25,
        pointerEvents: 'none',
      }}>
        <div style={{
          position: 'absolute',
          width: isLandscape ? '42%' : '66%',
          aspectRatio: '1',
          borderRadius: '50%',
          border: `1px solid ${themeColor}22`,
          right: align === 'right' ? 'auto' : '-14%',
          left: align === 'right' ? '-14%' : 'auto',
          top: '17%',
          boxShadow: `inset 0 0 90px ${themeColor}12, 0 0 60px ${themeColor}0d`,
          pointerEvents: 'none',
        }} />
        <div style={{
          position: 'absolute',
          top: '17%',
          bottom: '23%',
          [align === 'right' ? 'right' : 'left']: isLandscape ? '7%' : '5%',
          width: 5,
          borderRadius: 4,
          background: `linear-gradient(180deg, ${themeColor}, ${themeColor}00)`,
          boxShadow: `0 0 30px ${themeColor}55`,
        }} />
        <div style={{ width: '100%', maxWidth, paddingLeft: align === 'left' ? 24 : 0, paddingRight: align === 'right' ? 24 : 0 }}>
          <AnimatedKicker color={themeColor} align={align}>{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(50, Math.min(isLandscape ? 98 : 88, fittedTitleSize * 1.62))}
            align={align}
            accentColor={themeColor}
            fontFamily={textFont}
            layout={layout}
            uppercase
          />
          <AnimatedRule color={themeColor} width={84} align={align} />
          <Subline size={smallSize} align={align} maxWidth={maxWidth * 0.78}>{subline}</Subline>
        </div>
        <ProgressLine color={themeColor} width={100} />
      </AbsoluteFill>
    );
  }

  // 2. Cinema end frame: a composed closing card rather than a repeated lower third.
  if (treatment === 'cinema_end_frame') {
    return (
      <AbsoluteFill style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: isLandscape ? '0 12%' : '0 8%',
        boxSizing: 'border-box',
        textAlign: 'center',
        zIndex: 25,
        pointerEvents: 'none',
      }}>
        <div style={{ maxWidth: maxWidth * 0.86, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <div style={{
            width: 46,
            height: 46,
            borderRadius: '50%',
            border: `1px solid ${themeColor}aa`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: 18,
            boxShadow: `0 0 30px ${themeColor}33`,
          }}>
            <div style={{ width: 7, height: 7, borderRadius: '50%', background: themeColor }} />
          </div>
          <AnimatedKicker color={themeColor} align="center">{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(40, Math.min(isLandscape ? 78 : 72, fittedTitleSize * 1.24))}
            align="center"
            accentColor={themeColor}
            fontFamily={textFont}
            layout={sceneIndex % 2 ? 'serif' : 'marker'}
          />
          <AnimatedRule color={themeColor} width={110} align="center" />
          <Subline size={smallSize} align="center" maxWidth={maxWidth * 0.72}>{subline}</Subline>
        </div>
        <ProgressLine color={themeColor} width={100} />
      </AbsoluteFill>
    );
  }

  // 3. Process / timeline: numbered narrative rail with a visible connective line.
  if (treatment === 'process_blueprint' || treatment === 'vertical_timeline') {
    const items = scene.bullets || [];
    const hasItems = items.length > 0;
    return (
      <>
        <div style={{
          ...shell,
          top: hasItems ? (isLandscape ? '7%' : '10%') : '50%',
          transform: hasItems ? undefined : 'translateY(-50%)',
          padding: isLandscape ? '0 7%' : '0 6%',
        }}>
          <div style={{ maxWidth: maxWidth * 0.9 }}>
          <AnimatedKicker color={themeColor}>{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={fittedTitleSize}
            align={align}
            accentColor={themeColor}
            fontFamily={textFont}
            layout={sceneIndex % 2 ? 'marker' : 'outline'}
          />
          <Subline size={smallSize} align={align}>{subline}</Subline>
          {items.length > 0 && (
            <div style={{
              position: 'relative',
              marginTop: 22,
              paddingLeft: isLandscape ? 0 : 26,
              display: 'flex',
              flexDirection: isLandscape ? 'row' : 'column',
              gap: 11,
            }}>
              {!isLandscape && (
                <div style={{
                  position: 'absolute',
                  left: 9,
                  top: 8,
                  bottom: 8,
                  width: 1,
                  background: `linear-gradient(180deg, ${themeColor}aa, ${themeColor}18)`,
                }} />
              )}
              {items.slice(0, 4).map((item, index) => {
                const p = reveal(frame, fps, 18 + index * 5, 18, 120);
                return (
                  <div key={`${index}-${item}`} style={{
                    flex: isLandscape ? 1 : undefined,
                    minWidth: 0,
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 12,
                    opacity: p,
                    transform: `translateY(${(1 - p) * 16}px)`,
                  }}>
                    <div style={{
                      width: 30,
                      height: 30,
                      borderRadius: '50%',
                      border: `1px solid ${withAlpha(themeColor, 0.6)}`,
                      background: ad.palette.background,
                      color: themeColor,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontFamily: ad.typography.labelFamily,
                      fontWeight: ad.typography.labelWeight,
                      fontSize: 11,
                      flexShrink: 0,
                      boxShadow: `0 0 18px ${withAlpha(themeColor, 0.14)}`,
                    }}>•</div>
                    <div style={{
                      flex: 1,
                      minWidth: 0,
                      padding: isLandscape ? '9px 10px' : '6px 0 10px',
                      borderTop: isLandscape ? `1px solid ${withAlpha(themeColor, 0.27)}` : undefined,
                      color: ad.palette.ink,
                      fontFamily: ad.typography.bodyFamily,
                      fontWeight: 600,
                      fontSize: isLandscape ? 15 : 17,
                      lineHeight: 1.28,
                      overflowWrap: 'break-word',
                    }}>{item}</div>
                  </div>
                );
              })}
            </div>
          )}
          </div>
        </div>
      </>
    );
  }

  // 4. Comparative split: angled opposing panels with a spring-loaded VS marker.
  if (treatment === 'comparative_split') {
    const pA = reveal(frame, fps, 4, 18, 100);
    const pB = reveal(frame, fps, 8, 18, 100);
    const danger = light ? '#B91C1C' : '#F87171';
    const panelA: React.CSSProperties = {
      flex: 1,
      minWidth: 0,
      padding: isLandscape ? '18px 18px' : '15px 16px',
      background: `linear-gradient(140deg, ${mixColors(ad.palette.surface, danger, light ? 0.12 : 0.34)}, ${ad.palette.surfaceStrong})`,
      border: `1px solid ${withAlpha(danger, 0.58)}`,
      clipPath: isLandscape ? 'polygon(0 0, 100% 0, 94% 100%, 0 100%)' : 'polygon(0 0, 100% 0, 97% 100%, 0 100%)',
      opacity: pA,
      transform: `translateX(${(1 - pA) * -38}px)`,
    };
    const panelB: React.CSSProperties = {
      ...panelA,
      background: `linear-gradient(140deg, ${withAlpha(themeColor, light ? 0.18 : 0.24)}, ${ad.palette.surfaceStrong})`,
      border: `1px solid ${themeColor}`,
      clipPath: isLandscape ? 'polygon(6% 0, 100% 0, 100% 100%, 0 100%)' : 'polygon(3% 0, 100% 0, 100% 100%, 0 100%)',
      opacity: pB,
      transform: `translateX(${(1 - pB) * 38}px)`,
    };
    return (
      <>
        <div style={{ ...shell, top: isLandscape ? '8%' : '11%', padding: isLandscape ? '0 7%' : '0 6%' }}>
          <div style={{ maxWidth: maxWidth * 0.9 }}>
          <AnimatedKicker color={themeColor}>{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={fittedTitleSize * 0.96}
            align={align}
            accentColor={themeColor}
            fontFamily={textFont}
            layout="outline"
          />
          <div style={{
            position: 'relative',
            display: 'flex',
            flexDirection: isLandscape ? 'row' : 'column',
            gap: 12,
            marginTop: 18,
          }}>
            <div style={panelA}>
              <div style={{
                color: readableTextColor(danger),
                fontFamily: ad.typography.labelFamily,
                fontWeight: ad.typography.labelWeight,
                fontSize: 10,
                letterSpacing: '0.2em',
                marginBottom: 7,
              }}>{scene.leftLabel || 'CONVENTIONAL'}</div>
              <div style={{ color: ad.palette.ink, fontFamily: ad.typography.bodyFamily, fontSize: smallSize, fontWeight: 800, lineHeight: 1.25 }}>
                {subline || 'Reactive decisions'}
              </div>
            </div>
            <div style={panelB}>
              <div style={{
                color: themeColor,
                fontFamily: ad.typography.labelFamily,
                fontWeight: ad.typography.labelWeight,
                fontSize: 10,
                letterSpacing: '0.2em',
                marginBottom: 7,
              }}>{scene.rightLabel || 'STRATEGIC'}</div>
              <div style={{ color: ad.palette.ink, fontFamily: ad.typography.bodyFamily, fontSize: smallSize, fontWeight: 800, lineHeight: 1.25 }}>
                {scene.bullets?.[0] || 'Disciplined execution'}
              </div>
            </div>
            <div style={{
              position: 'absolute',
              left: '50%',
              top: '50%',
              transform: `translate(-50%, -50%) scale(${0.6 + pA * 0.4})`,
              width: 38,
              height: 38,
              borderRadius: ad.layout.cardStyle === 'none' ? 4 : '50%',
              background: ad.palette.background,
              border: `1px solid ${withAlpha(themeColor, 0.67)}`,
              color: themeColor,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: ad.typography.labelFamily,
              fontWeight: ad.typography.labelWeight,
              fontSize: 11,
              boxShadow: `0 0 26px ${withAlpha(themeColor, 0.27)}`,
              zIndex: 3,
            }}>VS</div>
          </div>
        </div>
        </div>
      </>
    );
  }

  // 5. Data stage: animated bars, a count-up metric and a visible analytical grid.
  if (treatment === 'data_stage' || treatment === 'market_chart') {
    const bars = scene.barValues?.filter((bar) => Number.isFinite(bar.value) && bar.value >= 0) || [];
    const maxValue = Math.max(1, ...bars.map((bar) => bar.value));
    const hasBody = bars.length > 0 || Boolean(scene.bullets?.length);
    return (
      <>
        <div style={{
          ...shell,
          top: hasBody ? (isLandscape ? '7%' : '10%') : '50%',
          transform: hasBody ? undefined : 'translateY(-50%)',
          padding: isLandscape ? '0 7%' : '0 6%',
        }}>
          <div style={{ maxWidth: maxWidth * 0.9 }}>
            <AnimatedKicker color={themeColor} marginBottom={38}>
              {kicker}{kicker ? ' / ' : ''}{bars.length ? 'VERIFIED METRICS' : 'ANALYSIS'}
          </AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={fittedTitleSize * 0.94}
            align={align}
            accentColor={themeColor}
            fontFamily={textFont}
            layout="marker"
          />
          <Subline size={smallSize} align={align}>{subline}</Subline>
          <StatValue
            value={scene.statValue}
            color={themeColor}
            size={Math.max(46, Math.min(82, height * 0.06))}
            align={align}
          />
          {bars.length > 0 && (
            <div style={{
              position: 'relative',
              height: isLandscape ? 170 : 215,
              marginTop: 20,
              borderBottom: `1px solid ${withAlpha(themeColor, 0.4)}`,
              backgroundImage: `linear-gradient(${withAlpha(ad.palette.muted, light ? 0.22 : 0.12)} 1px, transparent 1px)`,
              backgroundSize: '100% 25%',
            }}>
              <div style={{
                display: 'flex',
                alignItems: 'flex-end',
                gap: 10,
                height: '100%',
                paddingTop: 12,
              }}>
                {bars.slice(0, 5).map((bar, index) => {
                  const p = reveal(frame, fps, 16 + index * 4, 18, 90);
                  return (
                    <div key={bar.label + index} style={{
                      flex: 1,
                      minWidth: 0,
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      justifyContent: 'flex-end',
                    }}>
                      <div style={{
                        color: ad.palette.ink,
                        fontFamily: ad.typography.labelFamily,
                        fontSize: 11,
                        fontWeight: 700,
                        marginBottom: 4,
                        opacity: p,
                      }}>{bar.value}</div>
                      <div style={{
                        height: `${Math.max(6, (bar.value / maxValue) * 78)}%`,
                        transform: `scaleY(${Math.max(0.01, p)})`,
                        transformOrigin: 'bottom',
                        background: index === bars.length - 1
                          ? `linear-gradient(180deg, ${themeColor}, ${withAlpha(themeColor, 0.4)})`
                          : `linear-gradient(180deg, ${mixColors(ad.palette.muted, themeColor, 0.18)}, ${withAlpha(ad.palette.muted, 0.46)})`,
                        borderTop: `2px solid ${index === bars.length - 1 ? ad.palette.ink : themeColor}`,
                        borderRadius: ad.layout.cardRadius > 0 ? '3px 3px 0 0' : 0,
                      }} />
                      <div style={{
                        color: ad.palette.muted,
                        fontFamily: ad.typography.bodyFamily,
                        fontSize: 10,
                        lineHeight: 1.1,
                        marginTop: 5,
                        overflow: 'hidden',
                        whiteSpace: 'nowrap',
                        textOverflow: 'ellipsis',
                      }}>{bar.label}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
          {bars.length === 0 && scene.bullets?.length ? (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 18 }}>
              {scene.bullets.slice(0, 4).map((item, index) => {
                const p = reveal(frame, fps, 18 + index * 4, 18, 120);
                return (
                  <div key={`${index}-${item}`} style={{
                    padding: '8px 12px',
                    border: `1px solid ${withAlpha(themeColor, 0.36)}`,
                    borderRadius: ad.layout.cardRadius >= 8 ? 999 : Math.max(2, ad.layout.cardRadius),
                    color: ad.palette.ink,
                    fontFamily: ad.typography.bodyFamily,
                    fontSize: 13,
                    fontWeight: 600,
                    background: panel.background,
                    opacity: p,
                    transform: `translateY(${(1 - p) * 10}px)`,
                  }}>{item}</div>
                );
              })}
            </div>
          ) : null}
          </div>
        </div>
      </>
    );
  }

  // 6. Editorial side caption: a vertical magazine-style block that alternates sides.
  if (treatment === 'editorial_split' || treatment === 'cinematic_side_caption') {
    const right = scene.textSide === 'right';
    return (
      <AbsoluteFill style={{
        display: 'flex',
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: right ? 'flex-end' : 'flex-start',
        padding: isLandscape ? '0 7%' : '0 6%',
        boxSizing: 'border-box',
        zIndex: 25,
        pointerEvents: 'none',
      }}>
        <div style={{
          ...(ad.layout.cardStyle === 'solid' || ad.layout.cardStyle === 'paper' || ad.layout.cardStyle === 'tinted'
            ? panel
            : {}),
          width: isLandscape ? '48%' : '74%',
          maxWidth: maxWidth * 0.78,
          padding: '22px 20px',
          borderLeft: right ? undefined : `4px solid ${themeColor}`,
          borderRight: right ? `4px solid ${themeColor}` : undefined,
          background: ad.layout.cardStyle === 'solid' || ad.layout.cardStyle === 'paper' || ad.layout.cardStyle === 'tinted'
            ? (ad.layout.cardStyle === 'tinted' ? panel.background : withAlpha(ad.palette.surfaceStrong, light ? 0.94 : 0.86))
            : sideScrim(right, 0.9, 0.28, '100%'),
          borderRadius: Math.min(8, cardRadius),
        }}>
          <AnimatedKicker color={themeColor} align={right ? 'right' : 'left'}>{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(32, fittedTitleSize * 1.02)}
            align={right ? 'right' : 'left'}
            accentColor={themeColor}
            fontFamily={textFont}
            layout={sceneIndex % 2 ? 'serif' : 'marker'}
          />
          <AnimatedRule color={themeColor} width={74} align={right ? 'right' : 'left'} />
          <Subline size={smallSize} align={right ? 'right' : 'left'}>{subline}</Subline>
          <BulletList items={scene.bullets} color={themeColor} align={right ? 'right' : 'left'} />
        </div>

      </AbsoluteFill>
    );
  }

  // 7. Hero / editorial cover: media-first cover line, never a full-frame
  // type card. Scene one uses a slightly larger hook line but still leaves the
  // photograph or footage visible behind it.
  if (treatment === 'hero_full_bleed' || treatment === 'editorial_cover') {
    const right = scene.textSide === 'right';
    const serifCover = treatment === 'editorial_cover';
    const opening = sceneIndex === 0;
    return (
      <>
        <div style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: opening ? (isLandscape ? '10%' : '14%') : (isLandscape ? '12%' : '17%'),
          padding: isLandscape ? '0 8%' : '0 7%',
          zIndex: 25,
          pointerEvents: 'none',
          display: 'flex',
          justifyContent: right ? 'flex-end' : 'flex-start',
        }}>
        <div style={{
          maxWidth: isLandscape ? (opening ? '78%' : '68%') : '94%',
          textAlign: right ? 'right' : 'left',
          padding: serifCover ? '20px 22px' : '16px 20px',
          borderLeft: right ? undefined : `5px solid ${themeColor}`,
          borderRight: right ? `5px solid ${themeColor}` : undefined,
          background: ad.layout.cardStyle === 'solid'
            ? withAlpha(ad.palette.surfaceStrong, light ? 0.96 : 0.88)
            : sideScrim(right, 0.88, 0.34, '78%'),
          borderRadius: ad.layout.cardStyle === 'none'
            ? 0
            : (right ? `${Math.min(8, cardRadius)}px 0 0 ${Math.min(8, cardRadius)}px` : `0 ${Math.min(8, cardRadius)}px ${Math.min(8, cardRadius)}px 0`),
        }}>
          {opening && (
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: right ? 'flex-end' : 'flex-start',
              gap: 10,
              marginBottom: 10,
            }}>
              <span style={{
                fontFamily: ad.typography.labelFamily,
                fontWeight: ad.typography.labelWeight,
                fontSize: 10,
                letterSpacing: '0.26em',
                color: themeColor,
              }}>01 / OPENING HOOK</span>
              <span style={{ width: 42, height: 1, background: withAlpha(themeColor, 0.55) }} />
            </div>
          )}
          <AnimatedKicker color={themeColor} align={right ? 'right' : 'left'}>{kicker}</AnimatedKicker>
          <AnimatedHeadline
            text={title}
            size={Math.max(
              opening ? 58 : 48,
              Math.min(isLandscape ? (opening ? 100 : 84) : (opening ? 94 : 78), fittedTitleSize * (opening ? 1.62 : 1.34)),
            )}
            align={right ? 'right' : 'left'}
            accentColor={themeColor}
            fontFamily={textFont}
            layout={serifCover ? 'serif' : 'marker'}
            uppercase={!serifCover}
          />
          <AnimatedRule color={themeColor} width={opening ? 112 : 96} align={right ? 'right' : 'left'} delay={14} />
          <Subline
            size={smallSize}
            align={right ? 'right' : 'left'}
            maxWidth={maxWidth * 0.82}
            delay={18}
          >{subline}</Subline>
        </div>
        </div>
      </>
    );
  }

  // 8. Documentary / photo essay lower third: deliberately below the subject, above captions.
  const immersive = treatment === 'immersive_photo';
  const photoEssay = treatment === 'photo_essay';
  return (
    <>
      <div style={{
        position: 'absolute',
        left: isLandscape ? '7%' : '6%',
        right: isLandscape ? '16%' : '11%',
        bottom: isLandscape ? '17%' : '20%',
        zIndex: 25,
        pointerEvents: 'none',
      }}>
        <div style={{
        maxWidth: maxWidth * (immersive ? 0.94 : 0.88),
        borderLeft: immersive ? undefined : `3px solid ${themeColor}`,
        paddingLeft: immersive ? 0 : 16,
        background: immersive
          ? 'transparent'
          : (ad.layout.cardStyle === 'solid' || ad.layout.cardStyle === 'paper')
            ? withAlpha(ad.palette.surfaceStrong, light ? 0.94 : 0.84)
            : sideScrim(false, 0.86, 0.36, '72%'),
        paddingTop: 6,
        paddingBottom: 8,
        borderRadius: ad.layout.cardStyle === 'none' ? 0 : `0 ${Math.min(7, cardRadius)}px ${Math.min(7, cardRadius)}px 0`,
      }}>
        {photoEssay && (
          <div style={{
            color: withAlpha(themeColor, 0.8),
            fontFamily: ad.typography.labelFamily,
            fontWeight: ad.typography.labelWeight,
            fontSize: 9,
            letterSpacing: '0.3em',
            marginBottom: 7,
          }}></div>
        )}
        <AnimatedKicker color={themeColor} align={align}>{kicker}</AnimatedKicker>
        <AnimatedHeadline
          text={title}
          size={Math.max(32, Math.min(isLandscape ? 54 : 52, fittedTitleSize * (immersive ? 1.1 : 0.98)))}
          align={align}
          accentColor={themeColor}
          fontFamily={textFont}
          layout={photoEssay ? 'serif' : sceneIndex % 3 === 0 ? 'marker' : 'stacked'}
        />
          <Subline size={smallSize} align={align} maxWidth={maxWidth * 0.72}>{subline}</Subline>
        </div>
      </div>
    </>
  );
};

/**
 * Provides the authored word timings to every headline layout. The inner
 * director keeps its existing per-treatment springs, but a production with a
 * keyframe plan now reveals words on the same hits in every treatment.
 */
export const SceneDirector: React.FC<Props> = (props) => {
  const { fps } = useVideoConfig();
  const ad = useArtDirection();
  const cue = sceneCueFor(ad, props.scene, props.sceneIndex);
  const cueAlign: Align = cue.align === 'center' ? 'center' : cue.align === 'right' ? 'right' : 'left';
  const craft = props.scene.craft;
  const timing: HeadlineTiming = {
    delays: (craft?.typography?.wordHits ?? []).map((hit) =>
      Math.max(0, Math.round((hit - props.scene.startSec) * fps))
    ),
    accent: craft?.typography?.accentWord,
    stagger: craft?.typography?.mode === 'stagger_burst',
  };
  return (
    <HeadlineTimingContext.Provider value={timing}>
      <SceneCueContext.Provider
        value={{
          reveal: cue.reveal || ad.motion.reveal || 'rise',
          align: cueAlign,
          index: props.sceneIndex,
          light: isLightPalette(ad),
        }}
      >
        <SceneDirectorInner {...props} />
        <MarketStamp scene={props.scene} isLandscape={props.isLandscape} />
      </SceneCueContext.Provider>
    </HeadlineTimingContext.Provider>
  );
};
