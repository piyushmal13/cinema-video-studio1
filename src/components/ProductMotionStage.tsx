import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ArrowUpRight, BookOpen, Check, FileText, MousePointer2, PenLine } from 'lucide-react';
import type { ProductMotion, SceneItem } from '../types';

type Pose = { x: number; y: number; scale: number; yaw: number; pitch: number };
const poses: Record<ProductMotion['phase'], Pose> = {
  hook: { x: -12, y: 36, scale: 1.03, yaw: -8, pitch: 3 },
  fragment: { x: 24, y: -8, scale: 0.96, yaw: 7, pitch: 4 },
  action: { x: -10, y: -16, scale: 1.03, yaw: 0, pitch: 0 },
  reveal: { x: 0, y: 6, scale: 0.91, yaw: 0, pitch: 0 },
  detail: { x: 0, y: -12, scale: 1.03, yaw: 0, pitch: 0 },
  end: { x: 0, y: -26, scale: 0.84, yaw: -9, pitch: 8 },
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
const paper = '#f5f0e7';
const ink = '#242721';
const mono = '"JetBrains Mono", monospace';

const ease = (value: number, start: number, end: number): number => interpolate(
  value, [start, end], [0, 1],
  { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.22, 0.68, 0.25, 1) },
);

const blend = (start: number, end: number, progress: number) => start + (end - start) * progress;

export const ProductMotionStage: React.FC<{
  scene: SceneItem;
  motion: ProductMotion;
  previous?: ProductMotion;
  duration: number;
  themeColor: string;
  brand?: string;
}> = ({ scene, motion, previous, duration, themeColor, brand }) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const landscape = width > height;
  const { phase, items, focus } = motion;
  const opening = phase === 'hook';
  const fragmented = phase === 'fragment' || opening;
  const end = phase === 'end';
  const interaction = phase === 'action' || phase === 'detail';
  const branded = phase === 'reveal' || phase === 'detail' || end;
  const detail = phase === 'detail';
  const durationSec = duration / fps;
  const seconds = frame / fps;
  const stageEase = ease(seconds, 0, Math.min(0.5, durationSec * 0.25));
  const arrival = ease(seconds, 0, Math.min(0.24, durationSec * 0.2));
  const from = previous ? poses[previous.phase] : startPose;
  const inherited = previous ? drift[previous.phase] : drift.end;
  const to = poses[phase];
  const travel = drift[phase];
  const followThrough = ease(seconds, Math.min(0.5, durationSec * 0.25), Math.min(1.8, durationSec * 0.68));
  const camera = {
    x: blend(from.x + inherited.x, to.x, stageEase) + travel.x * followThrough,
    y: blend(from.y + inherited.y, to.y, stageEase) + travel.y * followThrough,
    scale: blend(from.scale + inherited.scale, to.scale, stageEase) + travel.scale * followThrough,
    yaw: blend(from.yaw + inherited.yaw, to.yaw, stageEase) + travel.yaw * followThrough,
    pitch: blend(from.pitch + inherited.pitch, to.pitch, stageEase) + travel.pitch * followThrough,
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
  const endTop = landscape ? 58 : 68;
  const panelTop = blend(previous?.phase === 'end' ? endTop : stageTop, end ? endTop : stageTop, stageEase);
  const headlineSize = (landscape ? 83 : 131) * (scene.headline.length > 48 ? 0.65 : scene.headline.length > 26 ? 0.82 : 1);
  const textOpacity = opening ? 1 : 0.48 + arrival * 0.52;
  const noteReveal = phase === 'action' ? ease(seconds, clickAt + 0.18, clickAt + 0.8) : noteProgress;
  const stepIcons = [FileText, PenLine, BookOpen];

  return (
    <AbsoluteFill style={{
      overflow: 'hidden', backgroundColor: '#191d1a', color: paper,
      backgroundImage: 'radial-gradient(ellipse at 45% 58%, #495147 0%, #292e29 41%, #1b1f1c 76%)',
      fontFamily: '"Inter", sans-serif',
    }}>
      <div style={{
        position: 'absolute', inset: '4%', opacity: 0.08,
        backgroundImage: 'repeating-linear-gradient(90deg, #f5f0e7 0px, #f5f0e7 1px, transparent 1px, transparent 86px)',
        maskImage: 'radial-gradient(ellipse, black, transparent 78%)',
      }} />
      <div style={{
        position: 'absolute', left: landscape ? '7%' : '9%', right: end || !landscape ? '9%' : '54%',
        top: end ? '33%' : landscape ? '28%' : '13%', zIndex: 3,
        opacity: textOpacity, transform: `translateY(${(1 - arrival) * (opening ? 0 : 20)}px)`,
      }}>
        {phase === 'reveal' && brand && (
          <div style={{ fontSize: landscape ? 27 : 34, fontWeight: 700, marginBottom: 16, color: themeColor }}>{brand}</div>
        )}
        <div style={{
          fontFamily: '"Noto Serif", Georgia, serif', fontSize: headlineSize, lineHeight: 0.99,
          fontWeight: 500, letterSpacing: '-0.055em', textWrap: 'balance', overflowWrap: 'anywhere',
        }}>{scene.headline}</div>
        {scene.subline && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 15, marginTop: end ? 42 : 26,
            maxWidth: landscape && !end ? 600 : 790, fontSize: landscape ? 27 : 35, lineHeight: 1.28,
            fontWeight: end ? 700 : 450, color: end ? themeColor : '#dbd8cd',
          }}>
            {scene.subline}
            {end && <ArrowUpRight size={landscape ? 29 : 39} strokeWidth={1.7} />}
          </div>
        )}
      </div>

      <div style={{
        position: 'absolute', width: stageWidth, height: panelHeight,
        left: landscape ? '70%' : '47%', top: `${panelTop}%`,
        opacity: end ? blend(0.65, 0.16, stageEase) : 1,
        transform: `translate(-50%, -50%) translate(${camera.x}px, ${camera.y}px) perspective(1650px) rotateX(${camera.pitch}deg) rotateY(${camera.yaw}deg) scale(${camera.scale})`,
        transformStyle: 'preserve-3d',
      }}>
        <div style={{
          position: 'absolute', inset: 0, backgroundColor: paper, color: ink,
          borderRadius: 25, border: '1px solid #fff9', boxShadow: '0 36px 96px #11150bc4',
        }}>
          <div style={{
            height: headerHeight, boxSizing: 'border-box', display: 'flex', justifyContent: 'space-between',
            alignItems: 'center', borderBottom: '1px solid #b6b4a4', padding: '0 36px',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 17, minWidth: 0 }}>
              <FileText size={30} strokeWidth={1.6} style={{ flexShrink: 0 }} />
              <div style={{ fontWeight: 730, fontSize: 32, letterSpacing: '-0.035em', lineHeight: 1.08 }}>
                {(branded && brand) || items[activeFocus]}
              </div>
            </div>
            <div style={{ display: 'flex', gap: 7, paddingLeft: 18 }}>
              {items.map((item, index) => (
                <div key={`header-${index}-${item}`} style={{
                  width: 20, height: 5, borderRadius: 3,
                  background: index <= activeFocus ? '#617153' : '#d4d3c7',
                }} />
              ))}
            </div>
          </div>
          <div style={{
            position: 'absolute', bottom: 0, height: noteArea, display: 'flex', flexDirection: 'column',
            justifyContent: 'center', gap: 13, left: 36, right: 36, color: '#4d5148',
          }}>
            <div style={{ fontFamily: mono, fontSize: 19 }}>
              {noteProgress > 0 && motion.exampleNote ? 'ILLUSTRATION · EXAMPLE NOTE' : 'PRODUCT ILLUSTRATION'}
            </div>
            {motion.exampleNote && (
              <div style={{
                position: 'relative', minHeight: 86, borderLeft: '3px solid #778965',
                padding: '7px 0 7px 19px', color: ink, fontSize: 30, lineHeight: 1.22,
                fontWeight: 520, opacity: noteProgress,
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
          const material = isFocused && (interaction || phase === 'reveal') ? '#e0e8d6' : '#f5f0e7';
          return (
            <div key={`${index}-${item}`} style={{
              position: 'absolute', top: headerHeight + rowHeight * index, left: 18, right: 18, height: rowHeight,
              borderBottom: '1px solid #c8c5b7', borderRadius: (1 - align) * 17,
              boxSizing: 'border-box', padding: '0 18px', display: 'flex', justifyContent: 'space-between',
              alignItems: 'center', backgroundColor: material, color: ink,
              boxShadow: `0 ${(1 - align) * 11}px ${(1 - align) * 25}px rgba(23,28,19,${(1 - align) * 0.48})`,
              opacity: opening && index > 0 ? stagger : 1,
              transform: `translate3d(${offset}px, ${(1 - align) * (index * 13 - 13) + (opening ? (1 - stagger) * 16 : 0)}px, ${(1 - align) * (80 - index * 13)}px) rotate(${(1 - align) * (index % 2 ? -4 : 3)}deg)`,
            }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: 21, paddingRight: 24 }}>
                <span style={{
                  display: 'grid', placeItems: 'center', flexShrink: 0, width: 49, height: 49,
                  borderRadius: 12, backgroundColor: isFocused ? '#c5d3b7' : '#e9e6db',
                  color: isFocused ? '#344b2b' : '#686c60',
                }}><StepIcon size={25} strokeWidth={1.7} /></span>
                <span style={{ fontSize: 33, fontWeight: 650, lineHeight: 1.12 }}>{item}</span>
              </span>
              <span style={{
                flexShrink: 0, display: 'grid', placeItems: 'center', width: 42, height: 42,
                border: '1px solid #8b9682', borderRadius: detail && isFocused ? 6 : 24,
                color: '#35422d', background: result > 0.5 ? '#c9d7b8' : undefined,
              }}>{result > 0.5 || phase === 'reveal' ? <Check size={24} strokeWidth={1.8} /> : <ArrowUpRight size={23} strokeWidth={1.5} />}</span>
            </div>
          );
        })}
        {interaction && (
          <>
            <div style={{
              position: 'absolute', left: stageWidth - 57, top: focusY, width: 50, height: 50,
              borderRadius: '50%', border: '2px solid #344e32', opacity: committed * (1 - ring),
              transform: `translate3d(-50%, -50%, 110px) scale(${0.64 + ring * 1.3})`,
            }} />
            <div style={{
              position: 'absolute', left: blend(stageWidth + 32, stageWidth - 57, cursor),
              top: blend(focusY + 108, focusY, cursor), opacity: cursorFade, transform: 'translateZ(115px)',
            }}><MousePointer2 size={44} fill="#273629" color="#f5f0e7" strokeWidth={1.6} /></div>
          </>
        )}
      </div>

      {end && brand && (
        <div style={{
          position: 'absolute', left: landscape ? '7%' : '9%', top: '21%', color: paper,
          fontSize: landscape ? 33 : 43, fontWeight: 730, letterSpacing: '-0.035em',
          opacity: arrival,
        }}>{brand}</div>
      )}
    </AbsoluteFill>
  );
};
