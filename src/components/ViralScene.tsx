import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ArrowDown, Check } from 'lucide-react';
import type { SceneItem } from '../types';
import {
  contrastRatio,
  easingFor,
  isLightPalette,
  mixColors,
  panelSurface,
  useArtDirection,
  withAlpha,
} from '../artDirection';
import { SceneMotifLayer } from './ArtMotif';

const enterWith = (frame: number, easingName: string) => (
  delay = 0,
  duration = 14,
) => interpolate(
  frame, [delay, delay + duration], [0, 1],
  { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easingFor(easingName) },
);

type GraphicProps = { scene: SceneItem; color: string; frame: number };
const sceneText = (scene: SceneItem) => [
  scene.headline, scene.kicker, scene.subline, scene.visualQuery,
  scene.leftLabel, scene.rightLabel, ...(scene.bullets || []),
].filter(Boolean).join(' ').toLowerCase();

/** Shared design tokens for the authored-graphic family, derived from the production's art direction. */
const useGraphicSkin = () => {
  const ad = useArtDirection();
  const light = isLightPalette(ad);
  const ink = ad.palette.ink;
  const muted = withAlpha(ad.palette.muted, 0.96);
  const accent = contrastRatio(ad.palette.accent, ad.palette.background) >= 2.4
    ? ad.palette.accent
    : mixColors(ad.palette.accent, ink, 0.34);
  const panel: React.CSSProperties = {
    ...panelSurface(ad, accent),
    color: ink,
  };
  const labelStyle: React.CSSProperties = {
    fontFamily: ad.typography.labelFamily,
    fontWeight: ad.typography.labelWeight,
    fontSize: 22,
    letterSpacing: ad.typography.labelTracking,
    textTransform: (ad.typography.labelTransform || 'uppercase') as React.CSSProperties['textTransform'],
    lineHeight: 1.2,
    color: muted,
  };
  const titleStyle: React.CSSProperties = {
    fontFamily: ad.typography.displayFamily,
    fontWeight: ad.typography.displayWeight,
    letterSpacing: ad.typography.displayTracking,
    lineHeight: Math.max(0.95, ad.typography.displayLineHeight + 0.04),
    color: ink,
  };
  const bodyStyle: React.CSSProperties = {
    fontFamily: ad.typography.bodyFamily,
    fontWeight: ad.typography.bodyWeight,
    lineHeight: ad.typography.bodyLineHeight,
    color: ink,
  };
  const enter = enterWith(useCurrentFrame(), ad.motion.easing);
  return { ad, light, ink, muted, accent, panel, labelStyle, titleStyle, bodyStyle, enter };
};

/** The two displayed quote sides are conceptual. Prices require source values. */
const QuotePair: React.FC<{ color: string; frame: number; focus?: 'bid' | 'ask'; gap?: boolean; light?: boolean }> = ({
  color, frame, focus, gap = false, light = false,
}) => {
  const skin = useGraphicSkin();
  const { ad, ink, muted, panel, labelStyle, titleStyle, enter } = skin;
  return (
    <div style={{ width: '100%' }}>
      <div style={{ display: 'flex', gap: 28, alignItems: 'stretch' }}>
        {(['bid', 'ask'] as const).map((side, index) => {
          const p = enter(3 + index * 8, 23);
          const active = focus === side || !focus;
          return (
            <div key={side} style={{
              ...panel,
              ...(light ? { background: ad.palette.surfaceStrong } : {}),
              flex: 1, padding: '52px 28px', minWidth: 0,
              opacity: p * (active ? 1 : 0.5),
              transform: `translateX(${(1 - p) * (index === 0 ? -86 : 86)}px) translateY(${(1 - p) * 68}px) scale(${0.88 + p * 0.12})`,
              borderTop: `5px solid ${active ? color : withAlpha(muted, 0.5)}`,
            }}>
              <div style={{ ...labelStyle, color: muted }}>{side === 'bid' ? 'SELL AT' : 'BUY AT'}</div>
              <div style={{ ...titleStyle, marginTop: 22, fontSize: 94, lineHeight: 1 }}>{side.toUpperCase()}</div>
            </div>
          );
        })}
      </div>
      {gap && (
        <div style={{ marginTop: 38, opacity: enter(12, 18) }}>
          <div style={{ position: 'relative', height: 24, margin: '0 9%' }}>
            <div style={{ position: 'absolute', left: 0, right: 0, top: 10, height: 2, background: color, transform: `scaleX(${enter(12, 18)})` }} />
            <div style={{ position: 'absolute', left: 0, height: 22, width: 2, background: color }} />
            <div style={{ position: 'absolute', right: 0, height: 22, width: 2, background: color }} />
          </div>
          <div style={{ ...titleStyle, marginTop: 20, textAlign: 'center', fontSize: 39 }}>SPREAD = ASK − BID</div>
        </div>
      )}
    </div>
  );
};

const SpreadConditions: React.FC<GraphicProps> = ({ color, frame }) => {
  const { ad, ink, muted, panel, labelStyle, bodyStyle, enter } = useGraphicSkin();
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 26 }}>
      {['Tighter spread', 'Wider spread'].map((text, index) => {
        const p = enter(index * 8, 18);
        return (
          <div key={text} style={{ ...panel, padding: '28px 32px', opacity: p, transform: `translateX(${(1 - p) * 28}px)` }}>
            <div style={{ ...bodyStyle, fontSize: 29, fontWeight: 700, marginBottom: 24 }}>{text}</div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18 }}>
              <span style={{ ...labelStyle, color: muted, fontSize: 17 }}>BID</span>
              <div style={{
                height: 34, width: index === 0 ? '12%' : '45%',
                borderLeft: `2px solid ${withAlpha(ink, 0.55)}`, borderRight: `2px solid ${withAlpha(ink, 0.55)}`,
                backgroundColor: withAlpha(ad.palette.muted, 0.4),
                transform: `scaleX(${p})`, transformOrigin: 'center',
              }} />
              <span style={{ ...labelStyle, color: muted, fontSize: 17 }}>ASK</span>
            </div>
          </div>
        );
      })}
      <div style={{ color: muted, ...labelStyle, textAlign: 'center', marginTop: 8 }}>CONCEPTUAL QUOTE GAP</div>
    </div>
  );
};

const CostParts: React.FC<GraphicProps> = ({ color, frame }) => {
  const { panel, bodyStyle, titleStyle, labelStyle, enter } = useGraphicSkin();
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 21 }}>
      {['Spread', 'Fees', 'Slippage'].map((text, index) => {
        const p = enter(index * 6, 16);
        return (
          <div key={text} style={{
            ...panel, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            padding: '30px 35px', opacity: p, transform: `translateX(${(1 - p) * -30}px)`,
          }}>
            <span style={{ ...bodyStyle, fontSize: 42, fontWeight: 700 }}>{text}</span>
            <span style={{ ...labelStyle, fontSize: 36 }}>{index < 2 ? '+' : '='}</span>
          </div>
        );
      })}
      <div style={{ ...titleStyle, color, fontSize: 40, textAlign: 'right', opacity: enter(22, 16) }}>Execution cost</div>
    </div>
  );
};

const SuppliedSteps: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const { ink, muted, bodyStyle, enter } = useGraphicSkin();
  const items = (scene.bullets || []).filter((item) => typeof item === 'string' && item.trim()).slice(0, 4);
  if (!items.length) return null;
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 24 }}>
      {items.map((item, index) => {
        const p = enter(index * 6, 15);
        return (
          <div key={`${index}-${item}`} style={{
            display: 'flex', alignItems: 'flex-start', gap: 25, padding: '22px 0',
            borderBottom: `1px solid ${withAlpha(muted, 0.35)}`, opacity: p, transform: `translateY(${(1 - p) * 24}px)`,
          }}>
            {scene.type === 'cinema_outro' ? <Check size={34} color={color} style={{ flexShrink: 0 }} /> : <ArrowDown size={34} color={color} style={{ flexShrink: 0 }} />}
            <div style={{ ...bodyStyle, color: ink, fontSize: 38, lineHeight: 1.2, fontWeight: 600 }}>{item}</div>
          </div>
        );
      })}
    </div>
  );
};

const SuppliedData: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const { ad, ink, bodyStyle, enter } = useGraphicSkin();
  const values = (scene.barValues || []).filter((bar) => Number.isFinite(bar.value)).slice(0, 5);
  if (values.length < 2) return null;
  const max = Math.max(1, ...values.map((bar) => Math.abs(bar.value)));
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 26 }}>
      {values.map((bar, index) => (
        <div key={`${bar.label}-${index}`} style={{ opacity: enter(index * 5, 16) }}>
          <div style={{ ...bodyStyle, display: 'flex', justifyContent: 'space-between', gap: 18, color: ink, fontSize: 30, fontWeight: 600, marginBottom: 13 }}>
            <span>{bar.label}</span><span>{bar.value}</span>
          </div>
          <div style={{ height: 13, background: withAlpha(ad.palette.muted, 0.34), borderRadius: Math.min(4, ad.layout.cardRadius) }}>
            <div style={{
              height: '100%', borderRadius: Math.min(4, ad.layout.cardRadius), background: color,
              width: `${Math.abs(bar.value) / max * enter(index * 5, 22) * 100}%`,
            }} />
          </div>
        </div>
      ))}
    </div>
  );
};

const SuppliedCompare: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const { muted, panel, titleStyle, enter } = useGraphicSkin();
  const labels = [scene.leftLabel, scene.rightLabel].filter((item): item is string => Boolean(item?.trim()));
  if (!labels.length) return <SuppliedSteps scene={scene} color={color} frame={frame} />;
  return (
    <div style={{ display: 'flex', gap: 25, width: '100%' }}>
      {labels.map((text, index) => (
        <div key={`${index}-${text}`} style={{
          ...panel, ...titleStyle, flex: 1, padding: '35px 28px', minHeight: 180,
          fontSize: 42, lineHeight: 1.15,
          opacity: enter(index * 7, 18),
          borderTop: `5px solid ${index ? color : withAlpha(muted, 0.7)}`,
        }}>{text}</div>
      ))}
    </div>
  );
};

const EditorialMotif: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const { ad, ink, muted, panel, labelStyle, titleStyle, enter } = useGraphicSkin();
  const source = [scene.headline, scene.subline, ...(scene.bullets || [])]
    .filter(Boolean)
    .join(' ');
  const tokens = Array.from(new Set(
    source.split(/[^A-Za-z0-9'’-]+/).map((word) => word.trim())
      .filter((word) => word.length > 2 && !['the', 'and', 'aur', 'with', 'har', 'hai', 'ke', 'ki', 'ka', 'mein'].includes(word.toLowerCase())),
  )).slice(0, 5);
  const pulse = 0.5 + 0.5 * Math.sin(frame / 11);
  const onAccent = ad.palette.onAccent;
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 22 }}>
      {tokens.length > 0 ? tokens.map((token, index) => {
        const p = enter(index * 5, 16);
        const float = Math.sin(frame / 16 + index) * 5;
        const first = index === 0 && tokens.length > 1;
        return (
          <div key={`${index}-${token}`} style={{
            ...(first ? { ...titleStyle, background: color, color: onAccent } : panel),
            alignSelf: index % 2 ? 'flex-end' : 'flex-start',
            maxWidth: '92%', padding: '18px 26px',
            border: first ? undefined : `1px solid ${withAlpha(ink, 0.14)}`,
            fontSize: 35, lineHeight: 1.15,
            opacity: p, transform: `translateY(${(1 - p) * 26 + float}px) scaleX(${0.94 + p * 0.06})`,
            transformOrigin: index % 2 ? 'right center' : 'left center',
          }}>{token}</div>
        );
      }) : null}
      <div style={{ position: 'relative', height: 5, width: '100%', borderRadius: 5, background: withAlpha(muted, 0.28), overflow: 'hidden' }}>
        <div style={{ position: 'absolute', inset: 0, width: `${28 + 24 * pulse}%`, borderRadius: 5, background: color, transform: `translateX(${(frame * 4.2) % 520}px)` }} />
      </div>
      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
        {[0, 1, 2, 3, 4].map((dot) => (
          <div key={dot} style={{
            height: 10, flex: 1, borderRadius: 8,
            background: dot === Math.floor((frame / 9) % 5) ? color : withAlpha(muted, 0.34),
            transform: `scaleY(${dot === Math.floor((frame / 9) % 5) ? 1.8 : 1})`,
          }} />
        ))}
      </div>
      <div style={{ ...labelStyle, fontSize: 14, color: muted, textAlign: 'right' }}>
        {ad.familyLabel}
      </div>
    </div>
  );
};

const Graphic: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const skin = useGraphicSkin();
  const text = sceneText(scene);
  const forex = /\b(?:forex|currency pair|currency ask|currency bid|broker quote|bid[- /]ask|bid price|ask price)\b/.test(text)
    || (/\bbid\b/.test(text) && /\bask\b/.test(text) && /\b(?:quote|spread|price)\b/.test(text));
  if (/\bslippage\b/.test(text) && /\b(?:execution|trading|fees?|spread)\b/.test(text) || (forex && /\b(?:fees?|total cost)\b/.test(text))) {
    return <CostParts scene={scene} color={color} frame={frame} />;
  }
  if (forex) {
    if (/\b(?:liquidity|conditions|widen|tight)\b/.test(text)) return <SpreadConditions scene={scene} color={color} frame={frame} />;
    const focus = /\bbid\b/.test(String(scene.kicker || '').toLowerCase()) ? 'bid' : /\bask\b/.test(String(scene.kicker || '').toLowerCase()) ? 'ask' : undefined;
    return <QuotePair color={color} frame={frame} focus={focus} gap={!focus} light={scene.type === 'cinema_outro'} />;
  }
  if ((scene.barValues || []).filter((bar) => Number.isFinite(bar.value)).length >= 2) {
    return <SuppliedData scene={scene} color={color} frame={frame} />;
  }
  if (scene.leftLabel || scene.rightLabel) return <SuppliedCompare scene={scene} color={color} frame={frame} />;
  if ((scene.bullets || []).length) return <SuppliedSteps scene={scene} color={color} frame={frame} />;
  if (scene.statValue) {
    return (
      <div style={{ ...skin.titleStyle, color, fontSize: 116, opacity: skin.enter(4, 18) }}>
        {scene.statValue}
      </div>
    );
  }
  return <EditorialMotif scene={scene} color={color} frame={frame} />;
};

export const ViralScene: React.FC<{
  scene: SceneItem;
  themeColor: string;
  index: number;
  count: number;
  character?: boolean;
  seed?: string;
  craft?: import('../choreography/keyframes').SceneCraft;
}> = ({ scene, themeColor, index, character = false }) => {
  const frame = useCurrentFrame();
  const ad = useArtDirection();
  const { width, height, fps } = useVideoConfig();
  const portrait = height > width;
  const seconds = frame / fps;
  const light = isLightPalette(ad);
  const { palette, typography: typo, background: bgAd, layout } = ad;
  const enter = enterWith(frame, ad.motion.easing);
  const headline = String(scene.headline || '').trim();
  const subline = String(scene.subline || '').trim();
  const end = scene.type === 'cinema_outro' && !(scene.bullets?.length || scene.barValues?.length || scene.leftLabel || scene.rightLabel);
  const compare = scene.type === 'split_compare';
  const hasMedia = Boolean(scene.mediaFile && ['image', 'video'].includes(scene.mediaKind || ''));
  const size = portrait ? headline.length > 70 ? 69 : headline.length > 42 ? 82 : 98 : 74;
  const headlineIn = enter(0, 20);
  const diagramSettle = enter(0, Math.min(fps * 1.5, (scene.endSec - scene.startSec) * fps * 0.45));
  const diagramFloat = Math.sin(seconds * 1.2) * 7;
  const accent = /^#[0-9a-f]{6}$/i.test(themeColor) ? themeColor : palette.accent;
  const readableAccentColor = contrastRatio(accent, palette.background) >= 2.4 ? accent : mixColors(accent, palette.ink, 0.34);
  const bg = palette.background;
  const bgAlt = palette.backgroundAlt;
  const bgBase = compare
    ? `linear-gradient(${bgAd.angle + 15}deg, ${bg} 0%, ${mixColors(bg, bgAlt, 0.85)} 52%, ${withAlpha(palette.accent2, light ? 0.14 : 0.2)} 100%)`
    : end
      ? `linear-gradient(${bgAd.angle - 20}deg, ${mixColors(bg, palette.highlight, light ? 0.1 : 0.06)} 0%, ${bg} 44%, ${bgAlt} 100%)`
      : bgAd.kind === 'split'
        ? `linear-gradient(${bgAd.angle}deg, ${bg} 0 47%, ${bgAlt} 47% 63%, ${mixColors(bg, bgAlt, 0.55)} 63% 100%)`
        : `linear-gradient(${bgAd.angle}deg, ${bg} 0%, ${mixColors(bg, bgAlt, 0.78)} 54%, ${bgAlt} 100%)`;
  const mutedInk = withAlpha(palette.muted, 0.96);
  const showGrid = bgAd.grid || bgAd.kind === 'grid' || ad.graphics.motif === 'grid';

  return (
    <AbsoluteFill style={{
      overflow: 'hidden',
      fontFamily: typo.bodyFamily,
      color: palette.ink,
      background: hasMedia ? palette.background : bgBase,
    }}>
      {!hasMedia && (
        <>
          <SceneMotifLayer
            scene={scene}
            sceneIndex={index}
            accent={readableAccentColor}
            style={{ opacity: 0.85 }}
          />
          {/* Moving colour fields keep authored graphics alive even on a still beat. */}
          <div style={{
            position: 'absolute', width: '78%', height: '78%', left: '-22%', top: '-26%',
            borderRadius: '50%', filter: 'blur(62px)', opacity: light ? 0.18 : 0.3,
            background: `radial-gradient(circle, ${withAlpha(accent, 0.9)} 0%, ${withAlpha(accent, 0)} 68%)`,
            transform: `translate(${Math.sin(seconds * 0.8) * 60}px, ${Math.cos(seconds * 0.6) * 44}px)`,
          }} />
          <div style={{
            position: 'absolute', width: '72%', height: '72%', right: '-18%', bottom: '-24%',
            borderRadius: '50%', filter: 'blur(68px)', opacity: light ? 0.16 : 0.46,
            background: `radial-gradient(circle, ${withAlpha(palette.accent2, 0.5)} 0%, ${withAlpha(palette.accent2, 0)} 68%)`,
            transform: `translate(${Math.cos(seconds * 0.55 + 1) * 54}px, ${Math.sin(seconds * 0.72) * 46}px)`,
          }} />
          {showGrid && (
            <div style={{
              position: 'absolute', inset: 0, opacity: light ? 0.14 : 0.1,
              backgroundImage: `linear-gradient(${withAlpha(palette.ink, 0.45)} 1px, transparent 1px), linear-gradient(90deg, ${withAlpha(palette.ink, 0.45)} 1px, transparent 1px)`,
              backgroundSize: '46px 46px',
              backgroundPosition: `${(seconds * 9) % 46}px ${(seconds * 6) % 46}px`,
            }} />
          )}
          {Array.from({ length: 14 }, (_, mote) => {
            const top = (mote * 41 + 9 - seconds * (5 + (mote % 4) * 2) + 100) % 100;
            const left = (mote * 29 + 13 + Math.sin(seconds * 0.9 + mote) * 3 + 100) % 100;
            const moteColor = mote % 3 === 0 ? accent : mote % 3 === 1 ? palette.highlight : palette.accent2;
            return (
              <div key={`mote-${mote}`} style={{
                position: 'absolute', left: `${left}%`, top: `${top}%`,
                width: 6 + (mote % 3) * 3, height: 6 + (mote % 3) * 3, borderRadius: '50%',
                background: moteColor,
                opacity: (light ? 0.26 : 0.42) * (0.45 + 0.55 * (0.5 + 0.5 * Math.sin(seconds * 2.4 + mote))),
              }} />
            );
          })}
        </>
      )}
      {scene.mediaKind === 'image' && scene.mediaFile && (
        <>
          <Img src={staticFile(scene.mediaFile)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover' }} />
          <AbsoluteFill style={{ background: withAlpha(palette.background, light ? 0.84 : 0.72) }} />
        </>
      )}
      <div style={{
        position: 'absolute', left: portrait ? '8%' : '7%', right: portrait ? '8%' : '54%',
        top: portrait ? (end ? '18%' : '13%') : '20%',
        display: 'flex', flexDirection: 'column', alignItems: layout.align === 'center' ? 'center' : 'flex-start', gap: 27,
        zIndex: 2,
      }}>
        {scene.kicker && (
          <div style={{
            fontFamily: typo.labelFamily,
            fontWeight: typo.labelWeight,
            fontSize: 22,
            letterSpacing: typo.labelTracking,
            textTransform: typo.labelTransform as React.CSSProperties['textTransform'],
            lineHeight: 1.2,
            color: readableAccentColor,
            opacity: enter(0, 10),
          }}>{scene.kicker}</div>
        )}
        <div style={{
          fontFamily: typo.displayFamily,
          fontWeight: typo.displayWeight,
          fontSize: size,
          lineHeight: typo.displayLineHeight,
          letterSpacing: typo.displayTracking,
          textTransform: typo.displayUppercase ? 'uppercase' : 'none',
          color: palette.ink,
          overflowWrap: 'anywhere', textWrap: 'balance',
          textShadow: light ? `0 2px 12px ${withAlpha(palette.surface, 0.5)}` : `0 4px 26px ${withAlpha('#000000', 0.55)}`,
          opacity: 0.15 + headlineIn * 0.85, transform: `translateY(${(1 - headlineIn) * -90}px)`,
        }}>{headline}</div>
        {subline && !/^forex spreads?$/i.test(subline) && (
          <div style={{
            fontFamily: typo.bodyFamily,
            fontWeight: typo.bodyWeight,
            fontSize: portrait ? 32 : 28,
            lineHeight: typo.bodyLineHeight,
            color: mutedInk,
            opacity: enter(8, 12),
          }}>{subline}</div>
        )}
      </div>
      {!character && (
        <div style={{
          position: 'absolute', left: portrait ? '8%' : '51%', right: portrait ? '8%' : '7%',
          top: portrait ? (end ? '48%' : '45%') : '28%', bottom: portrait ? '20%' : '17%',
          display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start',
          transform: `translateY(${(1 - diagramSettle) * 38 + diagramFloat}px) scale(${0.96 + diagramSettle * 0.04 + Math.sin(seconds * 0.9) * 0.006})`,
          transformOrigin: '50% 50%',
          zIndex: 2,
        }}>
          <Graphic scene={scene} color={readableAccentColor} frame={frame} />
        </div>
      )}
    </AbsoluteFill>
  );
};
