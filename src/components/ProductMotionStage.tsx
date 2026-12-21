import { PrecisionStage } from './PrecisionStage';
import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ArrowUpRight, BookOpen, Check, FileText, MousePointer2, PenLine } from 'lucide-react';
import type { MotionTrack, ProductMotion, SceneItem } from '../types';

type Pose = { x: number; y: number; scale: number; yaw: number; pitch: number };
const poses: Record<ProductMotion['phase'], Pose> = {
  hook: { x: -12, y: 36, scale: 1.03, yaw: -8, pitch: 3 },
  fragment: { x: 24, y: -8, scale: 0.96, yaw: 7, pitch: 4 },
  action: { x: -10, y: -16, scale: 1.03, yaw: 0, pitch: 0 },
  reveal: { x: 0, y: 6, scale: 0.91, yaw: 0, pitch: 0 },
  detail: { x: 0, y: -12, scale: 1.03, yaw: 0, pitch: 0 },
  end: { x: 0, y: 26, scale: 0.84, yaw: -9, pitch: 8 },
};
const startPose = { x: -32, y: 92, scale: 1.09, yaw: -15, pitch: 7 };
const drift: Record<ProductMotion['phase'], Pose> = {
  hook: { x: 14, y: -8, scale: 0.015, yaw: 2, pitch: 0 },
  fragment: { x: -12, y: 8, scale: 0.02, yaw: -3, pitch: -1 },
  action: { x: 0, y: -20, scale: 0.05, yaw: 0, pitch: 0 },
  reveal: { x: 0, y: 18, scale: -0.03, yaw: 0, pitch: 0 },
  detail: { x: 0, y: -24, scale: 0.05, yaw: 0, pitch: 0 },
  end: { x: 0, y: 0, scale: 0, yaw: 0, pitch: 0 },
};
const paper = '#fffaf2';
const ink = '#1b1630';
const mono = '"JetBrains Mono", monospace';
const VIOLET = '#7c5cff';
const CYAN = '#22d3ee';
const AMBER = '#ffb84d';

const ease = (value: number, start: number, end: number): number => interpolate(
  value, [start, end], [0, 1],
  { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.22, 0.68, 0.25, 1) },
);

const blend = (start: number, end: number, progress: number) => start + (end - start) * progress;

const hexToRgb = (value: string): [number, number, number] => {
  const clean = /^#[0-9a-f]{6}$/i.test(value) ? value : '#ff7a59';
  return [
    parseInt(clean.slice(1, 3), 16),
    parseInt(clean.slice(3, 5), 16),
    parseInt(clean.slice(5, 7), 16),
  ];
};

const alpha = (value: string, opacity: number): string => {
  const [r, g, b] = hexToRgb(value);
  return `rgba(${r}, ${g}, ${b}, ${Math.max(0, Math.min(1, opacity))})`;
};

// Deterministic constellation of colour motes: same production, same sky.
const MOTES = Array.from({ length: 16 }, (_, index) => ({
  x: (index * 37 + 11) % 100,
  y: (index * 53 + 7) % 100,
  size: 4 + ((index * 13) % 9),
  speed: 0.35 + ((index * 7) % 10) / 14,
  phase: (index * 29) % 100,
  colour: [VIOLET, CYAN, AMBER, '#ff5a8a'][index % 4],
}));

export const ProductMotionStage: React.FC<{
  scene: SceneItem;
  motion: ProductMotion;
  previous?: ProductMotion;
  duration: number;
  themeColor: string;
  brand?: string;
  motionTrack?: MotionTrack;
  shadowIntensity?: number;
}> = ({ scene, motion, previous, duration, themeColor, brand, motionTrack, shadowIntensity }) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const landscape = width > height;
  if (motion.look) return <PrecisionStage {...{motion, duration, brand, themeColor}} headline={scene.headline} />;
  const { phase, items, focus } = motion;
  const opening = phase === 'hook';
  const fragmented = phase === 'fragment' || opening;
  const end = phase === 'end';
  const interaction = phase === 'action' || phase === 'detail';
  const branded = phase === 'reveal' || phase === 'detail' || end;
  const detail = phase === 'detail';
  const durationSec = Math.max(0.4, duration / fps);
  const seconds = frame / fps;
  const accent = /^#[0-9a-f]{6}$/i.test(themeColor) ? themeColor : '#ff7a59';
  const stageEase = ease(seconds, 0, Math.min(0.5, durationSec * 0.25));
  const arrival = ease(seconds, 0, Math.min(0.24, durationSec * 0.2));
  const from = previous ? poses[previous.phase] : startPose;
  const inherited = previous ? drift[previous.phase] : drift.end;
  const to = poses[phase];
  const travel = drift[phase];
  // The camera now drifts for the whole shot, not only its first two seconds.
  // A short movement that stopped halfway left the end of each beat frozen.
  const followThrough = ease(seconds, Math.min(0.3, durationSec * 0.14), durationSec * 1.03);
  const swayX = Math.sin(seconds * 1.25) * 8;
  const swayY = Math.cos(seconds * 1.05) * 7;
  // Motion track from the final-cut desk: the crop travels from the start
  // focus point to the end focus point while easing in a slow push-in.
  const track = motionTrack;
  const trackX = track
    ? interpolate(followThrough, [0, 1], [
      (0.5 - (track.start?.x ?? 0.5)) * width * 0.28,
      (0.5 - (track.end?.x ?? 0.5)) * width * 0.28,
    ])
    : 0;
  const trackY = track
    ? interpolate(followThrough, [0, 1], [
      (0.5 - (track.start?.y ?? 0.5)) * height * 0.16,
      (0.5 - (track.end?.y ?? 0.5)) * height * 0.16,
    ])
    : 0;
  const trackZoom = track
    ? interpolate(followThrough, [0, 1], [track.zoomStart ?? 1.03, track.zoomEnd ?? 1.12])
    : 1;
  const shadowStrength = Math.max(0, Math.min(1, Number(shadowIntensity ?? 0.45) || 0.45));
  const camera = {
    x: blend(from.x + inherited.x, to.x, stageEase) + travel.x * followThrough + swayX + trackX,
    y: blend(from.y + inherited.y, to.y, stageEase) + travel.y * followThrough + swayY + trackY,
    scale: (blend(from.scale + inherited.scale, to.scale, stageEase) + travel.scale * followThrough
      + Math.sin(seconds * 1.6) * 0.012) * (1 + (trackZoom - 1) * 0.72),
    yaw: blend(from.yaw + inherited.yaw, to.yaw, stageEase) + travel.yaw * followThrough
      + Math.sin(seconds * 0.9) * 0.8,
    pitch: blend(from.pitch + inherited.pitch, to.pitch, stageEase) + travel.pitch * followThrough
      + Math.cos(seconds * 0.8) * 0.6,
  };
  const align = blend(previous?.phase === 'fragment' || previous?.phase === 'hook' || opening ? 0 : 1,
    fragmented ? 0 : 1, stageEase);
  const clickAt = Math.min(1.15, durationSec * 0.44);
  const cursor = interaction ? ease(seconds, 0.14, clickAt) : 0;
  const committed = interaction ? ease(seconds, clickAt, clickAt + 0.23) : Number(phase === 'reveal');
  const cursorFade = interaction ? ease(seconds, 0, 0.22) * (1 - ease(seconds, clickAt + 0.16, clickAt + 0.6)) : 0;
  const ring = interaction ? ease(seconds, clickAt, clickAt + 0.42) : 0;
  const stageWidth = landscape ? 700 : 780;
  const rowHeight = landscape ? 93 : 108;
  const headerHeight = 114;
  const activeFocus = Math.max(0, Math.min(items.length - 1, focus));
  const focusY = headerHeight + rowHeight * (activeFocus + 0.5);
  const noteArea = motion.exampleNote ? 214 : 78;
  const panelHeight = headerHeight + rowHeight * items.length + noteArea;
  const noteProgress = phase === 'action' ? committed
    : phase === 'reveal' || phase === 'detail' ? 1 : 0;
  const stageTop = landscape ? 49 : 58;
  const endTop = landscape ? 62 : 74;
  const panelTop = blend(previous?.phase === 'end' ? endTop : stageTop, end ? endTop : stageTop, stageEase);
  const headlineSize = (landscape ? 83 : 131) * (scene.headline.length > 48 ? 0.65 : scene.headline.length > 26 ? 0.82 : 1);
  const textOpacity = opening ? 1 : 0.48 + arrival * 0.52;
  const noteReveal = phase === 'action' ? ease(seconds, clickAt + 0.18, clickAt + 0.8) : noteProgress;
  const stepIcons = [FileText, PenLine, BookOpen];
  const progress = Math.max(0, Math.min(1, seconds / durationSec));
  const pulse = 0.5 + 0.5 * Math.sin(seconds * 3.1);

  return (
    <AbsoluteFill style={{
      overflow: 'hidden', backgroundColor: '#0b0820', color: paper,
      backgroundImage: 'linear-gradient(140deg, #140a34 0%, #2a0f4a 38%, #111a46 70%, #08132e 100%)',
      fontFamily: '"Inter", sans-serif',
    }}>
      {/* Animated colour field: three drifting aurora blobs give every frame new light. */}
      <div style={{
        position: 'absolute', width: '76%', height: '76%', left: '-18%', top: '-24%',
        borderRadius: '50%', filter: 'blur(70px)', opacity: 0.72,
        background: `radial-gradient(circle, ${alpha(accent, 0.95)} 0%, ${alpha(accent, 0)} 68%)`,
        transform: `translate(${Math.sin(seconds * 0.7) * 70}px, ${Math.cos(seconds * 0.55) * 50}px) scale(${1 + Math.sin(seconds * 0.9) * 0.08})`,
      }} />
      <div style={{
        position: 'absolute', width: '72%', height: '72%', right: '-16%', top: '8%',
        borderRadius: '50%', filter: 'blur(76px)', opacity: 0.68,
        background: `radial-gradient(circle, ${alpha(VIOLET, 0.95)} 0%, ${alpha(VIOLET, 0)} 68%)`,
        transform: `translate(${Math.cos(seconds * 0.62) * 64}px, ${Math.sin(seconds * 0.48) * 54}px)`,
      }} />
      <div style={{
        position: 'absolute', width: '70%', height: '64%', left: '18%', bottom: '-28%',
        borderRadius: '50%', filter: 'blur(72px)', opacity: 0.62,
        background: `radial-gradient(circle, ${alpha(CYAN, 0.9)} 0%, ${alpha(CYAN, 0)} 68%)`,
        transform: `translate(${Math.sin(seconds * 0.52 + 1.7) * 60}px, ${Math.cos(seconds * 0.66 + 1.1) * 40}px)`,
      }} />
      {/* Rotating colour halo behind the interface panel. */}
      <div style={{
        position: 'absolute', width: stageWidth * 1.5, height: stageWidth * 1.5,
        left: landscape ? '70%' : '47%', top: `${panelTop}%`,
        transform: `translate(-50%, -50%) rotate(${seconds * 16}deg)`,
        borderRadius: '50%', filter: 'blur(46px)', opacity: end ? 0.16 : 0.4,
        background: `conic-gradient(from 0deg, ${accent}, ${VIOLET}, ${CYAN}, ${AMBER}, ${accent})`,
      }} />
      {/* Slow diagonal spotlight sweep. */}
      <div style={{
        position: 'absolute', inset: '-30%',
        background: `linear-gradient(115deg, transparent 38%, ${alpha('#ffffff', 0.09)} 50%, transparent 62%)`,
        transform: `translateX(${((seconds * 12) % 120) - 60}%)`,
      }} />
      {/* Floating colour motes. */}
      {MOTES.map((mote, index) => {
        const y = (mote.y - seconds * mote.speed * 9 + 100) % 100;
        const x = mote.x + Math.sin(seconds * 0.8 + mote.phase) * 3;
        return (
          <div key={`mote-${index}`} style={{
            position: 'absolute', left: `${x}%`, top: `${y}%`, width: mote.size, height: mote.size,
            borderRadius: '50%', backgroundColor: mote.colour,
            opacity: 0.28 + 0.34 * (0.5 + 0.5 * Math.sin(seconds * 2.2 + index)),
            boxShadow: `0 0 ${mote.size * 2.4}px ${mote.colour}`,
          }} />
        );
      })}
      <div style={{
        position: 'absolute', inset: '4%', opacity: 0.11,
        backgroundImage: `repeating-linear-gradient(90deg, ${paper} 0px, ${paper} 1px, transparent 1px, transparent 86px)`,
        maskImage: 'radial-gradient(ellipse, black, transparent 78%)',
        backgroundPositionX: `${(seconds * 14) % 86}px`,
      }} />

      {/* Dark top scrim so the headline keeps contrast over the bright glow. */}
      <div style={{
        position: 'absolute', left: 0, right: 0, top: 0, height: end ? '58%' : '44%',
        background: 'linear-gradient(180deg, rgba(5,3,18,0.64) 0%, rgba(5,3,18,0.34) 52%, transparent 100%)',
        zIndex: 2, pointerEvents: 'none',
      }} />
      <div style={{
        position: 'absolute', left: landscape ? '7%' : '9%', right: end || !landscape ? '9%' : '54%',
        top: end ? '33%' : landscape ? '28%' : '13%', zIndex: 3,
        opacity: textOpacity, transform: `translateY(${(1 - arrival) * (opening ? 0 : 20)}px)`,
      }}>
        {phase === 'reveal' && brand && (
          <div style={{
            fontSize: landscape ? 27 : 34, fontWeight: 800, marginBottom: 16,
            color: accent, letterSpacing: '-0.02em',
            textShadow: `0 0 28px ${alpha(accent, 0.5)}`,
          }}>{brand}</div>
        )}
        <div style={{
          fontFamily: '"Noto Serif", Georgia, serif', fontSize: headlineSize, lineHeight: 0.99,
          fontWeight: 500, letterSpacing: '-0.055em', textWrap: 'balance', overflowWrap: 'anywhere',
          color: '#fff7ee', textShadow: `0 2px 8px ${alpha('#05020f', 0.85)}, 0 14px 42px ${alpha('#05020f', 0.72)}, 0 0 90px ${alpha('#05020f', 0.45)}`,
        }}>{scene.headline}</div>
        {scene.subline && (
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: 15, marginTop: end ? 42 : 26,
            maxWidth: landscape && !end ? 600 : 790, fontSize: landscape ? 27 : 35, lineHeight: 1.28,
            fontWeight: end ? 800 : 500, color: end ? '#0e0a20' : '#f4ecff',
            background: end ? accent : undefined,
            padding: end ? '12px 24px' : 0, borderRadius: end ? 999 : 0,
            boxShadow: end ? `0 18px 44px ${alpha(accent, 0.42)}` : undefined,
            textShadow: end ? undefined : `0 2px 12px ${alpha('#05020f', 0.85)}`,
          }}>
            {scene.subline}
            {end && <ArrowUpRight size={landscape ? 29 : 39} strokeWidth={1.9} />}
          </div>
        )}
      </div>

      {/* Soft feathered contact shadow under the panel; depth scales with the desk's shadow direction. */}
      <div style={{
        position: 'absolute', left: landscape ? '70%' : '47%', top: `${panelTop + (end ? 14.4 : 15.8)}%`,
        width: stageWidth * 0.9, height: 150, transform: 'translate(-50%, -50%)',
        background: `radial-gradient(ellipse at 50% 50%, ${alpha('#03010a', 0.6 + shadowStrength * 0.32)} 0%, ${alpha('#03010a', 0.28)} 44%, transparent 74%)`,
        filter: 'blur(20px)', zIndex: 2, opacity: end ? 0.45 : 1, pointerEvents: 'none',
      }} />
      <div style={{
        position: 'absolute', width: stageWidth, height: panelHeight,
        left: landscape ? '70%' : '47%', top: `${panelTop}%`,
        opacity: end ? blend(0.72, 0.34, stageEase) : 1,
        transform: `translate(-50%, -50%) translate(${camera.x}px, ${camera.y}px) perspective(1650px) rotateX(${camera.pitch}deg) rotateY(${camera.yaw}deg) scale(${camera.scale})`,
        transformStyle: 'preserve-3d', zIndex: 4,
      }}>
        <div style={{
          position: 'absolute', inset: 0, backgroundColor: paper, color: ink,
          borderRadius: 25, border: `1px solid ${alpha('#ffffff', 0.9)}`,
          boxShadow: `0 ${30 + shadowStrength * 20}px ${84 + shadowStrength * 70}px ${alpha('#05020f', 0.6 + shadowStrength * 0.26)}, 0 8px 22px ${alpha('#05020f', 0.42)}, 0 0 0 1px ${alpha(accent, 0.22)}, 0 0 70px ${alpha(accent, 0.22)}`,
          overflow: 'hidden',
        }}>
          {/* Live progress rail on the panel edge. */}
          <div style={{
            position: 'absolute', top: 0, left: 0, height: 5, borderRadius: '25px 25px 0 0',
            width: `${progress * 100}%`,
            background: `linear-gradient(90deg, ${accent}, ${VIOLET}, ${CYAN})`,
          }} />
          <div style={{
            height: headerHeight, boxSizing: 'border-box', display: 'flex', justifyContent: 'space-between',
            alignItems: 'center', borderBottom: '1px solid #d9d2e4', padding: '0 36px',
            background: `linear-gradient(90deg, ${alpha(accent, 0.14)}, rgba(255,250,242,0) 56%)`,
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 17, minWidth: 0 }}>
              <FileText size={30} strokeWidth={1.8} style={{ flexShrink: 0, color: accent }} />
              <div style={{ fontWeight: 760, fontSize: 32, letterSpacing: '-0.035em', lineHeight: 1.08 }}>
                {brand || items[activeFocus]}
              </div>
            </div>
            <div style={{ display: 'flex', gap: 7, paddingLeft: 18 }}>
              {items.map((item, index) => (
                <div key={`header-${index}-${item}`} style={{
                  width: index === activeFocus ? 34 : 20, height: 5, borderRadius: 3,
                  background: index <= activeFocus ? accent : '#dcd5e6',
                  boxShadow: index === activeFocus ? `0 0 12px ${alpha(accent, 0.7)}` : undefined,
                }} />
              ))}
            </div>
          </div>
          <div style={{
            position: 'absolute', bottom: 0, height: noteArea, display: 'flex', flexDirection: 'column',
            justifyContent: 'center', gap: 13, left: 0, right: 0, padding: '0 36px', zIndex: 5,
            background: `linear-gradient(180deg, ${alpha(paper, 0)} 0%, ${paper} 26%, ${paper} 100%)`,
            color: '#4d4564',
          }}>
            <div style={{ fontFamily: mono, fontSize: 19, color: '#2b2140', fontWeight: 700, letterSpacing: '0.04em' }}>
              {motion.exampleNote && noteProgress > 0 ? 'ILLUSTRATION · EXAMPLE NOTE' : 'WORKFLOW · ILLUSTRATION'}
            </div>
            {motion.exampleNote && (
              <div style={{
                position: 'relative', minHeight: 86, borderLeft: `3px solid ${accent}`,
                padding: '7px 0 7px 19px', color: ink, fontSize: 30, lineHeight: 1.22,
                fontWeight: 540, opacity: noteProgress,
                clipPath: `inset(0 ${(1 - noteReveal) * 100}% 0 0)`,
              }}>{motion.exampleNote}</div>
            )}
          </div>
        </div>

        {items.map((item, index) => {
          const isFocused = index === activeFocus;
          const StepIcon = stepIcons[Math.min(index, stepIcons.length - 1)];
          const result = interaction && isFocused ? committed : 0;
          const stagger = ease(seconds, index * 0.055, index * 0.055 + 0.22);
          const offset = (1 - align) * (index % 2 === 0 ? -24 - index * 12 : 42 + index * 12);
          const material = isFocused && (interaction || phase === 'reveal')
            ? `linear-gradient(90deg, ${alpha(accent, 0.3)}, ${alpha(VIOLET, 0.14)} 60%, ${paper})`
            : paper;
          const lift = isFocused ? 1 : 0;
          return (
            <div key={`${index}-${item}`} style={{
              position: 'absolute', top: headerHeight + rowHeight * index, left: 18, right: 18, height: rowHeight,
              borderBottom: '1px solid #d6cfe2', borderRadius: 17,
              boxSizing: 'border-box', padding: '0 18px', display: 'flex', justifyContent: 'space-between',
              alignItems: 'center', background: material, color: ink,
              boxShadow: lift
                ? `0 12px 30px ${alpha(accent, 0.24)}, inset 3px 0 0 ${accent}`
                : `0 ${(1 - align) * 11}px ${(1 - align) * 25}px ${alpha('#0d0820', (1 - align) * 0.5)}`,
              opacity: opening && index > 0 ? stagger : 1,
              transform: `translate3d(${offset}px, ${(1 - align) * (index * 13 - 13) + (opening ? (1 - stagger) * 16 : 0)}px, ${(1 - align) * (80 - index * 13)}px) rotate(${(1 - align) * (index % 2 ? -4 : 3)}deg) scale(${1 + (isFocused && interaction ? 0.012 * pulse : 0)})`,
            }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: 21, paddingRight: 24 }}>
                <span style={{
                  display: 'grid', placeItems: 'center', flexShrink: 0, width: 49, height: 49,
                  borderRadius: 12,
                  backgroundColor: isFocused ? accent : '#ece6f4',
                  color: isFocused ? '#14102a' : '#5b5273',
                  boxShadow: isFocused ? `0 8px 20px ${alpha(accent, 0.42)}` : undefined,
                }}><StepIcon size={25} strokeWidth={1.8} /></span>
                <span style={{ fontSize: 33, fontWeight: 660, lineHeight: 1.12 }}>{item}</span>
              </span>
              <span style={{
                flexShrink: 0, display: 'grid', placeItems: 'center', width: 42, height: 42,
                border: `1px solid ${alpha(VIOLET, 0.5)}`, borderRadius: detail && isFocused ? 6 : 24,
                color: '#2a2148', background: result > 0.5 ? accent : undefined,
              }}>{result > 0.5 || phase === 'reveal' ? <Check size={24} strokeWidth={2} /> : <ArrowUpRight size={23} strokeWidth={1.6} />}</span>
            </div>
          );
        })}
        {interaction && (
          <>
            <div style={{
              position: 'absolute', left: stageWidth - 57, top: focusY, width: 50, height: 50,
              borderRadius: '50%', border: `2px solid ${accent}`, opacity: committed * (1 - ring),
              transform: `translate3d(-50%, -50%, 110px) scale(${0.64 + ring * 1.3})`,
            }} />
            <div style={{
              position: 'absolute', left: blend(stageWidth + 32, stageWidth - 57, cursor),
              top: blend(focusY + 108, focusY, cursor), opacity: cursorFade, transform: 'translateZ(115px)',
            }}><MousePointer2 size={44} fill="#2a2148" color="#fff7ee" strokeWidth={1.6} /></div>
          </>
        )}
      </div>

      {end && brand && (
        <div style={{
          position: 'absolute', left: landscape ? '7%' : '9%', top: '21%', color: paper,
          fontSize: landscape ? 33 : 43, fontWeight: 800, letterSpacing: '-0.035em',
          opacity: arrival, textShadow: `0 0 34px ${alpha(accent, 0.55)}`,
        }}>{brand}</div>
      )}
    </AbsoluteFill>
  );
};
