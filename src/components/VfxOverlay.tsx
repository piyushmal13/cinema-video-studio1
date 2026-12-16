import React from 'react';
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { SceneItem } from '../types';

type Props = {
  scene: SceneItem;
  themeColor: string;
  isLandscape?: boolean;
};

const clamp01 = (value: number) => Math.max(0, Math.min(1, value));

const hash = (text: string): number => {
  let value = 2166136261;
  for (let index = 0; index < text.length; index += 1) {
    value ^= text.charCodeAt(index);
    value = Math.imul(value, 16777619);
  }
  return Math.abs(value);
};

/**
 * Playbook VFX layer. Every cue is deterministic from frame time and the
 * scene's authored playbook metadata, so renders are reproducible and cheap.
 */
export const VfxOverlay: React.FC<Props> = ({ scene, themeColor, isLandscape = false }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const cue = String(scene.vfxCue || '').toLowerCase();
  const seconds = frame / fps;
  const seed = hash(`${scene.headline || scene.beatLabel || cue}:${scene.storyRole || ''}`);
  const accent = scene.accentColor || themeColor || '#22D3EE';
  const mod = (value: number, size: number) => ((value % size) + size) % size;
  const flash = (startFrame: number, hold = 5, peak = 0.42) => {
    if (frame < startFrame) return 0;
    const t = frame - startFrame;
    return t < hold ? peak : Math.max(0, peak * (1 - (t - hold) / 12));
  };

  const common: React.CSSProperties = { pointerEvents: 'none', zIndex: 24 };
  const overlays: React.ReactNode[] = [];

  // A very short light flash on strong cues gives the cut a crisp impact.
  if (cue === 'impact_flash') {
    const alpha = flash(0, 4, 0.42);
    overlays.push(
      <AbsoluteFill key="flash" style={{ background: `radial-gradient(circle at 50% 46%, #ffffff 0%, ${accent}88 34%, transparent 72%)`, opacity: alpha }} />,
    );
  }

  if (cue === 'light_sweep') {
    const cycle = mod(frame, Math.round(fps * 2.6));
    const x = interpolate(cycle, [0, fps * 2.6], [-60, 160], { extrapolateRight: 'clamp' });
    overlays.push(
      <div key="sweep" style={{
        position: 'absolute', inset: '-30%',
        transform: `translateX(${x}%) rotate(18deg)`,
        width: '42%', height: '160%',
        background: `linear-gradient(90deg, transparent, #ffffff30 38%, ${accent}50 50%, #ffffff30 62%, transparent)`,
        filter: 'blur(10px)', opacity: 0.72,
      }} />,
    );
  }

  if (cue === 'lens_flare') {
    const pulse = 0.6 + 0.25 * Math.sin(seconds * 2.4 + (seed % 7));
    overlays.push(
      <React.Fragment key="flare">
        <div style={{
          position: 'absolute', left: '66%', top: '18%', width: '48%', height: '48%',
          transform: 'translate(-50%, -50%)',
          background: `radial-gradient(circle, #fff 0%, ${accent}aa 12%, ${accent}30 34%, transparent 68%)`,
          opacity: pulse, mixBlendMode: 'screen',
        }} />
        <div style={{
          position: 'absolute', left: '48%', top: '21%', width: '56%', height: 3,
          transform: 'rotate(-8deg)',
          background: `linear-gradient(90deg, transparent, #fff9, ${accent}, #fff9, transparent)`,
          opacity: pulse * 0.8, filter: 'blur(1px)',
        }} />
      </React.Fragment>,
    );
  }

  if (cue === 'speed_lines') {
    const burst = flash(0, 6, 0.55) + flash(Math.round(fps * 1.1), 4, 0.3);
    const lines = Array.from({ length: 16 }).map((_, index) => {
      const angle = (index / 16) * 360 + (seed % 20);
      const offset = mod(frame * (14 + (index % 5) * 4), width * 0.55);
      return (
        <div key={index} style={{
          position: 'absolute', left: '50%', top: '50%', width: '46%', height: 2,
          transformOrigin: '0 50%',
          transform: `rotate(${angle}deg) translateX(${22 + offset}%)`,
          background: `linear-gradient(90deg, transparent, ${index % 2 ? '#ffffffcc' : accent})`,
          opacity: 0.15 + burst,
        }} />
      );
    });
    overlays.push(<AbsoluteFill key="speed" style={{ overflow: 'hidden' }}>{lines}</AbsoluteFill>);
  }

  if (cue === 'news_ticker') {
    const slide = interpolate(frame, [0, fps * 0.45], [0, 1], { extrapolateRight: 'clamp' });
    const tickerText = `${scene.beatLabel || 'NEWS'}  •  ${scene.headline || 'VERIFIED UPDATE'}  •  SOURCE & TIMESTAMP ON SCREEN  •  ${scene.kicker || 'LIVE DESK'}  •  `;
    overlays.push(
      <React.Fragment key="ticker">
        <div style={{
          position: 'absolute', left: 0, right: 0,
          top: isLandscape ? '7%' : '6.2%', height: 3,
          background: accent, opacity: 0.9 * slide,
        }} />
        <div style={{
          position: 'absolute', left: 0, right: 0, top: isLandscape ? '8.4%' : '7.4%',
          height: 24, overflow: 'hidden',
          background: 'rgba(5,10,20,0.62)',
          borderTop: `1px solid ${accent}66`, borderBottom: `1px solid ${accent}33`,
          transform: `translateY(${(1 - slide) * -16}px)`, opacity: slide,
        }}>
          <div style={{
            whiteSpace: 'nowrap',
            font: '700 11px "JetBrains Mono", monospace',
            letterSpacing: '0.14em', lineHeight: '24px', color: '#E2E8F0',
            transform: `translateX(${-mod(frame * 2.2, width)}px)`,
          }}>{tickerText.repeat(4)}</div>
        </div>
      </React.Fragment>,
    );
  }

  if (cue === 'data_focus' || cue === 'ui_highlight') {
    const pulse = 0.55 + 0.35 * Math.sin(seconds * 4.2);
    const bracket: React.CSSProperties = {
      position: 'absolute', width: 46, height: 46,
      borderTop: `2px solid ${accent}`, borderLeft: `2px solid ${accent}`,
      opacity: pulse,
    };
    overlays.push(
      <React.Fragment key="focus">
        <div style={{ ...bracket, left: '8%', top: isLandscape ? '22%' : '24%' }} />
        <div style={{ ...bracket, right: '8%', bottom: isLandscape ? '24%' : '28%', transform: 'rotate(180deg)' }} />
        <div style={{
          position: 'absolute', left: '10%', right: '10%',
          top: `${mod(frame * 0.35, height * 0.55) + height * 0.2}px`, height: 1,
          background: `linear-gradient(90deg, transparent, ${accent}aa, transparent)`,
          opacity: 0.35,
        }} />
      </React.Fragment>,
    );
  }

  if (cue === 'diagram_build') {
    const progress = clamp01(frame / (fps * 1.3));
    overlays.push(
      <svg key="diagram" viewBox="0 0 400 700" preserveAspectRatio="none" style={{
        position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.75,
      }}>
        <g stroke={accent} strokeWidth="2" fill="none">
          <path d="M80 500 L200 380 L320 470" strokeDasharray="460" strokeDashoffset={460 * (1 - progress)} />
          <path d="M200 380 L200 230" strokeDasharray="180" strokeDashoffset={180 * (1 - clamp01(progress * 1.3 - 0.25))} />
        </g>
        {[
          { x: 80, y: 500, show: 0.05 },
          { x: 200, y: 380, show: 0.25 },
          { x: 320, y: 470, show: 0.45 },
          { x: 200, y: 230, show: 0.7 },
        ].map((node, index) => (
          <circle key={index} cx={node.x} cy={node.y} r={progress >= node.show ? 9 : 0}
            fill={index === 3 ? '#fff' : accent} stroke="#fff" strokeWidth="2" />
        ))}
      </svg>,
    );
  }

  if (cue === 'grid_surge') {
    const pulse = 0.25 + 0.2 * Math.sin(seconds * 3.6);
    overlays.push(
      <AbsoluteFill key="grid" style={{
        backgroundImage: `linear-gradient(${accent}33 1px, transparent 1px), linear-gradient(90deg, ${accent}33 1px, transparent 1px)`,
        backgroundSize: '46px 46px',
        opacity: pulse,
        transform: `perspective(900px) rotateX(52deg) scale(1.45) translateY(${mod(frame * 0.6, 46)}px)`,
        transformOrigin: '50% 70%',
      }} />,
    );
  }

  if (cue === 'type_glitch') {
    const active = frame < 8 || (frame > Math.round(fps * 0.9) && frame < Math.round(fps * 0.9) + 4);
    if (active) {
      overlays.push(
        <React.Fragment key="glitch">
          <div style={{ position: 'absolute', left: '-6%', right: '-6%', top: '36%', height: 7, background: `${accent}bb`, transform: 'translateX(10px)', mixBlendMode: 'screen' }} />
          <div style={{ position: 'absolute', left: '-6%', right: '-6%', top: '41%', height: 3, background: '#ffffffcc', transform: 'translateX(-14px)', mixBlendMode: 'screen' }} />
        </React.Fragment>,
      );
    }
  }

  if (cue === 'split_mask') {
    const open = interpolate(frame, [0, Math.round(fps * 0.4)], [0, 1], { extrapolateRight: 'clamp' });
    overlays.push(
      <React.Fragment key="split">
        <div style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: `${46 * open}%`, background: 'linear-gradient(90deg, rgba(4,8,16,0.34), transparent)' }} />
        <div style={{ position: 'absolute', left: '50%', top: 0, bottom: 0, width: 2, background: `linear-gradient(180deg, transparent, ${accent}, transparent)`, opacity: 0.8 * open }} />
      </React.Fragment>,
    );
  }

  if (cue === 'particle_bloom') {
    const dots = Array.from({ length: 14 }).map((_, index) => {
      const localSeed = hash(`${seed}:${index}`);
      const x = (localSeed % 100);
      const y = ((localSeed >> 4) % 100);
      const drift = Math.sin(seconds * (0.8 + (index % 4) * 0.25) + index) * 14;
      const size = 4 + (index % 5) * 2;
      return (
        <div key={index} style={{
          position: 'absolute', left: `${x}%`, top: `${y + drift * 0.25}%`,
          width: size, height: size, borderRadius: '50%',
          background: index % 3 === 0 ? '#ffffff' : accent,
          boxShadow: `0 0 ${size * 3}px ${accent}`,
          opacity: 0.35 + 0.25 * Math.sin(seconds * 2 + index),
          transform: `translate(${drift}px, ${-drift * 0.6}px)`,
        }} />
      );
    });
    overlays.push(<AbsoluteFill key="particles">{dots}</AbsoluteFill>);
  }

  if (cue === 'step_counter') {
    const p = interpolate(frame, [0, Math.round(fps * 0.4)], [0, 1], { extrapolateRight: 'clamp' });
    const label = String(scene.beatLabel || scene.storyRole || 'STEP').toUpperCase().slice(0, 22);
    overlays.push(
      <div key="step" style={{
        position: 'absolute', left: '6%', top: isLandscape ? '14%' : '15.5%',
        padding: '7px 11px', borderRadius: 8,
        background: 'rgba(5,10,20,0.68)', border: `1px solid ${accent}88`,
        font: '800 11px "JetBrains Mono", monospace', letterSpacing: '0.16em', color: '#F8FAFC',
        opacity: p, transform: `translateX(${(1 - p) * -14}px)`,
      }}>{label}</div>,
    );
  }

  if (cue === 'film_grain') {
    overlays.push(
      <AbsoluteFill key="grain" style={{
        opacity: 0.11, mixBlendMode: 'overlay',
        backgroundImage: 'repeating-radial-gradient(circle at 17% 32%, rgba(255,255,255,0.8) 0 1px, transparent 1px 3px)',
        backgroundSize: `${mod(Math.round(seconds * 24), 3) + 3}px ${mod(Math.round(seconds * 24), 3) + 3}px`,
      }} />,
    );
  }

  // Final-cut director layer: per-second micro-beats drive a restrained
  // cinematic pulse, shaped shadow vignette and a soft warm/cool grade wash.
  const cut = scene.finalCut;
  if (cut) {
    const shadow = clamp01(Number(cut.shadowIntensity ?? 0.45));
    overlays.push(
      <AbsoluteFill
        key="finalcut-vignette"
        style={{
          background: 'radial-gradient(ellipse at 50% 44%, transparent 42%, rgba(3,6,12,0.34) 74%, rgba(2,4,10,0.82) 100%)',
          opacity: 0.42 + shadow * 0.42,
          mixBlendMode: 'multiply',
        }}
      />,
    );
    const warm = /warm/i.test(cut.colorGrade || cut.palette || '');
    const cool = /teal|cool/i.test(cut.colorGrade || cut.palette || '');
    overlays.push(
      <AbsoluteFill
        key="finalcut-grade"
        style={{
          background: `linear-gradient(135deg, ${warm ? 'rgba(255,178,94,0.16)' : 'rgba(255,255,255,0.05)'} 0%, transparent 42%, ${cool ? 'rgba(0,150,178,0.18)' : 'rgba(12,20,40,0.10)'} 100%)`,
          mixBlendMode: 'soft-light',
          opacity: 0.82,
        }}
      />,
    );
    const beats = cut.microBeats || [];
    const active = beats.find((beat) => {
      const length = Math.max(0.12, Number(beat.durationSec ?? 0.22));
      return seconds >= beat.atSec && seconds <= beat.atSec + length + 0.12;
    });
    if (active) {
      const length = Math.max(0.12, Number(active.durationSec ?? 0.22));
      const progress = clamp01((seconds - active.atSec) / length);
      const strength = clamp01(Number(active.intensity ?? 0.5));
      const fade = (1 - progress) * strength;
      overlays.push(
        <React.Fragment key="finalcut-beat">
          <AbsoluteFill
            style={{
              background: `radial-gradient(circle at ${active.event === 'light_pulse' || active.event === 'particle_burst' ? '68% 24%' : '50% 44%'}, #ffffff 0%, ${accent}66 24%, transparent 64%)`,
              opacity: fade * (active.event === 'shadow_shift' ? 0.10 : 0.22),
              mixBlendMode: 'screen',
            }}
          />
          {(active.event === 'punch_in' || active.event === 'speed_ramp') && (
            <div
              style={{
                position: 'absolute', inset: '5%',
                border: `2px solid ${accent}`,
                borderRadius: 26,
                opacity: fade * 0.36,
                transform: `scale(${0.94 + progress * 0.08})`,
              }}
            />
          )}
          {active.event === 'caption_pop' && (
            <div
              style={{
                position: 'absolute', left: '8%', top: isLandscape ? '18%' : '21%',
                width: 6 + progress * 54, height: 3,
                borderRadius: 2, background: accent,
                opacity: fade * 0.9,
              }}
            />
          )}
        </React.Fragment>,
      );
    }
  }

  // Universal subtle accent corner ticks keep the frame alive even on plain cues.
  const breathe = 0.35 + 0.2 * Math.sin(seconds * 2.2 + (seed % 5));
  overlays.push(
    <React.Fragment key="corners">
      <div style={{ position: 'absolute', left: '4.5%', bottom: isLandscape ? '12%' : '18%', width: 34, height: 2, background: accent, opacity: breathe }} />
      <div style={{ position: 'absolute', right: '4.5%', top: isLandscape ? '10%' : '12%', width: 2, height: 26, background: accent, opacity: breathe }} />
    </React.Fragment>,
  );

  return (
    <AbsoluteFill style={common}>
      {overlays}
    </AbsoluteFill>
  );
};
