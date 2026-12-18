import React from 'react';
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ArrowDown, Check } from 'lucide-react';
import type { SceneItem } from '../types';

const easing = Easing.bezier(0.18, 0.8, 0.24, 1);
const enter = (frame: number, delay = 0, duration = 14) => interpolate(
  frame, [delay, delay + duration], [0, 1],
  { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing },
);
const ink = '#f2f0e9';
const muted = '#b8c2c7';
const panel: React.CSSProperties = {
  backgroundColor: '#e9eeeb', color: '#142629', borderRadius: 18,
  border: '1px solid rgba(255,255,255,0.26)',
};
const labelStyle: React.CSSProperties = {
  font: '600 24px "JetBrains Mono", monospace', letterSpacing: '0.035em', lineHeight: 1.2,
};
type GraphicProps = { scene: SceneItem; color: string; frame: number };
const sceneText = (scene: SceneItem) => [
  scene.headline, scene.kicker, scene.subline, scene.visualQuery,
  scene.leftLabel, scene.rightLabel, ...(scene.bullets || []),
].filter(Boolean).join(' ').toLowerCase();

/** The two displayed quote sides are conceptual. Prices require source values. */
const QuotePair: React.FC<{ color: string; frame: number; focus?: 'bid' | 'ask'; gap?: boolean; light?: boolean }> = ({
  color, frame, focus, gap = false, light = false,
}) => (
  <div style={{ width: '100%' }}>
    <div style={{ display: 'flex', gap: 28, alignItems: 'stretch' }}>
      {(['bid', 'ask'] as const).map((side, index) => {
        const p = enter(frame, 3 + index * 8, 23);
        const active = focus === side || !focus;
        return (
          <div key={side} style={{
            ...panel, flex: 1, padding: '52px 28px', minWidth: 0,
            backgroundColor: light ? '#18343c' : panel.backgroundColor,
            color: light ? ink : panel.color,
            opacity: p * (active ? 1 : 0.5),
            transform: `translateX(${(1 - p) * (index === 0 ? -86 : 86)}px) translateY(${(1 - p) * 68}px) scale(${0.88 + p * 0.12})`,
            borderTop: `5px solid ${active ? color : '#779198'}`,
          }}>
            <div style={{ ...labelStyle, color: light ? '#b8c2c7' : '#53676d' }}>{side === 'bid' ? 'SELL AT' : 'BUY AT'}</div>
            <div style={{ marginTop: 22, fontSize: 94, fontWeight: 750, letterSpacing: '-0.055em', lineHeight: 1 }}>{side.toUpperCase()}</div>
          </div>
        );
      })}
    </div>
    {gap && (
      <div style={{ marginTop: 38, opacity: enter(frame, 12, 18) }}>
        <div style={{ position: 'relative', height: 24, margin: '0 9%' }}>
          <div style={{ position: 'absolute', left: 0, right: 0, top: 10, height: 2, background: color, transform: `scaleX(${enter(frame, 12, 18)})` }} />
          <div style={{ position: 'absolute', left: 0, height: 22, width: 2, background: color }} />
          <div style={{ position: 'absolute', right: 0, height: 22, width: 2, background: color }} />
        </div>
        <div style={{ marginTop: 20, textAlign: 'center', fontSize: 39, fontWeight: 650, color: light ? '#18343c' : ink }}>SPREAD = ASK − BID</div>
      </div>
    )}
  </div>
);

const SpreadConditions: React.FC<GraphicProps> = ({ color, frame }) => (
  <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 26 }}>
    {['Tighter spread', 'Wider spread'].map((text, index) => {
      const p = enter(frame, index * 8, 18);
      return (
        <div key={text} style={{ ...panel, padding: '28px 32px', opacity: p, transform: `translateX(${(1 - p) * 28}px)` }}>
          <div style={{ fontSize: 29, fontWeight: 650, marginBottom: 24 }}>{text}</div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18 }}>
            <span style={{ ...labelStyle, color: '#37515a' }}>BID</span>
            <div style={{
              height: 34, width: index === 0 ? '12%' : '45%',
              borderLeft: '2px solid #45616b', borderRight: '2px solid #45616b',
              backgroundColor: '#c2d3d5',
              transform: `scaleX(${p})`, transformOrigin: 'center',
            }} />
            <span style={{ ...labelStyle, color: '#37515a' }}>ASK</span>
          </div>
        </div>
      );
    })}
    <div style={{ color: muted, ...labelStyle, textAlign: 'center', marginTop: 8 }}>CONCEPTUAL QUOTE GAP</div>
  </div>
);

const CostParts: React.FC<GraphicProps> = ({ color, frame }) => (
  <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 21 }}>
    {['Spread', 'Fees', 'Slippage'].map((text, index) => {
      const p = enter(frame, index * 6, 16);
      return (
        <div key={text} style={{
          ...panel, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '30px 35px', opacity: p, transform: `translateX(${(1 - p) * -30}px)`,
        }}>
          <span style={{ fontSize: 42, fontWeight: 650 }}>{text}</span>
          <span style={{ fontSize: 36, color: '#536a70' }}>{index < 2 ? '+' : '='}</span>
        </div>
      );
    })}
    <div style={{ color, fontSize: 40, fontWeight: 700, textAlign: 'right', opacity: enter(frame, 22, 16) }}>Execution cost</div>
  </div>
);

const SuppliedSteps: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const items = (scene.bullets || []).filter((item) => typeof item === 'string' && item.trim()).slice(0, 4);
  if (!items.length) return null;
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 24 }}>
      {items.map((item, index) => {
        const p = enter(frame, index * 6, 15);
        return (
          <div key={`${index}-${item}`} style={{
            display: 'flex', alignItems: 'flex-start', gap: 25, padding: '22px 0',
            borderBottom: '1px solid #51636a', opacity: p, transform: `translateY(${(1 - p) * 24}px)`,
          }}>
            {scene.type === 'cinema_outro' ? <Check size={34} color={color} style={{ flexShrink: 0 }} /> : <ArrowDown size={34} color={color} style={{ flexShrink: 0 }} />}
            <div style={{ fontSize: 38, lineHeight: 1.2, fontWeight: 600, color: ink }}>{item}</div>
          </div>
        );
      })}
    </div>
  );
};

const SuppliedData: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const values = (scene.barValues || []).filter((bar) => Number.isFinite(bar.value)).slice(0, 5);
  if (values.length < 2) return null;
  const max = Math.max(1, ...values.map((bar) => Math.abs(bar.value)));
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 26 }}>
      {values.map((bar, index) => (
        <div key={`${bar.label}-${index}`} style={{ opacity: enter(frame, index * 5, 16) }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 18, color: ink, fontSize: 30, fontWeight: 600, marginBottom: 13 }}>
            <span>{bar.label}</span><span>{bar.value}</span>
          </div>
          <div style={{ height: 13, background: '#34494e', borderRadius: 4 }}>
            <div style={{
              height: '100%', borderRadius: 4, background: color,
              width: `${Math.abs(bar.value) / max * enter(frame, index * 5, 22) * 100}%`,
            }} />
          </div>
        </div>
      ))}
    </div>
  );
};

const SuppliedCompare: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const labels = [scene.leftLabel, scene.rightLabel].filter((item): item is string => Boolean(item?.trim()));
  if (!labels.length) return <SuppliedSteps scene={scene} color={color} frame={frame} />;
  return (
    <div style={{ display: 'flex', gap: 25, width: '100%' }}>
      {labels.map((text, index) => (
        <div key={`${index}-${text}`} style={{
          ...panel, flex: 1, padding: '35px 28px', minHeight: 180,
          fontSize: 42, fontWeight: 650, lineHeight: 1.15,
          opacity: enter(frame, index * 7, 18),
          borderTop: `5px solid ${index ? color : '#7d969f'}`,
        }}>{text}</div>
      ))}
    </div>
  );
};

const EditorialMotif: React.FC<GraphicProps> = ({ scene, color, frame }) => {
  const source = [scene.headline, scene.subline, ...(scene.bullets || [])]
    .filter(Boolean)
    .join(' ');
  const tokens = Array.from(new Set(
    source.split(/[^A-Za-z0-9'’-]+/).map((word) => word.trim())
      .filter((word) => word.length > 2 && !['the', 'and', 'aur', 'with', 'har', 'hai', 'ke', 'ki', 'ka', 'mein'].includes(word.toLowerCase())),
  )).slice(0, 5);
  const pulse = 0.5 + 0.5 * Math.sin(frame / 11);
  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 22 }}>
      {tokens.length > 0 ? tokens.map((token, index) => {
        const p = enter(frame, index * 5, 16);
        const float = Math.sin(frame / 16 + index) * 5;
        return (
          <div key={`${index}-${token}`} style={{
            alignSelf: index % 2 ? 'flex-end' : 'flex-start',
            maxWidth: '92%', padding: '18px 26px', borderRadius: 16,
            background: index === 0 && tokens.length > 1 ? color : '#18343c',
            color: index === 0 && tokens.length > 1 ? '#10252a' : ink,
            border: '1px solid rgba(255,255,255,0.18)',
            fontSize: 35, fontWeight: 650, lineHeight: 1.15,
            opacity: p, transform: `translateY(${(1 - p) * 26 + float}px) scaleX(${0.94 + p * 0.06})`,
            transformOrigin: index % 2 ? 'right center' : 'left center',
          }}>{token}</div>
        );
      }) : null}
      <div style={{ position: 'relative', height: 5, width: '100%', borderRadius: 5, background: 'rgba(255,255,255,0.16)', overflow: 'hidden' }}>
        <div style={{ position: 'absolute', inset: 0, width: `${28 + 24 * pulse}%`, borderRadius: 5, background: color, transform: `translateX(${(frame * 4.2) % 520}px)` }} />
      </div>
      <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
        {[0, 1, 2, 3, 4].map((dot) => (
          <div key={dot} style={{
            height: 10, flex: 1, borderRadius: 8,
            background: dot === Math.floor((frame / 9) % 5) ? color : 'rgba(255,255,255,0.22)',
            transform: `scaleY(${dot === Math.floor((frame / 9) % 5) ? 1.8 : 1})`,
          }} />
        ))}
      </div>
    </div>
  );
};

const Graphic: React.FC<GraphicProps> = ({ scene, color, frame }) => {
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
    return <div style={{ color, fontSize: 116, fontWeight: 750, letterSpacing: '-0.055em', opacity: enter(frame, 4, 18) }}>{scene.statValue}</div>;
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
}> = ({ scene, themeColor, character = false }) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const portrait = height > width;
  const seconds = frame / fps;
  const headline = String(scene.headline || '').trim();
  const subline = String(scene.subline || '').trim();
  const end = scene.type === 'cinema_outro' && !(scene.bullets?.length || scene.barValues?.length || scene.leftLabel || scene.rightLabel);
  const compare = scene.type === 'split_compare';
  const hasMedia = Boolean(scene.mediaFile && ['image', 'video'].includes(scene.mediaKind || ''));
  const size = portrait ? headline.length > 70 ? 69 : headline.length > 42 ? 82 : 98 : 74;
  const headlineIn = enter(frame, 0, 20);
  const diagramSettle = enter(frame, 0, Math.min(fps * 1.5, (scene.endSec - scene.startSec) * fps * 0.45));
  const diagramFloat = Math.sin(seconds * 1.2) * 7;
  const color = /^#[0-9a-f]{6}$/i.test(themeColor) ? themeColor : '#c3d8d7';
  const rgb = [
    parseInt(color.slice(1, 3), 16),
    parseInt(color.slice(3, 5), 16),
    parseInt(color.slice(5, 7), 16),
  ];
  const tint = (opacity: number) => `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, ${opacity})`;

  return (
    <AbsoluteFill style={{
      overflow: 'hidden', fontFamily: '"Inter", sans-serif', color: ink,
      background: hasMedia ? 'transparent'
        : end ? `linear-gradient(135deg, #fff7ec 0%, ${tint(0.2)} 52%, #e8e2ff 100%)`
        : compare ? 'linear-gradient(135deg, #2a1450 0%, #1b2559 52%, #0d3340 100%)'
        : 'linear-gradient(140deg, #25104f 0%, #132b60 56%, #0a3a4c 100%)',
    }}>
      {!hasMedia && (
        <>
          {/* Moving colour field keeps authored graphics alive even on a still beat. */}
          <div style={{
            position: 'absolute', width: '78%', height: '78%', left: '-22%', top: '-26%',
            borderRadius: '50%', filter: 'blur(62px)', opacity: end ? 0.34 : 0.62,
            background: `radial-gradient(circle, ${tint(end ? 0.7 : 0.95)} 0%, ${tint(0)} 68%)`,
            transform: `translate(${Math.sin(seconds * 0.8) * 60}px, ${Math.cos(seconds * 0.6) * 44}px)`,
          }} />
          <div style={{
            position: 'absolute', width: '72%', height: '72%', right: '-18%', bottom: '-24%',
            borderRadius: '50%', filter: 'blur(68px)', opacity: end ? 0.3 : 0.56,
            background: end
              ? 'radial-gradient(circle, rgba(255,170,80,0.85) 0%, rgba(255,170,80,0) 68%)'
              : 'radial-gradient(circle, rgba(124,92,255,0.95) 0%, rgba(124,92,255,0) 68%)',
            transform: `translate(${Math.cos(seconds * 0.55 + 1) * 54}px, ${Math.sin(seconds * 0.72) * 46}px)`,
          }} />
          <div style={{
            position: 'absolute', inset: 0, opacity: end ? 0.08 : 0.12,
            backgroundImage: end
              ? 'linear-gradient(rgba(20,44,51,0.4) 1px, transparent 1px), linear-gradient(90deg, rgba(20,44,51,0.4) 1px, transparent 1px)'
              : 'linear-gradient(rgba(255,255,255,0.35) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.35) 1px, transparent 1px)',
            backgroundSize: '46px 46px',
            backgroundPosition: `${(seconds * 9) % 46}px ${(seconds * 6) % 46}px`,
          }} />
          {Array.from({ length: 14 }, (_, mote) => {
            const top = (mote * 41 + 9 - seconds * (5 + (mote % 4) * 2) + 100) % 100;
            const left = (mote * 29 + 13 + Math.sin(seconds * 0.9 + mote) * 3 + 100) % 100;
            return (
              <div key={`mote-${mote}`} style={{
                position: 'absolute', left: `${left}%`, top: `${top}%`,
                width: 6 + (mote % 3) * 3, height: 6 + (mote % 3) * 3, borderRadius: '50%',
                background: mote % 3 === 0 ? '#22d3ee' : mote % 3 === 1 ? '#ffb84d' : color,
                opacity: (end ? 0.35 : 0.55) * (0.45 + 0.55 * (0.5 + 0.5 * Math.sin(seconds * 2.4 + mote))),
              }} />
            );
          })}
        </>
      )}
      {scene.mediaKind === 'image' && scene.mediaFile && (
        <>
          <Img src={staticFile(scene.mediaFile)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover' }} />
          <AbsoluteFill style={{ background: 'rgba(12,28,34,0.78)' }} />
        </>
      )}
      <div style={{
        position: 'absolute', left: portrait ? '8%' : '7%', right: portrait ? '8%' : '54%',
        top: portrait ? (end ? '18%' : '13%') : '20%',
        display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 27,
      }}>
        {scene.kicker && (
          <div style={{ ...labelStyle, color: end ? '#52676d' : color, opacity: enter(frame, 0, 10) }}>{scene.kicker}</div>
        )}
        <div style={{
          color: end ? '#142c33' : ink, fontWeight: 730, fontSize: size, lineHeight: 1.05,
          letterSpacing: '-0.045em', overflowWrap: 'anywhere', textWrap: 'balance',
          opacity: 0.15 + headlineIn * 0.85, transform: `translateY(${(1 - headlineIn) * -90}px)`,
        }}>{headline}</div>
        {subline && !/^forex spreads?$/i.test(subline) && (
          <div style={{ fontSize: portrait ? 32 : 28, lineHeight: 1.3, color: end ? '#49636b' : muted, opacity: enter(frame, 8, 12) }}>{subline}</div>
        )}
      </div>
      {!character && (
        <div style={{
          position: 'absolute', left: portrait ? '8%' : '51%', right: portrait ? '8%' : '7%',
          top: portrait ? (end ? '48%' : '45%') : '28%', bottom: portrait ? '20%' : '17%',
          display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start',
          transform: `translateY(${(1 - diagramSettle) * 38 + diagramFloat}px) scale(${0.96 + diagramSettle * 0.04 + Math.sin(seconds * 0.9) * 0.006})`,
          transformOrigin: '50% 50%',
        }}>
          <Graphic scene={scene} color={end ? '#345b65' : color} frame={frame} />
        </div>
      )}
    </AbsoluteFill>
  );
};
